# Target design: verdicts, lifecycle, budget and build order

**Date:** 23 December 2026 (revision 6) · **Status:** Proposed; becomes Accepted when the operator merges it · **Baseline:** [docs/as-built/](as-built/README.md) · **Horizon:** March 2029 (month 28)

The platform is one long-lived Talos cluster on Proxmox, rebuilt from Git, with Azure used for state, secrets, backups and short AKS sessions. Every decision in the [decision register](as-built/02-decision-register.md) has one verdict below, chosen on merit and not on what is already built. A superseding ADR is written in the step that implements each change.

Revision 2 changes four verdicts from revision 1 (cluster, LLM gateway, policy engine, build order), corrects the budget guard, and adds a lifecycle plan: support windows, upgrade routine, exit paths and review dates. Revision 3 moves the Azure side to a [new tenant](#new-azure-tenant); the tenant used so far was for learning. Revision 4 makes the [automation and security work](#automation-and-security-proven-by-runs) something the operator runs and understands, driven from code, with a recorded run as the only proof. Revision 5 closes gaps found by checking the design against NCSC, CIS, SLSA and CAF guidance, and records where it [departs from them on purpose](#deliberate-departures). Revision 6 puts Azure architecture and identity first: a [hub-and-spoke network](#azure-network), [hybrid identity and Zero Trust](#identity-and-zero-trust), and a [design pack, threat model and control mapping](#architecture-evidence) for each step. The Talos rebuild moves from months 7–10 to 13–16, and the horizon grows from 24 to 28 months. Month 1 is December 2026.

## Operating rules

1. **Budget: £50/month all-in**, including host electricity. The Azure part is budgeted at £15 (see [Budget](#budget)).
2. **Persistent = light.** Anything under about £2/month idle that holds state stays up.
3. **Ephemeral = heavy.** Anything billed per compute hour is created by a pipeline and removed by a timer that runs in Azure.
4. **Never persistent:** AKS, EKS, Virtual WAN hubs, private endpoints, VPN Gateway, Azure Firewall, Bastion, NAT Gateway, Application Gateway, Defender plans, any GPU SKU.
5. **Nothing joins the platform without an exit.** A component needs a supported version, an owner outside this repo, and a row in [Exit paths](#exit-paths).
6. **Configuration lives in code.** A manual step needs a row in [What stays manual](#what-stays-manual) with a reason.
7. **Automation and controls count when they have run.** Code that has never run, or last ran long ago, is not evidence (see [Proof](#proof)).
8. **Add a component when something needs it**, not in advance. One operator has 6–8 hours a week.

## Verdicts per decision

| # | Area | Verdict | Target | Why |
|---|---|---|---|---|
| D-01 | IaC + state | **Keep, harden** | Azure Storage state with Entra authentication, shared keys disabled, one container per root. Modules tested with OpenTofu and Terraform; roots applied with OpenTofu, with no client-side state encryption. Blob versioning, and 30-day soft delete for blobs and containers. azurerm 5.x | No static backend credential. Client-side encryption would tie state to one tool and one key |
| D-02 | Homelab first | **Keep** | — | Cheapest place for persistent compute |
| D-03 | Ansible | **Keep, re-aim** | One repository of tested roles that builds and operates every machine that is not a Talos node: baseline, Ollama, automation runner, kubeadm lab, Windows domain controller. Scheduled drift checks and monthly patching | Two copies already drifted. A single hardening role would be too thin to count as Ansible experience |
| D-04 | VM provisioning | **Keep, harden** | Proxmox API token with a scoped role; no root password; TLS certificate verified against the Proxmox CA, replacing today's `insecure = true`; Talos image from Image Factory, other VMs from Packer | The root password is the largest homelab blast radius |
| D-05 | ApplicationSet | **Change** | Cluster-label selector plus a target list per workload | An ephemeral AKS must not receive the homelab stack |
| D-06 | Observability via GitOps | **Keep** | Persistence with D-14 | Correct pattern |
| D-07 | Plan-v4 narrative | **Superseded** by this document | — | — |
| D-08 | LLM gateway | **Fix, then replace** | Now: reject empty keys, give LiteLLM a master key (no database needed), remove the unused Redis, keep LiteLLM reachable only from the gateway. Months 19–21: the roadmap's Go gateway replaces FastAPI and applies per-key rate limits; spend is capped at the provider | LiteLLM's key check had a pre-login SQL injection in 2026 (CVE-2026-42208). It should not be the edge, and it does not justify running Postgres |
| D-09 | NetworkPolicy | **Change** | One Cilium cluster-wide default-deny for application namespaces, explicit allows next to each workload | Partial coverage gives false assurance |
| D-10 | Alertmanager | **Enable** | Critical alerts to one channel, plus a watchdog that reports to an external heartbeat service | A dead host cannot send its own alert |
| D-11 | Secrets | **Replace** Sealed Secrets | External Secrets Operator + Azure Key Vault, authenticated by workload identity federation. `deletionPolicy: Retain` | One store for homelab and AKS, no cloud credential in the cluster; running workloads survive an Azure outage. The AKS registration is the one exception, see [below](#ephemeral-aks-flow) |
| D-12 | Tunnel + Access | **Keep, simplify** | Terraform owns ingress; cloudflared runs with a token only; provider 5.x; Entra ID login with MFA; applied from the workstation, with a weekly read-only drift check | Two ingress definitions today, and MFA was dropped. Cloudflare has no OIDC login for CI, so a CI apply would need a stored token that can rewrite access rules |
| D-13 | Cluster | **Replace** k3s | Talos with Cilium, three control planes and two workers, defined in OpenTofu. Built beside k3s, then cut over. For kubeadm practice, Ansible builds and upgrades a throwaway kubeadm cluster | No OS to patch by hand, upgrades roll back automatically if a node fails to boot |
| D-14 | Storage | **Change** | Proxmox CSI for volumes, on the SSD pool only; Velero file-level backup to Azure Blob with our own repository password set before the first backup. No CSI snapshots | Longhorn replicas on one host add no resilience. CSI snapshots need `root@pam`, which would undo D-04 |
| D-15 | Images | **Change** | Digest pins and Renovate now. Build, sign and verify when the Go gateway exists: SLSA v1.2 Build Level 2 through GitHub artifact attestations, an SBOM with each image, and admission that checks the provenance. Level 3, by building in an isolated reusable workflow, is optional | Until then the only image built here is being retired |
| D-16 | CI auth to Azure | **Replace** | GitHub OIDC with two identities, listed in [CI identities](#ci-identities) | Removes `ARM_CLIENT_SECRET`. Plain Contributor cannot apply the policy module |
| D-17 | AKS | **Keep as ephemeral** | Azure CNI Overlay, workload identity, its own subnet, 4-hour TTL. First session in months 10–12, on its own; it joins Argo CD in months 17–18 | Kubenet retires on 31 March 2028. The first session does not need the Talos cluster, so it does not wait for it |
| D-18 | Argo CD | **Change** | Manages itself from a pinned chart; values, RBAC and Entra SSO in Git; one AppProject per domain; finalizer fixed (C-17); `argocd login --core` as break-glass | The control plane of GitOps is the one thing not in Git |
| D-19 | Landing zone | **Keep shape, fix** | Remove NSG `ignore_changes` and `allow_gateway_transit`; delete unused modules; add the budget and a Log Analytics cap; separate AKS subnet with its own NSG; route spoke traffic through a hub firewall that exists only during [network sessions](#azure-network) | The current workload NSG denies all outbound, so AKS nodes could not start there |

**Policy engine: none yet.** Pod Security Admission, ValidatingAdmissionPolicy and Cilium cover today's needs using parts the cluster already has. When image signatures need checking (months 19–21), add Kyverno with `ImageValidatingPolicy` only; the older `ClusterPolicy` type is deprecated. Rego stays in CI through Conftest.

**High availability, stated honestly.** Three control planes on one host allow rolling upgrades and quorum drills. They do not survive the host. Recovery from host loss is a rebuild, tested as below.

## Automation and security, proven by runs

**Verdict: before this revision, the design did not give enough real automation experience.** The tools were right, but most of the homelab was still operated by hand, and Talos left Ansible with one role. Today the VM template, k3s, kube-vip and Argo CD are all manual installs, there is no Molecule or Packer code, no pipeline reaches the homelab, and Terraform last applied from CI on 27 April 2026.

Talos stays. It removes the operating-system work from the platform cluster, so that work moves to places where it is worth doing: a fleet of ordinary Linux and Windows machines, and a kubeadm cluster that Ansible builds from nothing.

### What gets built and operated

| Area | Built | Operated repeatedly |
|---|---|---|
| **Ansible** | Five roles: Linux baseline, Ollama, automation runner, kubeadm node, Windows domain controller. Inventory generated from OpenTofu output. Linux roles tested with Molecule; the Windows role tested against the lab controller | Weekly `--check --diff` that reports drift. Monthly patching in batches, with a snapshot first, a health check after each host, and a stop on failure |
| **Packer** | Ubuntu template, using the same Ansible roles. Windows is built from the evaluation ISO with an unattended answer file; a Windows template is Stretch | Rebuilt monthly; machines are replaced from the new template, not patched forever |
| **OpenTofu** | Every VM, the Talos cluster, the Azure landing zone, Cloudflare | Plan on each pull request; weekly drift check |
| **CI/CD** | Public pipelines for tests, scans, plans and images. A private pipeline that changes the homelab | Every change to a machine goes through it after month 12 |
| **GitOps** | Argo CD managing itself and all workloads | Every deployment |
| **Recovery** | One command each for cluster rebuild, Velero restore, and kubeadm etcd restore | Timed drills, each following a deliberate failure |

**Working method: it does not matter who writes the code, only that the operator knows what it does.** AI may write any of it. For each piece the operator must be able to:

- **Explain** what it changes and why, in their own words, in the pull request or ADR.
- **Predict** the result before running it: what will change, and what must not.
- **Fix** it after a deliberate failure. The first 30 minutes of a drill are without AI help.

Code the operator cannot explain is simplified or removed, not merged. The kubeadm lab matters most here, because it exposes the control-plane join, certificates, etcd backup and upgrade steps that Talos hides.

### What stays manual

Everything not listed here is in code. A rebuild drill that needs an unlisted manual step has failed, and the step is then automated or added with a reason.

| Manual step | How often | Why it is not code |
|---|---|---|
| Create the Azure account, tenant and first subscription | Once | Needs identity and payment checks. The subscription API needs a billing account that does not exist yet |
| Create administrator and emergency accounts, and enrol MFA | Once | The people who approve everything else must not depend on the pipeline |
| Create the GitHub and Cloudflare accounts and the first token for each | Once, then on rotation | Something has to authenticate the first run |
| Boot the Proxmox installer | Per host | Needs hands on the hardware. The rest is code: an unattended answer file, then an Ansible role for repositories, storage, users and the scoped token |
| Type third-party secret values into Key Vault | On rotation | Values must never be in Git. The vault, access rules and sync are code |
| Store the offline copy of recovery keys | On change | It exists for when the automation is lost |
| Read a plan, then approve or dispatch it | Every change | Deliberate control, not missing automation |
| pfSense base install and interface assignment | Once | Losing the gateway loses the way to fix it. Firewall rules, aliases and DNS move to Ansible with `pfsensible.core` in step 6 |

These run **from the workstation, but from code**, because each needs a credential that is too powerful to leave on a runner:

| Root or role | Credential kept off CI | Check that does run in the pipeline |
|---|---|---|
| Azure bootstrap | Can grant roles | Weekly plan with a read-only identity |
| Entra tenant: Conditional Access, PIM, groups | Can lock everyone out or grant any role | Weekly plan with a read-only identity |
| Cloudflare | Can rewrite access rules | Weekly plan with a read-only token |
| GitHub settings: rulesets, environments, secret scanning, push protection, SHA pinning | Can turn off the protections | Weekly plan with a read-only token |
| Proxmox host role | Root on the hypervisor | None; `--check` before each upgrade window |

### How pipelines reach the homelab

GitHub warns against self-hosted runners on public repositories, because a pull request from a fork could run code on them. So:

- A small **private** repository, `bls-ops`, holds the real inventory and the workflows that touch the homelab. All roles, modules and playbooks stay in this public repository.
- Its runner is a small VM on Proxmox that connects out to GitHub. It checks out this repository's protected `main` at a fixed commit and never runs pull-request code.
- Checks run on a schedule. **Changes start only by manual dispatch**, after reading the last check, because GitHub offers required reviewers on private repositories only on the Enterprise plan.
- The runner holds a scoped Proxmox token and an SSH key for the managed VMs. It has no Proxmox root access, and its Cloudflare and GitHub tokens are read-only.
- **It is one of the most sensitive machines here**, because the Proxmox state it reads also holds the Talos cluster secrets. It accepts no inbound connections except from the workstation, and is rebuilt from template every month.
- The runner cannot rebuild itself. Its role is applied from the workstation, and that is part of the recovery drill.

Self-hosted runner minutes are free today. GitHub announced a charge in December 2025 and then postponed it, so this is a review trigger.

### Proof

Each row needs a run, not a document. A project may be marked "Done" in `README.md` only when its rows have a passing run from the last 90 days, or from the last scheduled repeat if that is less often.

**Automation**

| Claim | The run that proves it | By month | Repeats |
|---|---|---|---|
| Roles are idempotent | Molecule in public CI: second converge reports `changed=0` | 2 | Every pull request |
| A machine is replaceable | Destroy the Ollama VM; the pipeline rebuilds it from template to first answered prompt, timed | 3 | Quarterly |
| Windows is automated | Empty VM to domain controller with synthetic users, over WinRM and Kerberos | 9 | When the evaluation licence expires |
| Patching is safe | Batch run across the fleet with one host made to fail, showing that the run stops | 12 | Monthly |
| Drift is caught | Change a setting by hand; the next check reports it; the pipeline corrects it | 6 (Azure), 12 (VMs) | Weekly |
| Azure is built by CI | Merge, approval, apply and a clean follow-up plan, signed in through OIDC | 6 | Every change |
| Kubernetes is automated without Talos | Three empty VMs to a kubeadm cluster, then a minor upgrade and an etcd restore, all by playbook | 16 | On demand |
| Managed Kubernetes is operated, not only created | An AKS node pool is upgraded under load with no failed requests, then the timer deletes the cluster | 12 | Each AKS session |
| A second cloud is reachable without keys | GitHub OIDC to AWS, one EKS cluster running the same chart, deleted in the same run, and an empty leak check the next morning | 21 | Once |
| Slow failure is noticed | Inject errors into one service: the burn-rate alert fires and the notification arrives | 9 | Quarterly |
| The platform is rebuildable | Empty Proxmox pool to healthy workloads with restored data, timed, with only the listed manual steps | 16 | Yearly |
| Delivery is automated | Commit to signed image to rollout, and an automatic rollback of a bad release | 21 | Every release |

**Security.** Each control is attacked on purpose, in this lab only. A control that has never refused anything is unproven.

| Control | The run that proves it | By month | Repeats |
|---|---|---|---|
| Secrets stay out of Git | Push a fake credential: push protection refuses it, and CI fails if it gets through | 1 | Quarterly |
| `main` is protected | Try a direct push and a merge with a failing check: both refused | 1 | Quarterly |
| Gateway authentication | Unit tests for blank, wrong and malformed keys, then the same requests against the live endpoint | 1 | Every pull request; monthly live |
| Hosts are hardened | OpenSCAP scan of the template before and after the role; the build fails below the agreed score | 3 | Every template build |
| AD weaknesses are found and fixed | Plant a known misconfiguration in the lab domain, find it with a scanner, fix it with Ansible, scan again | 9 | When the lab is rebuilt |
| Azure traffic goes where the design says | From a VM in the spoke: an allowed name works, an unlisted one is refused and logged, and storage answers only on its private address. With the firewall deleted, nothing gets out | 6 | Each network session |
| Administrators need phishing-resistant sign-in | An admin sign-in with a weaker method is refused; the change was tested in report-only mode first | 9 | Quarterly |
| Privilege is temporary | A role is activated through PIM, used, and gone after it expires | 9 | Quarterly |
| Emergency access works | With every policy on, an emergency account signs in and an alert arrives | 9 | Quarterly |
| Identity survives losing the site | Shut the domain controller down: a synced user can still sign in to the cloud | 9 | When the lab is rebuilt |
| Lost state is recoverable | Overwrite, then delete, a scratch state file; restore both; the next plan is clean | 6 | Yearly |
| A lost workstation is survivable | From another device, revoke every credential it held and sign in again with the spare key, timed | 3 | Yearly |
| CI identities are least-privilege | The plan identity tries to write a resource, read a vault and grant a role: all refused | 6 | Monthly |
| Credentials can be rotated | Rotate the gateway key in Key Vault: the new key works, the old one is refused, timed | 16 | Quarterly |
| The network denies by default | A probe pod in each application namespace tries DNS, the internet, LiteLLM and the node metadata address; only allowed paths work | 16 | Nightly |
| Kubernetes meets the CIS Benchmark | `kube-bench` on the kubeadm lab and on Talos. Every failure is fixed or listed with a reason; Talos documents its own false positives | 16 | Each Kubernetes minor |
| Pods cannot run with extra privilege | Deploy a root pod and a privileged pod to an application namespace: both refused | 16 | Quarterly |
| Backups survive a compromise | The cluster's own identity deletes a backup; it is recovered from soft delete | 16 | Yearly |
| Only our images run | Deploy an unsigned image and one signed by the wrong identity: both refused | 21 | Monthly |
| Attacks are noticed | Open a shell in a pod and create an admin role binding: audit alerts arrive within five minutes | 24 | Quarterly |
| Vulnerabilities are closed | Time from a critical finding to the fixed version running, target seven days | 3 onwards | Every critical finding |

**Run records.** Each run writes a short record: commit, start and end time, result and change counts. The operator adds three lines: what they predicted, what differed, and why. A failed drill is recorded too, with its cause. Records contain no hostnames, addresses or IDs, and go in `docs/runs/`, so readers can see dated proof although the homelab pipeline is private. Open weaknesses and raw scan output never go there; they stay in `bls-ops` until fixed.

### Cost in time and money

| Item | Hours (est.) |
|---|---|
| Private repository, runner and run records | 8 |
| Extra Ansible roles, patching and drift playbooks | 8 |
| kubeadm by Ansible, beyond the CKA practice already planned | 6 |
| GitHub, Proxmox and pfSense settings into code | 8 |
| Security runs not already in the roadmap | 10 |
| Workstation, `kube-bench` and state recovery runs (revision 5) | 6 |
| **Added** | **46** |
| To Stretch: the AWS sign-in leg and AWS emulator in Layer 2, since this design used no AWS. Revision 6 brings back a smaller session | −12 |
| To Stretch: the gVisor runtime in Layer 5B. The blocked-egress drill stays | −6 |
| To Stretch: the operator's autonomy levels in Layer 6. The basic operator and its tests stay | −22 |

These are estimates up to revision 5. The added hours exceed the moved ones by about six, so the roadmap total stays at roughly 650 hours and the 6–8 hours a week holds. The labs fit on the host if they run one at a time, as below.

**Revision 6** changes the total from about 656 to 723 hours over 28 months. At the same pace, 28 months give about 758 usable hours, so about 35 stay free for a slip or a failed exam.

| Change | Hours (est.) |
|---|---|
| Azure network sessions | +15 |
| Hybrid identity and Zero Trust | +20 |
| Design packs, threat models and control mapping | +26 |
| One EKS session with OIDC | +15 |
| One Azure DevOps pipeline | +6 |
| Keeping k3s supported until it is retired | +6 |
| Study for four Microsoft exams, planned in the roadmap | +110 |
| To Stretch: the operator and Chaos Mesh | −40 |
| To Stretch: the directory drift exporter in Go; a scheduled Python report replaces it | −25 |
| To Stretch: pull-request preview environments | −20 |
| To Stretch: adaptive overload control in the gateway. Timeouts, retries and rate limits stay | −15 |
| To Stretch: mutation testing | −10 |
| To Stretch: the Terraform Associate exam | −10 |
| To Stretch: the Windows Packer template and Infracost | −11 |

### Host capacity

`02-k3s-platform/README.md` records the host as a 6-core Xeon with 128 GB of memory. That has not been checked on the machine. The operator confirms that virtual machines run on SSD and cold storage is on HDD. **Memory is enough; processor time is the limit.** The sizes below are planning figures.

| Virtual machines | Memory | vCPU |
|---|---|---|
| Talos: three control planes (4 GB), two workers (16 GB) | 44 GB | 10 |
| Ollama, one 7B model loaded at a time | 16 GB | 3 |
| Automation runner | 2 GB | 2 |
| Proxmox itself | 12 GB | — |
| **Always on** | **74 GB** | **15** |
| kubeadm lab, three nodes | 12 GB | 6 |
| AD lab, controller and one member that runs the Entra sync agent | 8 GB | 4 |
| **Everything at once** | **94 GB** | **25** |
| k3s, only during the cut-over | 44 GB | 10 |

The management VM and pfSense are not counted, because their sizes are not recorded; add them.

Fifteen vCPUs on six cores is fine while most are idle. It is not fine when several are busy: Ollama uses every core it is given, and etcd loses its leader when it has to wait for a core or a disk. So:

- Ollama is capped at three cores and given a low CPU weight; control planes get a high one. Both are set in OpenTofu.
- Run one lab at a time, with no template build or model benchmark beside it. Timed drills run with Ollama idle.
- During the cut-over, keep both labs off and start the Talos workers at 8 GB. Old and new clusters together then need about 102 GB. Raise the workers to 16 GB once k3s is gone.
- Load tests run from the workstation, so that the test does not compete with what it measures.
- etcd needs low write latency. SSD is the right place for it, but consumer drives can still be slow to flush. Measure with `fio` before the cut-over: the 99th percentile of `fdatasync` should stay under 10 ms while the other VMs are running.

**Where data goes.** OpenTofu names the storage pool for every disk, so nothing lands on HDD by default.

| Pool | Holds | Does not hold |
|---|---|---|
| SSD | Every VM disk, including etcd; every Kubernetes volume, through one Proxmox CSI storage class; Ollama models in use | Backups, installer images |
| HDD | Proxmox backups of the VMs that cannot be rebuilt from Git, such as pfSense; installer images; unused models | Any Kubernetes volume, including Prometheus, whose small random writes suit HDD badly |

- The HDD is in the same host, so it is a quick restore copy, not disaster recovery. Velero and etcd backups still go to Azure Blob.
- Talos VMs are not backed up to HDD. They are rebuilt from code, and an image of a control plane would hold every cluster Secret.
- Proxmox backups are encrypted or kept on an encrypted disk, run at night, and have a bandwidth limit, because reading a VM disk competes with etcd on the SSD.

**Before step 6:** record the real core, thread and memory figures, the free space on each pool, and a week of CPU use. If the always-on load averages above half the cores, drop to one Talos worker before adding hardware.

## Security boundaries

- **Hypervisor:** Ollama moves off the Proxmox host into its own VM. Only LiteLLM may reach it.
- **Identity root of trust:** the homelab OIDC issuer files live in a dedicated storage account. Anyone who can write them can mint Azure identities, so only the bootstrap identity can.
- **Trust resource group:** Terraform state, the platform Key Vault, the issuer account and the backup account sit in their own resource group, which only the bootstrap identity manages. A Contributor on the landing zone could otherwise re-enable shared keys and read them.
- **Backups:** etcd snapshots contain every cluster Secret, so they are encrypted before upload. The backup account keeps deleted blobs for 14 days, so a compromised cluster cannot erase its own backups at once.
- **Terraform state:** old versions hold the same secrets as the current one, so they are deleted after 30 days and access to them is no wider.
- **Pod privileges:** application namespaces enforce the `restricted` Pod Security level. Talos enforces only `baseline` by default. Namespaces that need more, such as those for the Proxmox CSI node plugin, node-exporter, the Velero node agent and `kube-bench`, are labelled `privileged` in Git with a reason, and run nothing else. The FastAPI gateway image runs as root today, so it needs a non-root user before the cut-over.
- **Repository:** `main` requires a pull request and passing checks, because Argo CD applies it automatically.

### Operator workstation

**This is the most powerful machine in the design.** It can grant Azure roles, rewrite Cloudflare access rules, switch off GitHub protections and act as root on Proxmox. Earlier revisions moved those credentials off CI without saying how the workstation is protected.

- **Separate account.** Privileged work uses its own operating-system account and browser profile. Email, browsing, development and **AI coding tools** run in the everyday account, which cannot read the privileged one.
- **Sign-in.** Three hardware security keys for Entra, GitHub, Cloudflare and Proxmox: one for daily use, and two kept in separate places. Each of those holds one emergency account and a spare sign-in for the daily account, so losing any one key locks nobody out. They are a one-off cost outside the monthly ceiling.
- **Azure.** Interactive sign-in only, with no stored service principal.
- **Tokens.** Cloudflare and GitHub administration tokens expire within 90 days, live in a password manager, and are passed to a run as environment variables. They never go in `terraform.tfvars` or a shell profile.
- **Machine.** Full-disk encryption, automatic updates, and a screen lock.

### CI identities

| Identity | Trigger | Rights |
|---|---|---|
| Plan | `pull_request` | Reader on the landing-zone and AKS resource groups; read on their state containers only, so plans run without a state lock. No access to the Cloudflare or Proxmox state |
| Apply | `main`, through a protected environment | Contributor and Resource Policy Contributor on the landing-zone resource group; Contributor on the AKS and network-session resource groups; write on those two state containers and on a small vault used only for AKS registration |
| Homelab | `main` of the private `bls-ops` repository | Read and write on the Proxmox state container; read on the Cloudflare, GitHub and bootstrap state, and Reader on the subscription, for drift checks |
| Azure DevOps plan | One pipeline, signed in by workload identity federation | The same read-only rights as Plan. It never applies |
| Teardown | Azure Automation timer | Contributor on the AKS and network-session resource groups; a custom role on the landing-zone group that deletes only firewalls and public addresses; delete on the registration vault |
| Bootstrap | Operator, by hand | Creates resource groups, role assignments, the state account and the issuer account. Nothing in CI can grant roles |

### New Azure tenant

The platform is built in a new Entra tenant with a new subscription. The learning subscription is **not** transferred: a transfer permanently deletes every role assignment and breaks managed identities, and nothing in it is worth that. The landing zone is recreated from code. The state files for Proxmox and Cloudflare **do** move, because they describe things that keep running.

**Before the first pipeline run**, in this order. Steps 1 to 3 are manual and happen once. Steps 4 and 5 are code, run from the operator's workstation because no pipeline can sign in yet.

1. **Tenant.** Creating a second workforce tenant from an existing one needs a paid licence there. Without one, sign up for a new Azure account, which creates a tenant and a subscription together. Choose the country carefully; it cannot be changed later.
2. **Administrators.** A named cloud-only admin with MFA for daily work, and two emergency accounts whose credentials are kept offline. Leave security defaults on until step 4 replaces them with Conditional Access; they are free and require MFA for administrators.
3. **Subscription.** One pay-as-you-go subscription. Check the vCPU quota for the AKS node size in UK South, since a new subscription can start low.
4. **Bootstrap root.** Run first with local state. It creates the £15 budget and alerts, resource provider registrations (azurerm 5.x no longer does this by default), resource groups, the state account (shared keys disabled), the CI identities with their GitHub federated credentials, and all role assignments. The landing-zone root then reads its resource group instead of creating it. Afterwards, migrate its state into the new account and delete the local copy.
5. **GitHub root.** Sets rulesets, environments and secret scanning, and writes the tenant, subscription, client and state-account values as secrets. They are not credentials, but secrets are masked in this repository's public logs.

**Keeping the new identifiers private.** The old ones leaked through commits, and masking alone would not stop a repeat:

- Real values live only in GitHub secrets and git-ignored `*.tfbackend` and `terraform.tfvars` files. A pre-commit check rejects GUIDs outside an allow-list of built-in role and policy IDs.
- `terraform-plan.yml` uploads the binary plan as an artifact and prints the full plan. In a public repository any signed-in GitHub user can download that artifact, and masking does not apply inside it. Before the new tenant is connected, the plan file moves to the state account and the log shows only the change summary.

**The learning tenant.** Removing things there cannot be undone, so the operator runs each step after reading a destroy plan:

1. Delete the CI service principal's client secret, then the service principal, then the `ARM_*` secrets in GitHub. This comes first because it is the only live Azure credential this repository uses, and only CI uses it.
2. Run `terraform plan -destroy` for the landing zone from the workstation, read it, then destroy.
3. Copy the Proxmox and Cloudflare state to the new state account with `terraform init -migrate-state`. Confirm that a plan against the new account shows no unexpected changes.
4. Only then delete the old state account.
5. Keep the tenant if it is still useful for learning. Otherwise cancel the subscription, and delete the tenant once the subscription is gone.

Sealed Secrets and the running workloads do not depend on the old tenant.

### Azure network

**Verdict: hub-and-spoke, not Virtual WAN.** Two networks in one region do not need a managed transit hub. Hub-and-spoke costs nothing while idle, and the as-built address plan already reserves the firewall and gateway subnets. The Basic firewall also needs an `AzureFirewallManagementSubnet`, which must be added. Virtual WAN earns its price with many sites or regions; the ADR compares the two with real figures, and one Virtual WAN session is Stretch.

| Always on | Only during a session |
|---|---|
| Hub and spoke networks, peering, network security groups | Azure Firewall Basic in the hub, with its policy in code |
| Route table that sends all spoke traffic to the firewall's address | A private endpoint for a session storage account, with its private DNS zone |
| | One small test VM in the spoke, with no public address |

- **It fails closed.** When the firewall is deleted, the route still points at it, so the spoke has no way out.
- **AKS does not use this route.** Its subnet keeps its own outbound path, so AKS sessions do not need the firewall.
- **The same timer that removes AKS cleans up**, using the `expires-at` tag. The endpoint, storage account and VM sit in a session resource group that is deleted whole. The firewall cannot: Azure needs it in the same resource group as the hub network. For that, the teardown identity gets a custom role that can delete only firewalls and public addresses there. Prove both paths, with a cheap public address, before the first firewall.
- **Session resources have their own OpenTofu root**, so removing them does not show up as drift in the landing zone. After each creation the pipeline checks that the route still matches the firewall's address.
- **At most four sessions of four hours.** The firewall is charged by the hour from the moment it exists. Read the current price first, and shorten the session if it would cost more than £10.
- The platform Key Vault keeps its public endpoint, limited by firewall rules, because the homelab has no private path into Azure. A site-to-site VPN from pfSense is Stretch.

### Identity and Zero Trust

Everything here is in the new tenant, against the lab domain with synthetic users. The Entra root runs from the workstation, because it can lock everyone out.

| Part | Design |
|---|---|
| **Hybrid identity** | Entra Cloud Sync from the lab domain, one organisational unit only, with password hash sync, so cloud sign-in works when the lab is off |
| **Administrators** | Cloud-only, never synced. A compromised domain controller must not lead to the tenant |
| **Conditional Access** | Phishing-resistant sign-in for administrators, MFA for everyone, legacy protocols blocked. In Terraform |
| **Privilege** | PIM: roles are eligible, not permanent, and activation is time-limited |
| **Emergency access** | Two accounts with permanent rights and their own hardware keys, excluded from policies that could block them, with an alert on every use |
| **Workloads** | Federated identities only, as in [CI identities](#ci-identities) |

**Order matters, because a mistake here locks the operator out:** prove both emergency accounts can sign in; create the policies in report-only mode; read the results; turn off security defaults and enforce the policies in one sitting; test an emergency account again.

**Licences.** Conditional Access needs Entra ID P1 and PIM needs P2, for every account they cover. P2 is listed at £7.70 a user each month on an annual commitment.

- Run the multi-user drills inside one free P2 trial. Write and review the code before starting it, and check the trial's length on the day.
- Then keep **one** P2 licence, for the daily admin account, and narrow the policies to that account. Without a licence, PIM removes eligible role assignments, and Conditional Access policies stay in force but cannot be edited.
- **If the licence is not kept,** give the admin account back a permanent role before the trial ends, then delete the policies and turn security defaults back on.

**Known limits.** The sync agent needs Windows Server with the desktop, not Server Core. An agent that stays off for about ten days is removed from the portal, so its installation is a playbook and the lab runs weekly in months 7–9. Whoever controls the agent's server can change synced users, so it is treated like a domain controller. Sentinel and paid Defender plans stay out; they are design topics here, not running services.

### Ephemeral AKS flow

The first sessions, in months 10–12, use steps 1 and 4 below and the cluster creation in step 2: one cluster built by the pipeline, a workload that reads a secret through workload identity, and a node pool upgrade under load. The Argo CD registration in steps 2 and 3 needs External Secrets, so it follows the Talos cluster.


1. Bootstrap creates a permanent, empty AKS resource group and a cluster identity that already holds its subnet role. The group must persist: deleting it would delete its role assignments, which CI cannot recreate.
2. The workflow creates the cluster with an `expires-at` tag and writes its Argo CD entry to the registration vault, never the platform vault. If the last session's entry is still soft-deleted, the workflow recovers it first.
3. External Secrets creates the labelled cluster secret with `deletionPolicy: Delete`, so the registration disappears with the vault entry. The AKS ApplicationSet sets `preserveResourcesOnDeletion`, otherwise its Applications would hang trying to clean up a cluster that no longer exists.
4. An Azure Automation runbook runs every three hours, starts deletion of expired clusters without waiting for it, and removes the vault entry. A failed run raises an alert. A cluster therefore lives for about seven hours at most. That is about 240 runs a month, inside the 500 free minutes if each stays under two minutes.

Teardown does not rely on GitHub schedules: GitHub turns those off in public repositories after 60 days without activity.

### AWS session

One session proves that the pipeline and charts are not tied to Azure. GitHub signs in through OIDC to a role limited to this repository's `main` environment. The pipeline creates a small EKS cluster, deploys the same chart, and deletes everything in a final step that always runs. The Azure timer cannot see AWS, so an AWS budget alert and a check from the homelab runner the next morning look for anything left. There is no persistent AWS resource apart from the role.

### Azure DevOps pipeline

One pipeline runs the landing-zone plan with the read-only identity. GitHub remains the only place that applies, so two systems can never race for the same state. It shows the same delivery pattern in a second tool; it is not a second route to production.

## Architecture evidence

Each step ends with a **design pack** in `docs/design-packs/`, written for a reader who has not seen the platform. The [template](design-packs/000-template.md) has the high-level and low-level design, non-functional requirements with numbers, cost, recovery, and what was rejected. The non-functional requirements are the ones the proof runs measure, so a pack cannot claim what has not been tested.

- **Threat model.** Every new ADR has a short STRIDE section. If the decision moves no trust boundary, one line saying so is enough.
- **Control mapping.** One table, `docs/controls.md`, maps each ADR to NIST CSF 2.0, ISO/IEC 27001:2022 Annex A and the NCSC Cyber Assessment Framework. Each row is marked designed, built or proven, and proven needs a link to a run record. This is a mapping, not a claim of compliance.
- **Existing ADRs are not rewritten.** They get a threat model when they are next superseded.
- **What stays private.** Open weaknesses found by a threat model go to `bls-ops` until they are fixed, as with scan output.

## Deliberate departures

| Guidance | What this design does instead | Revisit when |
|---|---|---|
| SLSA Source Level 4: two people review every change | One operator, so nobody else can approve. Required checks, a pull request and a run the operator can explain take its place. This does not stop a compromised operator account | A second maintainer joins |
| CAF: a management-group hierarchy carrying policy | One subscription. Policy is assigned to the landing-zone resource group, which is as far as the CI identity can reach | A second subscription is added |
| Landing zone: a permanent central firewall and private endpoints | Both exist only during sessions, to stay inside the budget. The rest of the time the spoke has no way out | Something permanent runs in the spoke |

## Lifecycle

### Support windows

Checked 21 December 2026. Versions show where things stand, not what to install in 2028.

| Component | In the repo | Current | Window that matters | Action |
|---|---|---|---|---|
| Proxmox VE | Not recorded in code; the operator confirms 9 | 9.3 | 9 is supported for about three years from Aug 2025, which ends before month 28 | Apply updates to reach the current 9.x. Plan 9 to 10 around mid-2028 |
| Kubernetes | Unpinned k3s | 1.38 | About 14 months per minor | Pin k3s now and upgrade it once or twice before month 16, or it falls out of support. Then two to three minors a year |
| Talos | — | 1.14 | Community support ends when the next minor ships, about every four months | Step through each minor; do not skip |
| Cilium | — | 1.20 | Tested on Kubernetes 1.33–1.36 today | Usually sets the Kubernetes ceiling |
| Argo CD | Unpinned | 3.6 | Latest three minors, one every three months. 4.0 planned Nov 2027, before the Talos cluster is built | Read the 4.0 notes, then start the new cluster on 4.x if the charts used here support it |
| External Secrets | — | 3.0 | Only the latest minor is supported | Highest-churn component; upgrade every window |
| AKS | kubenet | — | 12 months per version | Pick a supported version per session |
| azurerm | 3.x | 5.16 | Two majors behind; the 6.0 guide is already published | Go straight to 5.x. It drops the `metric` block this repo uses and stops registering resource providers by default |
| Cloudflare provider | 4.52 | 5.30 | One major behind | Move with D-12; expect resource renames |
| bpg/proxmox | 0.66.3 | 0.127 | Pre-1.0, so minors can break. 0.66.3 is older than Proxmox 9; the current provider targets 9 | **Use the current version for every new machine, from step 2.** Leave the k3s root on 0.66.3 and do not apply it; it is deleted with k3s. If it has to change first, upgrade the provider and read the plan before applying |

### Compatibility rule

Run the **newest Kubernetes minor that Talos, Cilium and Argo CD all list as tested**. Today that is 1.36, although 1.38 is out. CKA practice uses whatever version the exam uses, on throwaway VMs, so the exam never forces a platform upgrade.

### Upgrade routine

- **Weekly, automatic:** Renovate opens patch and digest updates. They merge after CI passes and a seven-day wait. Security fixes skip the wait. Cilium, Argo CD and External Secrets always need a manual merge, because a bad patch there can cut off the way back.
- **Quarterly, about four hours:** one window for minors, in this order: back up and check the backup, Talos, Cilium, Kubernetes, Argo CD, External Secrets, providers. Stop at the first failure.
- **Yearly:** Proxmox, provider majors, and a full restore onto new VMs.

The windows start after the cut-over, so there are four by month 28, costing about 16 hours. They come out of the 45-hour buffer.

### Recovery targets

| Event | Target | Proof |
|---|---|---|
| One node lost | No outage for the API | Quarterly window |
| Cluster lost | Rebuilt from Git and backups within 4 hours; at most 24 hours of data lost | Timed drill at cut-over, then yearly |
| Host lost | Same steps on replacement hardware | Same drill, using only off-host copies |
| Azure unavailable | Running workloads continue on synced secrets | Block Azure egress for an hour |

These are targets until the first drill records real numbers. The Talos secrets bundle and service-account signing key are kept in Key Vault **and** offline. Without them a rebuilt cluster cannot use the existing identity federation, and with only the Key Vault copy a rebuild would depend on Azure access.

## Exit paths

| Component | Main risk | Exit | Cost to leave |
|---|---|---|---|
| Talos | Single vendor, short support window | Any conformant distribution; workloads are plain manifests in Git | High: a cluster rebuild |
| Cilium | Cluster-wide policies are Cilium-specific | Per-workload allows use standard NetworkPolicy; only the default-deny needs rewriting | Low |
| Proxmox CSI | One maintainer writes most of it | Restore with Velero file-level backups onto another storage class | Low while few volumes exist |
| External Secrets | CNCF sandbox project that paused releases in 2025; active again now | Secrets stay in the cluster; switch to the Secrets Store CSI driver on the same Key Vault | Low |
| Key Vault, Blob | Azure lock-in | Another External Secrets provider; any S3 store for Velero | Medium |
| Entra ID P2 | Annual commitment, and PIM stops without it | Give the admin account a permanent role, delete the Conditional Access policies, turn security defaults on | Low |
| Cloudflare | Tunnel and Access are proprietary | VPN through pfSense for the operator; the public demo goes offline | Low |
| LiteLLM | Frequent security fixes | Clients use the OpenAI format; the Go gateway can call Ollama directly | Low |
| OpenTofu | Diverges from Terraform | Modules pass both tools; state is not client-side encrypted. Test before switching | Low |
| GitHub | Actions, OIDC trust and registry | Mirror the repo; images are referenced by digest | Medium |

## Review triggers

Revisit a verdict when its trigger fires, not on a fixed cycle.

| Trigger | Revisit |
|---|---|
| Two quarterly windows missed in a row | D-13: Talos needs regular upgrades. Consider a distribution with longer support |
| Proxmox CSI has no release for six months | D-14 |
| Only one LLM provider in use at month 21 | Remove LiteLLM |
| Two monthly patch runs missed in a row | The fleet: fewer machines, or a simpler routine |
| GitHub starts charging for self-hosted runners | The private pipeline; a scheduled pull from `main` on the runner VM is the fallback |
| A second physical host arrives | D-13 and D-14: real high availability becomes possible |
| Something permanent needs to run in the spoke | The Azure network: a firewall or NAT that stays on, and its cost |
| The Entra P2 licence comes up for renewal | Keep it, or return to security defaults |
| Month 12 (November 2027) | Whole document, before the Talos build starts: Argo CD 4.0, azurerm 6.0, component versions and actual costs |
| Month 24 (November 2028) | Proxmox 9 to 10, actual costs, and what the next horizon should be |

## Budget

Estimates, not measurements. Electricity assumes 80–120 W at 25p/kWh; measure it and replace this line.

| Item | Mode | £/month (est.) |
|---|---|---|
| Proxmox host electricity, 24/7 | Persistent | 15–22 |
| Azure Storage + Key Vault | Persistent | 1–2 |
| Log Analytics, 0.1 GB/day cap (inside the 5 GB free allowance) | Persistent | 0 |
| Domain | Persistent | 1 |
| AKS sessions, about 10 × 4 h | Ephemeral | 2–4 |
| Entra ID P2, one user, from month 9 | Persistent | 8 |
| Cloud LLM, capped at the provider | Usage | up to 5 |
| **Total** | | **about 27–42** |
| Azure network session, months 4–6, at most £10 each | Ephemeral | up to 10 in a session month |

- **The Azure budget is £15**, alerting at 50%, 80% and 100%. A £40 alert would fire only after total spend had passed £50.
- **Session months can pass £15 in Azure.** Run no more than one network session a month, and none in the same month as a long AKS series.
- **A budget is an alarm, not a cap.** Azure does not stop resources, and cost data can arrive a day or more late. The runbook is the real control.

## Build order

The work follows the phases of the 28-month roadmap. **Azure architecture and identity come first; the Talos rebuild follows in the second year.** Nothing in the first year needs the new cluster, and the cluster is still rebuilt before anything stateful is added.

| Step | When | Scope | Closes |
|---|---|---|---|
| 1. Close the holes | Now | Empty keys rejected; LiteLLM master key; images refreshed and pinned; Redis removed; Terraform CI backend settings; old CI credential revoked and the old landing zone destroyed; `main` protected; MFA restored; Actions pinned by SHA; k3s pinned; Proxmox updated to the current 9.x | C-01, C-03 (part), C-07, C-31 to C-35 |
| 2. Hosts | Months 1–3 | [New tenant and bootstrap](#new-azure-tenant); Proxmox and Cloudflare state moved, old state account deleted; workstation protection, before the new tenant's first administrator signs in; Ansible roles with Molecule; Ubuntu template; private pipeline and runner; Proxmox host role, a scoped token using Proxmox 9 permission names, and verified TLS; Ollama in its own VM; docs fixes from #29 | C-05, C-09 to C-11, C-15, C-22, C-23, C-29, C-36 |
| 3. Azure network | Months 4–6 | Trust resource group; private plan output; OIDC; providers to 5.x; budget; Key Vault; landing-zone fixes; hub firewall and private endpoint sessions with the timer | C-02, C-16, C-18, C-26, C-27, C-30 |
| 4. Identity | Months 7–9 | Lab domain by Ansible; Cloud Sync; Conditional Access; PIM; emergency access; one SLO with a burn-rate alert on the existing Prometheus | — |
| 5. Managed Kubernetes | Months 10–12 | First AKS sessions; Azure DevOps plan pipeline; patching, drift checks and GitHub settings in code; whole-document review | — |
| 6. Cluster | Months 13–16 | Talos + Cilium; self-managed Argo CD; homelab OIDC issuer; External Secrets; Proxmox CSI; Velero; `restricted` pod security; CIS Benchmark run; watchdog alert; kubeadm lab by Ansible; pfSense rules in code; security probes; timed restore; retire k3s | C-08, C-12 to C-14, C-17, C-24, C-25, C-28 |
| 7. Cloud clusters | Months 17–18 | AKS joins Argo CD through the full ephemeral flow; blocked-egress drill | — |
| 8. Gateway and AWS | Months 19–21 | Go gateway replaces FastAPI; build, SBOM, sign, verify provenance; one EKS session | C-03, C-04, C-06, C-20, C-21 |
| 9. Observability | Months 22–24 | Collector, Loki, Tempo, more SLOs, reusing #31 | — |
| 10. Stateful, then buffer | Months 25–28 | CloudNativePG failover, archiving to Azure Blob; slippage; upgrade windows | — |

- **The new tenant comes at the start of step 2,** because the Proxmox and Cloudflare state needs a home before the old state account can go.
- **k3s now stays until month 16, six months longer than before.** It holds no persistent data and step 1 closes the exposed holes, but its version must be pinned and kept in support until then. Sealed Secrets, the FastAPI gateway and the current Argo CD install stay with it.
- **Automation glue is written in Python**, such as drift reports, leak checks and small Ansible modules. Go is kept for the gateway.

## Open pull requests

| PR | Verdict | Action |
|---|---|---|
| [#29](https://github.com/CalmAfterReboot/BLS-platform/pull/29) reference gateway | **Close** | Carry its documentation corrections into step 2 |
| [#31](https://github.com/CalmAfterReboot/BLS-platform/pull/31) OTel, Loki, Tempo | **Close, reuse in step 9** | Its versions would be stale by then; keep the structure |
| [#32](https://github.com/CalmAfterReboot/BLS-platform/pull/32) digests + Gatekeeper | **Split** | Take digest pinning and Renovate. Refresh the LiteLLM digest first: it was resolved on 28 May 2026, before later security fixes. Drop Gatekeeper |

## Where this differs from the roadmap

Revision 3 of the roadmap uses the same phases, hours and Stretch list as this document. Its older code samples still differ in these ways, and this document wins:

- State stays in Azure Storage instead of Cloudflare R2, and is not encrypted client-side. R2 needs a stored token; Azure does not.
- CloudNativePG archives to Azure Blob instead of R2, so there is one object store to secure.
- The monthly ceiling is £50 all-in, not £10–15 for cloud.
- Work happens in this repository, not in a new `platform-bridge` repository.
- A gate passes on a recorded run the operator can explain, predict and fix, whoever wrote the code.

## Accepted: identifiers in Git history

Git history still holds the learning tenant's identifiers (see C-19). The operator accepted this on 21 December 2026, because the platform moves to a new tenant. History is not rewritten. The old CI credential is revoked in step 1, so the identifiers lead to nothing in use here.

## Sources

- Security frameworks: [Talos and the CIS Benchmark](https://docs.siderolabs.com/talos/v1.14/security/talos-default-hardening-and-cis-compliance), [GitHub artifact attestations and SLSA levels](https://docs.github.com/en/actions/concepts/security/artifact-attestations), [SLSA source requirements](https://slsa.dev/spec/v1.2/source-requirements), [Kyverno SLSA provenance policy](https://github.com/kyverno/policies/blob/main/other-ivpol/verify-image-slsa/verify-image-slsa.yaml)
- Lifecycles: [Talos](https://docs.siderolabs.com/talos/v1.14/getting-started/support-matrix), [Talos upgrades](https://docs.siderolabs.com/talos/v1.14/configure-your-talos-cluster/lifecycle-management/upgrading-talos), [Kubernetes](https://kubernetes.io/releases/), [Cilium](https://docs.cilium.io/en/stable/network/kubernetes/compatibility/), [Argo CD](https://argo-cd.readthedocs.io/en/stable/developer-guide/release-process-and-cadence/), [External Secrets](https://external-secrets.io/latest/introduction/stability-support/), [Proxmox VE](https://endoflife.date/proxmox-ve), [AKS](https://learn.microsoft.com/azure/aks/supported-kubernetes-versions), [kubenet](https://learn.microsoft.com/azure/aks/configure-kubenet)
- Tools: [azurerm 5.0 guide](https://github.com/hashicorp/terraform-provider-azurerm/blob/main/website/docs/guides/5.0-upgrade-guide.html.markdown), [Kyverno migration](https://kyverno.io/docs/guides/migration-to-cel/), [Proxmox CSI snapshots](https://github.com/sergelogvinov/proxmox-csi-plugin/blob/main/docs/volumesnapshot.md), [Velero file-level backup](https://velero.io/docs/v1.19/file-system-backup/), [LiteLLM settings](https://docs.litellm.ai/docs/proxy/config_settings)
- Tenant: [create a tenant](https://learn.microsoft.com/entra/fundamentals/create-new-tenant), [subscription transfer impact](https://learn.microsoft.com/azure/role-based-access-control/transfer-subscription), [security defaults](https://learn.microsoft.com/entra/fundamentals/security-defaults), [delete a tenant](https://learn.microsoft.com/entra/identity/users/directory-delete-howto)
- Identity: [Conditional Access licences](https://learn.microsoft.com/entra/identity/conditional-access/overview#license-requirements), [PIM licences and expiry](https://learn.microsoft.com/entra/id-governance/licensing-fundamentals#privileged-identity-management), [Entra prices](https://www.microsoft.com/en-gb/security/business/microsoft-entra-pricing), [emergency access accounts](https://learn.microsoft.com/entra/identity/role-based-access-control/security-emergency-access), [Cloud Sync limits](https://learn.microsoft.com/entra/identity/hybrid/cloud-sync/reference-cloud-sync-faq)
- Network: [Azure Firewall tiers](https://learn.microsoft.com/azure/firewall/features-by-sku), [Virtual WAN pricing](https://learn.microsoft.com/azure/virtual-wan/pricing-concepts)
- Proxmox 9: [`VM.Monitor` removed](https://github.com/proxmox/pve-access-control/blob/master/debian/changelog), [provider compatibility](https://github.com/bpg/terraform-provider-proxmox#compatibility)
- Automation: [Proxmox unattended install](https://pve.proxmox.com/wiki/Automated_Installation), [pfSense collection](https://github.com/pfsensible/core), [GitHub provider](https://github.com/integrations/terraform-provider-github), [self-hosted runner security](https://docs.github.com/en/actions/reference/security/secure-use), [environments by plan](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments), [runner pricing](https://github.blog/changelog/2025-12-16-coming-soon-simpler-pricing-and-a-better-experience-for-github-actions/)
- Azure and GitHub: [budgets](https://learn.microsoft.com/azure/cost-management-billing/costs/tutorial-acm-create-budgets), [Automation pricing](https://learn.microsoft.com/azure/automation/overview), [AKS outbound rules](https://learn.microsoft.com/azure/aks/outbound-rules-control-egress), [Contributor role](https://learn.microsoft.com/azure/role-based-access-control/built-in-roles/privileged), [GitHub schedules](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)
