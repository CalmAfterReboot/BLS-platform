# Decision register

> Every design decision found in the repository. **Still true?** compares the record with the code at commit `a5e7efa`. The [target design](../target-design.md#verdicts) gives a verdict on each, under the same number.

Ten decisions already had a record. Seven still match the code and three have drifted. Nine had none, and were recorded in December 2026 by reading the code.

| | Decision | Record | Written | Still true? | Note |
|---|---|---|---|---|---|
| 1 | Terraform for all infrastructure, with state in Azure Storage | [Terraform and state](../adr/ADR-001-terraform-azure-remote-state.md) | Afterwards | Yes | Only the landing zone runs through a pipeline |
| 2 | Develop at home on Proxmox; use Azure only for demonstrations | [Home first](../adr/ADR-002-homelab-over-cloud-only.md) | Then | Yes | Sets a £60 limit for Azure |
| 3 | Ansible, not cloud-init, for hardening | [Ansible](../adr/ADR-003-ansible-over-cloud-init.md) | Then | **Partly** | The record says Ansible runs on each machine. In fact it connects over SSH from another one |
| 4 | Terraform creates machines, Ansible configures them, cloud-init only adds the first user | [Creating machines](../../02-k3s-platform/docs/adr/ADR-004-proxmox-provisioning-approach.md) | Then | Yes | k3s itself is installed outside both tools |
| 5 | Every workload goes to every cluster | [Workload delivery](../adr/ADR-005-applicationset-matrix-pattern.md) | Then | Yes | Secrets sealed for the home cluster cannot be read on the Azure one |
| 6 | The monitoring chart is its own Argo CD application, at a fixed version | [Monitoring](../adr/ADR-006-observability-gitops.md) | Then | Yes | |
| 7 | Keep one repository and finish in six weeks | [May 2026 plan](../adr/ADR-007-plan-v4-narrative-correction.md) | Then | Finished | Its closing review was never written |
| 8 | A FastAPI gateway in front of LiteLLM, in front of Ollama | [Language model gateway](../adr/ADR-008-llm-gateway-design.md) | Then | **Partly** | The cloud models it describes are not configured |
| 9 | Network rules for the gateway only | [Network rules](../adr/ADR-009-networkpolicy-scope.md) | Then | **Drifted** | Access from the Cloudflare connector was added later |
| 10 | Alerts are visible in Prometheus but not sent | [Alerts](../adr/ADR-010-alertmanager-scope.md) | Then | Yes | |
| 11 | Sealed Secrets for secrets in Git | [Sealed Secrets](../adr/ADR-020-sealed-secrets.md) | Afterwards | Yes | Full restore on a new cluster is untested |
| 12 | Public access through a Cloudflare tunnel with sign-in; visitors reach only Grafana, with an emailed code | [Public access](../adr/ADR-012-cloudflare-zero-trust-exposure.md) | Then | Yes | Routes are defined in two places |
| 13 | k3s with a built-in database and a shared address, installed by hand | [k3s](../adr/ADR-021-k3s-embedded-etcd-kube-vip.md) | Afterwards | Yes | No fixed versions |
| 14 | Monitoring data is not kept | [Monitoring storage](../adr/ADR-022-ephemeral-observability-storage.md) | Afterwards | Yes | `CLAUDE.md` claims Longhorn storage |
| 15 | Images in the GitHub registry, deployed by moving tags | [Images](../adr/ADR-023-image-registry-and-tagging.md) | Afterwards | Yes | Should be replaced by exact versions |
| 16 | Pipelines sign in to Azure with a stored password | [Pipeline sign-in](../adr/ADR-024-ci-azure-authentication.md) | Afterwards | Yes | Should be replaced by short-lived tokens |
| 17 | A one-node Azure cluster, created for each session and destroyed | [Azure demo cluster](../adr/ADR-025-aks-demo-cluster.md) | Afterwards | Yes | Not connected to the landing zone |
| 18 | Argo CD is installed and configured outside Git | [Argo CD setup](../adr/ADR-026-argocd-bootstrap-outside-git.md) | Afterwards | Yes | The live settings may differ from any record |
| 19 | Landing zone network: reserved subnets, everything blocked, untagged resources refused | [Landing zone network](../adr/ADR-027-landing-zone-network-shape.md) | Afterwards | Yes | Rule changes made in the portal are never noticed |

## Smaller choices without a record

| Choice | Where it is written |
|---|---|
| One repository for all projects | The May 2026 plan |
| Ollama runs on the host, to avoid container memory limits | Language model gateway record and README |
| Argo CD does not update the Cloudflare connector automatically, so a bad commit cannot cut the tunnel | Public access record |
| Only the read-only `viewonly` account can use Argo CD through the tunnel | Public access record |
| The slow-answer alert leaves out `/v1/chat/completions` | The alert's own notes |
| Checkov reports most findings without failing, and skips `CKV2_AZURE_31` | `.checkov.yml`, with no reason given |
| Two copies of the hardening role | Nowhere |
