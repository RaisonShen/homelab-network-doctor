"""Guardian: re-apply hand-written ad-blocking layers after a panel deploy.

Panels that generate the core config (sing-box ``config.json``) from their
own database wipe anything edited into the generated file on every deploy
or update. The fix that survives is a small idempotent guardian: back up,
ensure the rule-sets and REJECT rules exist, validate, write atomically.
Run it on a timer and a redeploy heals itself within minutes.

This module is deliberately generic: you declare which local rule-set
files must be present; it never invents routing policy of its own.
"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path


def ensure_adblock_layers(
    config: dict, rule_sets: dict[str, str]
) -> tuple[dict, list[str]]:
    """Return (config, changes) with ad-blocking layers guaranteed present.

    ``rule_sets`` maps tag -> local .srs path. Idempotent: running it on an
    already-fixed config returns no changes.
    """
    changes: list[str] = []
    route = config.setdefault("route", {})

    existing = {entry.get("tag") for entry in route.get("rule_set", [])}
    route.setdefault("rule_set", [])
    for tag, path in rule_sets.items():
        if tag not in existing:
            route["rule_set"].append(
                {"format": "binary", "path": path, "tag": tag, "type": "local"}
            )
            changes.append(f"added rule_set {tag} ({path})")

    rules = route.setdefault("rules", [])
    present = {
        tuple(rule.get("rule_set", []))
        for rule in rules
        if rule.get("action") == "reject"
    }
    for tag in rule_sets:
        if (tag,) not in present:
            rules.append({"action": "reject", "rule_set": [tag]})
            changes.append(f"added REJECT rule for {tag}")

    return config, changes


def apply_guardian(
    config_path: str | Path,
    rule_sets: dict[str, str],
    *,
    dry_run: bool = False,
) -> list[str]:
    """Ensure layers in the config file at ``config_path``.

    Returns the list of changes made (or that would be made, if dry-run).
    Writes are atomic and the previous file is kept as ``.bak-guardian``.
    """
    path = Path(config_path)
    for tag, rule_path in rule_sets.items():
        if not Path(rule_path).exists():
            raise FileNotFoundError(
                f"rule-set file for {tag!r} not found: {rule_path}. "
                "Fetch it first; a guardian that points at a missing file "
                "fails silently on every run."
            )

    config = json.loads(path.read_text(encoding="utf-8"))
    config, changes = ensure_adblock_layers(config, rule_sets)
    if not changes or dry_run:
        return changes

    shutil.copyfile(path, str(path) + ".bak-guardian")
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(config, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(tmp_name, path)
    except BaseException:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise
    return changes
