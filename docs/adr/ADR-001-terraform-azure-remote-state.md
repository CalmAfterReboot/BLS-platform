# ADR-001 — Terraform for all infrastructure, state in Azure Storage

| Field | Value |
|---|---|
| **Status** | Accepted (as-built) |
| **Date** | 2026-04 (decision); 2026-12-16 (recorded) |
| **Project** | Cross-cutting — P1, P2, P3, P6 |
| **Deciders** | BLS DevOps |
| **Kind** | Retrospective — reconstructed from code at `a5e7efa`. Rationale marked *(to confirm)* is inferred |

---

## Context

The portfolio provisions resources in three places: Azure (landing zone, AKS), Proxmox (k3s VMs) and Cloudflare (tunnel, DNS, Access). Each needs a declarative tool, remote state and a review path. The diagram source `02-landing-zone-topology.py` already cites an "ADR-001" for this choice; the file did not exist.

## Decision

Use Terraform for every infrastructure surface, with the `azurerm` backend (Azure Storage blob, lease-based locking) for all four root modules. Backend values are passed as partial configuration from a git-ignored `*.tfbackend` file. Provider versions: `azurerm ~> 3.100` / `~> 3.110`, `bpg/proxmox 0.66.3`, `cloudflare ~> 4.52`.

Only `projects/01-landing-zone` runs through CI (plan on merge, gated apply). P2, P3 and the Cloudflare stack are applied from the operator's workstation.

## Rationale

- One tool and one state backend across three providers keeps the mental model small. *(to confirm)*
- Azure Storage was already in the subscription and gives native locking without a separate lock table. *(to confirm)*
- Terraform has the broadest provider coverage, including Proxmox and Cloudflare, which Bicep cannot reach (concept-tool mapping).

## Alternatives considered

- **Bicep** — Azure-only; would need a second tool for Proxmox and Cloudflare.
- **OpenTofu** — drop-in compatible; not chosen. *(to confirm: no record of it being evaluated)*
- **Local state** — rejected; a workstation is a single point of failure.

## Consequences

- Easier: one workflow pattern, one backend, one set of pre-commit hooks.
- Harder: three of four stacks have no CI plan, so their changes are reviewed only by the operator at apply time.
- The Cloudflare tunnel secret (`random_id`) and Proxmox credentials pass through state; the state container's access control is the real secret boundary.
- `azurerm` 3.x is a major version behind; an upgrade to 4.x is pending.

## Review trigger

Adding a second operator, or moving P2/P3/P6 applies into CI.
