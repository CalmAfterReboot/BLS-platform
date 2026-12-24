output "machines" {
  description = "Name to address, for the Ansible inventory."
  value       = { for name, m in local.machines : name => split("/", m.address)[0] }
}
