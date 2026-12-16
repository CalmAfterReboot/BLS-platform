# ADR-016 — CI authentication to Azure

| Field | Value |
|---|---|
| **Status** | Accepted (as-built); to be superseded |
| **Date** | 2026-04 (decision); 2026-12-16 (recorded) |
| **Project** | BLS Project 1 — Azure Landing Zone |
| **Deciders** | BLS DevOps |
| **Kind** | Retrospective — reconstructed from code at `a5e7efa`. Rationale marked *(to confirm)* is inferred |

---

## Context

GitHub Actions plans and applies `projects/01-landing-zone`. The April brief and the bridge document describe GitHub OIDC with a federated credential and no stored secret.

## Decision (as built)

All three Terraform workflows authenticate with a service principal **client secret**: `ARM_CLIENT_ID`, `ARM_CLIENT_SECRET`, `ARM_TENANT_ID`, `ARM_SUBSCRIPTION_ID` from repository secrets. Plan and apply jobs run in the `production` environment; the Infracost job runs on same-repo pull requests with the same credentials.

## Rationale

- Quickest path to a working pipeline in week 3. *(to confirm)*

## Alternatives considered

- **GitHub OIDC + federated identity credential** — described in the brief; not built.

## Consequences

- A long-lived credential with write access to the subscription sits in GitHub secrets; it must be rotated by hand and is valid outside GitHub if leaked.
- One identity serves plan, cost estimation and apply, so the PR-time jobs hold apply-level rights.
- The public documentation claims the opposite, which an interviewer can check in one click.

## Recommended supersession

1. Add a federated identity credential (subject `repo:CalmAfterReboot/bls-platform:environment:production`) to an apply identity with Contributor at RG scope.
2. Add a second, Reader-only identity for PR plan and Infracost (subject `…:pull_request`).
3. Set `permissions: id-token: write`, `ARM_USE_OIDC: true`, and `use_azuread_auth = true` on the backend so state access is keyless too.
4. Delete the client secret and the secret values from GitHub.
