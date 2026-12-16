# ADR-026 — Argo CD bootstrapped and configured outside Git

| Field | Value |
|---|---|
| **Status** | Accepted (as-built) |
| **Date** | 2026-05 (decision); 2026-12-16 (recorded) |
| **Project** | BLS Projects 3, 5, 6 |
| **Deciders** | BLS DevOps |
| **Kind** | Retrospective — reconstructed from code at `a5e7efa`. Rationale marked *(to confirm)* is inferred |

---

## Context

Argo CD manages every workload, but something has to install and configure Argo CD itself.

## Decision (as built)

- Installed with `kubectl apply -n argocd -f …/argo-cd/stable/manifests/install.yaml` (unpinned) per the P2 README.
- The root objects (`k8s/apps/*.yaml`: the ApplicationSet and three Applications) are applied by hand.
- `argocd-cm` and `argocd-rbac-cm` patches for the `viewonly` account live in `k8s/workloads/argocd-config/`, excluded from the ApplicationSet, and are applied by hand.
- Server HTTP mode (needed for cloudflared to reach `argocd-server:80` without a redirect loop) was set on the live cluster; the change is not in Git.
- Every Application uses `project: default`.

## Rationale

- Bootstrapping is a chicken-and-egg problem; a manual first install is common practice. *(to confirm)*
- `project: default` was sufficient with a single operator. *(to confirm)*

## Alternatives considered

- **Argo CD managing itself** (Helm chart as an Application, with config values in Git) — not built.
- **Separate AppProjects** per trust level (platform vs workloads) — not built.

## Consequences

- The Argo CD version and its security-relevant config cannot be reproduced from Git; a rebuild would re-introduce the redirect loop and lose the RBAC patch.
- `project: default` lets any Application deploy any resource to any cluster and namespace; a mistake in a workload folder has cluster-wide reach.
- Two Applications use the finalizer `resources-finalizer.argocd.io`, which Argo CD does not recognise (the correct name is `resources-finalizer.argocd.argoproj.io`). Deleting them would hang. *(confirm on the cluster)*

## Review trigger

Before the next cluster rebuild: move Argo CD to a pinned Helm install whose values (including `server.insecure` and RBAC) are in Git, and add AppProjects.
