"""In-memory demo session: which evidence has been released for each patient.

Deliberately not a database. The derived state is recomputed from the source
record plus this list, so a restart only resets the demo to stage 1.

The version is a per-patient counter that only ever increases while the
process runs: every release and every reset that changes the list bumps it.
Deriving it from the length of the list would hand out the same number for
two different states (release A, reset, release B), which defeats the
stale-answer check.
"""

from __future__ import annotations

from collections import defaultdict


class SessionStore:
    def __init__(self) -> None:
        self._released: dict[str, list[str]] = defaultdict(list)
        self._version: dict[str, int] = defaultdict(lambda: 1)

    def released(self, patient_id: str) -> list[str]:
        return list(self._released[patient_id])

    def release(self, patient_id: str, item_id: str) -> bool:
        """Returns False when the item was already released (duplicate ingest)."""
        if item_id in self._released[patient_id]:
            return False
        self._released[patient_id].append(item_id)
        self._version[patient_id] += 1
        return True

    def reset(self, patient_id: str) -> None:
        if self._released.pop(patient_id, None):
            self._version[patient_id] += 1

    def version(self, patient_id: str) -> int:
        return self._version[patient_id]
