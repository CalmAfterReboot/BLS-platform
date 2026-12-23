# Run records

Each run leaves a short, dated record here, as the [target design](../target-design.md) asks: the commit, the start and end time, the result and what changed. Failed drills are recorded too.

The public [Architecture page](https://bluelayersystems.com/architecture) reads these records once an hour. A record with `result: pass` marks its part as proven on that page, with a link back to the record.

## File name

`YYYY-MM-DD-what-was-run.md`, for example `2027-01-14-gateway-rejects-blank-keys.md`. The date in the name is the date shown on the site.

## Front matter

```yaml
---
part: gateway          # which part this run proves; a list is allowed
result: pass           # pass or fail
lesson: 01-05          # optional: the course lesson it came from
---
```

The site reads only `part`, `result` and the date in the file name.

## Body

Paste the lesson's proof run record (date, commit, what ran, what you predicted, what happened, and why it differed).

Records are public. They must hold no machine names, internal addresses, tenant or subscription identifiers, keys, or raw scan output. Open weaknesses stay in the private operations repository until they are fixed.

## Part names

| Part | `part:` |
|---|---|
| Homelab for everyday compute, Azure for what must survive | `homelab-first` |
| Cloudflare Tunnel and Access in front of every service | `cloudflare-edge` |
| OpenTofu, with state stored in Azure and no shared keys | `state-storage` |
| Pipelines sign in to Azure without stored secrets | `pipeline-sign-in` |
| Three pipeline tools, only one of them applies changes | `ci-tools` |
| Language model gateway: harden now, rewrite in Go later | `gateway` |
| Rebuild the Kubernetes cluster on Talos Linux | `talos-cluster` |
| Hub-and-spoke network, with a firewall that exists only when needed | `network` |
| Hybrid identity with Conditional Access and time-limited admin roles | `identity` |
| A private pipeline for changes to the homelab | `homelab-pipeline` |
| Ansible and Packer for every machine outside the cluster | `host-automation` |
| Argo CD manages itself and every workload from Git | `gitops` |
| Secrets come from Azure Key Vault | `secrets` |
| Deny all traffic by default inside the cluster | `network-policy` |
| Storage and recovery with Proxmox volumes and Velero | `storage-recovery` |
| Azure Kubernetes Service only in four-hour sessions | `cloud-cluster` |
| One Amazon Web Services session to test portability | `aws-session` |
| Alerts that still arrive when the host is down | `alerting` |
| Pin every image and action now, sign images later | `supply-chain` |
