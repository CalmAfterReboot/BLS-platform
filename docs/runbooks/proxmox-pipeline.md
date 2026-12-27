# Manage Proxmox from GitHub

Add, resize and remove virtual machines from a form in the private `bls-ops`
repository, from a laptop or a phone, without signing in to Proxmox. Status:
**In review**. It has not been run against a real host.

## How it works

1. **Change a machine** (form) edits `machines.yaml`, commits it and shows a
   numbered plan. Nothing changes yet.
2. You read the plan.
3. **Apply a plan** with that number changes Proxmox, exactly as shown.
4. **Weekly drift check** fails if someone changed a machine by hand.

GitHub sends the job to a small runner at home, which only connects outwards.
No port is opened and nothing at home is published.

| Refused without question | Refused unless you name the machine |
| --- | --- |
| A disk shrinking | Deleting a machine |
| Sizes above `limits.yaml` | Replacing a machine (erases its disk) |
| A repeated address or identifier | |
| A plan made before the files last changed | |

Growing a disk, or changing cores or memory, may restart the machine.

## A machine on another network

By default every machine joins the network set in `site.tfvars`. To put one
elsewhere, list the tag in `vlan_ids` in `limits.yaml`, then add three lines to
that machine in `machines.yaml` by hand (the form keeps them on later edits):

```yaml
    vlan_id: 30
    gateway: 192.0.2.1
    dns_servers: [192.0.2.1]
```

The firewall must already allow what the machine needs, including SSH from
wherever you configure it. The pipeline does not change firewall rules.

## What it does not manage

- Machines that already exist. They are left alone; the k3s machines are
  replaced later in the roadmap. Do not add them to `machines.yaml`.
- Containers, storage, networks, backups and host updates.
- The template, the host itself, and the pipeline's own permissions.

## Set up once

All of this runs from a Linux workstation with `tofu`, `ansible`, `git` and
`gh`, which can reach Proxmox. Steps marked **changes the host** need your
attention. Each can be run again safely.

1. **Token** (changes the host: adds a role, a user and a token). Copy
   `ansible/inventory/proxmox.example.yml` to `proxmox.yml` and fill it in.
   ```bash
   cd ansible
   ansible-playbook -i inventory/proxmox.yml proxmox-access.yml --check --diff
   ansible-playbook -i inventory/proxmox.yml proxmox-access.yml \
     -e proxmox_access_node=NODE -e proxmox_access_show_secret=true
   ```
   The dry run only reads; it lists the changing steps as skipped. Put the
   secret in your password manager. It expires after 90 days.
2. **Private repository.** Create `bls-ops` as private, copy the contents of
   `ops-template/` into it, then fill in `site.tfvars` and `limits.yaml`. Run
   `qm list` on the host first: `vm_id_range` must hold no existing machine,
   and the memory totals must fit beside everything already running.
3. **Template.** An Ubuntu 24.04 cloud-init template with the guest agent must
   exist, with the identifier in `site.tfvars`. A new
   copy must be able to resolve names: if the template carries a fixed
   `/etc/resolv.conf`, every machine inherits it and first-boot updates fail. New disks cannot be smaller
   than the template's. Put the
   template's network card on the same bridge as your new machines: Proxmox
   checks the token's right to the template's bridge when it clones, so a
   template left on another network fails with `403 ... SDN.Use`. Move the
   card (**changes the template**, back up its file in `/etc/pve/qemu-server/`
   first) rather than granting the token that network.
4. **First machine, the runner** (changes the host: creates one machine). The
   runner cannot create itself. `NAME` must be one the host's certificate lists
   (`openssl s_client -connect ADDRESS:8006 </dev/null | openssl x509 -noout -ext subjectAltName`);
   if no DNS server knows it, add it to `/etc/hosts` on the workstation. Copy the host's `/etc/pve/pve-root-ca.pem` to
   the workstation and trust it, so the certificate is checked. Then, with
   `machines.yaml` holding only `runner-01`:
   ```bash
   export OPS_DIR=~/bls-ops PIPELINE_HOME=~/.bls-pipeline
   export PROXMOX_VE_ENDPOINT=https://NAME:8006/
   read -rsp 'Token (bls-iac@pve!pipeline=SECRET): ' PROXMOX_VE_API_TOKEN; export PROXMOX_VE_API_TOKEN
   scripts/homelab/pipeline.sh preview
   scripts/homelab/pipeline.sh apply PLAN_NUMBER
   ```
5. **Runner software** (changes the new machine only).
   ```bash
   cd ansible
   ansible-playbook -i inventory/proxmox.yml pipeline-runner.yml \
     -e pipeline_runner_repo_url=https://github.com/OWNER/bls-ops \
     -e pipeline_runner_proxmox_ca=/path/to/pve-root-ca.pem \
     -e pipeline_runner_proxmox_name=NAME -e pipeline_runner_proxmox_address=ADDRESS \
     -e pipeline_runner_token="$(gh api -X POST repos/OWNER/bls-ops/actions/runners/registration-token -q .token)"
   scp "$PIPELINE_HOME/state/proxmox.tfstate" ops@RUNNER:/tmp/
   ssh ops@RUNNER 'sudo install -o ghrunner -g ghrunner -m 600 /tmp/proxmox.tfstate /var/lib/bls-pipeline/state/ && shred -u /tmp/proxmox.tfstate'
   ```
   Keep the workstation copy until a preview on the runner says "No changes".
6. **GitHub settings** in `bls-ops`: secrets `PROXMOX_VE_ENDPOINT` and
   `PROXMOX_VE_API_TOKEN`, and the variable `PLATFORM_COMMIT` set to the full
   commit of BLS-platform `main` that you reviewed. Protect your GitHub account
   with a security key.
7. **Prove it.** Run **Preview** (expect no changes), add a throwaway machine,
   apply, grow its disk, then remove it with `allow_destroy`. Record the run in
   `docs/runs/`.

## Risks

- **Your GitHub account is the control panel.** Whoever takes it can run
  anything on the runner and create or destroy machines. The plan checks do not
  stop someone who can edit the workflows. The token cannot delete backups or
  change permissions.
- **No second approval.** GitHub offers approval steps for private repositories
  only on its Enterprise plan, so applying by hand is the control.
- **State is on the runner** until Azure exists. Include the runner in Proxmox
  backups, and move the state before any rebuild of it.
- **Removing `runner-01`** through its own pipeline cuts the branch it sits on.
  Change it from the workstation.

## Undo

Remove the runner in the repository settings, delete the token
(`pveum user token remove bls-iac@pve pipeline`), then stop the runner machine.
Other machines keep running.
