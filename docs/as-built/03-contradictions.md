# 03 — Docs versus code: contradictions register

> Every place where a document (README, ADR, CLAUDE.md, bridge document, diagram, project brief) says one thing and the code at `a5e7efa` does another. Ranked by what a reviewer or attacker would find first. Each row proposes a resolution: **fix code**, **fix docs**, or **decide** (operator call). Nothing here has been changed yet.

## Severity key

| Severity | Meaning |
|---|---|
| High | A security weakness, or a public claim an interviewer can disprove in under five minutes |
| Medium | Reproducibility or reliability gap, or a claim that overstates the build |
| Low | Stale wording, naming or housekeeping |

## High

| # | Docs say | Code does | Where | Resolution |
|---|---|---|---|---|
| C-01 | Gateway Bearer auth is backend layer 2 of the defence chain (ADR-012) | `set(os.getenv("BLS_API_KEYS","").split(","))` contains `""` when the variable is unset or ends in a comma; `Authorization: Bearer ` with an empty token then passes. `/metrics` and `/docs` skip auth entirely | `llm-gateway/app/middleware/auth.py` | **Fix code**: drop empty keys, fail start-up with no keys, `hmac.compare_digest`, test for the empty token |
| C-02 | OIDC, "zero secrets" (project brief, bridge document) | All three Terraform workflows use `ARM_CLIENT_SECRET` | `.github/workflows/terraform-*.yml` | **Fix code** per [ADR-024](../adr/ADR-024-ci-azure-authentication.md) |
| C-03 | Images tagged by git SHA, never `latest`; multi-stage, non-root image (brief) | Chart deploys `bls-llm-gateway:latest` and `litellm:main-latest`; Dockerfile is single-stage and runs as root; no `securityContext` on gateway, LiteLLM or Redis | `llm-gateway/values.yaml`, `app/Dockerfile`, `templates/deployment-*.yaml` | **Fix code** per [ADR-023](../adr/ADR-023-image-registry-and-tagging.md); copy cloudflared's `securityContext` |
| C-04 | Pipeline gates: Semgrep SAST, Trivy, unit + integration + E2E tests; pre-commit runs tflint (CLAUDE.md, brief) | None of Semgrep, Trivy, tflint or app unit tests run anywhere; ruff covers `tests/` only | `CLAUDE.md`, `.pre-commit-config.yaml`, workflows | **Decide**: add the gates, or remove the claims. Removing is one line each |
| C-05 | "3 of 6 projects complete"; repo link and tree show `BLS-DevOps` | P4 and P5 built (tags `v0.4.0`, `v0.5.0`); repo is `BLS-platform` | `README.md` | **Fix docs** |
| C-06 | Gateway backends include Azure OpenAI and DeepSeek; failover is verified | Deployed LiteLLM config lists three Ollama models only. Failover evidence is a local SDK test against OpenAI, not a request through the deployed gateway | `llm-gateway/README.md`, `templates/configmap-litellm.yaml`, `docs/verification/` | **Fix docs** to say what was tested, or **fix code** by adding a cloud model with a fallback |
| C-07 | Actions pinned (v2 roadmap cites the March 2026 Trivy action compromise) | Every `uses:` is pinned by tag (`@v4`, `@v3`, `@v5`) | All five workflows | **Fix code**: `pinact run` |

## Medium

