"""Read-only access to the vocabulary tables of an OMOP CDM (candidate search for concept mapping).

Patient4D never writes to the CDM. Every session is opened read-only on the
server side (``default_transaction_read_only``) and checked before use; a
connection that does not report read-only is closed and refused.

Connection settings come from the environment (see .env.example):
    P4D_OMOP_HOST, P4D_OMOP_PORT (5432), P4D_OMOP_DB, P4D_OMOP_USER,
    P4D_OMOP_VOCAB_SCHEMA (optional; found automatically when there is one),
    P4D_OMOP_SSLMODE (require).
The password is never read by this code: libpq takes it from the user's own
~/.pgpass file (or PGPASSWORD), so it stays out of settings, logs and git.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
STATEMENT_TIMEOUT_MS = 60_000


class VocabularyDbError(RuntimeError):
    pass


def load_dotenv(path: Path, prefixes: tuple[str, ...] = ("P4D_OMOP_",)) -> None:
    """Minimal .env reader for keys starting with `prefixes` only; values already in the environment win."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        key, sep, value = line.strip().partition("=")
        if sep and key.startswith(prefixes) and value.strip() and key not in os.environ:
            os.environ[key] = value.strip().strip('"').strip("'")


@dataclass(frozen=True)
class OmopDbSettings:
    host: str
    dbname: str
    user: str
    port: int = 5432
    vocab_schema: str | None = None
    sslmode: str = "require"

    @classmethod
    def from_env(cls) -> OmopDbSettings:
        missing = [name for name in ("P4D_OMOP_HOST", "P4D_OMOP_DB", "P4D_OMOP_USER") if not os.getenv(name)]
        if missing:
            raise VocabularyDbError(f"Set {', '.join(missing)} (see .env.example); put the password in ~/.pgpass")
        schema = os.getenv("P4D_OMOP_VOCAB_SCHEMA") or None
        if schema and not IDENTIFIER.match(schema):
            raise VocabularyDbError(f"P4D_OMOP_VOCAB_SCHEMA '{schema}' is not a plain schema name")
        return cls(
            host=os.environ["P4D_OMOP_HOST"],
            dbname=os.environ["P4D_OMOP_DB"],
            user=os.environ["P4D_OMOP_USER"],
            port=int(os.getenv("P4D_OMOP_PORT", "5432")),
            vocab_schema=schema,
            sslmode=os.getenv("P4D_OMOP_SSLMODE", "require"),
        )

    def describe(self) -> str:
        return f"{self.user}@{self.host}:{self.port}/{self.dbname}"


def _connect(settings: OmopDbSettings) -> Any:
    import psycopg  # optional dependency: pip install -e '.[omop]'

    return psycopg.connect(
        host=settings.host,
        port=settings.port,
        dbname=settings.dbname,
        user=settings.user,
        sslmode=settings.sslmode,
        # Read-only enforced by the server for every transaction in this session.
        options=f"-c default_transaction_read_only=on -c statement_timeout={STATEMENT_TIMEOUT_MS}",
        application_name="patient4d-vocabulary",
        connect_timeout=15,
    )


