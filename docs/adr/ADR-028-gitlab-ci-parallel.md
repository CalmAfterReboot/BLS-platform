# ADR-028: GitLab CI runs in parallel with GitHub Actions, verify and build only
**Date:** 2026-12-21
**Status:** Proposed

## Context
The platform should give hands-on experience with both GitHub Actions and GitLab CI/CD.
GitHub is where the code, pull requests and the planned Azure OIDC trust live
(target design D-16). Two CI systems that can both change infrastructure would race on
the same Terraform/OpenTofu state, the same cluster and the same Cloudflare account,
and would double the number of places holding powerful credentials.

## Decision
- GitHub stays the source of truth and the **only applier**. Every change to Azure,
  Cloudflare, Proxmox or Kubernetes goes through GitHub (or the workstation, per the
  target design).
- A GitHub workflow (`mirror-to-gitlab.yml`) pushes every branch and tag to the private
  GitLab project, whose path is a GitHub repository variable rather than committed.
- GitLab CI (`.gitlab-ci.yml`) runs read-only checks: `terraform fmt`, TFLint,
  validation of every root and module under **both Terraform and OpenTofu**, Hadolint,
  Checkov, Trivy and GitLab secret detection. It builds the gateway image and, from
  `main` only, pushes it to GitLab's own container registry with the job token.
- GitLab holds no cloud, cluster, Cloudflare or Proxmox credential. The only stored
  secret in the whole arrangement is the mirror token on the GitHub side, which can
  write to this one GitLab repository and nothing else.
- Security scanning jobs live in `.gitlab/ci/security.yml`, owned by the Semgrep work.

## Rationale
- One applier removes state races and keeps the blast radius of a compromised GitLab
  account to "a private copy of public code and an unused image".
- Validating under both tools is what D-01 asks for (modules pass both), and GitHub
  only checks Terraform, so GitLab adds coverage instead of repeating it.
- Push mirroring from GitHub needs no paid tier. GitLab pull mirroring and CI/CD for
  external repositories are paid features on GitLab.com.

## Alternatives considered
- **Both platforms apply**: rejected; state races, doubled credentials, no single audit trail.
- **GitLab as the applier**: rejected; the OIDC, environments and review design is built
  on GitHub, and moving it gains nothing.
- **GitLab pull mirror**: needs a paid tier.
- **Mirror the public repo to a public GitLab project**: a private project keeps logs and
  any future runner off the public internet at no extra cost.

## Consequences
- Each push costs GitLab compute minutes; jobs are change-filtered, interruptible and
  capped at 15 minutes to fit the Free tier.
- GitLab's protected `main` rejects non-fast-forward pushes, so a history rewrite on
  GitHub `main` makes the mirror fail loudly instead of overwriting.
- Results show in GitLab, not on the GitHub pull request.

## Review trigger
- The private homelab pipeline (target design, "How pipelines reach the homelab") is
  built: a private GitLab project with its own runner is a candidate for that role.
  Weigh it on runner control and manual jobs on protected branches; protected
  environments and deployment approvals are paid GitLab tiers, so neither platform
  gives approvals on a private project for free.
- The new Azure tenant exists and a read-only drift plan from GitLab, through GitLab's
  OIDC `id_tokens`, becomes worth the extra federated credential.
- GitLab project settings should then move into code (GitLab provider), like the
  GitHub settings in the target design.
