variable "machines_file" {
  description = "Path to machines.yaml, the list of virtual machines. It lives in the private repository."
  type        = string
}

variable "node" {
  description = "Proxmox node name."
  type        = string
}

variable "template_vm_id" {
  description = "Identifier of the cloud-init template that new machines are cloned from."
  type        = number
  default     = 9000
}

variable "datastore" {
  description = "Storage for machine disks. Solid-state only."
  type        = string
  default     = "local-lvm"
}

variable "bridge" {
  type    = string
  default = "vmbr0"
}

variable "vlan_id" {
  description = "Network tag, or null for an untagged bridge."
  type        = number
  default     = null
}

variable "gateway" {
  type = string
}

variable "dns_servers" {
  type = list(string)
}

variable "admin_user" {
  type    = string
  default = "ops"
}

variable "admin_ssh_public_key" {
  type = string
}
