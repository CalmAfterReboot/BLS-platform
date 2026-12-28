# Multi-agent lab (Agensh)

**Status:** In review. Optional extra in the roadmap. Decision record: [Run the Agensh multi-agent lab on its own machine, off the cluster](../docs/adr/ADR-030-agent-team-lab.md).

One throwaway Proxmox machine that runs [Agensh](https://github.com/microsoft/Agensh), Microsoft Research's harness for teams of AI coding agents. It is off unless a lab session is running. Nothing here touches the Kubernetes cluster, Argo CD or Azure, and no pipeline applies it.

## What you learn from it

- How a team of agents is kept away from secrets and networks: the model key lives only in a proxy, agents have no direct network, and a token cap stops the run.
- How to run a many-container Compose stack: memory slices, a reboot guard, run archives and clean teardown.
- Three layers of network isolation you build yourself: Agensh's filter, a host rule in Docker's `DOCKER-USER` chain, and a pfSense VLAN rule.

## Cost and limits

| Limit | Where | Default |
|---|---|---|
| Tokens per run | Agensh's model proxy refuses calls once spent; the team is warned at 90% | 2,000,000 (`agent_team_max_model_tokens`) |
| Money per month | Provider workspace spend limit, set by you in the provider's console | £10 or less (out of the £50 lab budget) |
| Machine | Memory 16 GB, 4 processors, low processor priority | Off by default |

A 4-agent, 30-minute run on a low-cost model should stay well inside 2 million tokens. This is an estimate, not a measurement: record the real figure from the first run.

## Before the first run (once)

1. **Provider key.** Create a separate workspace or project at the model provider, set a monthly spend limit of £10 or less, and create a key in it. Never reuse a key from anywhere else.
2. **pfSense.** Create the lab VLAN. Rules for that VLAN, in order: allow DNS to the VLAN gateway; allow HTTPS to the provider's API host only (an alias by name, for example `api.anthropic.com`); allow HTTPS to `github.com`, `ghcr.io`, Docker Hub, the Ubuntu mirrors, `registry.npmjs.org` and `pypi.org` while you build images; block everything else, including every private range. Allow SSH into the VLAN from your workstation only.
3. **Local files** (all ignored by Git):
   - `tofu/terraform.tfvars` from `terraform.tfvars.example`, `tofu/backend.tfbackend` from `backend.tfbackend.example`.
   - `ansible/inventory/hosts.yml` from `hosts.example.yml`.
   - `ansible/vault.yml` from `vault.example.yml`, then `ansible-vault encrypt ansible/vault.yml`.

## Build the machine

Dry run first, every time. Nothing below touches the cluster.

```bash
cd 07-agent-team-lab/tofu
export TF_VAR_proxmox_api_token='…'           # from your password manager, never a file
tofu init -backend-config=backend.tfbackend
tofu plan -var running=true                   # check: one machine created, nothing changed or destroyed
tofu apply -var running=true

cd ../ansible
ansible-playbook agent-team.yml --check --diff --ask-vault-pass   # dry run
ansible-playbook agent-team.yml --ask-vault-pass
```

Check the host rule after Ansible: `sudo iptables -S DOCKER-USER` on the machine should end with `DROP` lines for each private range, then `RETURN`.

## Run the smoke test

On the machine, as the `agensh` account (`sudo -iu agensh`):

```bash
source ~/agent-team.env
cd /opt/agensh

# 1. Shared images (no model calls)
sudo docker build -f core/agent/Dockerfile.base       -t agensh-agent-base:pbench    core/agent/
sudo docker build -f core/mini-router/Dockerfile      -t agensh-mini-router:local    core/mini-router/
sudo docker build -f core/board-service/Dockerfile    -t agensh-board:local          core/board-service/
sudo docker build -f core/secret-service/Dockerfile   -t agensh-secret-service:local core/
sudo docker build -f core/docker/bootstrap/Dockerfile -t agensh-bootstrap:local      core/docker/bootstrap/

# 2. The practice task (no model calls)
uv sync --project "$PROGRAMBENCH_REPO" --frozen
uv run --project "$PROGRAMBENCH_REPO" programbench blob sync jgm__pandoc.5caad90
sudo docker pull programbench/jgm_1776_pandoc.5caad90:task_cleanroom_v6

# 3. Check the run settings, build the worker image and write the run profile
python3 -m skills check --skill-config "$SKILL_CONFIG"
JOBS=1 bash tasks/programbench/scripts/pbench_build_pertask_images.sh --skill-config "$SKILL_CONFIG"
bash tasks/programbench/scripts/pbench_gen_env.sh --skill-config "$SKILL_CONFIG"

# 4. Preflight: checks the slice, guard, images and makes ONE small model call
PREFLIGHT_ONLY=1 bash tasks/programbench/scripts/launch_single_node.sh --skill-config "$SKILL_CONFIG"

# 5. The run (spends tokens, up to the cap)
mkdir -p out
setsid nohup bash tasks/programbench/scripts/launch_single_node.sh --skill-config "$SKILL_CONFIG" \
  > out/launch-bls-smoke.log 2>&1 < /dev/null &
```

Watch it: `tail -f out/single-node.driver.log`. To see Gitea and Mattermost, tunnel from your workstation (`ssh -L 8080:127.0.0.1:<port> …`): the stack publishes them on the machine's loopback address only. The ports are in the run profile.

The run ends with `ALL DONE` or `FINISHED WITH ERRORS`. Write a run record in `docs/runs/` as usual: what you predicted, tokens used, the pass rate, what differed and why. No addresses or names in it.

## Stop and tear down

```bash
# On the machine: stop a run early, keeping its data
make -C tasks/programbench/scripts down PROFILE=<profile name from out/>

# From the workstation: power the machine off (it keeps its disk)
cd 07-agent-team-lab/tofu && tofu apply -var running=false
```

**Destroying the machine deletes its disk and every run archive on it.** Copy anything you want to keep first. Then, after checking the plan shows only this machine: `tofu destroy`.

## What is not done yet

- No run has been made, so nothing here is Proven. The token figure above is an estimate.
- The host rule and pfSense rules have not been tested against a live run.
- The `07-agent-team-lab/tofu/.terraform.lock.hcl` file is created on first `tofu init` and should be committed then.
- Pointing a team at a BLS repository needs a runner of your own: Agensh ships a pack for it (`tasks/software_project_example/`) but no runner.
- Routing through LiteLLM or the Go gateway instead of straight to the provider is a later change (see the decision record).
