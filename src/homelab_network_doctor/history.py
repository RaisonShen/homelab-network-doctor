"""Run history: append each report, diff against the previous run.

Long-term maintenance works when you only hear about *changes*: a check
that newly fails, or one that recovered. A wall of identical green output
every morning teaches you to ignore it.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from .checks import FAIL, OK, CheckResult


def append_run(path: str | Path, results: list[CheckResult]) -> None:
    record = {
        "ts": int(time.time()),
        "checks": {r.name: r.status for r in results},
    }
    with Path(path).open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def load_runs(path: str | Path) -> list[dict]:
    file = Path(path)
    if not file.exists():
        return []
    runs = []
    for line in file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            runs.append(json.loads(line))
    return runs


def diff_against_previous(
    path: str | Path, results: list[CheckResult]
) -> list[str]:
    """Human-readable changes versus the last recorded run."""
    runs = load_runs(path)
    if not runs:
        return ["first recorded run; no baseline to compare against"]
    previous: dict[str, str] = runs[-1].get("checks", {})
    notes: list[str] = []
    for result in results:
        before = previous.get(result.name)
        if before is None:
            notes.append(f"new check: {result.name} is {result.status}")
        elif before != result.status:
            if result.status == FAIL:
                notes.append(f"NEW FAILURE: {result.name} ({before} -> fail)")
            elif result.status == OK and before == FAIL:
                notes.append(f"recovered: {result.name} (fail -> ok)")
            else:
                notes.append(f"changed: {result.name} ({before} -> {result.status})")
    if not notes:
        notes.append("no change since the previous run")
    return notes
