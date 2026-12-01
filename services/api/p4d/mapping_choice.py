"""Step 4 of report mapping: the model picks among vocabulary candidates, then rules and a critic check the pick.

For each term without reviewed codes:
1. Claude chooses one of the numbered candidates found in the CDM, or "none".
   It can only pick from the list (the answer schema enumerates the choices),
   so it cannot invent a concept or a code.
2. If nothing fits, it suggests up to 3 other phrasings in standard clinical
   wording; those are searched in the vocabulary and it chooses once more.
3. Rule checks (no model): right vocabulary and domain for the kind of term,
   a standard concept, a relationship that can serve as the main code, and a
   name that shares a word with the term (catches synonym-only matches).
4. A critic (a separate call) judges whether the chosen concept means what
   the report says.

The result is a proposal for a person to accept or correct. Nothing here
writes a code anywhere.
"""

from __future__ import annotations

import asyncio
import re
from typing import Any

from p4d import contracts
from p4d.llm import MODEL, default_client, structured_call
from p4d.mapping_candidates import ANATOMY_DOMAINS, FINDING_DOMAINS, CandidateFinder

PROMPT_VERSION = "mapping-choice-v3"
MAX_CANDIDATES = 15
MAX_ALTERNATIVES = 3
MAX_RADELEMENT = 6
CONCURRENCY = 4
EXPECTED = {
    "finding": ("SNOMED", FINDING_DOMAINS),
    "anatomy": ("SNOMED", ANATOMY_DOMAINS),
    "measurement": ("LOINC", ["Measurement"]),
}

CHOOSER_SYSTEM = """You map one term extracted from radiology reports to a standard concept for a clinical research \
database (OMOP). You are given the term, what kind of term it is, the report text it came from, and numbered candidate \
concepts found in the vocabulary. Choose only from the numbered candidates. Negation, uncertainty and \"not assessed\" are recorded separately from the code (as in OMOP NOTE_NLP term_exists), so the code names the thing itself: \"no pneumothorax\" is coded as Pneumothorax with the finding marked absent.

How to choose:
- Pick the concept that means what the term means in the quoted report text.
- Prefer standard concepts.
- Findings (SNOMED CT): prefer the general concept over one that adds a cause, age group (e.g. fetal), acuity or \
location the report does not state; those details are recorded separately.
- Anatomy (SNOMED CT body structures): prefer the "structure of ..." concept over "entire ...".
- Measurements (LOINC): prefer the concept matching what was measured and, if stated, the method.
- relationship: exact (same meaning); broader (the concept is more general than the term: acceptable); narrower (the \
concept adds detail the report does not state); related (associated but not the same).
- If no candidate is exact or broader, answer "none" with relationship "none", and give up to 3 alternative search \
phrasings in standard clinical terminology (for example the SNOMED CT preferred term) that might find the right \
concept. Otherwise leave alternative_search_terms empty.
- confidence: high only when the meaning clearly matches; low when you are guessing.
- reason: one or two sentences a reviewer can check.

RadElement common data elements (CDEs) may also be listed. They are not codes: they define a reporting item and \
its allowed values. Pick the one that describes this finding (radelement_choice), preferring published elements \
from general sets over ones built for an unrelated condition or procedure, or "none" when none fits. A CDE name can \
also suggest a better search phrasing."""

CRITIC_SYSTEM = """You review a proposed mapping from a term in a radiology report to a standard vocabulary concept, \
before a clinical informaticist sees it. Judge only whether the concept is an acceptable code for the thing the term \
names. Negation, uncertainty and \"not assessed\" are recorded separately from the code (as in OMOP NOTE_NLP term_exists), so the code names the thing itself: \"no pneumothorax\" is coded as Pneumothorax with the finding marked absent. Do not disagree because the report negates the finding.

Answer agree when a clinician coding this report would accept the concept as the code (same meaning, or a correct \
more general concept). Answer disagree when it means something else, names a different body site or kind of thing, \
or adds detail the report does not support. Answer unsure when the report text is not enough to decide. \
Give a one or two sentence reason."""


