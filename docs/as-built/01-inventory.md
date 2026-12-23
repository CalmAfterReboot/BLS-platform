# Inventory

> Read from the repository at commit `a5e7efa` (30 May 2026). The [introduction](README.md#evidence-levels) explains the evidence levels.

## Summary

| Project | Built from Git? | Main gap |
|---|---|---|
| 1. Azure landing zone | Yes, with Terraform | Two unused modules; pipelines sign in with a stored password |
| 2. Home cluster | Virtual machines yes, cluster no | k3s, kube-vip and Argo CD were installed by hand, with no fixed version |
| 3. Several clusters from one repository | Workload delivery yes, cluster registration no | The Azure cluster is gone and was registered by hand |
| 4. Language model gateway | Yes, with Helm and Argo CD | Image tags that move; container runs as root; only local models configured |
| 5. Monitoring and secrets | Yes, with Argo CD | Nothing is stored permanently; alerts are off by decision |
| 6. Public access | Yes, with Terraform and Argo CD | One Argo CD server setting is not in Git |

## Project 1: Azure landing zone

Paths: `projects/01-landing-zone/`, `modules/`. State is in Azure Storage, with its settings in a file Git ignores. Azure provider `~> 3.100`.

| Component | Detail | Evidence |
|---|---|---|
| Resource group | `bls-landing-zone-dev-rg` in UK South, tagged `environment`, `project`, `owner`, `managed_by` | Code |
| Hub network | `10.0.0.0/16`, with subnets for a gateway (/27), a firewall (/26) and management (/24). No gateway or firewall exists | Code |
| Spoke network | `10.1.0.0/16`, with one workload subnet (/24) | Code |
| Link between them | Both ways, with forwarded traffic allowed. The hub offers `allow_gateway_transit`, although it has no gateway | Code |
| Network security groups | Management and workload subnets block all traffic in **and out**. Terraform ignores later rule changes (`ignore_changes = [security_rule]`) | Code |
| Logs | One Log Analytics workspace, kept for 30 days, created inside the **networking** module. It receives network metrics and security group logs | Code |
| Azure Policy | Only UK regions allowed; `environment` and `managed_by` tags required. The tag policy **refuses** untagged resources, although its description says it audits them | Code |
| Access roles | Optional Contributor and Reader on the resource group | Code |
| `modules/observability` | A second Log Analytics module that nothing uses | Code (unused) |
| `modules/compute` | Empty | Code (empty) |
| Live state | Whether the landing zone still exists and costs money | Unknown |

## Project 2: home cluster on Proxmox

Paths: `02-k3s-platform/`, and `ansible/`, which holds a second copy of the hardening role.

| Component | Detail | Evidence |
|---|---|---|
| Proxmox host | 128 GB of memory, 6-core Xeon | Claimed |
| Virtual machines | Proxmox provider 0.66.3. Copies of template 9000 (Ubuntu 24.04): three control machines (2 processors, 4 GB, 32 GB disk) and two workers (2 processors, 16 GB, 80 GB disk), with fixed addresses | Code |
| Sign-in to Proxmox | A token plus the **root password**. The host's certificate is not checked (`insecure = true`) | Code |
| Template 9000 | How it was built is not recorded | Manual |
| Machine list | `scripts/generate-inventory.sh` builds the Ansible list from Terraform output | Code |
| Hardening | The Ansible `node-hardening` role. Its **two copies** now differ in `defaults`, `auditd`, `ntp` and `packages` | Code (duplicated) |
| k3s | Installed from `get.k3s.io` with a built-in etcd database, a shared address, and Traefik off. No fixed version | Manual |
| kube-vip | Written by hand on the first control machine, using the `latest` image | Manual |
| Argo CD | Installed with `kubectl apply` from the moving `stable` file. The diagram says Helm | Manual |
| Longhorn | Listed in `CLAUDE.md`. No files or steps found | Claimed |
| Backups | None for the cluster database or volumes | Not present |

## Project 3: several clusters from one repository

Paths: `k8s/apps/app-of-apps.yaml`, `03-aks-multicluster/`.

| Component | Detail | Evidence |
|---|---|---|
| ApplicationSet `bls-workloads` | Sends every folder in `k8s/workloads/` to **every** registered cluster, and keeps them in step automatically. Skips `cloudflared`, `argocd-config`, and two folders that do not exist | Code |
| Workloads | `podinfo`, `llm-gateway`, and `monitoring`, which holds only the Grafana password | Code |
| Azure Kubernetes Service | `bls-aks-demo` in its own resource group: one small node on the older `kubenet` network. Not connected to the landing zone | Code |
| Registration in Argo CD | `argocd cluster add`, by hand | Manual |
| Live state | Removed to save money. The May 2026 plan noted leftover registrations | Unknown |

## Project 4: language model gateway

Path: `k8s/workloads/llm-gateway/`.

| Component | Detail | Evidence |
|---|---|---|
| Gateway | FastAPI 0.111. Checks a key, then passes `/v1/chat/completions` to LiteLLM. Accepts a request to stream but does not support it. Runs the moving `latest` image | Code |
| Container | Python 3.11, runs as root, two worker processes, no security settings in the chart | Code |
| LiteLLM | Runs the moving `main-latest` image. Three local models: `llama3.2`, `mistral`, `deepseek-r1:7b`. Two retries, 120-second limit | Code |
| Redis | One copy, nothing stored on disk, no password. Only LiteLLM may reach it | Code |
| Ollama | Runs on the Proxmox host, outside Kubernetes | Claimed |
| Cloud models | The documentation names Azure OpenAI and DeepSeek. Neither is configured | Claimed |
| Failover evidence | `docs/verification/*.json`: a local test of the LiteLLM library against OpenAI, not a request through the gateway | Code (test) |
| Secrets | One sealed secret holds the gateway keys, the LiteLLM key and the Ollama address | Code |
| Network rules | Everything blocked, then listed exceptions between the gateway, LiteLLM, Redis, Prometheus and the Cloudflare connector | Code |
| Ingress | A Traefik route for `llm-gateway.local`. Traefik is off, so it does nothing | Code (orphaned) |
| Alerts | Gateway down, high error rate, slow answers | Code |
| Image build | `build-gateway.yaml` publishes to the GitHub container registry when `app/` changes | Code |

## Project 5: monitoring and secrets

| Component | Detail | Evidence |
|---|---|---|
| Prometheus and Grafana | The `kube-prometheus-stack` chart, fixed at 84.5.0, deployed by Argo CD | Code |
| Prometheus | One copy, keeps 7 days or 5 GB, **no permanent storage** | Code |
| Grafana | Administrator password from a sealed secret, nothing stored, sign-up off | Code |
| Alertmanager | Off, by decision | Code |
| Control machine metrics | Off | Code |
| Sealed Secrets | Chart 2.18.5. The guide covers key backup and a restart test. A full restore on a new cluster is untested | Code and Manual |

## Project 6: public access

| Component | Detail | Evidence |
|---|---|---|
| Cloudflare | Tunnel, routes, public names and access rules in Terraform. Provider `~> 4.52`. The tunnel's secret is in Terraform state | Code |
| Cloudflare connector | Two copies, fixed at 2026.5.0, no root, read-only disk, limited network. Argo CD does **not** update it automatically | Code |
| Routes | Grafana, Argo CD and the gateway, under `bluelayersystems.com` | Code |
| Argo CD read-only account | `viewonly`, in `k8s/workloads/argocd-config/`, applied by hand | Code and Manual |
| Argo CD without its own encryption | The connector talks to port 80, which needs `server.insecure`. That setting is not in the repository | Manual |
| The rest | Gatekeeper, Azure OpenAI, Google Cloud and a website widget, listed in `CLAUDE.md` | Claimed (not started) |

## Pipelines and checks

| Workflow or tool | What it does | Signs in with | Evidence |
|---|---|---|---|
| `terraform-ci.yml` | On pull requests: format, validate, Checkov, cost estimate | A stored Azure password | Code |
| `terraform-plan.yml` | On `main`: plans the landing zone and uploads the plan | A stored Azure password | Code |
| `terraform-apply.yml` | After a plan, or by hand, with approval | A stored Azure password | Code |
| `build-gateway.yaml` | Builds and publishes the gateway image | GitHub's own token | Code |
| `render-diagrams.yml` | Draws the diagrams and commits the pictures | GitHub's own token | Code |
| Checks before each commit | Formatting, private keys, secrets, Terraform, Dockerfile | Nothing | Code |
| Not present | TFLint, Trivy, Semgrep, gateway unit tests, end-to-end tests. All are named in the documents | | Claimed |

Only the landing zone runs through a pipeline. Everything else is applied from a workstation.

## Older open pull requests

Three pull requests from May 2026 are still open. Nothing in them is on `main`, so nothing in them is counted above. They use decision record numbers 11 and 13 to 16, so the records written afterwards start at 20.

| Pull request | What it adds | Effect |
|---|---|---|
| [Reference gateway](https://github.com/CalmAfterReboot/BLS-platform/pull/29) (25 May) | A second gateway with a fake provider and unit tests; documentation corrections | Partly covers the missing tests and the failover evidence |
| [Tracing and logs](https://github.com/CalmAfterReboot/BLS-platform/pull/31) (28 May) | OpenTelemetry Collector, Loki, Tempo | Explains why `otel-collector` is skipped |
| [Exact image versions and Gatekeeper](https://github.com/CalmAfterReboot/BLS-platform/pull/32) (28 May) | Fixed image versions, Renovate, Gatekeeper | Partly covers moving image tags; explains why `gatekeeper-constraints` is skipped |

The [target design](../target-design.md#older-pull-requests) says what to do with each.
