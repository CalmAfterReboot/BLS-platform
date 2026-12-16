# ADR-013 — k3s with embedded etcd and kube-vip, installed by hand

| Field | Value |
|---|---|
| **Status** | Accepted (as-built) |
| **Date** | 2026-05 (decision); 2026-12-16 (recorded) |
| **Project** | BLS Project 2 — k3s HA Platform on Proxmox |
| **Deciders** | BLS DevOps |
| **Kind** | Retrospective — reconstructed from code at `a5e7efa`. Rationale marked *(to confirm)* is inferred |

---

## Context

ADR-004 covers how the VMs are created and hardened. It stops at the operating system. The choice of Kubernetes distribution, datastore and control-plane endpoint was never recorded.

## Decision

- **Distribution:** k3s, three server nodes and two agents.
- **Datastore:** embedded etcd (`--cluster-init` on the first server, others join).
- **API endpoint:** a kube-vip static pod on the control planes advertising a VIP over ARP; the VIP and first node IP are in `--tls-san`.
- **Ingress:** bundled Traefik disabled (`--disable traefik`). ServiceLB is left at its default.
- **Install method:** by hand, with `curl -sfL https://get.k3s.io | sh -s - server …` and a hand-written kube-vip manifest (`02-k3s-platform/README.md`, issues 6–8). The k3s version is not pinned; kube-vip uses `:latest`.

## Rationale

- k3s gives an HA control plane in one binary with a footprint that fits the homelab (concept-tool mapping).
- Embedded etcd allows three-node quorum and snapshot/restore without running a separate etcd. *(to confirm)*
- kube-vip provides a stable API address without an external load balancer. *(to confirm)*
- Traefik disabled because nothing needed an in-cluster ingress once access moved to port-forward and later the Cloudflare tunnel. *(to confirm)*

## Alternatives considered

- **kubeadm** — not recorded. *(to confirm)* It is the distribution the CKA exam uses.
- **Talos** — not recorded. Proposed in the December 2026 roadmap.
- **Managed only (AKS)** — rejected by ADR-002 on cost.

## Consequences

- The cluster cannot be rebuilt from Git alone. The README commands are the only record, and they install whatever k3s version is current on the day.
- No etcd snapshot schedule is configured in the repo, so the recovery path in issue 6 was a full reinstall.
- An `Ingress` with class `traefik` in the gateway chart routes nothing.

## Review trigger

The next cluster rebuild. Codify the install (Ansible role or `k3s-ansible`), pin the version, and schedule etcd snapshots before then.
