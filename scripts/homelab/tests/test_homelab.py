import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_plan  # noqa: E402
import machines  # noqa: E402

LIMITS = {
    "vm_id_range": [200, 299],
    "max_cores_each": 8,
    "max_memory_mb_each": 32768,
    "max_disk_gb_each": 200,
    "max_memory_mb_total": 65536,
    "max_disk_gb_total": 1000,
}


def web(**changes):
    return {"vm_id": 200, "cores": 2, "memory_mb": 4096, "disk_gb": 40,
            "address": "192.0.2.10/24", "groups": [], **changes}


def test_new_machine_takes_the_first_free_id():
    document = {"machines": {"web-01": web()}}
    changes = {"cores": 2, "memory_mb": 2048, "disk_gb": 20, "address": "192.0.2.11/24"}
    machines.set_machine(document, LIMITS, "web-02", changes)
    assert document["machines"]["web-02"]["vm_id"] == 201
    assert machines.problems(document, LIMITS) == []


def test_new_machine_needs_its_size_and_address():
    with pytest.raises(ValueError, match="needs"):
        machines.set_machine({"machines": {}}, LIMITS, "web-01", {"cores": 2})


def test_resize_changes_only_what_is_given():
    document = {"machines": {"web-01": web()}}
    machines.set_machine(document, LIMITS, "web-01", {"disk_gb": 80})
    assert document["machines"]["web-01"] == web(disk_gb=80)


def test_disk_cannot_shrink():
    with pytest.raises(ValueError, match="shrink"):
        machines.set_machine({"machines": {"web-01": web()}}, LIMITS, "web-01", {"disk_gb": 20})


@pytest.mark.parametrize("entry, reason", [
    (web(memory_mb=40000), "above the limit"),
    (web(vm_id=100), "vm_id must be between"),
    (web(address="192.0.2.10"), "address must look like"),
])
def test_bad_values_are_refused(entry, reason):
    assert any(reason in p for p in machines.problems({"machines": {"web-01": entry}}, LIMITS))


def test_own_network_must_be_listed_and_have_its_gateway():
    limits = {**LIMITS, "vlan_ids": [30]}
    good = {"machines": {"web-01": web(vlan_id=30, gateway="192.0.2.1")}}
    assert machines.problems(good, limits) == []
    assert "not listed" in " ".join(machines.problems(good, LIMITS))
    for bad in (web(vlan_id=30), web(vlan_id=30, gateway="198.51.100.1")):
        assert "needs a gateway" in " ".join(machines.problems({"machines": {"web-01": bad}}, limits))


def test_duplicate_address_and_total_memory_are_refused():
    document = {"machines": {f"web-{i}": web(vm_id=200 + i, memory_mb=30000) for i in range(3)}}
    found = " ".join(machines.problems(document, LIMITS))
    assert "already used" in found and "totals 90000" in found


def test_form_edit_writes_the_file_once(tmp_path):
    import yaml
    file, limits = tmp_path / "machines.yaml", tmp_path / "limits.yaml"
    file.write_text("machines: {}\n")
    limits.write_text(yaml.safe_dump(LIMITS))
    command = ["set", "--file", str(file), "--limits", str(limits), "--name", "web-01",
               "--cores", "2", "--memory-gb", "4", "--disk-gb", "40",
               "--address", "192.0.2.10/24"]
    assert machines.main(command) == 0
    first = file.read_text()
    assert machines.main(command) == 0
    assert file.read_text() == first


def change(actions, name="web-01", before=None, after=None, kind=check_plan.MACHINE):
    return {"type": kind, "address": f"{kind}.this", "index": name,
            "change": {"actions": actions, "before": before, "after": after}}


def shape(disk=40, memory=4096):
    return {"cpu": [{"cores": 2}], "memory": [{"dedicated": memory}], "disk": [{"size": disk}]}


@pytest.mark.parametrize("actions", [["delete"], ["delete", "create"], ["create", "delete"]])
def test_delete_and_replace_need_the_machine_named(actions):
    plan = {"resource_changes": [change(actions, before=shape())]}
    assert check_plan.review(plan)[1]
    assert not check_plan.review(plan, {"web-01"})[1]
    assert check_plan.review(plan, {"web-02"})[1]


def test_growing_is_allowed_and_shrinking_is_not():
    grow = {"resource_changes": [change(["update"], before=shape(), after=shape(disk=80))]}
    shrink = {"resource_changes": [change(["update"], before=shape(), after=shape(disk=20))]}
    assert check_plan.review(grow) == (
        ["update web-01: disk GB 40 to 80 (may restart the machine)"], [])
    assert check_plan.review(shrink, {"web-01"})[1]


def test_other_resource_types_are_refused():
    plan = {"resource_changes": [change(["create"], kind="proxmox_virtual_environment_user")]}
    assert check_plan.review(plan)[1]
