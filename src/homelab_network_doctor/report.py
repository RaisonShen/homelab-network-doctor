"""Render check results as text, Markdown or JSON."""

from __future__ import annotations

import json

from .checks import FAIL, OK, WARN, CheckResult

_ICONS = {OK: "OK  ", WARN: "WARN", FAIL: "FAIL"}
_MD_ICONS = {OK: "✅", WARN: "⚠️", FAIL: "❌"}


def summarize(results: list[CheckResult]) -> dict[str, int]:
    counts = {OK: 0, WARN: 0, FAIL: 0}
    for result in results:
        counts[result.status] = counts.get(result.status, 0) + 1
    return counts


def render_text(results: list[CheckResult]) -> str:
    lines = [f"[{_ICONS[r.status]}] {r.name}: {r.detail}" for r in results]
    counts = summarize(results)
    lines.append(
        f"\n{counts[OK]} ok, {counts[WARN]} warning(s), {counts[FAIL]} failure(s)"
    )
    return "\n".join(lines)


def render_markdown(results: list[CheckResult]) -> str:
    lines = ["# HomeLab Network Doctor report", ""]
    for result in results:
        lines.append(
            f"- {_MD_ICONS[result.status]} **{result.name}** — {result.detail}"
        )
    counts = summarize(results)
    lines += [
        "",
        f"**Summary:** {counts[OK]} ok, {counts[WARN]} warning(s), "
        f"{counts[FAIL]} failure(s)",
    ]
    return "\n".join(lines)


def render_json(results: list[CheckResult]) -> str:
    payload = {
        "summary": summarize(results),
        "checks": [
            {"name": r.name, "status": r.status, "detail": r.detail}
            for r in results
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)
