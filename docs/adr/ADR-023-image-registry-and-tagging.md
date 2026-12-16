# ADR-023 — Image registry and tagging

| Field | Value |
|---|---|
| **Status** | Accepted (as-built); to be superseded |
| **Date** | 2026-05-08 (decision); 2026-12-16 (recorded) |
| **Project** | BLS Project 4 — LLM Gateway |
| **Deciders** | BLS DevOps |
| **Kind** | Retrospective — reconstructed from code at `a5e7efa`. Rationale marked *(to confirm)* is inferred |

---

## Context

The April brief specified Azure Container Registry and git-SHA tags ("never latest"). The gateway image is built by `build-gateway.yaml`.

## Decision (as built)

- Registry: GitHub Container Registry (`ghcr.io/calmafterreboot/bls-llm-gateway`), pushed with `GITHUB_TOKEN`.
- Tags pushed: `:latest` and `:<git sha>`.
- Tag deployed: the chart's `values.yaml` uses `:latest` for the gateway and `main-latest` for LiteLLM. `redis:7-alpine` is a floating minor tag.

## Rationale

- GHCR is free for a public repo and needs no Azure resource or credential, unlike ACR. *(to confirm)*
- `latest` in the chart avoided a commit per build while the gateway changed daily. *(to confirm)*

## Alternatives considered

- **ACR** (brief) — costs money and needs a registry credential or AKS-attached identity.
- **SHA tag written back to values by CI** (brief, week 7) — not built.

## Consequences

- Git does not say which code is running: Argo CD sees no change when a new `:latest` is pushed, and a pod restart can silently pull a different image.
- Rollback by `git revert` does not roll back the image.
- `main-latest` tracks LiteLLM's main branch, so any restart can pull an untested upstream build.

## Recommended supersession

Open PR [#32](https://github.com/CalmAfterReboot/bls-platform/pull/32) (28 May 2026) already proposes digest pinning with Renovate; merging it would supersede this ADR.


Deploy by immutable SHA (or digest). Have `build-gateway.yaml` open a PR or commit that bumps `gateway.image` in `values.yaml`, or use Argo CD Image Updater with write-back to Git. Pin LiteLLM and Redis to released versions and let Renovate bump them.
