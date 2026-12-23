terraform {
  required_version = ">= 1.9.0"

  required_providers {
    proxmox = {
      source = "bpg/proxmox"
      # The k3s code still pins 0.66.3, which predates Proxmox 9.
      # This lab is new code, so it starts on a current release.
      version = "~> 0.127.0"
    }
  }

  # Same partial backend as the other machine code: a container of its own,
  # given in backend.tfbackend (ignored by Git). See backend.tfbackend.example.
  backend "azurerm" {}
}
