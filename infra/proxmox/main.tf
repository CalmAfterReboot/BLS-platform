locals {
  machines = yamldecode(file(var.machines_file)).machines
}

resource "proxmox_virtual_environment_vm" "this" {
  for_each = local.machines

  name        = each.key
  node_name   = var.node
  vm_id       = each.value.vm_id
  description = "Managed by OpenTofu through the pipeline. Changes made in the web interface are reverted."
  tags        = sort(distinct(concat(["tofu"], each.value.groups)))
  on_boot     = true

  clone {
    vm_id = var.template_vm_id
    full  = true
  }

  agent {
    enabled = true
  }

  cpu {
    cores = each.value.cores
    type  = "host"
  }

  memory {
    dedicated = each.value.memory_mb
  }

  disk {
    datastore_id = var.datastore
    interface    = "scsi0"
    size         = each.value.disk_gb
    discard      = "on"
  }

  network_device {
    bridge   = var.bridge
    vlan_id  = try(each.value.vlan_id, var.vlan_id)
    firewall = true
  }

  initialization {
    datastore_id = var.datastore

    ip_config {
      ipv4 {
        address = each.value.address
        gateway = try(each.value.gateway, var.gateway)
      }
    }

    dns {
      servers = try(each.value.dns_servers, var.dns_servers)
    }

    user_account {
      username = var.admin_user
      keys     = [var.admin_ssh_public_key]
    }
  }

  lifecycle {
    ignore_changes = [clone] # a rebuilt template must not replace existing machines
  }
}
