# Target design

**Date:** 23 December 2026 (revision 7) · **Status:** Proposed; it becomes Accepted when the operator merges it · **Starting point:** [the platform as it is today](as-built/README.md) · **Covers:** December 2026 (month 1) to March 2029 (month 28)

The platform is one long-lived Kubernetes cluster at home, running Talos Linux on Proxmox and rebuilt from Git. Azure holds state, secrets and backups, and runs short Kubernetes sessions. Azure architecture and identity come first; the home cluster is rebuilt in the second year.

Every decision in the [decision register](as-built/02-decision-register.md) has one verdict below, chosen on merit and not on what is already built. The step that implements a change also writes its decision record.

**Contents:** [Rules](#operating-rules) · [Verdicts](#verdicts) · [Proof](#automation-and-security-proven-by-runs) · [Security](#security-boundaries) · [Azure](#azure) · [Upkeep](#lifecycle) · [Exits](#exit-paths) · [Budget](#budget) · [Build order](#build-order)

## Operating rules

1. **£50 a month covers everything**, including electricity for the host. Azure gets £15 of it (see [Budget](#budget)).
2. **Light things stay on.** Anything that holds state and costs under about £2 a month idle stays up.
3. **Heavy things are temporary.** Anything billed by the hour is created by a pipeline and removed by a timer that runs in Azure.
4. **These never stay on:** managed Kubernetes, Virtual WAN hubs, private endpoints, VPN Gateway, Azure Firewall, Bastion, NAT Gateway, Application Gateway, paid Defender plans, and anything with a graphics processor.
5. **Nothing joins without a way out.** A component needs a supported version, an owner outside this repository, and a row in [Exit paths](#exit-paths).
6. **Configuration lives in code.** A manual step needs a row in [What stays manual](#what-stays-manual), with a reason.
7. **Automation and controls count when they have run.** Code that has never run, or last ran long ago, proves nothing (see [Proof](#proof)).
8. **Add a component when something needs it**, not in advance. One operator has 6 to 8 hours a week.

## Verdicts

The numbers match the [decision register](as-built/02-decision-register.md).

| | Area | Verdict | Target | Why |
|---|---|---|---|---|
| 1 | Infrastructure code and its state | **Keep, harden** | State in Azure Storage, opened with an Entra sign-in and never a shared key, with one container for each set of code. Old versions kept, and deleted files recoverable for 30 days. Modules are tested with OpenTofu and Terraform; OpenTofu applies them. Azure provider 5.x | No stored password for the state. Encrypting state on the client would tie it to one tool and one key |
| 2 | Home first, cloud second | **Keep** | No change | Home is the cheapest place for things that stay on |
| 3 | Ansible | **Keep, widen** | One set of tested roles builds and runs every machine that is not a Talos node: Linux baseline, Ollama, automation runner, practice cluster, Windows domain controller. Scheduled drift checks and monthly patching | The two copies have already drifted apart, and one hardening role is too little to learn from |
| 4 | Creating virtual machines | **Keep, harden** | A Proxmox token with limited rights, no root password, and a certificate that is checked. The Talos image comes from its Image Factory; other images from Packer | The root password is the most damaging thing to lose at home |
| 5 | Which workload goes to which cluster | **Change** | Each workload lists its target clusters, matched by label | A short-lived Azure cluster must not receive everything that runs at home |
| 6 | Monitoring deployed by Argo CD | **Keep** | Gains storage together with decision 14 | The pattern is right |
| 7 | The May 2026 plan | **Replaced** by this document | | |
| 8 | Language model gateway | **Fix, then replace** | Now: reject blank keys, give LiteLLM a master key, remove the unused Redis cache, and let only the gateway reach LiteLLM. Months 19 to 21: a gateway written in Go replaces the Python one and limits requests for each key. The provider caps spending | In 2026 LiteLLM had a flaw that exposed its database before sign-in (CVE-2026-42208). It should not face the outside, and it does not justify running a database |
| 9 | Network rules in the cluster | **Change** | One Cilium rule denies all traffic between applications; each workload lists what it needs | Partial coverage gives false confidence |
| 10 | Alerts | **Turn on** | Critical alerts go to one channel. A watchdog reports to an outside service, which raises the alarm when the reports stop | A dead host cannot send its own alert |
| 11 | Secrets | **Replace** Sealed Secrets | External Secrets reads from Azure Key Vault, signed in through workload identity, and keeps the copy in the cluster if the vault entry disappears | One store for home and Azure, no cloud password in the cluster, and workloads keep running when Azure is down. Cluster registration is the one [exception](#temporary-azure-kubernetes-clusters) |
| 12 | Public access through Cloudflare | **Keep, simplify** | Terraform owns the routes. The connector holds only a token. Provider 5.x. Sign-in through Entra with a second factor. Applied from the workstation, with a weekly read-only drift check | The routes are defined twice today, and the second factor was dropped. A pipeline would need a stored token that can rewrite access rules |
| 13 | Home cluster | **Replace** k3s | Talos with Cilium: three control machines and two workers, defined in OpenTofu, built beside k3s and then switched over. Ansible also builds and upgrades a throwaway kubeadm cluster for practice | No operating system to patch by hand, and a node that fails to start after an upgrade goes back to the old version by itself |
| 14 | Storage | **Change** | The Proxmox storage plugin, on solid-state disks only. Velero copies files to Azure, encrypted with our own password, set before the first backup. No volume snapshots | Copies on one host add no safety. Snapshots would need the root account that decision 4 removes |
| 15 | Container images | **Change** | Now: fix every image to an exact version and let Renovate propose updates. With the Go gateway: build, sign and verify images, with a software bill of materials for each, and let the cluster refuse anything else. The target is build level 2 of the Supply-chain Levels for Software Artifacts standard, version 1.2; level 3 is optional | Until then the only image built here is about to be retired |
| 16 | How pipelines sign in to Azure | **Replace** | Short-lived tokens from GitHub, with separate [identities](#pipeline-identities) for planning and applying | Removes the stored password. The basic Contributor role cannot apply the policy module |
| 17 | Azure Kubernetes Service | **Keep, temporary** | Azure's overlay network, workload identity, its own subnet, and a four-hour life. First session in months 10 to 12; joins Argo CD in months 17 to 18 | The current network option retires on 31 March 2028. The first session does not depend on Talos, so it does not wait for it |
| 18 | Argo CD | **Change** | Manages itself from a fixed chart version, with its settings, roles and Entra sign-in in Git. One project for each area. Clean-up setting corrected. `argocd login --core` is the emergency way in | The tool that enforces Git is the one thing not in Git |
| 19 | Azure landing zone | **Keep the shape, fix** | Track firewall rule changes again, drop the unused gateway setting and modules, add a budget and a log limit, and give Kubernetes its own subnet and rules. Spoke traffic goes through a central firewall that exists only during [network sessions](#azure-network) | Today's rules block all outgoing traffic, so Kubernetes nodes could not start there |

**No policy engine yet.** The checks built into Kubernetes, plus Cilium, cover today's needs. When image signatures need checking (months 19 to 21), add Kyverno and use only its `ImageValidatingPolicy` type, because the older `ClusterPolicy` type is deprecated.

**What three control machines do and do not give.** They allow upgrades without an outage, and practice at losing one. They do not survive losing the host. Recovery from that is a rebuild, tested as described below.

## Automation and security, proven by runs

Today the virtual machine template, k3s, its shared address and Argo CD are installed by hand, no pipeline reaches the home lab, and the last Terraform run from a pipeline was on 27 April 2026. This section turns that into code that runs often and is broken on purpose.

Talos removes operating system work from the platform cluster. That work moves to places where it teaches something: ordinary Linux and Windows machines, and a practice cluster that Ansible builds from nothing.

### What gets built and operated

| Area | Built | Repeated |
|---|---|---|
| **Ansible** | Five roles: Linux baseline, Ollama, automation runner, practice cluster node, Windows domain controller. The machine list comes from OpenTofu. Linux roles are tested with Molecule, the Windows role against the lab | A weekly check that reports drift. Monthly patching in batches: snapshot first, health check after each machine, stop on failure |
| **Packer** | An Ubuntu template that uses the same Ansible roles. Windows installs from the evaluation image with an answer file | Rebuilt monthly. Machines are replaced from the new template, not patched forever |
| **OpenTofu** | Every virtual machine, the Talos cluster, the Azure landing zone, Cloudflare | A plan on each pull request and a weekly drift check |
| **Pipelines** | Public ones for tests, scans, plans and images. A private one that changes the home lab | Every machine change goes through it after month 12 |
| **Argo CD** | Manages itself and all workloads | Every deployment |
| **Recovery** | One command each to rebuild the cluster, restore a backup, and restore the practice cluster's database | Timed, and always after a deliberate failure |

**It does not matter who writes the code, only that the operator knows what it does.** AI may write any of it. For each piece the operator must be able to:

- **Explain** what it changes and why, in their own words.
- **Predict** the result before running it: what will change, and what must not.
- **Fix** it after a deliberate failure. The first 30 minutes of a drill are without AI help.

Code the operator cannot explain is simplified or removed, not merged. The practice cluster matters most here, because it shows how nodes join, how certificates work, and how the cluster database is backed up. Talos hides all of that.

### What stays manual

Everything not listed here is in code. A rebuild that needs an unlisted manual step has failed; that step is then automated, or added here with a reason.

| Manual step | How often | Why |
|---|---|---|
| Create the Azure account, tenant and first subscription | Once | Needs identity and payment checks |
| Create administrator and emergency accounts, and register their security keys | Once | The people who approve everything else must not depend on the pipeline |
| Create the GitHub and Cloudflare accounts and their first tokens | Once, then when they expire | Something has to sign in for the first run |
| Start the Proxmox installer | Each host | Needs hands on the hardware. An answer file and an Ansible role do the rest |
| Type outside secrets into Key Vault | When they change | Values must never be in Git |
| Store the offline copy of the recovery keys | When they change | It exists for the day the automation is lost |
| Read a plan, then approve it | Every change | A deliberate control |
| Install pfSense and assign its network ports | Once | Losing the router loses the way to fix it. Its rules, aliases and DNS move to Ansible in step 6 |

These run **from the workstation, but from code**, because each needs rights too strong to leave in a pipeline:

| Code | Why it stays off the pipeline | Weekly check that does run there |
|---|---|---|
| First Azure setup | Can grant roles | Plan with a read-only identity |
| Entra: sign-in rules, temporary roles, groups | Can lock everyone out | Plan with a read-only identity |
| Cloudflare | Can rewrite access rules | Plan with a read-only token |
| GitHub settings and protections | Can turn the protections off | Plan with a read-only token |
| Proxmox host role | Root on the host | None; checked before each upgrade |

### How pipelines reach the home lab

GitHub warns against private runners on public repositories, because a pull request from a stranger could run code on them. So:

- A small **private** repository, `bls-ops`, holds the real machine list and the workflows that touch the home lab. Roles, modules and playbooks stay in this public repository.
- Its runner is a small virtual machine on Proxmox that only connects outwards. It uses this repository's protected `main` at a fixed commit and never runs code from a pull request.
- Checks run on a schedule. **Changes start only by hand**, after reading the last check, because GitHub offers approval steps for private repositories only on its Enterprise plan.
- The runner has a limited Proxmox token and a key for the machines it manages. It has no root access to Proxmox, and its Cloudflare and GitHub tokens are read-only.
- **It is one of the most sensitive machines here**, because the state it reads holds the cluster's secrets. It accepts connections only from the workstation and is rebuilt every month.
- It cannot rebuild itself. That is done from the workstation, as part of the recovery drill.

### Proof

Each row needs a run, not a document. `README.md` may call a project "Done" only when its rows have a passing run from the last 90 days, or from the last scheduled repeat if that is less often.

**Automation**

| Claim | The run that proves it | By month | Repeats |
|---|---|---|---|
| Roles are safe to run twice | The second run of each Molecule test changes nothing | 2 | Every pull request |
| A machine is replaceable | Destroy the Ollama machine. The pipeline rebuilds it until it answers a prompt, timed | 3 | Quarterly |
| Azure is built by the pipeline | Merge, approve, apply, and a second plan that finds nothing to change, with no stored password | 6 | Every change |
| Drift is caught | Change a setting by hand. The next check reports it and the pipeline corrects it | 6 (Azure), 12 (machines) | Weekly |
| Windows is automated | An empty machine becomes a domain controller with made-up users | 9 | When the evaluation licence ends |
| Slow failure is noticed | Put errors into one service. The alert fires and the message arrives | 9 | Quarterly |
| Patching is safe | Patch all machines with one made to fail. The run stops there | 12 | Monthly |
| Managed Kubernetes is operated, not only created | Upgrade a node pool under load with no failed requests. The timer then deletes the cluster | 12 | Each session |
| Kubernetes is automated without Talos | Three empty machines become a cluster, get upgraded, and have their database restored, all by playbook | 16 | When needed |
| The platform can be rebuilt | From an empty Proxmox pool to healthy workloads with restored data, timed, using only the listed manual steps | 16 | Yearly |
| Delivery is automated | From commit to signed image to release, and a bad release rolls back by itself | 21 | Every release |
| A second cloud works without stored keys | GitHub signs in to Amazon, runs the same chart on its Kubernetes service, and deletes everything. A check the next morning finds nothing left | 21 | Once |

**Security.** Each control is attacked on purpose, in this lab only. A control that has never refused anything is unproven.

| Control | The run that proves it | By month | Repeats |
|---|---|---|---|
| Secrets stay out of Git | Push a fake password. GitHub refuses it, and the scan fails if it gets through | 1 | Quarterly |
| `main` is protected | Try a direct push, and a merge with a failing check. Both are refused | 1 | Quarterly |
| The gateway needs a valid key | Tests for blank, wrong and malformed keys, then the same requests against the live address | 1 | Every pull request; live monthly |
| Machines are hardened | Scan the template before and after the role. The build fails below the agreed score | 3 | Every template build |
| A lost workstation is survivable | From another device, cancel every credential it held and sign in with the spare key, timed | 3 | Yearly |
| Serious flaws are fixed quickly | Time from a critical finding to the fixed version running. Target: seven days | 3 onwards | Every critical finding |
| Azure traffic goes where the design says | From a machine in the spoke, an allowed name works, any other is refused and logged, and storage answers only on its private address. With the firewall deleted, nothing gets out | 6 | Each network session |
| Lost state is recoverable | Overwrite, then delete, a practice state file. Restore both. The next plan is clean | 6 | Yearly |
| Pipeline identities have only the rights they need | The planning identity tries to change a resource, read a vault and grant a role. All are refused | 6 | Monthly |
| Administrators need a security key | An administrator sign-in with a weaker method is refused | 9 | Quarterly |
| High privilege is temporary | A role is activated, used, and gone when its time ends | 9 | Quarterly |
| Emergency access works | With every rule on, an emergency account signs in and an alert arrives | 9 | Quarterly |
| Sign-in survives losing the home lab | Shut the domain controller down. A synchronised user can still sign in to the cloud | 9 | When the lab is rebuilt |
| Active Directory weaknesses are found and fixed | Plant a known mistake, find it with a scanner, fix it with Ansible, scan again | 12 | When the lab is rebuilt |
| Credentials can be replaced | Replace the gateway key in Key Vault. The new key works and the old one is refused, timed | 16 | Quarterly |
| The network denies by default | A test pod beside each application tries DNS, the internet, LiteLLM and the node's metadata address. Only the allowed paths work | 16 | Nightly |
| Kubernetes is configured safely | Run the Center for Internet Security benchmark on the practice cluster and on Talos. Every failure is fixed or listed with a reason | 16 | Each Kubernetes version |
| Pods cannot take extra rights | Start a root pod and a privileged pod beside an application. Both are refused | 16 | Quarterly |
| Backups survive a break-in | The cluster's own identity deletes a backup. It is recovered | 16 | Yearly |
| Only our images run | Start an unsigned image and one signed by someone else. Both are refused | 21 | Monthly |
| Attacks are noticed | Open a shell in a pod and create an administrator role. Alerts arrive within five minutes | 24 | Quarterly |

**Run records.** Each run leaves a short record in `docs/runs/`: commit, start and end time, result, and what changed. The operator adds three lines: what they predicted, what differed, and why. Failed drills are recorded too. Records hold no machine names, addresses or identifiers. Open weaknesses and raw scan output stay in `bls-ops` until they are fixed.

**Time.** The roadmap plans 723 hours in 28 months, against about 758 available. To make room, these are optional extras: the custom Kubernetes operator and Chaos Mesh, a drift reporter in Go, preview environments for pull requests, adaptive overload control in the gateway, mutation testing, a Windows Packer template, cost estimates on pull requests, and the multi-agent lab (Agensh, `07-agent-team-lab/`, decision record 30).

### Host capacity

`02-k3s-platform/README.md` records the host as a 6-core Xeon with 128 GB of memory. That has not been checked on the machine. **Memory is enough; processor time is the limit.** These are planning figures.

| Virtual machines | Memory | Virtual processors |
|---|---|---|
| Talos: three control machines (4 GB each), two workers (16 GB each) | 44 GB | 10 |
| Ollama, one mid-sized model loaded at a time | 16 GB | 3 |
| Automation runner | 2 GB | 2 |
| Proxmox itself | 12 GB | |
| **Always on** | **74 GB** | **15** |
| Practice cluster, three nodes | 12 GB | 6 |
| Active Directory lab: a controller, and a member that runs the Entra synchronisation agent | 8 GB | 4 |
| Multi-agent lab (Agensh), optional, off unless in use | 16 GB | 4 |
| **Everything at once** (without the multi-agent lab, which runs alone) | **94 GB** | **25** |
| k3s, only while switching over | 44 GB | 10 |

Add the management machine and pfSense; their sizes are not recorded.

Fifteen virtual processors on six cores is fine while most are idle. It is not fine when several are busy: Ollama uses every core it is given, and the cluster database (etcd) loses its leader when it waits too long for a core or a disk. So:

- Ollama is limited to three cores and has low priority. Control machines have high priority. Both are set in OpenTofu.
- Run one lab at a time, with no template build or model test beside it. Timed drills run with Ollama idle.
- While switching from k3s, keep the labs off and start the Talos workers at 8 GB. Both clusters together then need about 102 GB. Raise the workers to 16 GB once k3s is gone.
- Load tests run from the workstation, so the test does not compete with what it measures.
- Measure the disk with `fio` before switching. With the other machines running, 99 out of 100 flushes to disk (`fdatasync`) should take less than 10 milliseconds.

**Where data goes.** OpenTofu names the storage pool for every disk, so nothing lands on hard disks by accident.

| Pool | Holds | Never holds |
|---|---|---|
| Solid-state disks | Every virtual machine, every Kubernetes volume, models in use | Backups, installer images |
| Hard disks | Backups of machines that cannot be rebuilt from Git, such as pfSense; installer images; unused models | Any Kubernetes volume |

- The hard disks are in the same host, so they give a quick restore, not disaster recovery. Cluster backups still go to Azure.
- Talos machines are not backed up here. They are rebuilt from code, and a copy of a control machine would hold every secret.
- Proxmox backups are encrypted, run at night and are limited in speed, because they compete with the cluster database.

**Before step 6,** record the real cores, threads and memory, the free space on each pool, and a week of processor use. If the always-on load averages above half the cores, run one Talos worker instead of two before buying hardware.

## Security boundaries

- **Host:** Ollama moves off the Proxmox host into its own virtual machine. Only LiteLLM may reach it.
- **Who the cluster is:** Azure trusts the home cluster through a small set of public files in their own storage account. Anyone who can change them can pretend to be any workload, so only the first-setup identity can.
- **Trust resource group:** state, the platform Key Vault, those public files and the backups sit in their own resource group, managed only by the first-setup identity. Otherwise a Contributor on the landing zone could turn shared keys back on and read them.
- **Backups:** copies of the cluster database hold every secret, so they are encrypted before upload. Deleted backups stay recoverable for 14 days, so a compromised cluster cannot erase them at once.
- **Terraform state:** old versions hold the same secrets as the current one. They are deleted after 30 days and are no easier to reach.
- **Pods:** application namespaces use the strictest built-in level, `restricted`. Talos enforces only `baseline` by default. Namespaces that need more, such as those for storage, monitoring agents and backups, are marked `privileged` in Git with a reason and run nothing else. The current gateway image runs as root, so it needs a normal user before the switch.
- **Repository:** `main` needs a pull request and passing checks, because Argo CD applies it automatically.

### Operator workstation

**This is the most powerful machine in the design.** It can grant Azure roles, rewrite Cloudflare rules, switch off GitHub protections and act as root on Proxmox.

- **Separate account.** Privileged work has its own operating system account and browser profile. Email, browsing, development and **AI coding tools** stay in the everyday account, which cannot read the privileged one.
- **Sign-in.** Three hardware security keys: one for daily use and two kept in separate places. Each of those two holds one emergency account and a spare sign-in for the daily account, so losing any one key locks nobody out. They are a one-off cost outside the monthly limit.
- **Azure.** Interactive sign-in only, with no stored password.
- **Tokens.** Cloudflare and GitHub administration tokens last at most 90 days, live in a password manager, and reach a run as environment variables. They never go in a file.
- **Machine.** Full-disk encryption, automatic updates and a screen lock.

### Pipeline identities

| Identity | Used by | Rights |
|---|---|---|
| Plan | Pull requests | Read the landing zone and Kubernetes resource groups and their state. It cannot see Cloudflare or Proxmox state |
| Apply | `main`, after approval | Change the landing zone, its policies, and the Kubernetes and network session groups. Write their state and a small vault used only to register clusters |
| Home lab | `main` of the private `bls-ops` repository | Read and write Proxmox state. Read everything else, for drift checks |
| Azure DevOps plan | One pipeline | The same read-only rights as Plan. It never applies |
| Clean-up | A timer in Azure | Delete the Kubernetes and network session groups, firewalls, public addresses, and registration entries |
| First setup | The operator, by hand | Create resource groups, role assignments and the trust storage. No pipeline can grant roles |

## Azure

### New Azure tenant

The platform gets a new Entra tenant with a new subscription. The old one was for learning. Its subscription is **not** transferred, because a transfer permanently deletes every role assignment and nothing in it is worth that. The landing zone is recreated from code. The state files for Proxmox and Cloudflare **do** move, because they describe things that keep running.

**Before the first pipeline run**, in this order. Steps 1 to 3 are manual and happen once. Steps 4 and 5 are code, run from the workstation because no pipeline can sign in yet.

1. **Tenant.** Adding a second tenant from an existing one needs a paid licence there. Without one, sign up for a new Azure account, which creates a tenant and a subscription together. The country cannot be changed later.
2. **Administrators.** One named cloud-only administrator with a security key, and two emergency accounts whose keys are kept offline. Leave Microsoft's free security defaults on until Conditional Access replaces them in the identity step.
3. **Subscription.** One pay-as-you-go subscription. Check the processor quota for the Kubernetes node size in UK South; new subscriptions can start low.
4. **First Azure setup.** Run with local state. It creates the £15 budget and alerts, provider registrations, resource groups, the state account, the pipeline identities and all role assignments. Then move its state into the new account and delete the local copy.
5. **GitHub setup.** Creates rules, environments and secret scanning, and saves the tenant, subscription and state account names as secrets. They are not passwords, but secrets are hidden in this repository's public logs.

**Keeping the new identifiers private.** The old ones leaked through commits, and hiding them in logs would not stop a repeat:

- Real values live only in GitHub secrets and in files Git ignores. A check before each commit refuses identifiers that are not Microsoft's own built-in ones.
- Today `terraform-plan.yml` uploads the full plan. In a public repository any signed-in GitHub user can download it. Before the new tenant is connected, the plan file moves to the state account and the log shows only a summary.

**Retiring the learning tenant.** Removing things there cannot be undone, so the operator runs each step after reading what it will delete:

1. Delete the pipeline's stored password, then its account, then the `ARM_*` secrets in GitHub. It is the only live Azure credential this repository uses.
2. Run `terraform plan -destroy` for the landing zone, read it, then destroy.
3. Copy the Proxmox and Cloudflare state with `terraform init -migrate-state`. Check that a plan against the new account shows no surprises.
4. Only then delete the old state account.
5. Keep the tenant if it is still useful. Otherwise cancel the subscription, then delete the tenant.

Sealed Secrets and the running workloads do not depend on the old tenant.

### Azure network

**Verdict: a hub with spokes, not Virtual WAN.** Two networks in one region do not need a managed hub, and this shape costs nothing while idle. Virtual WAN earns its price with many sites or regions. The decision record compares the two with real prices.

| Always on | Only during a session |
|---|---|
| Hub and spoke networks, the link between them, and their security groups | Azure Firewall Basic in the hub, with its rules in code |
| A route that sends all spoke traffic to the firewall's address | A private endpoint for a practice storage account, with its private DNS zone |
| | One small test machine in the spoke, with no public address |

- **It fails closed.** When the firewall is deleted, the route still points at it, so nothing leaves the spoke.
- **Kubernetes does not use this route.** Its subnet has its own way out, so its sessions do not need the firewall.
- **The Kubernetes timer cleans up here too**, using the `expires-at` tag. Everything except the firewall sits in one resource group that is deleted whole. Azure needs the firewall in the hub's resource group, so the clean-up identity may delete only firewalls and public addresses there. Prove both with a cheap public address before the first firewall.
- **Sessions have their own code**, so removing them does not look like drift in the landing zone. After each start the pipeline checks that the route still matches the firewall's address.
- **At most four sessions of four hours.** The firewall is charged by the hour from the moment it exists. Read the price first, and shorten the session if it would cost more than £10.
- The Basic firewall also needs an `AzureFirewallManagementSubnet`, which must be added.
- Key Vault keeps its public address, limited to known networks, because the home lab has no private path into Azure.

### Identity and Zero Trust

Everything here is in the new tenant, with a lab domain and made-up users. The Entra code runs from the workstation, because it can lock everyone out.

| Part | Design |
|---|---|
| **One identity at home and in the cloud** | Entra Cloud Sync copies one part of the lab domain, with password hashes, so cloud sign-in works when the lab is off |
| **Administrators** | Exist only in the cloud. A compromised domain controller must not lead to the tenant |
| **Sign-in rules** | Security keys for administrators, a second factor for everyone, old sign-in methods blocked. All in Terraform |
| **Temporary privilege** | Privileged Identity Management: roles are available on request for a limited time, never permanent |
| **Emergency access** | Two accounts with permanent rights and their own security keys, left out of rules that could block them, with an alert on every use |
| **Workloads** | Short-lived tokens only, as in [Pipeline identities](#pipeline-identities) |

**Order matters, because a mistake here locks the operator out:** prove both emergency accounts can sign in; create the rules in report-only mode; read the results; switch off security defaults and enforce the rules in one sitting; test an emergency account again.

**Licences.** Sign-in rules need Entra ID P1 and temporary privilege needs P2, for every account they cover. P2 is listed at £7.70 a user each month on a yearly commitment.

- Do the exercises with several users inside one free P2 trial. Write the code before starting it, and check the trial's length on the day.
- Then keep **one** P2 licence, for the daily administrator, and limit the rules to that account. Without a licence, temporary role assignments are removed, and the sign-in rules stay on but cannot be edited.
- **If the licence is not kept,** give the administrator a permanent role before the trial ends, then delete the rules and turn security defaults back on.

**Known limits.** The synchronisation agent needs Windows Server with a desktop. An agent that is off for about ten days is removed from the portal, so a playbook installs it and the lab runs weekly in months 7 to 9. Whoever controls that server can change synchronised users, so it is protected like a domain controller. Sentinel and paid Defender plans are studied, not run.

### Temporary Azure Kubernetes clusters

The first sessions, in months 10 to 12, use steps 1 and 4 and the cluster creation in step 2. The Argo CD parts need External Secrets, so they follow the Talos cluster.

1. First setup creates a permanent, empty resource group and a cluster identity with rights on its subnet. The group stays, because deleting it would delete role assignments that the pipeline cannot recreate.
2. The workflow creates the cluster with an `expires-at` tag and writes its Argo CD entry to the registration vault, never the platform vault. If the last entry is still recoverable, it recovers that first.
3. External Secrets turns the entry into a cluster registration and removes it when the entry goes. The setting `preserveResourcesOnDeletion` stops Argo CD waiting for a cluster that no longer exists.
4. A timer in Azure runs every three hours, starts deleting expired clusters, and removes the vault entry. A failed run raises an alert. A cluster therefore lives about seven hours at most.

The timer is in Azure because GitHub switches off schedules in public repositories after 60 days without activity.

### Amazon session

One session proves that the pipeline and charts are not tied to Azure. GitHub signs in with a short-lived token, creates a small cluster on Amazon's Kubernetes service, deploys the same chart, and deletes everything in a last step that always runs. The Azure timer cannot see Amazon, so a budget alert and a check from the home runner the next morning look for anything left. Only the sign-in role remains.

### Azure DevOps pipeline

One pipeline plans the landing zone with the read-only identity. GitHub is the only place that applies, so two systems never compete for the same state.

## Architecture evidence

Each step ends with a **design pack** in `docs/design-packs/`, written for a reader who has not seen the platform. The [template](design-packs/000-template.md) covers the high-level and detailed design, measurable requirements, cost, recovery, and what was rejected. Requirements are the ones the proof runs measure, so a pack cannot claim what has not been tested.

- **Threat model.** Every new decision record has a short one, using the six STRIDE questions: spoofing, tampering, repudiation, information disclosure, denial of service, elevation of privilege. If nothing about trust changes, one line saying so is enough.
- **Control mapping.** [One table](controls.md) links each decision to three public security frameworks. Each row is marked designed, built or proven, and proven needs a run record. It is a mapping, not a claim of compliance.
- **Older decision records are not rewritten.** They get a threat model when they are next replaced.
- **Open weaknesses stay private** in `bls-ops` until they are fixed.

## Deliberate departures

| Guidance | What this design does instead | Revisit when |
|---|---|---|
| Two people review every change (Supply-chain Levels for Software Artifacts, source level 4) | One operator, so nobody else can approve. Required checks, a pull request, and a run the operator can explain take its place. This does not stop someone who takes over the operator's account | A second maintainer joins |
| A tree of management groups carrying policy (Microsoft Cloud Adoption Framework) | One subscription, with policy on the landing zone's resource group | A second subscription is added |
| A permanent central firewall and private endpoints | Both exist only during sessions, to stay inside the budget. The rest of the time nothing leaves the spoke | Something permanent runs in the spoke |

## Lifecycle

### Support windows

Checked 21 December 2026. Versions show where things stand, not what to install in 2028.

| Component | Here today | Current | What matters | Action |
|---|---|---|---|---|
| Proxmox | 9, confirmed by the operator | 9.3 | Version 9 is supported for about three years from August 2025 | Update to the current 9.x. Plan version 10 for around mid-2028 |
| Kubernetes | k3s, no fixed version | 1.38 | About 14 months for each version | Fix the k3s version now and upgrade it once or twice before month 16. After that, two or three versions a year |
| Talos | Not used | 1.14 | Support ends when the next version ships, about every four months | Take every version in turn; do not skip |
| Cilium | Not used | 1.20 | Tested on Kubernetes 1.33 to 1.36 | Usually sets the newest Kubernetes we can run |
| Argo CD | No fixed version | 3.6 | The latest three versions, one every three months. Version 4.0 is planned for November 2027 | Read the 4.0 notes, then start the Talos cluster on 4.x if the charts here support it |
| External Secrets | Not used | 3.0 | Only the latest version is supported | Upgrade in every window |
| Azure Kubernetes Service | Old network option | | 12 months for each version | Choose a supported version for each session |
| Azure provider | 3.x | 5.16 | Two major versions behind; the 6.0 guide is already out | Go straight to 5.x. It drops the `metric` block used here and stops registering Azure services by default |
| Cloudflare provider | 4.52 | 5.30 | One major version behind | Move with the public access work; expect renamed resources |
| Proxmox provider | 0.66.3 | 0.127 | Not yet 1.0, so any version can break. 0.66.3 is older than Proxmox 9 | **Use the current version for every new machine, from step 2.** Leave the k3s code on 0.66.3 and do not apply it; it goes away with k3s. If it must change first, upgrade the provider and read the plan |

### Compatibility rule

Run the **newest Kubernetes version that Talos, Cilium and Argo CD all list as tested**. Today that is 1.36, although 1.38 is out. The practice cluster can use any version, so it never forces a platform upgrade.

### Upgrade routine

- **Weekly, automatic:** Renovate proposes small updates. They merge after the checks pass and a seven-day wait; security fixes skip the wait. Cilium, Argo CD and External Secrets always need a manual merge, because a bad update there can cut off the way back.
- **Quarterly, about four hours:** check the backup, then upgrade in this order: Talos, Cilium, Kubernetes, Argo CD, External Secrets, providers. Stop at the first failure.
- **Yearly:** Proxmox, major provider versions, and a full restore onto new machines.

### Recovery targets

| Event | Target | Proof |
|---|---|---|
| One node lost | The cluster keeps answering | Quarterly window |
| Cluster lost | Rebuilt from Git and backups within 4 hours, losing at most 24 hours of data | Timed drill when switching to Talos, then yearly |
| Host lost | The same steps on new hardware | The same drill, using only copies kept elsewhere |
| Azure unavailable | Running workloads continue on the secrets they already have | Block the way to Azure for an hour |

These are targets until the first drill records real numbers. The Talos secrets and the cluster's signing key are kept in Key Vault **and** offline. Without them a rebuilt cluster cannot sign in to Azure, and with only the Key Vault copy a rebuild would depend on Azure.

## Exit paths

| Component | Main risk | Way out | Cost to leave |
|---|---|---|---|
| Talos | One vendor, short support | Any standard Kubernetes; workloads are plain files in Git | High: a cluster rebuild |
| Cilium | Cluster-wide rules are its own format | Workload rules use the standard format; only the deny-all rule needs rewriting | Low |
| Proxmox storage plugin | One person writes most of it | Restore backups onto other storage | Low while few volumes exist |
| External Secrets | A young project that paused releases in 2025; active again now | Secrets stay in the cluster; switch to the Secrets Store plugin with the same vault | Low |
| Key Vault and Azure Storage | Tied to Azure | Another secret store, and any S3-compatible store for backups | Medium |
| Entra ID P2 | Yearly commitment, and temporary privilege stops without it | Give the administrator a permanent role, delete the sign-in rules, turn security defaults on | Low |
| Cloudflare | Its tunnel and access rules are its own | A private tunnel through pfSense for the operator; the public demo goes offline | Low |
| LiteLLM | Frequent security fixes | Clients use the OpenAI format; the Go gateway can call Ollama directly | Low |
| OpenTofu | Moves away from Terraform | Modules pass both tools. Test before switching | Low |
| GitHub | Pipelines, sign-in and images depend on it | Copy the repository elsewhere; images are named by exact version | Medium |

## Review triggers

Revisit a verdict when its trigger happens, not on a fixed cycle.

| Trigger | Revisit |
|---|---|
| Two quarterly windows missed in a row | Talos, which needs regular upgrades. Consider something with longer support |
| No release of the Proxmox storage plugin for six months | Storage |
| Only one language model provider in use at month 21 | Remove LiteLLM |
| Two monthly patch runs missed in a row | Fewer machines, or a simpler routine |
| GitHub starts charging for private runners (announced in December 2025, then postponed) | The private pipeline. The fallback is a scheduled pull from `main` |
| A second physical host arrives | Cluster and storage: real high availability becomes possible |
| Something permanent needs to run in the spoke | The Azure network, and the cost of a permanent way out |
| The Entra P2 licence comes up for renewal | Keep it, or return to security defaults |
| Month 12 (November 2027) | This whole document, before the Talos build: versions, Argo CD 4.0, and actual costs |
| Month 24 (November 2028) | Proxmox 10, actual costs, and what comes next |

## Budget

Estimates, not measurements. Electricity assumes 80 to 120 watts at 25p a unit; measure it and replace this line.

| Item | When | £ a month |
|---|---|---|
| Electricity for the host | Always | 15 to 22 |
| Azure Storage and Key Vault | Always | 1 to 2 |
| Azure logs, limited to 0.1 GB a day, inside the free allowance | Always | 0 |
| Domain name | Always | 1 |
| Azure Kubernetes, about ten sessions of four hours | Sessions | 2 to 4 |
| Entra ID P2, one user | From month 9 | 8 |
| Cloud language models, capped at the provider | Use | up to 5 |
| **Total** | | **about 27 to 42** |
| One Azure network session | Months 4 to 6 | up to 10 more |

- **The Azure budget is £15**, with alerts at 50%, 80% and 100%.
- **Months with sessions can pass £15.** Run at most one network session a month, and none in a month with many Kubernetes sessions.
- **A budget is an alarm, not a limit.** Azure does not stop anything, and cost figures can arrive a day or more late. The clean-up timer is the real control.

## Build order

The first year does not need the new cluster, and the cluster is rebuilt before anything that stores data is added.

| Step | When | What |
|---|---|---|
| 1. Close the holes | Now | Blank keys rejected; LiteLLM key; images fixed to exact versions; Redis removed; Azure pipelines repaired; old Azure password cancelled and old landing zone destroyed; `main` protected; second factor back on; pipeline actions fixed to exact commits; k3s version fixed; Proxmox updated |
| 2. Hosts | Months 1 to 3 | Workstation protection first, then the [new tenant](#new-azure-tenant); Proxmox and Cloudflare state moved and the old state account deleted; Ansible roles with tests; Ubuntu template; private pipeline and runner; limited Proxmox token and checked certificate; Ollama in its own machine; documentation corrections |
| 3. Azure network | Months 4 to 6 | Trust resource group; private plans; sign-in without passwords; provider 5.x; budget; Key Vault; landing zone fixes; firewall and private endpoint sessions with the timer |
| 4. Identity | Months 7 to 9 | Lab domain; Entra Cloud Sync; sign-in rules; temporary privilege; emergency access; one reliability target with an alert |
| 5. Managed Kubernetes | Months 10 to 12 | First Azure Kubernetes sessions; Azure DevOps plan; patching, drift checks and GitHub settings in code; Active Directory weakness scan; review of this document |
| 6. Cluster | Months 13 to 16 | Talos and Cilium; Argo CD managing itself; External Secrets; storage and backups; strict pod security; security benchmark; outside watchdog; practice cluster; pfSense rules in code; nightly network test; key replacement drill; timed restore; retire k3s |
| 7. Cloud clusters | Months 17 to 18 | Azure clusters join Argo CD; the drill with Azure blocked |
| 8. Gateway and Amazon | Months 19 to 21 | Go gateway replaces the Python one; images built, listed, signed and verified; one Amazon session |
| 9. Observability | Months 22 to 24 | OpenTelemetry Collector, Loki, Tempo and more reliability targets; alerts from the audit log |
| 10. Data, then spare time | Months 25 to 28 | PostgreSQL with CloudNativePG, tested failover, and copies in Azure; time for anything that slipped |

- **k3s stays until month 16.** It stores nothing permanent and step 1 closes the exposed holes, but its version must stay supported until then. Sealed Secrets, the Python gateway and the current Argo CD stay with it.
- **Small tools are written in Python**, such as drift reports and leak checks. Go is kept for the gateway.

Each step closes entries in the [list of mismatches](as-built/03-contradictions.md), which names the step for each one.

## Older pull requests

| Pull request | Verdict | Action |
|---|---|---|
| [Reference gateway](https://github.com/CalmAfterReboot/BLS-platform/pull/29) | **Close** | Carry its documentation corrections into step 2 |
| [Tracing and logs](https://github.com/CalmAfterReboot/BLS-platform/pull/31) | **Close, reuse in step 9** | Its versions will be out of date by then; keep the structure |
| [Exact image versions and Gatekeeper](https://github.com/CalmAfterReboot/BLS-platform/pull/32) | **Split** | Take the exact versions and Renovate, with a newer LiteLLM. Drop Gatekeeper |

## Where this differs from the roadmap

The roadmap decides when; this document decides how. Its older code samples still differ in these ways, and this document wins:

- State stays in Azure Storage, not Cloudflare R2, and is not encrypted on the client. R2 needs a stored token; Azure does not.
- Database copies go to Azure too, so there is one store to secure.
- The monthly limit is £50 for everything.
- Work happens in this repository, not in a new one.

## Accepted: old identifiers in Git history

Git history still holds the learning tenant's identifiers. The operator accepted this on 21 December 2026, because the platform moves to a new tenant. History is not rewritten. The old password is cancelled in step 1, so they lead to nothing in use here.

## Sources

- Security frameworks: [Talos and the Center for Internet Security benchmark](https://docs.siderolabs.com/talos/v1.14/security/talos-default-hardening-and-cis-compliance), [GitHub signed builds and their levels](https://docs.github.com/en/actions/concepts/security/artifact-attestations), [source code requirements](https://slsa.dev/spec/v1.2/source-requirements), [Kyverno image signature policy](https://github.com/kyverno/policies/blob/main/other-ivpol/verify-image-slsa/verify-image-slsa.yaml)
- Lifecycles: [Talos](https://docs.siderolabs.com/talos/v1.14/getting-started/support-matrix), [Talos upgrades](https://docs.siderolabs.com/talos/v1.14/configure-your-talos-cluster/lifecycle-management/upgrading-talos), [Kubernetes](https://kubernetes.io/releases/), [Cilium](https://docs.cilium.io/en/stable/network/kubernetes/compatibility/), [Argo CD](https://argo-cd.readthedocs.io/en/stable/developer-guide/release-process-and-cadence/), [External Secrets](https://external-secrets.io/latest/introduction/stability-support/), [Proxmox](https://endoflife.date/proxmox-ve), [Azure Kubernetes Service](https://learn.microsoft.com/azure/aks/supported-kubernetes-versions), [kubenet](https://learn.microsoft.com/azure/aks/configure-kubenet)
- Tools: [Azure provider 5.0 guide](https://github.com/hashicorp/terraform-provider-azurerm/blob/main/website/docs/guides/5.0-upgrade-guide.html.markdown), [Kyverno migration](https://kyverno.io/docs/guides/migration-to-cel/), [Proxmox storage plugin snapshots](https://github.com/sergelogvinov/proxmox-csi-plugin/blob/main/docs/volumesnapshot.md), [Velero file-level backup](https://velero.io/docs/v1.19/file-system-backup/), [LiteLLM settings](https://docs.litellm.ai/docs/proxy/config_settings)
- Tenant: [create a tenant](https://learn.microsoft.com/entra/fundamentals/create-new-tenant), [subscription transfer impact](https://learn.microsoft.com/azure/role-based-access-control/transfer-subscription), [security defaults](https://learn.microsoft.com/entra/fundamentals/security-defaults), [delete a tenant](https://learn.microsoft.com/entra/identity/users/directory-delete-howto)
- Identity: [Conditional Access licences](https://learn.microsoft.com/entra/identity/conditional-access/overview#license-requirements), [temporary privilege licences and expiry](https://learn.microsoft.com/entra/id-governance/licensing-fundamentals#privileged-identity-management), [Entra prices](https://www.microsoft.com/en-gb/security/business/microsoft-entra-pricing), [emergency access accounts](https://learn.microsoft.com/entra/identity/role-based-access-control/security-emergency-access), [Cloud Sync limits](https://learn.microsoft.com/entra/identity/hybrid/cloud-sync/reference-cloud-sync-faq)
- Network: [Azure Firewall tiers](https://learn.microsoft.com/azure/firewall/features-by-sku), [Virtual WAN pricing](https://learn.microsoft.com/azure/virtual-wan/pricing-concepts)
- Proxmox 9: [`VM.Monitor` removed](https://github.com/proxmox/pve-access-control/blob/master/debian/changelog), [provider compatibility](https://github.com/bpg/terraform-provider-proxmox#compatibility)
- Automation: [Proxmox unattended install](https://pve.proxmox.com/wiki/Automated_Installation), [pfSense collection](https://github.com/pfsensible/core), [GitHub provider](https://github.com/integrations/terraform-provider-github), [self-hosted runner security](https://docs.github.com/en/actions/reference/security/secure-use), [environments by plan](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments), [runner pricing](https://github.blog/changelog/2025-12-16-coming-soon-simpler-pricing-and-a-better-experience-for-github-actions/)
- Azure and GitHub: [budgets](https://learn.microsoft.com/azure/cost-management-billing/costs/tutorial-acm-create-budgets), [Automation pricing](https://learn.microsoft.com/azure/automation/overview), [Azure Kubernetes outgoing traffic](https://learn.microsoft.com/azure/aks/outbound-rules-control-egress), [Contributor role](https://learn.microsoft.com/azure/role-based-access-control/built-in-roles/privileged), [GitHub schedules](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)
