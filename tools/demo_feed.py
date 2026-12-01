#!/usr/bin/env python3
"""Feed the demo's new information into Patient4D from a terminal.

    npm run demo                                         # local API (npm run dev)
    npm run demo -- --api https://host/api/patient4d     # behind WintEHR's proxy
    npm run demo -- --patient <id>                       # another curated patient

Keys: space or enter introduces the next study or event; r resets the demo;
s reprints the list; q quits. The workspace picks each change up on its own
(it polls every 5 seconds), so nothing in the clinician's view has to be
clicked. In real use this information arrives from the record itself.

This drives the demonstration endpoints only (/demo/steps, /imaging/ingest,
/demo/release, /demo/reset). It needs the API; the browser-only fixture mode
(npm run dev:mock) keeps its state in the page and cannot be fed from here.
"""

from __future__ import annotations

import argparse
import sys
from typing import Any

import httpx


def read_key() -> str:
    """One keypress without enter when stdin is a terminal; a whole line otherwise."""
    if not sys.stdin.isatty():
        line = sys.stdin.readline()
        return "q" if line == "" else (line.strip()[:1] or " ")
    import termios
    import tty

    fd = sys.stdin.fileno()
    saved = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        return sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, saved)


class Feed:
    def __init__(self, api: str, patient: str | None) -> None:
        self.client = httpx.Client(base_url=api.rstrip("/"), timeout=60)
        params = {"patient": patient} if patient else {}
        self.patient_id: str = self._call("GET", "/context", params=params)["patientId"]

    def _call(self, method: str, path: str, **kwargs: Any) -> Any:
        response = self.client.request(method, path, **kwargs)
        if response.is_error:
            try:
                message = response.json()["error"]["message"]
            except Exception:  # noqa: BLE001 - any unreadable error body
                message = response.text[:200]
            raise RuntimeError(f"{method} {path}: HTTP {response.status_code}: {message}")
        return response.json()

    def steps(self) -> list[dict[str, Any]]:
        return self._call("GET", "/demo/steps", params={"patientId": self.patient_id})

    def release(self, step: dict[str, Any]) -> dict[str, Any]:
        if step["kind"] == "study":
            return self._call("POST", "/imaging/ingest", json={"patientId": self.patient_id, "studyId": step["id"]})
        return self._call("POST", "/demo/release", json={"patientId": self.patient_id, "stepId": step["id"]})

    def reset(self) -> None:
        self._call("POST", "/demo/reset", json={"patientId": self.patient_id})


def show(steps: list[dict[str, Any]]) -> None:
    print()
    for number, step in enumerate(steps, 1):
        mark = "x" if step["released"] else " "
        print(f"  [{mark}] {number}. {step['label']}  ({step['kind']}, available {step['available_at']})")
    upcoming = next((s for s in steps if not s["released"]), None)
    print(f"\n  Next: {upcoming['label']}" if upcoming else "\n  All demo evidence introduced. r resets.")
    print("  space/enter: introduce next   r: reset   s: list   q: quit")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--api", default="http://localhost:8010/api", help="Patient4D API base (default: %(default)s)")
    parser.add_argument("--patient", help="patient id (default: the API's demo patient)")
    args = parser.parse_args()

    try:
        feed = Feed(args.api, args.patient)
        steps = feed.steps()
    except (httpx.HTTPError, RuntimeError) as error:
        print(f"Cannot reach the Patient4D API at {args.api}: {error}\nStart it with: npm run dev", file=sys.stderr)
        return 1
    if not steps:
        print(f"Patient {feed.patient_id} has no demo steps.")
        return 0
    print(f"Patient4D demo feed: patient {feed.patient_id}, API {args.api}")
    show(steps)

    while True:
        key = read_key().lower()
        try:
            if key in (" ", "\n", "\r", "n"):
                upcoming = next((s for s in steps if not s["released"]), None)
                if not upcoming:
                    print("  Nothing left to introduce. r resets.")
                    continue
                print(f"\n  Introducing {upcoming['label']}…", flush=True)
                result = feed.release(upcoming)
                print(f"  {result.get('status', 'done')}: state version {result.get('patientStateVersion', '?')}")
                for warning in result.get("warnings") or []:
                    print(f"  warning: {warning}")
                if result.get("status") == "failed":
                    print(f"  {result.get('message', '')} The patient state is unchanged.")
                steps = feed.steps()
                show(steps)
            elif key == "r":
                feed.reset()
                print("\n  Demo reset.")
                steps = feed.steps()
                show(steps)
            elif key == "s":
                steps = feed.steps()
                show(steps)
            elif key in ("q", "\x04", "\x1b"):
                return 0
        except (httpx.HTTPError, RuntimeError) as error:
            print(f"  error: {error}")
        except KeyboardInterrupt:
            return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
