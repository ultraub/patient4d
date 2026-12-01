"""Clinical state engine contract."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class DemoStep:
    """One piece of evidence that can be introduced during the demonstration."""

    id: str
    kind: str  # "study" | "event"
    label: str
    available_at: str


class ClinicalStateEngine(Protocol):
    async def build(self, patient_id: str, released: list[str], at: str | None = None) -> dict[str, Any]:
        """Return a PatientState.

        released: ids of studies/events introduced so far (the store's list).
        at: optional ISO timestamp. Nothing with availableAt later than `at`
            may appear anywhere in the result.
        The API overwrites `version` with the session store's counter, so the
        value an engine puts there only matters when it is called directly.
        """
        ...

    def steps(self, patient_id: str) -> list[DemoStep]:
        """Evidence that can still be introduced, in clinical order."""
        ...
