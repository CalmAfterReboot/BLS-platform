# How pipelines sign in to Azure

**Status:** Accepted, as built · **Decided:** April 2026 · **Recorded:** 16 December 2026 · **Project:** 1, Azure landing zone

Written afterwards, from the code at commit `a5e7efa`. Reasons marked *(to confirm)* are reconstructed.

## Context

GitHub Actions plans and applies `projects/01-landing-zone`. The project documents describe short-lived tokens from GitHub (OpenID Connect) and no stored password.

## Decision

All three Terraform workflows sign in with a **stored password**: `ARM_CLIENT_ID`, `ARM_CLIENT_SECRET`, `ARM_TENANT_ID` and `ARM_SUBSCRIPTION_ID`, kept as repository secrets. Planning and applying run in the `production` environment. The cost estimate runs on pull requests with the same password.

## Reasons

- It was the quickest way to a working pipeline. *(to confirm)*

## Alternatives considered

- **Short-lived tokens from GitHub:** described in the brief, not built.

## Consequences

- A long-lived password that can change the subscription sits in GitHub. It must be replaced by hand, and it works from anywhere if it leaks.
- One identity plans, estimates and applies, so jobs on pull requests have more rights than they need.
- The public documentation says the opposite of what the workflows do.

## What should replace it

1. An identity for applying, trusted only from the `production` environment, with rights on the resource group.
2. A second, read-only identity for pull requests.
3. Short-lived tokens for both Azure and the state storage: `id-token: write`, `ARM_USE_OIDC` and `use_azuread_auth`.
4. Delete the password in Azure and in GitHub.
