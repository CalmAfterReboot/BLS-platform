# GitLab checks alongside GitHub

GitHub applies changes. GitLab checks and builds, and never holds an infrastructure
credential. The [decision record](../adr/ADR-028-gitlab-ci-parallel.md) explains why.

```
GitHub push ──► Actions: terraform-ci / plan / apply   (the only applier)
            └─► Actions: mirror-to-gitlab ──► gitlab.com/<namespace>/bls-platform (private)
                                                └─► .gitlab-ci.yml: lint ► validate ► build ► security
```

## Pipeline

| Stage | Job | Runs when | What it proves |
|---|---|---|---|
| lint | `terraform-fmt`, `tflint` | Terraform changed | Formatting and basic Terraform hygiene |
| lint | `hadolint` | Gateway changed | Dockerfile best practice |
| validate | `validate:terraform`, `validate:opentofu` | Terraform changed | Every root and module under `modules/` and `projects/` validates with both tools, no backend, no credentials (`scripts/ci/tf-validate.sh`) |
| build | `gateway-image` | Gateway changed | Image builds; on `main` it is pushed to this project's registry as `llm-gateway:<sha>` |
| security | `checkov` | Terraform changed | Same policy as GitHub (`.checkov.yml`: any failed check fails the job) |
| security | `gateway-image-scan` | Gateway changed | Trivy: no serious, fixable vulnerabilities in the built image |
| security | `secret_detection` + Semgrep | Every push | Defined in `.gitlab/ci/security.yml` |

Schedules and manual runs (`web`) run every job regardless of what changed.

## One-off setup (about 10 minutes)

The GitLab project already exists (private, created 2026-12-21). Then:

1. **GitLab, protect `main`.** Settings → Repository → Protected branches: `main`,
   allowed to push *Maintainers*, **allowed to force push off** (the default).
2. **GitLab, create the mirror token.** Project → Settings → Access tokens: name
   `github-mirror`, role *Maintainer* (needed to push the protected `main`), scope
   `write_repository` only, expiry 90 days or less. If project access tokens are not
   offered on your plan, use a personal access token with only `write_repository` and a
   short expiry, and note that it can then write to all your projects.
3. **GitHub, store it.** `gh secret set GITLAB_MIRROR_TOKEN -R CalmAfterReboot/BLS-platform`
   and paste the token, then
   `gh variable set GITLAB_MIRROR_PATH -R CalmAfterReboot/BLS-platform -b '<namespace>/bls-platform'`.
   The path is a variable so the public repo does not name the GitLab account.
4. **Run the mirror once.** Actions → *Mirror to GitLab* → Run workflow. Every later push
   mirrors itself.
5. **GitLab may ask for identity verification** before shared runners run the first
   pipeline. That is a one-time account check.
6. Optional: Build → Pipeline schedules → weekly on `main`, so new
   vulnerabilities show up even in quiet weeks.

Nothing to add under GitLab Settings → CI/CD → Variables. If a job ever seems to need
one, read the [decision record](../adr/ADR-028-gitlab-ci-parallel.md) first.

## Replacing or cancelling the token

- Replace: create a new token, `gh secret set` it, then revoke the old one in GitLab.
- Turn it off: revoke the token in GitLab, or delete the GitHub secret. The workflow then
  does nothing and says so.

## Cost

£0. Uses GitLab.com shared runners within the Free tier's monthly compute minutes; jobs
are filtered by path, interruptible and time-boxed to 15 minutes.

## Follow-ups (not in this change)

- `.tflint.hcl` with the Azure rules.
- GitLab project settings (protection, token expiry policy, schedules) managed as code.
- Renovate fixing the pipeline images to exact versions.
