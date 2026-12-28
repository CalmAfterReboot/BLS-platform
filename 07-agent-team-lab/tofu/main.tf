# One throwaway machine for the Agensh multi-agent lab.
# Nothing here reaches the Kubernetes cluster or Azure. The machine is
# rebuilt from this code and Ansible, so it is never backed up.

resource "proxmox_virtual_environment_vm" "agent_team" {
  name        = "agent-team-lab"
  description = "Agensh multi-agent lab. Isolated VLAN. Off unless a lab session is running."
  tags        = ["lab", "agent-team", "rebuildable"]
  node_name   = var.proxmox_node
  vm_id       = var.vm_id

  # Off by default and never started at host boot: it competes with the
  # cluster for processor time (design: one lab at a time).
  started = var.running
  on_boot = false

  clone {
    vm_id = var.template_vm_id
    full  = true
  }

  agent {
    enabled = true
  }

  cpu {
    cores = var.vcpus
    type  = "host"
    # Lower than the cluster machines (512 in the k3s code) so the
    # cluster wins when both are busy.
    units = 100
  }

  memory {
    dedicated = var.memory_mb
  }

  disk {
    datastore_id = var.ssd_pool
    interface    = "scsi0"
    size         = var.disk_gb
    discard      = "on"
    iothread     = true
  }

  network_device {
    bridge   = var.network_bridge
    vlan_id  = var.lab_vlan
    firewall = true
  }

  initialization {
    datastore_id = var.ssd_pool

    ip_config {
      ipv4 {
        address = var.ip_cidr
        gateway = var.gateway
      }
    }

    dns {
      servers = var.dns_servers
    }

    user_account {
      username = var.admin_user
      keys     = [var.ssh_public_key]
    }
  }

  lifecycle {
    # The template may be rebuilt; that alone must not replace the machine.
    ignore_changes = [clone]
  }
}
