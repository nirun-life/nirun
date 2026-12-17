"""Compare the snapshots smoke.sh takes after each step with the 16.0 baseline.

Usage: compare.py <folder of the snapshots> <version>
Fails when records or unit conversions that must survive an upgrade changed, and
prints every other difference for review.
"""

# pylint: disable=print-used
import json
import math
import sys
from pathlib import Path

# Datasets no step may change (migration_snapshot.py)
STRICT = [
    "ni.patient",
    "ni.encounter",
    "ni.observation",
    "survey.user_input",
    "survey.user_input.line",
    "ni.workflow.event",
    "res.users.role",
]


def load(folder, name):
    return json.loads((Path(folder) / name).read_text())


def changed_records(before, after):
    old, new = before.get("records", {}), after.get("records", {})
    return sorted(
        (k for k in old.keys() | new.keys() if old.get(k) != new.get(k)), key=int
    )


def main(folder, version):
    major = version.split(".")[0]
    base, snap = load(folder, "snap-16.json"), load(folder, f"snap-{major}.json")
    failures = []

    for name in STRICT:
        before, after = base["datasets"].get(name), snap["datasets"].get(name)
        if before is None or after is None:
            failures.append(f"{name}: not in the snapshot")
            continue
        for key in sorted(before.keys() | after.keys()):
            if key != "records" and before.get(key) != after.get(key):
                failures.append(
                    f"{name}.{key}: {before.get(key)} -> {after.get(key)} "
                    f"(records {changed_records(before, after)[:10]})"
                )

    for group, users in base["groups"].items():
        if snap["groups"].get(group) != users:
            failures.append(
                f"group {group}: {users} -> {snap['groups'].get(group)} users"
            )

    before, after = load(folder, "uom-16.json"), load(folder, f"uom-{major}.json")
    if not before:
        failures.append("no Nirun or user-created unit to check")
    for uom, (name, ratio) in before.items():
        new = after.get(uom)
        if not new or not math.isclose(ratio, new[1], rel_tol=1e-4):
            failures.append(f"unit {name}: ratio {ratio} -> {new and new[1]}")

    # For review: what else differs from the baseline
    for name, data in sorted(snap["datasets"].items()):
        old = base["datasets"].get(name)
        if name in STRICT or old == data:
            continue
        keys = sorted(
            k
            for k in (old or {}).keys() | (data or {}).keys()
            if k != "records" and (old or {}).get(k) != (data or {}).get(k)
        )
        for key in keys:
            values = [(d or {}).get(key) for d in (old, data)]
            text = "changed" if key == "sha256" else f"{values[0]} -> {values[1]}"
            print(f"{version} differs: {name}.{key}: {text}")
    for name in sorted(base["counts"].keys() | snap["counts"].keys()):
        values = base["counts"].get(name), snap["counts"].get(name)
        if name.startswith(("ni.", "survey.")) and values[0] != values[1]:
            print(f"{version} differs: count of {name}: {values[0]} -> {values[1]}")

    if failures:
        print("\n".join(f"::error::{version}: {f}" for f in failures))
        sys.exit(1)
    print(
        f"{version}: data unchanged ({len(before)} unit conversions, "
        + ", ".join(f"{base['datasets'][n]['count']} {n}" for n in STRICT)
        + ")"
    )


if __name__ == "__main__":
    main(*sys.argv[1:])
