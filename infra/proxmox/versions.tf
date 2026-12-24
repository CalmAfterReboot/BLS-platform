# Virtual machines on Proxmox 9, applied by the private pipeline
# (docs/runbooks/proxmox-pipeline.md). The pipeline supplies the backend.
terraform {
  required_version = ">= 1.13.0"

  required_providers {
    proxmox = {
      source  = "bpg/proxmox"
      version = "~> 0.127.0" # patch releases only: minor releases of this provider break things
    }
  }
}

# Endpoint and token come from PROXMOX_VE_ENDPOINT and PROXMOX_VE_API_TOKEN.
# No SSH block on purpose: the pipeline holds no root access to the host.
provider "proxmox" {
  insecure = false
}
