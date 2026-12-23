# Monitoring data is not kept

**Status:** Accepted, as built · **Decided:** 9 May 2026 · **Recorded:** 16 December 2026 · **Project:** 5, monitoring and secrets

Written afterwards, from the code at commit `a5e7efa`. Reasons marked *(to confirm)* are reconstructed.

## Context

[Prometheus and Grafana](ADR-006-observability-gitops.md) need somewhere to keep their data. `CLAUDE.md` lists Longhorn, but nothing in this repository installs any storage.

## Decision

Prometheus keeps its data inside its pod (`storageSpec: {}`), for 7 days or up to 5 GB. Grafana keeps nothing. Dashboards come from the chart and from Git.

## Reasons

- Metrics from a home lab have little value after a few days. *(to confirm)*
- It avoids running a storage system on five small machines. *(to confirm)*

## Alternatives considered

- **Longhorn volumes:** named in `CLAUDE.md`, not installed.
- **k3s local storage:** would survive a pod restart but not the loss of a machine. *(to confirm: not considered)*
- **Sending metrics to Grafana Cloud:** not recorded.

## Consequences

- Every Prometheus restart loses all history, so 7 days is the most it can hold, not a promise.
- Alerts that look back further than the last restart cannot be trusted.
- Dashboard changes made by hand are lost, which keeps dashboards in Git.

## Review trigger

Reliability targets measured over several days, or any alert that must survive a restart.
