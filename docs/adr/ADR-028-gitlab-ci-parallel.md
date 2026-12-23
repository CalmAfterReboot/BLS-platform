# GitLab checks run alongside GitHub, and only GitHub applies

**Date:** 21 December 2026
**Status:** Proposed

## Context

The platform should give hands-on experience with both GitHub Actions and GitLab
pipelines. The code, the pull requests and the planned sign-in to Azure are on GitHub.
Two systems that can both change infrastructure would compete for the same state, the
same cluster and the same Cloudflare account, and would double the places that hold
powerful credentials.

## Decision

- GitHub stays the source of truth and the **only place that applies changes**. Every
  change to Azure, Cloudflare, Proxmox or Kubernetes goes through GitHub or the
  operator's workstation.
- A GitHub workflow (`mirror-to-gitlab.yml`) pushes every branch and tag to a private
  GitLab project. Its path is a GitHub setting, not committed here.
- GitLab (`.gitlab-ci.yml`) runs read-only checks: formatting, TFLint, validation under
  **both Terraform and OpenTofu**, Hadolint, Checkov, Trivy and secret detection. It
  builds the gateway image and, from `main` only, stores it in GitLab's own registry.
- GitLab holds no cloud, cluster, Cloudflare or Proxmox credential. The only stored
  secret is the copy token on the GitHub side, which can write to this one GitLab
  project and nothing else.
- Security scans live in `.gitlab/ci/security.yml`.

## Reasons

- With one place that applies, nothing competes for state. Someone who takes over the
  GitLab account gets a private copy of public code and an unused image.
- The target design tests modules with both tools. GitHub checks only Terraform, so
  GitLab adds something new and does not repeat work.
- Copying from GitHub to GitLab is free. The other direction is a paid GitLab feature.

## Alternatives considered

- **Both apply:** rejected. They would compete for state and need two sets of credentials.
- **GitLab applies:** rejected. Sign-in and approvals are designed around GitHub, and
  moving them gains nothing.
- **GitLab fetches from GitHub:** needs a paid plan.
- **A public GitLab project:** a private one keeps logs off the internet at no extra cost.

## Consequences

- Each push uses GitLab's free minutes. Jobs run only when their files change, can be
  interrupted, and stop after 15 minutes.
- GitLab refuses a rewritten `main`, so a rewrite on GitHub makes the copy fail visibly.
- Results show in GitLab, not on the GitHub pull request.

## Review trigger

- The private home lab pipeline is built. A private GitLab project with its own runner
  could do that job. Neither platform offers free approvals on a private project.
- The new Azure tenant exists, and a read-only drift check from GitLab becomes worth one
  more trusted identity.
- GitLab project settings should then move into code.