def chooser_schema(count: int, radelement_ids: list[str] | None = None) -> dict[str, Any]:
    text = {"type": "string"}
    return {
        "type": "object",
        "additionalProperties": False,
        "required": [
            "choice", "relationship", "confidence", "reason", "alternative_search_terms",
            "radelement_choice", "radelement_reason",
        ],
        "properties": {
            "radelement_choice": {"type": "string", "enum": [*(radelement_ids or []), "none"]},
            "radelement_reason": text,
            "choice": {"type": "string", "enum": [*(str(i) for i in range(1, count + 1)), "none"]},
            "relationship": {"type": "string", "enum": ["exact", "broader", "narrower", "related", "none"]},
            "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
            "reason": text,
            "alternative_search_terms": {"type": "array", "items": text},
        },
    }


CRITIC_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["verdict", "reason"],
    "properties": {"verdict": {"type": "string", "enum": ["agree", "disagree", "unsure"]}, "reason": {"type": "string"}},
}


def describe_candidates(candidates: list[dict[str, Any]]) -> str:
    if not candidates:
        return "(no candidates were found)"
    lines = []
    for i, c in enumerate(candidates, start=1):
        extra = [] if c["standard"] else ["non-standard"]
        if c.get("matchedName") and c["matchedName"].lower() != c["conceptName"].lower():
            extra.append(f"matched synonym: {c['matchedName']}")
        lines.append(
            f"{i}. {c['vocabularyId']} {c['conceptCode']} | {c['conceptName']} | domain {c['domainId']}"
            + (f" | {', '.join(extra)}" if extra else "")
        )
    return "\n".join(lines)


def describe_radelement(elements: list[dict[str, Any]]) -> str:
    if not elements:
        return "(none listed)"
    lines = []
    for e in elements:
        values = ", ".join(v["name"] for v in e["values"][:8]) or f"{e['valueType']} {e.get('unit', '')}".strip()
        sets = "; ".join(e["sets"][:2]) or "no set"
        lines.append(f"- {e['elementId']} | {e['name']} | {e['status']} | values: {values} | sets: {sets}")
    return "\n".join(lines)


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) >= 4 or w.isdigit()}


def rule_checks(kind: str, term: str, concept: dict[str, Any], relationship: str) -> list[str]:
    vocabulary, domains = EXPECTED[kind]
    problems = []
    if concept["vocabularyId"] != vocabulary:
        problems.append(f"A {kind} should be coded in {vocabulary}, not {concept['vocabularyId']}")
    if concept["domainId"] not in domains:
        problems.append(f"Domain '{concept['domainId']}' is unusual for a {kind} (expected {', '.join(domains)})")
    if not concept["standard"]:
        problems.append("Not a standard concept: use the standard concept it maps to")
    if relationship in ("narrower", "related"):
        problems.append(f"A {relationship} concept cannot be the main code (only exact or broader)")
    term_tokens = {w.lower() for w in re.findall(r"[A-Za-z0-9]+", term)}
    synonym_tokens = {w.lower() for w in re.findall(r"[A-Za-z0-9]+", concept.get("matchedName", ""))}
    if kind == "measurement" and term_tokens and term_tokens <= synonym_tokens:
        pass  # an abbreviation (e.g. LVEF) listed as a whole-word LOINC synonym is a real match
    elif not _words(term) & (_words(concept["conceptName"]) | _words(concept.get("matchedName", ""))):
        problems.append("The concept shares no word with the term; check the meaning")
    elif not _words(term) & _words(concept["conceptName"]):
        problems.append(f"Matched only through the synonym '{concept.get('matchedName')}'; check the meaning")
    return problems


