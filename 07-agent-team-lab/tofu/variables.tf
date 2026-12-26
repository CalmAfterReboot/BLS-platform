variable "proxmox_api_endpoint" {
  description = "Proxmox API address, for example https://proxmox.example:8006/"
  type        = string
}

variable "proxmox_api_token" {
  description = "Proxmox API token (USER@REALM!TOKENID=SECRET). Needs VM.Allocate, VM.Clone, VM.Config.* and Datastore.AllocateSpace on the lab pool only."
  type        = string
  sensitive   = true
}

variable "proxmox_insecure" {
  description = "Skip the Proxmox certificate check. Keep false once the host has a proper certificate."
  type        = bool
  default     = false
}

variable "proxmox_node" {
  description = "Proxmox node name"
  type        = string
}

variable "template_vm_id" {
  description = "Ubuntu 24.04 cloud-init template to clone"
  type        = number
  default     = 9000
}

variable "vm_id" {
  description = "Proxmox VM number for the lab machine"
  type        = number
  default     = 470
}

variable "ssd_pool" {
  description = "Solid-state storage pool. The design keeps every virtual machine disk on solid-state disks."
  type        = string
}

variable "network_bridge" {
  description = "Bridge the lab machine attaches to"
  type        = string
}

variable "lab_vlan" {
  description = "Isolated lab VLAN. pfSense lets this VLAN reach only DNS and the model provider (see the runbook)."
  type        = number
}

variable "ip_cidr" {
  description = "Address of the lab machine with prefix, for example 10.0.70.10/24. Kept in terraform.tfvars, not in Git."
  type        = string
}

variable "gateway" {
  description = "Default gateway on the lab VLAN"
  type        = string
}

variable "dns_servers" {
  description = "DNS servers for the lab machine"
  type        = list(string)
}

variable "admin_user" {
  description = "Cloud-init user that Ansible connects as"
  type        = string
  default     = "dev"
}

variable "ssh_public_key" {
  description = "Public key for the admin user"
  type        = string
}

variable "running" {
  description = "Whether the machine should be running. Default off: start it only for a lab session, then set back to false."
  type        = bool
  default     = false
}

variable "vcpus" {
  description = "Virtual processors. Four fits a 4-worker team next to the always-on load; see the host capacity table in docs/target-design.md."
  type        = number
  default     = 4
}

variable "memory_mb" {
  description = "Memory in MB"
  type        = number
  default     = 16384
}

variable "disk_gb" {
  description = "Disk in GB. Worker images and run archives are large; 120 GB holds one task's images and a few runs."
  type        = number
  default     = 120
}
