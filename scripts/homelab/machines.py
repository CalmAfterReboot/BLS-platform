#!/usr/bin/env python3
"""Check and edit machines.yaml. Running the same edit twice changes nothing."""

import argparse
import ipaddress
import re
import sys

import yaml

HEADER = "# Virtual machines. Edited by the pipeline form or by hand. Comments are not kept.\n"
NAME = re.compile(r"^[a-z][a-z0-9-]{0,61}[a-z0-9]$")
NUMBERS = ("vm_id", "cores", "memory_mb", "disk_gb")


def load(path):
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def problems(document, limits):
    """Return every reason this list of machines must not reach Proxmox."""
    found = []
    machines = document.get("machines") or {}
    seen = {}
    for name, machine in machines.items():
        if not NAME.match(str(name)):
            found.append(f"{name}: use lower case letters, digits and hyphens")
        missing = [k for k in (*NUMBERS, "address", "groups") if k not in machine]
        if missing:
            found.append(f"{name}: missing {', '.join(missing)}")
            continue
        if not all(type(machine[k]) is int and machine[k] > 0 for k in NUMBERS):
            found.append(f"{name}: {', '.join(NUMBERS)} must be whole numbers above zero")
            continue
        low, high = limits["vm_id_range"]
        if not low <= machine["vm_id"] <= high:
            found.append(f"{name}: vm_id must be between {low} and {high}")
        for key, limit in (("cores", "max_cores_each"), ("memory_mb", "max_memory_mb_each"),
                           ("disk_gb", "max_disk_gb_each")):
            if machine[key] > limits[limit]:
                found.append(f"{name}: {key} {machine[key]} is above the limit of {limits[limit]}")
        try:
            address = ipaddress.ip_interface(machine["address"])
            if "/" not in str(machine["address"]):
                raise ValueError
        except ValueError:
            found.append(f"{name}: address must look like 192.0.2.10/24")
            continue
        if "vlan_id" in machine:
            if machine["vlan_id"] not in limits.get("vlan_ids", []):
                found.append(f"{name}: vlan_id {machine['vlan_id']} is not listed in vlan_ids")
            try:
                inside = ipaddress.ip_address(machine.get("gateway", "")) in address.network
            except ValueError:
                inside = False
            if not inside:
                found.append(f"{name}: a machine with its own vlan_id needs a gateway inside its address range")
        for key, value in (("vm_id", machine["vm_id"]), ("address", address.ip)):
            if (key, value) in seen:
                found.append(f"{name}: {key} {value} is already used by {seen[key, value]}")
            seen[key, value] = name
    for key, limit in (("memory_mb", "max_memory_mb_total"), ("disk_gb", "max_disk_gb_total")):
        total = sum(m.get(key, 0) for m in machines.values() if type(m.get(key, 0)) is int)
        if total > limits[limit]:
            found.append(f"all machines: {key} totals {total}, above the limit of {limits[limit]}")
    return found


def set_machine(document, limits, name, changes):
    """Add a machine, or change only the values given. Disks only grow."""
    machines = document.setdefault("machines", {}) or {}
    document["machines"] = machines
    current = machines.get(name)
    if current is None:
        missing = [k for k in ("cores", "memory_mb", "disk_gb", "address") if k not in changes]
        if missing:
            raise ValueError(f"a new machine needs {', '.join(missing)}")
        used = {m["vm_id"] for m in machines.values()}
        low, high = limits["vm_id_range"]
        free = next((i for i in range(low, high + 1) if i not in used), None)
        if free is None:
            raise ValueError("no free vm_id left in the range")
        current = {"vm_id": free, "groups": []}
    elif changes.get("disk_gb", current["disk_gb"]) < current["disk_gb"]:
        raise ValueError(f"a disk cannot shrink ({current['disk_gb']} GB today)")
    elif "vm_id" in changes and changes["vm_id"] != current["vm_id"]:
        raise ValueError("vm_id cannot change on an existing machine")
    machines[name] = {**current, **changes}
    return document


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check", "set", "remove"])
    parser.add_argument("--file", default="machines.yaml")
    parser.add_argument("--limits", default="limits.yaml")
    parser.add_argument("--name", default="")
    for flag in ("--vm-id", "--cores", "--memory-gb", "--disk-gb", "--address", "--groups"):
        parser.add_argument(flag, default="")
    args = parser.parse_args(argv)

    document, limits = load(args.file), load(args.limits)
    try:
        if args.command == "set":
            changes = {}
            for key, text, scale in (("vm_id", args.vm_id, 1), ("cores", args.cores, 1),
                                     ("memory_mb", args.memory_gb, 1024),
                                     ("disk_gb", args.disk_gb, 1)):
                if text:
                    changes[key] = int(text) * scale
            if args.address:
                changes["address"] = args.address
            if args.groups:
                changes["groups"] = [g.strip() for g in args.groups.split(",") if g.strip()]
            set_machine(document, limits, args.name, changes)
        elif args.command == "remove":
            (document.get("machines") or {}).pop(args.name, None)
    except ValueError as error:
        print(f"Refused: {error}", file=sys.stderr)
        return 1

    found = problems(document, limits)
    if found:
        print("\n".join(f"Refused: {line}" for line in found), file=sys.stderr)
        return 1
    if args.command != "check":
        with open(args.file, "w", encoding="utf-8") as handle:
            handle.write(HEADER + yaml.safe_dump(document, sort_keys=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
