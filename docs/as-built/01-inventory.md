# 01 — Component inventory

> Read from the repository at commit `a5e7efa` (30 May 2026). Evidence levels (**Code**, **Manual**, **Claimed**, **Unknown**) are defined in [README.md](README.md).

## Summary

| Project | Built from Git? | Main gap |
|---|---|---|
| P1 Azure landing zone | Yes — Terraform | Two unused modules; CI uses a client secret, not OIDC |
| P2 k3s HA cluster | VMs yes; cluster no | k3s, kube-vip and Argo CD were installed by hand, unpinned |
| P3 Multi-cluster GitOps | ApplicationSet yes; AKS registration no | AKS is torn down; cluster registration is manual |
| P4 LLM gateway | Yes — Helm via Argo CD | Mutable image tags; root container; only Ollama models configured |
| P5 Observability + secrets | Yes — Argo CD | No persistent storage; Alertmanager off by decision |
| P6 Public access (stream A) | Yes — Terraform + Argo CD | Argo CD server HTTP mode not in Git |

## P1 — Azure landing zone

Path: `projects/01-landing-zone/`, `modules/`. Backend: `azurerm` (partial config, values in a git-ignored `.tfbackend`). Provider `azurerm ~> 3.100`.

| Component | Detail | Evidence |
|---|---|---|
| Resource group | `bls-landing-zone-dev-rg`, `uksouth`, default tags `environment`, `project`, `owner`, `managed_by` | Code |
| Hub VNet | `10.0.0.0/16`; subnets `GatewaySubnet` /27, `AzureFirewallSubnet` /26, `ManagementSubnet` /24. No gateway or firewall is deployed into the reserved subnets | Code |
| Spoke VNet | `10.1.0.0/16`; `WorkloadSubnet` /24 | Code |
| Peering | Hub↔spoke, forwarded traffic allowed, `allow_gateway_transit = true` on the hub side (no gateway exists) | Code |
| NSGs | Management and workload: deny-all inbound **and outbound** at priority 4096. `lifecycle { ignore_changes = [security_rule] }` on both | Code |
| Log Analytics | `PerGB2018`, 30-day retention, created inside the **networking** module | Code |
| Diagnostics | VNet metrics and NSG event/rule-counter logs to Log Analytics | Code |
| Azure Policy | At resource-group scope: Allowed locations (`uksouth`, `ukwest`); **Require a tag on resources** for `environment` and `managed_by`. The built-in definition's effect is **Deny**; the Terraform descriptions say "Audits" | Code |
| RBAC | Optional Contributor and Reader assignments at RG scope, by object ID | Code |
| `modules/observability` | A second Log Analytics module with daily quota and ingestion settings. **Not referenced** by any root module | Code (unused) |
| `modules/compute` | Empty (`main.tf` has no resources) | Code (empty) |
| Live state | Whether the landing zone is still deployed and billing | Unknown |

## P2 — k3s HA cluster on Proxmox

Paths: `02-k3s-platform/`, `ansible/` (a second copy of the hardening role).

| Component | Detail | Evidence |
|---|---|---|
| Proxmox host | 128 GB RAM, 6-core Xeon (ADR-002) | Claimed |
| VMs | `bpg/proxmox 0.66.3`; full clones of template VM 9000 (Ubuntu 24.04 cloud-init); 3 control planes (2 vCPU, 4 GB, 32 GB) and 2 workers (2 vCPU, 16 GB, 80 GB); `on_boot = true`; VLAN-tagged NIC; static IPs via cloud-init | Code |
| Provider auth | API token plus **root SSH password**; `insecure = true` (self-signed Proxmox certificate) | Code |
| Template VM 9000 | How it was built is not in the repo | Manual |
| Inventory | `scripts/generate-inventory.sh` renders Ansible inventory from Terraform outputs | Code |
| Node hardening | Ansible `node-hardening` role: packages, SSH, UFW, sysctl, auditd, fail2ban, chrony, limits. **Two copies** (`ansible/` and `02-k3s-platform/ansible/`) that have diverged in `defaults`, `auditd`, `ntp` and `packages` | Code (duplicated) |
| k3s | Installed with `curl get.k3s.io \| sh` using `--cluster-init` (embedded etcd), `--tls-san` for the VIP, `--disable traefik`. Version not pinned | Manual (README commands) |
| kube-vip | Static-pod manifest written by hand on control-01, image `ghcr.io/kube-vip/kube-vip:latest` | Manual |
| Argo CD | `kubectl apply` of the upstream `stable/manifests/install.yaml` (unpinned). The diagram says "installed via Helm" | Manual |
| Longhorn | Listed in CLAUDE.md for P2. No manifest, Application or README step found | Claimed |
| Backups | No etcd snapshot schedule, Velero or volume backup in the repo | Not present |

