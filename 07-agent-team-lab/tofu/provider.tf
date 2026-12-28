provider "proxmox" {
  endpoint  = var.proxmox_api_endpoint
  api_token = var.proxmox_api_token
  # Checked certificate, as the design asks. Set to true only while the
  # host still serves its self-signed certificate.
  insecure = var.proxmox_insecure
}