| # | Docs say | Code does | Where | Resolution |
|---|---|---|---|---|
| C-08 | P2 includes Longhorn (CLAUDE.md) | No Longhorn manifest, Application or install step. Prometheus and Grafana run without persistent volumes | `CLAUDE.md`, `kube-prometheus-stack.yaml` | **Fix docs**; see [ADR-022](../adr/ADR-022-ephemeral-observability-storage.md) |
| C-09 | One `node-hardening` role | Two copies (`ansible/` and `02-k3s-platform/ansible/`) that differ in `defaults`, `auditd`, `ntp`, `packages` | Both role paths | **Decide** which is canonical; delete the other in its own PR |
| C-10 | Hardening runs with `ansible_connection: local` on the node (ADR-003) | Generated inventory connects over SSH as `ansible` from a control host | ADR-003, `generate-inventory.sh` | **Fix docs**: amend ADR-003 |
| C-11 | NetworkPolicy gateway ingress from Prometheus only (ADR-009) | Also allows ingress from the `cloudflared` namespace (added 30 May) | ADR-009, `networkpolicies.yaml` | **Fix docs**: addendum to ADR-009 |
| C-12 | Argo CD "installed via Helm" (diagram 03) | Installed with `kubectl apply` of the unpinned `stable` manifest | `docs/diagrams/03-k3s-ha-cluster.py`, P2 README | **Fix docs**; record version; see [ADR-026](../adr/ADR-026-argocd-bootstrap-outside-git.md) |
| C-13 | Tunnel ingress defined in Terraform (ADR-012) | Terraform sets `config_src = "cloudflare"` with remote ingress rules, and the cloudflared chart also ships a local `ingress:` config. Two sources of truth for the same routes | Cloudflare `main.tf`, cloudflared `configmap.yaml` | **Decide** one owner; verify which one cloudflared actually uses |
| C-14 | Argo CD server served over the tunnel | cloudflared targets `argocd-server:80`; the redirect-loop fix implies `server.insecure: "true"`, which is not in Git | cloudflared `values.yaml`; commit `fix(p6.1)` of 30 May | **Fix code**: commit the `argocd-cmd-params-cm` change |
| C-15 | Tagging policy "audits" missing tags | Built-in definition `871b6d14…` is **Require a tag on resources**, effect **Deny** ([Microsoft Learn](https://learn.microsoft.com/azure/governance/policy/samples/built-in-policies#tags)) | `modules/security/main.tf` descriptions | **Fix docs** (the Deny behaviour is the stronger claim) |
| C-16 | Every NSG rule reviewed in Terraform | `ignore_changes = [security_rule]` means rule changes in the portal never show in a plan | `modules/networking/main.tf` | **Decide**; see [ADR-027](../adr/ADR-027-landing-zone-network-shape.md) |
| C-17 | Argo CD cascade-deletes Application resources | `monitoring.yaml` and `sealed-secrets.yaml` use finalizer `resources-finalizer.argocd.io`; Argo CD's finalizer is `resources-finalizer.argocd.argoproj.io` (cloudflared uses that one). An unrecognised finalizer is never removed, so deleting those Applications would hang | `k8s/apps/monitoring.yaml`, `sealed-secrets.yaml` | **Fix code**, after confirming on the cluster |
| C-18 | Checkov fails the build on HIGH/CRITICAL | Checkov only knows severities when connected to the Prisma Cloud platform; without an API key, `hard-fail-on` may never trigger and every finding soft-fails | `.checkov.yml` | **Verify** with a deliberate HIGH finding; switch to explicit `check:` lists if confirmed |
| C-19 | Scrub of Azure IDs and homelab IPs (#14, #15) | Removed from `HEAD` only; history still holds subscription and tenant IDs, private ranges, storage-account names, and two dev placeholder keys | `git log -p` | **Accepted** 21 Dec 2026: the tenant was for learning and the platform moves to a [new one](../target-design.md#new-azure-tenant). History is not rewritten |
| C-20 | Gateway metrics drive the error-rate and latency alerts | `uvicorn --workers 2` without Prometheus multiprocess mode: each scrape sees one worker's counters, so rates jump between workers | `app/Dockerfile`, `main.py` | **Fix code**: one worker per pod and scale replicas, or multiprocess mode |
| C-21 | `stream: bool` accepted on `/v1/chat/completions` | Handler calls `resp.json()`, so a streaming request fails | `routers/completions.py` | **Fix code** or reject `stream=true` with 400 |

## Low

| # | Docs say | Code does | Where | Resolution |
|---|---|---|---|---|
| C-22 | Tenant isolation: adversarial RLS tests (CLAUDE.md) | There is no tenant data or database in the repo | `CLAUDE.md` | **Fix docs**: remove |
| C-23 | Marketing lines ("Spotify, Netflix, Google"; "runs live in production-like environments") | — | `README.md` | **Fix docs** |
| C-24 | ApplicationSet excludes `otel-collector`, `gatekeeper-constraints` | Neither folder exists on `main`; both come from open PRs #31 and #32 | `app-of-apps.yaml` | Resolves itself when those PRs merge or close |
| C-25 | Traefik ingress for the gateway | Traefik is disabled; the Ingress object routes nothing | `templates/ingress.yaml` | **Fix code**: `ingress.enabled: false` |
| C-26 | `modules/observability` and `modules/compute` are part of P1 | Neither is used; `compute` is empty | `modules/` | **Decide**: delete or wire in |
| C-27 | Hub supports gateway transit | `allow_gateway_transit = true` with no gateway deployed | `modules/networking/main.tf` | **Fix docs** (note in ADR-027) |
| C-28 | One source of truth for the repo | Argo CD sources mix `targetRevision: HEAD` and `main`, and URLs with and without `.git` | `k8s/apps/*.yaml` | **Fix code**: one canonical URL and revision |
| C-29 | AZ-104 passed (brief, April) | ADR-007 (May) says in progress | Brief, ADR-007 | **Fix docs** with the true status |
| C-30 | Azure cap £50 (brief), £60 (ADR-002, Plan-v4) | No budget resource in Terraform | ADR-002, brief | **Decide** one figure; add `azurerm_consumption_budget_resource_group` |

## Added 21 December 2026

Found while reviewing the target design against the same commit. C-31 to C-35 have the severity of the High table. C-31 and C-32 were reproduced locally with the current release, not on the cluster.

| # | Docs say | Code does | Where | Resolution |
|---|---|---|---|---|
| C-31 | Removing LiteLLM's `master_key` is "architecturally correct", because a key would need PostgreSQL (gateway README, note 3) | Tested on LiteLLM 1.114.2: without a key the proxy refuses to start; with a key and no database it starts, accepts the key and rejects others. The chart deploys `main-latest` without a key, so the next fresh image pull should fail | `templates/deployment-litellm.yaml`, `templates/configmap-litellm.yaml` | **Fix code** and the README note: pass `LITELLM_MASTER_KEY` to the LiteLLM pod |
| C-32 | Redis caches LLM responses (ADR-008, gateway README) | The config uses a top-level `cache:` key, which LiteLLM ignores. Tested on 1.114.2: the cache is never initialised | `templates/configmap-litellm.yaml` | **Fix code**: remove Redis |
| C-33 | Argo CD and the gateway require MFA at the edge (ADR-012, tunnel runbook) | The MFA requirement was removed; access is an emailed one-time PIN | Cloudflare `main.tf`, operator policy | **Fix code**: Entra ID login with MFA |
| C-34 | Changes reach the cluster through reviewed pull requests | `main` has no branch protection or ruleset, and Argo CD applies it automatically | GitHub settings | **Fix**: require a pull request and passing checks |
| C-35 | P1 is applied through CI | PR #15 (24 May) emptied the backend block, and no workflow passes backend settings, so `terraform init` fails. The last successful apply was 27 April 2026 | `projects/01-landing-zone/providers.tf`, `terraform-*.yml` | **Fix code**: pass `-backend-config` from repository secrets |

## Added 23 December 2026

The operator confirmed that the host runs Proxmox VE 9. Medium severity: running machines are not affected, but new ones are.

| # | Docs say | Code does | Where | Resolution |
|---|---|---|---|---|
| C-36 | The API token's role needs `VM.Monitor`; the provider is pinned at 0.66.3 | Proxmox 9 removed `VM.Monitor` and replaced it with `VM.GuestAgent.*` permissions, so the documented role cannot be created on this host. The pinned provider was released before Proxmox 9 | `02-k3s-platform/README.md`, `terraform/versions.tf` | **Fix docs and code** in step 2: new role, current provider for new machines |
