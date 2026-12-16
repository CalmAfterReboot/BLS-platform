# ADR-014 — Ephemeral observability storage

| Field | Value |
|---|---|
| **Status** | Accepted (as-built) |
| **Date** | 2026-05-09 (decision); 2026-12-16 (recorded) |
| **Project** | BLS Project 5 — Observability + Security |
| **Deciders** | BLS DevOps |
| **Kind** | Retrospective — reconstructed from code at `a5e7efa`. Rationale marked *(to confirm)* is inferred |

---

## Context

kube-prometheus-stack (ADR-006) needs somewhere to keep TSDB blocks and Grafana state. CLAUDE.md lists Longhorn for P2, but no storage provisioner is deployed from this repo.

## Decision

Run Prometheus with `storageSpec: {}` (pod-local `emptyDir`), retention 7 days or 5 GB, and Grafana with `persistence.enabled: false`. Dashboards and data sources come from the chart and Git, not from Grafana's database.

## Rationale

- Homelab metrics have no audit or capacity-planning value beyond a few days. *(to confirm)*
- Avoids running and maintaining a distributed block-storage layer on five small VMs. *(to confirm)*

## Alternatives considered

- **Longhorn PVCs** — named in CLAUDE.md, not deployed.
- **k3s `local-path` provisioner** — available by default; would survive pod restarts but not node loss. *(to confirm: not evaluated)*
- **Remote write to Grafana Cloud free tier** — not recorded.

## Consequences

- Every Prometheus pod restart or reschedule loses all history; the 7-day retention is an upper bound, not a guarantee.
- Burn-rate alerts over windows longer than the pod's uptime are unreliable.
- Grafana changes made in the UI are lost on restart, which enforces dashboards-as-code.

## Review trigger

Adding SLOs with multi-day windows, or any alert that must survive a restart.
