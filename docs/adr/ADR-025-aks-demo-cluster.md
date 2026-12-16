# ADR-025 — AKS demo cluster

| Field | Value |
|---|---|
| **Status** | Accepted (as-built) |
| **Date** | 2026-05-07 (decision); 2026-12-16 (recorded) |
| **Project** | BLS Project 3 — Multi-Cluster GitOps |
| **Deciders** | BLS DevOps |
| **Kind** | Retrospective — reconstructed from code at `a5e7efa`. Rationale marked *(to confirm)* is inferred |

---

## Context

P3 needed a second, cloud-hosted cluster to prove the matrix ApplicationSet (ADR-005) delivers to more than one cluster, within the £60 Azure cap (ADR-002).

## Decision

`03-aks-multicluster/terraform` creates `bls-aks-demo` in its own resource group `rg-bls-aks-demo` (UK South): one `Standard_D2pls_v6` system node, kubenet networking, system-assigned identity, default (Free) control-plane tier. It is registered in Argo CD by hand (`argocd cluster add`), used for the demo, then destroyed.

## Rationale

- One small ARM node is the cheapest AKS shape that runs the demo workloads. *(to confirm)*
- A standalone resource group makes teardown a single `terraform destroy` with no effect on P1. *(to confirm)*
- The VM size was chosen after a regional quota failure (README "VM quota exhaustion" incident).

## Alternatives considered

- **Attach to the P1 spoke VNet with Azure CNI** — planned in the brief (week 6); not built. *(to confirm)*
- **Keep AKS running** — rejected on cost.

## Consequences

- P1 and P3 are not connected: the landing zone's hub-spoke network never hosts a workload.
- No workload identity, OIDC issuer or Key Vault integration, so the Azure-native secrets path was never exercised.
- After teardown, Argo CD keeps the cluster registration and its Applications show `Unknown` until removed (ADR-007, WU-5).
- AKS has announced the retirement of kubenet; a rebuild should use Azure CNI Overlay. *(check the retirement date on Microsoft Learn before relying on it)*

## Review trigger

The next AKS session.