## P3 — Multi-cluster GitOps

Paths: `k8s/apps/app-of-apps.yaml`, `03-aks-multicluster/`.

| Component | Detail | Evidence |
|---|---|---|
| ApplicationSet `bls-workloads` | Matrix of a Git directory generator (`k8s/workloads/*`) and a `clusters: {}` generator: every workload folder goes to **every** registered cluster. Excludes `cloudflared`, `argocd-config`, and two folders that do not exist (`otel-collector`, `gatekeeper-constraints`). `project: default`, automated prune + self-heal, `CreateNamespace=true`, `targetRevision: HEAD` | Code |
| Workloads it generates | `podinfo`, `llm-gateway`, `monitoring` (holds only the Grafana admin SealedSecret) | Code |
| AKS | `bls-aks-demo` in its own RG `rg-bls-aks-demo`: 1 × `Standard_D2pls_v6`, kubenet, system-assigned identity, Free tier by default. Not attached to the P1 hub VNet | Code |
| AKS registration in Argo CD | `argocd cluster add` by hand (README) | Manual |
| Live state | AKS torn down for cost; ADR-007 recorded dangling registrations | Unknown |

## P4 — LLM gateway

Path: `k8s/workloads/llm-gateway/` (Helm chart, deployed by the ApplicationSet).

| Component | Detail | Evidence |
|---|---|---|
| Gateway | FastAPI 0.111, Bearer-key middleware, `/v1/chat/completions` proxy to LiteLLM, `prometheus-fastapi-instrumentator`. New `httpx.AsyncClient` per request; `stream` accepted but not supported. Image `ghcr.io/calmafterreboot/bls-llm-gateway:latest` | Code |
| Container | Single-stage `python:3.11-slim`, no `USER` (runs as root), `uvicorn --workers 2`. No `securityContext` in the chart | Code |
| LiteLLM | `ghcr.io/berriai/litellm:main-latest`; models `ollama/llama3.2`, `ollama/mistral`, `ollama/deepseek-r1:7b` only; `least-busy` routing, 2 retries, 120 s timeout; Redis cache TTL 3600 s | Code |
| Redis | `redis:7-alpine`, one replica, no persistence, no auth (NetworkPolicy restricts clients to LiteLLM) | Code |
| Ollama | Runs natively on the Proxmox host, outside Kubernetes; endpoint is sealed into the secret | Claimed (ADR-008) |
| Cloud providers | README and alert text name Azure OpenAI and DeepSeek. Neither is in the LiteLLM config | Claimed |
| Failover evidence | `docs/verification/*.json` (23 May): a local pytest run of the LiteLLM SDK against OpenAI, not a request through the deployed gateway | Code (test) |
| Secrets | SealedSecret `llm-gateway-secrets`, strict scope: `bls-api-keys`, `litellm-master-key`, `ollama-endpoint` | Code |
| NetworkPolicy | Default deny; gateway ← Prometheus and cloudflared on 8000, gateway → LiteLLM and DNS; LiteLLM → Redis, DNS, and any non-cluster IP on 443 and 11434; Redis → DNS | Code |
| Ingress | Traefik `Ingress` for `llm-gateway.local`; Traefik is disabled on the cluster, so it routes nothing | Code (orphaned) |
| Alerts | PrometheusRule: `LLMGatewayDown`, `LLMGatewayHighErrorRate` (5xx > 5 %), `LLMGatewayHighLatency` (fast-path p99 > 1 s) | Code |
| Image build | `build-gateway.yaml` pushes `:latest` and `:<sha>` to GHCR on changes under `app/` | Code |

## P5 — Observability and secrets

| Component | Detail | Evidence |
|---|---|---|
| kube-prometheus-stack | Argo CD multi-source Application, chart pinned `84.5.0`, values in `05-observability-security/values/` | Code |
| Prometheus | 1 replica, 7-day / 5 GB retention, **no persistent volume** (`storageSpec: {}`), selects all ServiceMonitors and rules cluster-wide | Code |
| Grafana | Admin from SealedSecret, persistence off, sign-up off | Code |
| Alertmanager | Disabled (ADR-010) | Code |
| k3s control-plane scraping | Scheduler, controller-manager, etcd, kube-proxy scraping off | Code |
| Sealed Secrets | Chart `2.18.5`, controller in `sealed-secrets`; key backup and restart test in the runbook; full restore on a fresh cluster untested | Code + Manual |

