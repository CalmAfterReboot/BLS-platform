# 02 — Decision register

> Every design decision found in the repository, documented or not. **Holds?** says whether the code at `a5e7efa` still matches the recorded decision. Retrospective ADRs are new in this baseline; their rationale is partly inferred and marked **(to confirm)**.

## Summary

- 10 decisions already had an ADR. 7 still hold as written; 3 have drifted from the code (ADR-003, ADR-008, ADR-009).
- 9 decisions had no ADR. They are now recorded as retrospective ADRs: ADR-001, ADR-011 and ADR-013 to ADR-019.
- 2 retrospective ADRs record a current state that should be superseded: ADR-015 (mutable image tags) and ADR-016 (CI client secret).

## Register

| ID | Decision | ADR | Kind | Holds? | Note |
|---|---|---|---|---|---|
| D-01 | Terraform for all IaC; state in Azure Storage with blob lease locking | [ADR-001](../adr/ADR-001-terraform-azure-remote-state.md) | Retrospective | Yes | P2, P3 and Cloudflare are applied from a workstation, not CI |
| D-02 | Proxmox homelab for development, Azure only for portfolio deployments | [ADR-002](../adr/ADR-002-homelab-over-cloud-only.md) | Existing | Yes | £60 Azure cap stated here |
| D-03 | Ansible over cloud-init for node hardening | [ADR-003](../adr/ADR-003-ansible-over-cloud-init.md) | Existing | **Partly** | ADR says `ansible_connection: local` on the node; the generated inventory runs over SSH from a control host |
| D-04 | Terraform for VM lifecycle, Ansible for config, cloud-init for first user only | [ADR-004](../../02-k3s-platform/docs/adr/ADR-004-proxmox-provisioning-approach.md) | Existing | Yes | The k3s install itself sits outside both tools (see D-13) |
| D-05 | Matrix ApplicationSet: every workload to every cluster | [ADR-005](../adr/ADR-005-applicationset-matrix-pattern.md) | Existing | Yes | Consequence not in the ADR: SealedSecrets sealed for k3s cannot decrypt on AKS |
| D-06 | kube-prometheus-stack as a standalone multi-source Application, chart pinned | [ADR-006](../adr/ADR-006-observability-gitops.md) | Existing | Yes | — |
| D-07 | Plan-v4: monorepo kept, six-week polish-and-position plan | [ADR-007](../adr/ADR-007-plan-v4-narrative-correction.md) | Existing | n/a | Its week-6 retrospective was never written |
| D-08 | API gateway (FastAPI) → LiteLLM proxy → Ollama on the host; three Deployments | [ADR-008](../adr/ADR-008-llm-gateway-design.md) | Existing | **Partly** | Cloud providers it describes are not in the deployed LiteLLM config |
| D-09 | NetworkPolicy enforced on `llm-gateway`; `monitoring` and `sealed-secrets` deferred | [ADR-009](../adr/ADR-009-networkpolicy-scope.md) | Existing | **Drifted** | Code added ingress from `cloudflared` on 30 May; ADR text not updated |
| D-10 | Alertmanager disabled; rules fire in the Prometheus UI only | [ADR-010](../adr/ADR-010-alertmanager-scope.md) | Existing | Yes | — |
| D-11 | Sealed Secrets for secrets in Git, strict scope | [ADR-011](../adr/ADR-011-sealed-secrets.md) | Retrospective | Yes | Full restore on a fresh cluster untested |
| D-12 | Cloudflare Tunnel + Access for public routes; recruiter PIN on Grafana only | [ADR-012](../adr/ADR-012-cloudflare-zero-trust-exposure.md) | Existing | Yes | Two ingress sources of truth (see C-13) |
| D-13 | k3s with embedded etcd, kube-vip VIP, Traefik disabled, installed by hand | [ADR-013](../adr/ADR-013-k3s-embedded-etcd-kube-vip.md) | Retrospective | Yes | Unpinned k3s and kube-vip versions |
| D-14 | Observability data is ephemeral: no PVs for Prometheus or Grafana | [ADR-014](../adr/ADR-014-ephemeral-observability-storage.md) | Retrospective | Yes | Conflicts with the Longhorn claim |
| D-15 | Images on GHCR; charts deploy `:latest` / `main-latest` | [ADR-015](../adr/ADR-015-image-registry-and-tagging.md) | Retrospective | Yes | Recommends superseding with SHA tags |
| D-16 | CI authenticates to Azure with a service principal client secret | [ADR-016](../adr/ADR-016-ci-azure-authentication.md) | Retrospective | Yes | Recommends superseding with OIDC |
| D-17 | AKS demo: single node, kubenet, own RG, created per session and destroyed | [ADR-017](../adr/ADR-017-aks-demo-cluster.md) | Retrospective | Yes | Not attached to the P1 hub |
| D-18 | Argo CD installed and configured outside Git; `project: default` throughout | [ADR-018](../adr/ADR-018-argocd-bootstrap-outside-git.md) | Retrospective | Yes | Live drift risk (HTTP mode, RBAC patch) |
| D-19 | Landing-zone network shape: reserved gateway and firewall subnets, deny-all NSGs whose rules Terraform ignores, Deny tag policy at RG scope | [ADR-019](../adr/ADR-019-landing-zone-network-shape.md) | Retrospective | Yes | `ignore_changes` hides NSG rule drift |

## Decisions recorded elsewhere, not promoted to ADRs

These are real choices but small enough that a README or runbook line is the right home. Listed so a reviewer can find them.

| Decision | Where it lives |
|---|---|
| Monorepo, not one repo per project | ADR-007, option B |
| Ollama runs on the host, not in a pod, to avoid container memory limits | ADR-008; P4 README |
| cloudflared Application has auto-sync off so a bad commit cannot delete the tunnel | ADR-012 |
| Argo CD `viewonly` local account is the only one reachable through the tunnel | ADR-012 layer 4 |
| Fast-path latency alert excludes `/v1/chat/completions` | PrometheusRule annotation |
| Checkov soft-fails except HIGH/CRITICAL; `CKV2_AZURE_31` (subnet without NSG) skipped, presumably because GatewaySubnet and AzureFirewallSubnet cannot take NSGs | `.checkov.yml` (no reason recorded) |
| Duplicate hardening role kept in two paths | None — see C-09 |
