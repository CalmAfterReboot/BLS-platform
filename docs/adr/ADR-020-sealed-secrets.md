# ADR-020 — Sealed Secrets for secrets in Git

| Field | Value |
|---|---|
| **Status** | Accepted (as-built) |
| **Date** | 2026-05 (decision); 2026-12-16 (recorded) |
| **Project** | BLS Project 5 — Observability + Security |
| **Deciders** | BLS DevOps |
| **Kind** | Retrospective — reconstructed from code at `a5e7efa`. Rationale marked *(to confirm)* is inferred |

---

## Context

GitOps needs every manifest in Git, including the ones that carry credentials: the gateway's API keys and LiteLLM master key, the Grafana admin login, and the cloudflared tunnel credentials. Plain `Secret` manifests cannot go in a public repo.

## Decision

Run the Bitnami Sealed Secrets controller (chart `2.18.5`, namespace `sealed-secrets`, Argo CD Application) and commit only `SealedSecret` resources, sealed with `--scope=strict` so each one decrypts only under its own name and namespace. The controller's private key is backed up off-cluster (encrypted with GPG) per `docs/runbooks/sealed-secrets-controller.md`.

## Rationale

- Encryption is asymmetric: `kubeseal` needs only the public key, so sealing needs no cluster credentials (concept-tool mapping).
- No external dependency (no Key Vault, no Vault server) on a homelab cluster. *(to confirm)*
- Strict scope stops a sealed value being replayed into another namespace.

## Alternatives considered

- **External Secrets Operator + Azure Key Vault** — strongest Azure story, but needs workload identity from a non-Azure cluster. *(to confirm: no record of evaluation)*
- **HashiCorp Vault** — listed in the April brief (week 11); not built.
- **SOPS + age** — not recorded.

## Consequences

- Each cluster has its own key pair, so a secret sealed for k3s does not decrypt on AKS. With the matrix ApplicationSet (ADR-005), the `llm-gateway` and `monitoring` Applications on AKS cannot start their secrets. `SECURITY.md` notes this; ADR-005 does not.
- Rebuilding or replacing the cluster strands every SealedSecret unless the key is restored first. The runbook tests a controller restart but lists the full restore on a fresh cluster as an untested gap.
- Rotation means re-sealing and committing; there is no automatic rotation.

## Review trigger

Any cluster rebuild or migration; adding a second cluster that needs the same secrets.
