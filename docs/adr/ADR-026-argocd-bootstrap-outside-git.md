# Argo CD is installed and configured outside Git

**Status:** Accepted, as built · **Decided:** May 2026 · **Recorded:** 16 December 2026 · **Project:** 3, 5 and 6

Written afterwards, from the code at commit `a5e7efa`. Reasons marked *(to confirm)* are reconstructed.

## Context

Argo CD manages every workload, but something has to install and configure Argo CD itself.

## Decision

- Installed with `kubectl apply` from the moving `stable` file, with no fixed version.
- The top-level files in `k8s/apps/` are applied by hand.
- The settings for the read-only `viewonly` account are in `k8s/workloads/argocd-config/` and are applied by hand.
- The server runs without its own encryption (`server.insecure`), so the Cloudflare connector can reach it. This was set on the live cluster and is not in Git.
- Every application uses `project: default`.

## Reasons

- Something has to be installed by hand first, and this is a common way to do it. *(to confirm)*
- One operator did not need separate projects. *(to confirm)*

## Alternatives considered

- **Argo CD manages itself** from a chart and settings in Git: not built.
- **Separate projects** for the platform and the workloads: not built.

## Consequences

- Neither the version nor the security settings can be rebuilt from Git. A rebuild would bring back the redirect loop and lose the read-only role.
- `project: default` lets any application change anything in any cluster, so one mistake in a workload folder can reach everything.
- Two applications use a clean-up setting that Argo CD does not recognise, so deleting them would hang. *(confirm on the cluster)*

## Review trigger

Before the next cluster rebuild: install from a fixed chart version with all settings in Git, and add separate projects.
