# Where container images live and how they are named

**Status:** Accepted, as built · **Decided:** 8 May 2026 · **Recorded:** 16 December 2026 · **Project:** 4, language model gateway

Written afterwards, from the code at commit `a5e7efa`. Reasons marked *(to confirm)* are reconstructed.

## Context

The April brief asked for Azure Container Registry and a tag for each commit, never `latest`. The gateway image is built by `build-gateway.yaml`.

## Decision

- Images go to the GitHub container registry, using GitHub's own token.
- Each build publishes two tags: `latest` and the commit.
- The chart deploys `latest` for the gateway, `main-latest` for LiteLLM and `redis:7-alpine`. All three can change without a commit.

## Reasons

- The GitHub registry is free for a public repository and needs no Azure password. *(to confirm)*
- `latest` avoided a commit for every build while the gateway changed daily. *(to confirm)*

## Alternatives considered

- **Azure Container Registry:** costs money and needs a credential.
- **The pipeline writes the new tag into the chart:** planned, not built.

## Consequences

- Git does not say which code is running. Argo CD sees no change when a new `latest` appears, and a restart can quietly bring in a different image.
- Reverting a commit does not bring back the old image.
- `main-latest` follows LiteLLM's development branch, so any restart can bring in an untested build.

## What should replace it

Deploy exact versions by their digest, and let Renovate propose updates. The [target design](../target-design.md#verdicts) sets this out.
