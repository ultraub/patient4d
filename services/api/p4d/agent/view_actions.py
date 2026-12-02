"""View actions that follow from what an answer cites.

The model chooses its own view commands (highlight, open a study, overlay...).
This module adds a floor under that choice, derived from the answer's
citations, so an answer that rests on a study or an organ always comes with a
way to see it:

- the answer cites a study's evidence and no study is opened -> open the most
  recent cited study;
- the answer cites findings on anatomy and nothing is highlighted or focused ->
  highlight that anatomy.

It also tidies the list so applying every command in order gives one coherent
view: at most one `open_study`, one `set_layer` and one timepoint command (the
first, which is the model's most relevant choice). The model's order is kept,
derived commands go after it, `open_evidence` (a modal dialog) goes last so it
never runs automatically, and ids are renumbered. Everything here only changes
the view.
"""

from __future__ import annotations

from typing import Any

MAX_HIGHLIGHT = 8
_SINGLE = {"open_study", "set_layer", "set_timepoint", "compare_timepoints"}
_TIMEPOINT = {"set_timepoint", "compare_timepoints"}
_MODAL = {"open_evidence"}


def derive_view_actions(commands: list[dict[str, Any]], cited: list[str], state: dict[str, Any]) -> list[dict[str, Any]]:
    evidence = {e["id"]: e for e in state["evidence"]}
    studies = {s["id"]: s for s in state["imagingStudies"]}
    out = [dict(c) for c in commands]

    cited_studies = [evidence[e]["studyId"] for e in cited if evidence.get(e, {}).get("studyId") in studies]
    if cited_studies and not any(c["action"] == "open_study" for c in out):
        latest = max(dict.fromkeys(cited_studies), key=lambda s: studies[s]["availableAt"])
        out.append({"action": "open_study", "studyId": latest})

    if not any(c["action"] in ("highlight_anatomy", "focus_anatomy", "show_relationships") for c in out):
        cited_set = set(cited)
        anatomy = [a for f in state["findings"] if cited_set & set(f["evidenceIds"]) for a in f["anatomyIds"]]
        if anatomy:
            out.append({"action": "highlight_anatomy", "anatomyIds": list(dict.fromkeys(anatomy))[:MAX_HIGHLIGHT]})

    # `open_evidence` opens a modal dialog. As the first action it would run automatically when the answer
    # arrives and block every other button until closed, so it always goes last (still one click away).
    out.sort(key=lambda c: c["action"] in _MODAL)

    tidy: list[dict[str, Any]] = []
    seen: set[str] = set()
    for command in out:
        kind = "timepoint" if command["action"] in _TIMEPOINT else command["action"]
        if command["action"] in _SINGLE and kind in seen:
            continue
        seen.add(kind)
        tidy.append(command)
    return [{**c, "id": f"vc-{i + 1}"} for i, c in enumerate(tidy)]
