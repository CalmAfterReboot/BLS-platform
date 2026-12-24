mock_provider "proxmox" {}

variables {
  machines_file        = "tests/fixtures/machines.yaml"
  node                 = "pve1"
  gateway              = "192.0.2.1"
  dns_servers          = ["192.0.2.1"]
  admin_ssh_public_key = "ssh-ed25519 AAAAexample ops"
}

run "one_machine_for_each_entry" {
  command = plan

  assert {
    condition     = length(proxmox_virtual_environment_vm.this) == 2
    error_message = "Expected one machine for each entry in the file."
  }

  assert {
    condition     = proxmox_virtual_environment_vm.this["web-01"].memory[0].dedicated == 4096
    error_message = "Memory did not come from the file."
  }

  assert {
    condition     = output.machines["runner-01"] == "192.0.2.10"
    error_message = "The address output should drop the prefix length."
  }
}
