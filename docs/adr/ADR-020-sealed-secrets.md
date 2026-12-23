# Sealed Secrets for secrets in Git

**Status:** Accepted, as built · **Decided:** May 2026 · **Recorded:** 16 December 2026 · **Project:** 5, monitoring and secrets

Written afterwards, from the code at commit `a5e7efa`. Reasons marked *(to confirm)* are reconstructed.

## Context

Argo CD needs every manifest in Git, including those with passwords: the gateway keys, the LiteLLM key, the Grafana login and the Cloudflare tunnel credentials. Plain secrets cannot go in a public repository.

## Decision

Run the Sealed Secrets controller (chart `2.18.5`) and commit only `SealedSecret` files. Each is sealed with `--scope=strict`, so it opens only under its own name and namespace. The controller's private key is backed up outside the cluster, encrypted, as described in `docs/runbooks/sealed-secrets-controller.md`.

## Reasons

- Sealing needs only the public key, so it needs no access to the cluster.
- Nothing outside the cluster is needed. *(to confirm)*
- The strict setting stops a sealed value being reused somewhere else.

## Alternatives considered

- **External Secrets with Azure Key Vault:** the strongest option for Azure, but the home cluster would need a way to sign in to Azure. *(to confirm: no record that it was considered)*
- **HashiCorp Vault:** planned in April, not built.
- **SOPS with age:** not recorded.

## Consequences

- Each cluster has its own key, so secrets sealed for the home cluster cannot be read on the Azure one. Because [every workload goes to every cluster](ADR-005-applicationset-matrix-pattern.md), the gateway and Grafana cannot start there.
- Rebuilding the cluster makes every sealed secret useless unless the key is restored first. A full restore on a new cluster has not been tested.
- Changing a secret means sealing and committing it again.

## Review trigger

Any cluster rebuild, or a second cluster that needs the same secrets.
