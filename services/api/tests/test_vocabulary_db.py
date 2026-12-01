"""Read-only vocabulary access, tested against a fake connection (no database needed)."""

from __future__ import annotations

import pytest

from p4d.vocabulary_db import OmopDbSettings, OmopVocabulary, VocabularyDbError


class Column:
    def __init__(self, name: str):
        self.name = name


class FakeCursor:
    def __init__(self, conn: FakeConnection):
        self.conn = conn
        self.description: list[Column] = []
        self._rows: list[tuple] = []

    def __enter__(self) -> FakeCursor:
        return self

    def __exit__(self, *_: object) -> None:
        pass

    def execute(self, query: str, params: dict | None = None) -> None:
        self.conn.executed.append((query, params or {}))
        if query == "SHOW transaction_read_only":
            self._rows = [(self.conn.read_only_setting,)]
        else:
            self.description = [Column("concept_id"), Column("concept_name")]
            self._rows = [(1, "Test concept")]

    def fetchone(self) -> tuple:
        return self._rows[0]

    def fetchall(self) -> list[tuple]:
        return self._rows


class FakeConnection:
    def __init__(self, read_only_setting: str = "on"):
        self.read_only_setting = read_only_setting
        self.read_only = False
        self.closed = False
        self.executed: list[tuple[str, dict]] = []

    def cursor(self) -> FakeCursor:
        return FakeCursor(self)

    def rollback(self) -> None:
        pass

    def close(self) -> None:
        self.closed = True


def test_refuses_a_session_that_is_not_read_only():
    conn = FakeConnection(read_only_setting="off")
    with pytest.raises(VocabularyDbError, match="not read-only"):
        OmopVocabulary(conn, "vocab")
    assert conn.closed


def test_marks_the_connection_read_only():
    conn = FakeConnection()
    OmopVocabulary(conn, "vocab")
    assert conn.read_only is True


def test_schema_name_must_be_a_plain_identifier():
    with pytest.raises(VocabularyDbError, match="plain schema name"):
        OmopVocabulary(FakeConnection(), "vocab; DROP TABLE concept")


def test_search_matches_every_word_with_parameters_and_filters():
    conn = FakeConnection()
    vocab = OmopVocabulary(conn, "vocab")
    rows = vocab.search("Pleural effusion, left", ["SNOMED"], standard_only=True, domain_ids=["Condition"], limit=5)
    assert rows == [{"concept_id": 1, "concept_name": "Test concept"}]
    query, params = conn.executed[-1]
    assert "vocab.concept_synonym" in query and "{s}" not in query
    assert "c.standard_concept = 'S'" in query and "c.domain_id = ANY(%(domains)s)" in query
    assert {params[k] for k in ("w0", "w1", "w2")} == {"%pleural%", "%effusion%", "%left%"}
    assert "pleural" not in query  # user text only ever travels as a parameter
    assert params["vocabs"] == ["SNOMED"] and params["limit"] == 5


def test_search_with_no_usable_words_does_not_query():
    conn = FakeConnection()
    vocab = OmopVocabulary(conn, "vocab")
    before = len(conn.executed)
    assert vocab.search(" , - ", ["SNOMED"]) == []
    assert len(conn.executed) == before


def test_settings_require_host_db_and_user(monkeypatch):
    for name in ("P4D_OMOP_HOST", "P4D_OMOP_DB", "P4D_OMOP_USER", "P4D_OMOP_VOCAB_SCHEMA"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(VocabularyDbError, match="P4D_OMOP_HOST, P4D_OMOP_DB, P4D_OMOP_USER"):
        OmopDbSettings.from_env()
    monkeypatch.setenv("P4D_OMOP_HOST", "db.example.test")
    monkeypatch.setenv("P4D_OMOP_DB", "cdm")
    monkeypatch.setenv("P4D_OMOP_USER", "reader")
    settings = OmopDbSettings.from_env()
    assert settings.describe() == "reader@db.example.test:5432/cdm" and settings.sslmode == "require"
    monkeypatch.setenv("P4D_OMOP_VOCAB_SCHEMA", "bad-name")
    with pytest.raises(VocabularyDbError, match="plain schema name"):
        OmopDbSettings.from_env()
