"""Who is asking: the clinician's role, chosen once in the copilot.

The role tailors which questions the copilot suggests and how it frames its
answers. It never changes the rules: every role gets cited, grounded answers,
the same timepoint cut, and actions that only change the view.
"""

from __future__ import annotations

from typing import Any

ROLES: dict[str, dict[str, str]] = {
    "radiologist": {
        "label": "radiologist",
        "suggest": (
            "The clinician is a radiologist. Favour questions about the imaging itself: comparison with prior "
            "studies, findings that are unexpected or incidental, whether the study answered the clinical "
            "question or another modality would, and where the imaging and the rest of the record disagree."
        ),
        "answer": (
            "The clinician is a radiologist. Lead with the imaging: describe findings precisely, compare with "
            "prior studies, and say how they fit or conflict with the clinical picture. Keep management detail "
            "brief."
        ),
        "lead": "How does the {study} compare with the prior imaging, and what is new or unexpected?",
    },
    "primary_care": {
        "label": "primary care physician",
        "suggest": (
            "The clinician is the patient's primary care physician. Favour questions about the longer course: "
            "baseline and chronic conditions, medications and their reconciliation, results still outstanding, "
            "follow-up after this admission, and what to explain to the patient."
        ),
        "answer": (
            "The clinician is the patient's primary care physician. Frame the answer around the patient's "
            "overall course: what changed from baseline, what it means for ongoing care, medications and "
            "follow-up. Explain imaging findings in plain clinical terms."
        ),
        "lead": "What changed from this patient's baseline, and what needs follow-up after this admission?",
    },
    "emergency": {
        "label": "emergency physician",
        "suggest": (
            "The clinician is an emergency physician. Favour questions about what is urgent: immediate threats, "
            "the leading diagnosis and what must not be missed, disposition (admit, observe, discharge), and "
            "what to order next."
        ),
        "answer": (
            "The clinician is an emergency physician. Be brief and lead with what is urgent: immediate risks, "
            "the leading explanation and the alternatives that must not be missed, and what would change "
            "disposition."
        ),
        "lead": "What here is most urgent, and what diagnosis must not be missed?",
    },
    "hospitalist": {
        "label": "hospitalist",
        "suggest": (
            "The clinician is the hospitalist managing the admission. Favour questions about the inpatient "
            "course: whether treatment is working, trends since admission, what changed since the last "
            "assessment, and readiness for discharge."
        ),
        "answer": (
            "The clinician is the hospitalist managing the admission. Frame the answer around the inpatient "
            "course: response to treatment, trends since admission, and what stands between the patient and "
            "discharge."
        ),
        "lead": "Is the current treatment working, and what is still in the way of discharge?",
    },
}


def known(role: Any) -> str | None:
    """The role if it is one we know; anything else is treated as no role."""
    return role if isinstance(role, str) and role in ROLES else None


def suggest_focus(role: Any) -> str:
    role = known(role)
    return f"\n\n{ROLES[role]['suggest']}" if role else ""


def answer_focus(role: Any) -> str:
    role = known(role)
    return ROLES[role]["answer"] if role else ""