class OmopVocabulary:
    """Lookups over CONCEPT / CONCEPT_SYNONYM / CONCEPT_RELATIONSHIP. Read-only by construction."""

    def __init__(self, connection: Any, schema: str):
        if not IDENTIFIER.match(schema):
            raise VocabularyDbError(f"'{schema}' is not a plain schema name")
        self._conn = connection
        self.schema = schema
        self._conn.read_only = True
        if self.scalar("SHOW transaction_read_only") != "on":
            self._conn.close()
            raise VocabularyDbError("The session is not read-only; refusing to use it")

    @classmethod
    def open(cls, settings: OmopDbSettings | None = None) -> OmopVocabulary:
        settings = settings or OmopDbSettings.from_env()
        connection = _connect(settings)
        schema = settings.vocab_schema
        if schema is None:
            schemas = vocabulary_schemas(connection)
            if len(schemas) != 1:
                connection.close()
                raise VocabularyDbError(
                    f"Found vocabulary tables in {schemas or 'no schema'}; set P4D_OMOP_VOCAB_SCHEMA to choose one"
                )
            schema = schemas[0]
        return cls(connection, schema)

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> OmopVocabulary:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def rows(self, query: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        with self._conn.cursor() as cursor:
            cursor.execute(query.replace("{s}", self.schema), params or {})
            names = [d.name for d in cursor.description or []]
            result = [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]
        self._conn.rollback()  # nothing to commit; end the read-only transaction
        return result

    def scalar(self, query: str) -> Any:
        with self._conn.cursor() as cursor:
            cursor.execute(query)
            value = cursor.fetchone()[0]
        self._conn.rollback()
        return value

    def vocabulary_versions(self, vocabulary_ids: list[str]) -> list[dict[str, Any]]:
        return self.rows(
            "SELECT vocabulary_id, vocabulary_name, vocabulary_version FROM {s}.vocabulary "
            "WHERE vocabulary_id = ANY(%(ids)s) ORDER BY vocabulary_id",
            {"ids": vocabulary_ids},
        )

    def concept_by_code(self, vocabulary_id: str, code: str) -> dict[str, Any] | None:
        found = self.rows(
            "SELECT concept_id, concept_name, domain_id, vocabulary_id, concept_class_id, standard_concept, concept_code, "
            "invalid_reason FROM {s}.concept WHERE vocabulary_id = %(v)s AND concept_code = %(c)s",
            {"v": vocabulary_id, "c": code},
        )
        return found[0] if found else None

    def search(
        self,
        text: str,
        vocabulary_ids: list[str],
        *,
        standard_only: bool = False,
        domain_ids: list[str] | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """Valid concepts whose name or a synonym contains every word of `text`, closest names first."""
        words = [w for w in re.split(r"[^\w]+", text.lower()) if len(w) > 1][:8]
        if not words:
            return []
        params: dict[str, Any] = {"vocabs": vocabulary_ids, "text": text.lower(), "limit": limit}
        name_filter = " AND ".join(f"lower(n.name) LIKE %(w{i})s" for i in range(len(words)))
        params.update({f"w{i}": f"%{w}%" for i, w in enumerate(words)})
        filters = ["c.vocabulary_id = ANY(%(vocabs)s)", "c.invalid_reason IS NULL"]
        if standard_only:
            filters.append("c.standard_concept = 'S'")
        if domain_ids:
            filters.append("c.domain_id = ANY(%(domains)s)")
            params["domains"] = domain_ids
        return self.rows(
            f"""
            WITH n AS (
              SELECT concept_id, concept_name AS name FROM {{s}}.concept
              WHERE vocabulary_id = ANY(%(vocabs)s) AND invalid_reason IS NULL
              UNION ALL
              SELECT cs.concept_id, cs.concept_synonym_name AS name
              FROM {{s}}.concept_synonym cs JOIN {{s}}.concept c2 ON c2.concept_id = cs.concept_id
              WHERE c2.vocabulary_id = ANY(%(vocabs)s) AND c2.invalid_reason IS NULL
            ), hits AS (
              SELECT n.concept_id, min(n.name) AS matched_name,
                     bool_or(lower(n.name) = %(text)s) AS exact, min(length(n.name)) AS shortest
              FROM n WHERE {name_filter} GROUP BY n.concept_id
            )
            SELECT c.concept_id, c.concept_name, c.domain_id, c.vocabulary_id, c.concept_class_id,
                   c.standard_concept, c.concept_code, h.matched_name, h.exact
            FROM hits h JOIN {{s}}.concept c ON c.concept_id = h.concept_id
            WHERE {" AND ".join(filters)}
            ORDER BY h.exact DESC, (c.standard_concept = 'S') DESC NULLS LAST, h.shortest, c.concept_id
            LIMIT %(limit)s
            """,
            params,
        )


def vocabulary_schemas(connection: Any) -> list[str]:
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT table_schema FROM information_schema.tables WHERE lower(table_name) = 'concept' "
            "AND table_schema IN (SELECT table_schema FROM information_schema.tables WHERE lower(table_name) = 'vocabulary') "
            "ORDER BY table_schema"
        )
        schemas = [row[0] for row in cursor.fetchall()]
    connection.rollback()
    return schemas