## P6 — Public access (stream A)

| Component | Detail | Evidence |
|---|---|---|
| Cloudflare Terraform | `projects/06-platform-hardening/terraform/cloudflare/`: tunnel (`config_src = "cloudflare"`), remote ingress rules, proxied CNAMEs, Access applications and policies. Provider `~> 4.52`. Tunnel secret from `random_id`, so it is in Terraform state | Code |
| cloudflared | 2 replicas, pinned `2026.5.0`, non-root, read-only root FS, all capabilities dropped, anti-affinity, egress limited to Cloudflare edge and three namespaces. Argo CD Application with auto-sync **off** | Code |
| Routes | `grafana.`, `argocd.`, `gateway.bluelayersystems.com` | Code |
| Argo CD read-only account | `viewonly` account and RBAC role in `k8s/workloads/argocd-config/` (excluded from the ApplicationSet, so applied by hand) | Code + Manual |
| Argo CD HTTP mode | cloudflared targets `argocd-server:80`; the 30 May fix for the redirect loop implies `server.insecure`, which is not in the repo | Manual |
| P6 remainder | Gatekeeper, Azure OpenAI, GCP, site widget (CLAUDE.md) | Claimed (not started) |

## CI/CD and repo tooling

| Workflow / tool | What it does | Auth | Evidence |
|---|---|---|---|
| `terraform-ci.yml` | On PRs touching `modules/**`, `projects/**`: fmt, validate, Checkov (soft-fail, hard-fail on HIGH/CRITICAL), Infracost on same-repo PRs | Service principal **client secret** | Code |
| `terraform-plan.yml` | On push to `main`: plan `projects/01-landing-zone`, upload artefact | Client secret, `environment: production` | Code |
| `terraform-apply.yml` | After a successful plan run, or manual dispatch with `APPLY`; `environment: production` | Client secret | Code |
| `build-gateway.yaml` | Build and push gateway image to GHCR | `GITHUB_TOKEN` | Code |
| `render-diagrams.yml` | Render Python `diagrams` sources and commit PNGs | `GITHUB_TOKEN` | Code |
| Pre-commit | Whitespace/YAML checks, detect-private-key, detect-secrets (baseline), ruff on tests only, terraform fmt/validate/Checkov, hadolint | Local | Code |
| Not present | tflint, Trivy, Semgrep, unit tests for the gateway app, any E2E test (all named in CLAUDE.md or the brief) | — | Claimed |

Terraform for P2, P3 and the Cloudflare stack is applied from a workstation; only P1 runs through CI.

## Unmerged work: open pull requests

Three pull requests from 25–28 May 2026 are still open. None of their content is on `main`, so none of it is counted above. Each also adds ADRs that use numbers 011, 013, 014, 015 and 016; this baseline's retrospective ADRs start at 020 to avoid a clash.

| PR | Opened | What it adds | Size | Effect on this baseline |
|---|---|---|---|---|
| [#29](https://github.com/CalmAfterReboot/bls-platform/pull/29) `p6/0` scope-honesty pass | 25 May | A reference LLM gateway under `projects/04-llm-gateway-reference/` with provider abstraction, mock provider, unit tests; ADR-011 (gateway implementation choice); CLAUDE.md and P2 README edits | +1,899 / 38 files | Would resolve part of C-04 (app unit tests) and C-06 (failover evidence location) |
| [#31](https://github.com/CalmAfterReboot/bls-platform/pull/31) `p6/2` OpenTelemetry + Loki + Tempo | 28 May | OTel Collector, Loki, Tempo Applications; gateway tracing; ADR-013, ADR-014 | +1,125 / 21 files | Explains the `otel-collector` exclusion in C-24 |
| [#32](https://github.com/CalmAfterReboot/bls-platform/pull/32) `p6/3` digest pinning + Gatekeeper | 28 May | Image digest pinning, Renovate, Gatekeeper and constraints; ADR-015, ADR-016 | +930 / 12 files | Would supersede ADR-023 (image tags) and resolve C-03 in part; explains the `gatekeeper-constraints` exclusion in C-24 |

Decide for each: rebase and merge, or close with a note. Left open, they are the largest source of drift between what the repo claims and what `main` runs.