class MappingChooser:
    def __init__(self, finder: CandidateFinder, client: Any | None = None, model: str = MODEL):
        self._finder = finder
        self._client = client or default_client()
        self.model = model

    def _context(self, entry: dict[str, Any]) -> str:
        quotes = "\n".join(f'- "{q}"' for q in entry["quotes"])
        return f"Term: {entry['term']}\nKind: {entry['kind']}\nReport text:\n{quotes}"

    async def _choose(
        self, entry: dict[str, Any], candidates: list[dict[str, Any]], radelement: list[dict[str, Any]]
    ) -> tuple[dict[str, Any] | None, str]:
        user = f"{self._context(entry)}\n\nCandidates:\n{describe_candidates(candidates)}"
        if radelement:
            user += f"\n\nRadElement CDEs:\n{describe_radelement(radelement)}"
        answer = await structured_call(
            self._client,
            system=CHOOSER_SYSTEM,
            user=user,
            schema=chooser_schema(len(candidates), [e["elementId"] for e in radelement]),
            model=self.model,
        )
        return answer.data, answer.problem or ""

    async def propose(self, entry: dict[str, Any]) -> dict[str, Any]:
        result: dict[str, Any] = {
            "term": entry["term"],
            "kind": entry["kind"],
            "searchedTerms": [entry["term"]],
            "checks": [],
            "model": self.model,
            "promptVersion": PROMPT_VERSION,
        }
        if entry.get("concept"):
            result["concept"] = entry["concept"]
        if entry.get("conceptMapCodes"):
            return contracts.validate("MappingProposal", {**result, "status": "already_mapped"})

        candidates = list(entry["candidates"][:MAX_CANDIDATES])
        radelement = list(entry.get("radElement", [])[:MAX_RADELEMENT])
        choice, problem = await self._choose(entry, candidates, radelement)
        if choice and choice["choice"] == "none" and choice["alternative_search_terms"]:
            seen = {c["conceptId"] for c in candidates}
            seen_cde = {e["elementId"] for e in radelement}
            before = (len(candidates), len(radelement))
            for phrase in choice["alternative_search_terms"][:MAX_ALTERNATIVES]:
                result["searchedTerms"].append(phrase)
                for c in self._finder.search(entry["kind"], phrase):
                    if c["conceptId"] not in seen and len(candidates) < MAX_CANDIDATES:
                        seen.add(c["conceptId"])
                        candidates.append(c)
                for e in self._finder.radelement_search(entry["kind"], phrase):
                    if e["elementId"] not in seen_cde and len(radelement) < MAX_RADELEMENT:
                        seen_cde.add(e["elementId"])
                        radelement.append(e)
            if (len(candidates), len(radelement)) != before:
                choice, problem = await self._choose(entry, candidates, radelement)
        if choice and choice.get("radelement_choice", "none") != "none":
            picked = next((e for e in radelement if e["elementId"] == choice["radelement_choice"]), None)
            if picked:
                result["radElement"] = {
                    "elementId": picked["elementId"],
                    "name": picked["name"],
                    "status": picked["status"],
                    "reason": choice.get("radelement_reason", ""),
                    "values": [v["name"] for v in picked["values"]]
                    or [f"{picked['valueType']} {picked.get('unit', '')}".strip()],
                }

        if choice is None:
            return contracts.validate("MappingProposal", {**result, "status": "needs_review", "checks": [f"No choice: {problem}"]})
        if choice["choice"] == "none":
            return contracts.validate("MappingProposal", {**result, "status": "no_match", "checks": [f"No candidate fits: {choice['reason']}"]})

        concept = candidates[int(choice["choice"]) - 1]
        relationship = choice["relationship"] if choice["relationship"] != "none" else "related"
        result["proposal"] = {"concept": concept, "relationship": relationship, "confidence": choice["confidence"], "reason": choice["reason"]}
        result["checks"] = rule_checks(entry["kind"], entry["term"], concept, relationship)

        critic = await structured_call(
            self._client,
            system=CRITIC_SYSTEM,
            user=(
                f"{self._context(entry)}\n\nProposed concept: {concept['vocabularyId']} {concept['conceptCode']} | "
                f"{concept['conceptName']} | domain {concept['domainId']}\nProposed relationship: {relationship}"
            ),
            schema=CRITIC_SCHEMA,
            model=self.model,
            effort="medium",
        )
        result["critic"] = critic.data or {"verdict": "unsure", "reason": f"No critic answer: {critic.problem}"}
        good = not result["checks"] and result["critic"]["verdict"] == "agree" and choice["confidence"] != "low"
        return contracts.validate("MappingProposal", {**result, "status": "proposed" if good else "needs_review"})

    async def propose_all(self, entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
        gate = asyncio.Semaphore(CONCURRENCY)

        async def one(entry: dict[str, Any]) -> dict[str, Any]:
            async with gate:
                return await self.propose(entry)

        return list(await asyncio.gather(*(one(e) for e in entries)))
