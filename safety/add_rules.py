#!/usr/bin/env python3
"""Add the deny rules to your user settings without removing anything already there."""
import json, shutil, sys, time
from pathlib import Path

rules = json.loads((Path(__file__).parent / "block-trading-orders.json").read_text())["permissions"]["deny"]
target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / ".claude" / "settings.json"
target.parent.mkdir(parents=True, exist_ok=True)
settings = {}
if target.exists():
    settings = json.loads(target.read_text() or "{}")  # stops here, changing nothing, if invalid
    shutil.copy(target, f"{target}.backup-{int(time.time())}")
deny = settings.setdefault("permissions", {}).setdefault("deny", [])
added = [r for r in rules if r not in deny]
deny.extend(added)
target.write_text(json.dumps(settings, indent=2) + "\n")
print(f"Added {len(added)} rules to {target}")
