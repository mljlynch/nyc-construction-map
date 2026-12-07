"""Sanity-check freshly built data/ against the committed version before it ships.

Run with:  python3 pipeline/check_data.py   (after pipeline/build_data.py)

Exits non-zero if the new build looks broken (e.g. a Socrata outage returned partial
results), so the scheduled refresh doesn't deploy it.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_ROW_DROP = 0.05  # new data only grows; a real drop this big means a bad download


def committed(name: str) -> dict:
    out = subprocess.run(["git", "show", f"HEAD:data/{name}"], cwd=ROOT, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def current(name: str) -> dict:
    return json.loads((ROOT / "data" / name).read_text())


def main() -> None:
    errors = []
    old_meta, new_meta = committed("meta.json"), current("meta.json")
    old_rows, new_rows = len(committed("projects.json")["rows"]), len(current("projects.json")["rows"])
    old_ntas, new_ntas = len(committed("series.json")), len(current("series.json"))

    if new_rows < old_rows * (1 - MAX_ROW_DROP):
        errors.append(f"projects dropped from {old_rows:,} to {new_rows:,}")
    if new_ntas < old_ntas:
        errors.append(f"neighborhoods with data dropped from {old_ntas} to {new_ntas}")
    for key in ("hdbPermitCutoff", "hdbCompleteCutoff", "dataEnd"):
        if new_meta[key] < old_meta[key]:
            errors.append(f"{key} went backwards: {old_meta[key]} -> {new_meta[key]}")

    print(f"projects {old_rows:,} -> {new_rows:,}; NTAs {old_ntas} -> {new_ntas}")
    for key in ("hdbVersion", "hdbPermitCutoff", "hdbCompleteCutoff", "dataEnd"):
        print(f"{key}: {old_meta[key]} -> {new_meta[key]}")
    if errors:
        print("Refusing to ship this build:\n  " + "\n  ".join(errors), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
