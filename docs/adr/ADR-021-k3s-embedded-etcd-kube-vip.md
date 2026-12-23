# k3s with a built-in database and a shared address, installed by hand

**Status:** Accepted, as built · **Decided:** May 2026 · **Recorded:** 16 December 2026 · **Project:** 2, home cluster

Written afterwards, from the code at commit `a5e7efa`. Reasons marked *(to confirm)* are reconstructed.

## Context

An [earlier record](../../02-k3s-platform/docs/adr/ADR-004-proxmox-provisioning-approach.md) covers how the virtual machines are created and hardened. It stops at the operating system. The choice of Kubernetes was never recorded.

## Decision

- **Kubernetes:** k3s, with three control machines and two workers.
- **Database:** the etcd that comes with k3s (`--cluster-init`).
- **Address:** kube-vip gives the control machines one shared address.
- **Ingress:** the Traefik that comes with k3s is off.
- **Installation:** by hand, with commands from `02-k3s-platform/README.md`. Neither k3s nor kube-vip has a fixed version.

## Reasons

- k3s gives three control machines in one small program, which suits a home lab.
- The built-in database can lose one machine and can be backed up, without running a separate one. *(to confirm)*
- kube-vip gives a stable address without a load balancer. *(to confirm)*
- Nothing needed Traefik once access moved to the Cloudflare tunnel. *(to confirm)*

## Alternatives considered

- **kubeadm:** not recorded. *(to confirm)*
- **Talos:** not recorded. The [target design](../target-design.md) chooses it.
- **Azure Kubernetes Service only:** [rejected on cost](ADR-002-homelab-over-cloud-only.md).

## Consequences

- The cluster cannot be rebuilt from Git. The commands are the only record, and they install whatever version is current that day.
- The cluster database is not backed up on a schedule, so the last recovery was a full reinstall.
- The gateway's Traefik route does nothing.

## Review trigger

The next cluster rebuild. Before then: put the installation in code, fix the versions, and schedule backups.
