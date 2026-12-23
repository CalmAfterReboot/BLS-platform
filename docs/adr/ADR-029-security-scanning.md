# Security scans on every change, with findings kept out of public logs

**Date:** 21 December 2026
**Status:** Proposed

## Context

`CLAUDE.md` lists Semgrep as a check, but no workflow ran it. This repository is public, so anyone can read its pipeline logs. A scanner that prints what it finds would publish a list of the platform's weaknesses. The whole lab has £50 a month.

## Decision

1. **Semgrep Community Edition** looks for insecure code on every pull request to `main`, every push to `main`, weekly, and on demand (`.github/workflows/security-scan.yml`, `.gitlab/ci/security.yml`). It uses the public rules for Python, Terraform, Kubernetes, Dockerfile and GitHub Actions, plus this repository's own rules in `.semgrep/rules/`, each with a test. It needs no account, and usage reporting is off.
2. **Gitleaks** looks for passwords and keys, which the free Semgrep does not. The program is downloaded directly and its checksum is verified. Known false alarms are listed with a reason in `.gitleaks.toml` and `.gitleaksignore`.
3. **Nothing about a finding goes to a public log.** On GitHub the log shows only counts. Details go to the private Security tab, and only from `main`, the weekly run and manual runs, because notes on a pull request are public. The GitLab project is private, so its jobs may show everything.
4. **Only new findings block a change.** A pull request is compared with the point where it left `main`, and fails if it adds a finding. `main` and the weekly run report everything and never fail, so older findings become planned work and do not block unrelated changes.

## Cost

£0. The free Semgrep platform adds deeper rules and a private dashboard. To use it later, add a `SEMGREP_APP_TOKEN` secret and change `semgrep scan` to `semgrep ci`.

## Alternatives considered

- **A ready-made Gitleaks action:** rejected. A verified download trusts one party fewer.
- **Failing on every finding:** rejected. Old findings would block unrelated work.

## Consequences

- The author of a pull request sees only a count. For details, run `semgrep scan --config .semgrep/rules --config p/default` or `gitleaks git . --redact` locally.
- The first run on `main` lists existing findings in the Security tab. That is a list of work, not a broken build.
- Not covered here: vulnerabilities in container images on GitHub, and dependency updates through Renovate. GitLab already scans the gateway image with Trivy. On GitHub, download Trivy and verify its checksum; do not use `aquasecurity/trivy-action`, whose tags were hijacked in March 2026.
- Semgrep fetches its rules at each run, so new findings can appear on `main` without a code change. That is the point of the weekly run.

## Review trigger

The first container image built and signed here, or a paid plan becoming necessary.
