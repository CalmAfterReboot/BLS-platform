# ADR-029: Security scanning in CI (Semgrep, gitleaks)

- Status: Proposed
- Date: 2026-12-21
- Related: ADR-028 (GitLab CI in parallel), target design Phase 0

## Context

CLAUDE.md lists Semgrep SAST as a pipeline gate, but no workflow ran it. The repository is public, so GitHub Actions logs and artifacts are readable by anyone. A scanner that prints its findings to the log publishes a list of the platform's weaknesses. The lab budget is £50/month in total.

## Decision

1. **Semgrep Community Edition** runs on every PR to `main`, on every push to `main`, weekly and on demand (`.github/workflows/security-scan.yml`, `.gitlab/ci/security.yml`). Rulesets: `p/default`, `p/python`, `p/terraform`, `p/kubernetes`, `p/dockerfile`, `p/github-actions`, and the repository's own rules in `.semgrep/rules/` (each with a test file, `semgrep --test .semgrep/rules`). No account or token is needed, and metrics are off.
2. **gitleaks** covers secrets, which Semgrep's free tier does not (Semgrep Secrets is a paid product). It is installed as a checksum-verified binary, not through a third-party action. Known false positives are allow-listed in `.gitleaks.toml` (by pattern, with the reason) and `.gitleaksignore` (by fingerprint).
3. **Nothing about a finding goes to a public log.** On GitHub, scanner output goes to SARIF files only and the log shows counts. SARIF is uploaded to code scanning only from `main`, the schedule and manual runs, because the alert list needs write access while PR annotations are readable by anyone. The GitLab project is a private mirror, so its jobs may show full output and keep reports as artifacts.
4. **Gate on new findings only.** PRs (and non-default GitLab branches) are compared with their merge base (`--baseline-commit`, a commit range for gitleaks) and fail when they add a finding. `main` and the schedule report everything and never fail, so existing findings are fixed as tracked work instead of blocking unrelated PRs.

## Cost

£0. The Semgrep AppSec Platform free tier (10 contributors, unlimited public repositories, Pro rules, cross-file analysis, Supply Chain) is the next step when wanted: add a `SEMGREP_APP_TOKEN` secret and switch `semgrep scan` to `semgrep ci`. Findings then go to the private Semgrep dashboard. The paid Teams tier ($30 per contributor per month per product) is only needed for more than 10 private repositories or contributors.

## Consequences

- PR authors see only a count. They run `semgrep scan --config .semgrep/rules --config p/default` (or `gitleaks git . --redact`) locally for details.
- The first `main` run will report existing findings to the Security tab. They are backlog, not a broken build.
- Not covered here, and the next additions: container image and dependency CVEs (Trivy on built images, already in the GitLab pipeline; on GitHub, call the Trivy binary pinned by checksum, not `aquasecurity/trivy-action`, whose tags were hijacked in March 2026), and dependency updates through Renovate (target design Phase 0), which will also move the Semgrep image to a digest pin.
- Semgrep rulesets come from the registry at run time, so a ruleset change can add findings to `main` without a code change. That is the point of the weekly run.
