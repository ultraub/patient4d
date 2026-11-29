"""In-memory demo session: which evidence has been released for each patient.

Deliberately not a database. The derived state is recomputed from the source
record plus this list, so a restart only resets the demo to stage 1.
"""

from __future__ import annotations

from collections import defaultdict


class SessionStore:
    def __init__(self) -> None:
        self._released: dict[str, list[str]] = defaultdict(list)

    def released(self, patient_id: str) -> list[str]:
        return list(self._released[patient_id])

    def release(self, patient_id: str, item_id: str) -> bool:
        """Returns False when the item was already released (duplicate ingest)."""
        if item_id in self._released[patient_id]:
            return False
        self._released[patient_id].append(item_id)
        return True

    def reset(self, patient_id: str) -> None:
        self._released.pop(patient_id, None)

    def version(self, patient_id: str) -> int:
        return 1 + len(self._released[patient_id])
