#!/usr/bin/env python3
"""Read `tofu show -json <plan>` and refuse changes that lose data.

A machine is deleted or replaced only when its name is passed with --allow-destroy.
A disk is never shrunk. The summary says which machines will restart.
"""

import argparse
import json
import sys

MACHINE = "proxmox_virtual_environment_vm"


def block(values, name):
    items = (values or {}).get(name) or [{}]
    return items[0]


def review(plan, allow_destroy=()):
    """Return (summary lines, refusals)."""
    summary, refused = [], []
    for item in plan.get("resource_changes", []):
        actions = item["change"]["actions"]
        if actions in (["no-op"], ["read"]):
            continue
        before, after = item["change"].get("before"), item["change"].get("after")
        name = item.get("index") or item["address"]
        if item["type"] != MACHINE:
            refused.append(f"{item['address']}: this pipeline only manages virtual machines")
            continue
        if "delete" in actions:
            word = "REPLACE (disk is erased)" if "create" in actions else "DELETE"
            summary.append(f"{word} {name}")
            if name not in allow_destroy:
                refused.append(f"{name}: would be {word.split()[0].lower()}d. "
                               "Name it in allow_destroy if you mean it")
            continue
        if actions == ["create"]:
            summary.append(f"create {name}: {block(after, 'cpu').get('cores')} cores, "
                           f"{block(after, 'memory').get('dedicated')} MB, "
                           f"{block(after, 'disk').get('size')} GB")
            continue
        changes = []
        for group, key, label in (("cpu", "cores", "cores"), ("memory", "dedicated", "memory MB"),
                                  ("disk", "size", "disk GB")):
            old, new = block(before, group).get(key), block(after, group).get(key)
            if old != new:
                changes.append(f"{label} {old} to {new}")
                if group == "disk" and (new is None or new < old):
                    refused.append(f"{name}: a disk cannot shrink")
        summary.append(f"update {name}: {', '.join(changes) or 'settings other than size'} "
                       "(may restart the machine)")
    return summary, refused


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan_json")
    parser.add_argument("--allow-destroy", default="", help="comma-separated machine names")
    args = parser.parse_args(argv)
    with open(args.plan_json, encoding="utf-8") as handle:
        plan = json.load(handle)
    allowed = {n.strip() for n in args.allow_destroy.split(",") if n.strip()}
    summary, refused = review(plan, allowed)
    print("\n".join(f"- {line}" for line in summary) or "No changes.")
    for line in refused:
        print(f"Refused: {line}")
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main())
