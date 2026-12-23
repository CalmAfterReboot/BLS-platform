# Azure Kubernetes demo cluster

**Status:** Accepted, as built · **Decided:** 7 May 2026 · **Recorded:** 16 December 2026 · **Project:** 3, several clusters from one repository

Written afterwards, from the code at commit `a5e7efa`. Reasons marked *(to confirm)* are reconstructed.

## Context

A second cluster in the cloud was needed to prove that [one repository can deliver to several clusters](ADR-005-applicationset-matrix-pattern.md), within the [£60 Azure limit](ADR-002-homelab-over-cloud-only.md).

## Decision

`03-aks-multicluster/terraform` creates `bls-aks-demo` in its own resource group in UK South: one `Standard_D2pls_v6` node, the older `kubenet` network and the free tier. It is registered in Argo CD by hand, used, then destroyed.

## Reasons

- One small Arm node is the cheapest cluster that runs the demo. *(to confirm)*
- Its own resource group makes removal one command, with no effect on the landing zone. *(to confirm)*
- The machine size was chosen after the first choice ran out of quota in the region.

## Alternatives considered

- **Connect it to the landing zone:** planned, not built. *(to confirm)*
- **Keep it running:** rejected on cost.

## Consequences

- The landing zone network has never hosted a workload.
- The cluster has no workload identity and no Key Vault, so Azure's own way of handling secrets was never tried.
- After removal, Argo CD keeps the registration and shows its applications as `Unknown` until someone deletes it.
- `kubenet` [retires on 31 March 2028](https://learn.microsoft.com/azure/aks/configure-kubenet). A rebuild should use the overlay network.

## Review trigger

The next Azure Kubernetes session.
