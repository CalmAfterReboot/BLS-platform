output "vm_id" {
  description = "Proxmox VM number of the lab machine"
  value       = proxmox_virtual_environment_vm.agent_team.vm_id
}

output "running" {
  description = "Whether the lab machine is set to run"
  value       = var.running
}
