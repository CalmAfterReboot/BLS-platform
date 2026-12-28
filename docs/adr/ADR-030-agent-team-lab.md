# Run the Agensh multi-agent lab on its own machine, off the cluster

**Date:** 2026-12-23
**Status:** Proposed

## Context

[Agensh](https://github.com/microsoft/Agensh) is a research harness from Microsoft Research (MIT licence, version 1.5, December 2026). It runs a team of AI coding agents (Claude Code, Codex, Copilot or Pi), from 1 to 1,024 of them, that split one goal into tasks, claim them, review each other's work and merge it, with no central controller. Each team is one Docker Compose stack: Gitea for the code, Mattermost for messages, MySQL, a shared notes service, an identity service, a model proxy and an outbound allowlist filter, plus one container per agent.

The operator wants hands-on time with it. The things worth learning are its isolation design and operating a stack like it, not its benchmark scores:

- Agents never hold the model key. A proxy adds it on the way out, counts tokens and refuses calls once a cap is spent.
- Agents have no direct network. Only the proxy can reach the model provider.
- The agents run code they wrote themselves, so the machine has to be treated as untrusted.

It needs Docker with Compose, systemd with control groups version 2, and passwordless `sudo`. It is not built for Kubernetes.

## Decision

1. One virtual machine, `07-agent-team-lab/`, built by OpenTofu and Ansible. It is off by default and never starts at host boot.
2. It is not part of the cluster and Argo CD never manages it. Nothing in `07-agent-team-lab/` is applied by a pipeline.
3. It sits on its own VLAN. pfSense lets that VLAN reach only DNS and the model provider over HTTPS. The operator's workstation may reach it over SSH.
4. On the machine, a rule in Docker's `DOCKER-USER` chain stops any container opening a connection to a private address range (home network, cluster, Proxmox). Containers can still talk to each other.
5. The model is reached directly at the provider, with a key from a provider workspace that has a monthly spend limit. Agensh's proxy also enforces a token cap on every run (2 million tokens by default).
6. The first run is the published 4-agent smoke test on one ProgramBench task, cut to 30 minutes, on a low-cost model.
7. It is an optional extra in the roadmap. It runs alone, with the other labs off.

## Reasons

- Docker Compose with host-level `sudo` does not belong in a cluster that holds the platform's secrets. A separate machine keeps the blast radius to one disposable VM.
- Three layers stop agents reaching the home network: Agensh's own filter, the host rule and pfSense. Any one can fail without exposing anything.
- Two caps stop runaway cost. The proxy cap ends a run, and the provider limit ends the month. Neither depends on the other.

## Alternatives considered

- **Route through the cluster's LiteLLM.** It only serves small local models today, which cannot drive a coding agent usefully, and LiteLLM's per-key budgets need a database the design removed. Opening LiteLLM to the lab VLAN would also mean a cluster change that Argo CD applies straight away. This can be added later, after the Go gateway replaces the FastAPI one.
- **Local models through Ollama.** They cost nothing but are too weak to drive Claude Code or Codex. Useful only to prove the stack starts.
- **Run it in Kubernetes.** Agensh starts its own containers through the Docker socket, which would mean a privileged pod. Rejected.
- **Do not run it, only study it.** Still possible. The machine costs nothing while it is off.

## Consequences

- Up to 16 GB of memory and 4 processors while it runs. It must not run beside a timed drill or the Kubernetes switch-over.
- Image builds need the internet. The host rule blocks only private ranges, so builds still work. pfSense is what limits public destinations.
- The `agensh` account on the machine is root-equivalent there. That is accepted because the machine holds one provider key and nothing else.
- Agensh is pinned to a commit and moved only by pull request.
- Model spend comes out of the £50 monthly lab budget. Set the provider limit to £10 or less.

## Threat model

**What is trusted differently:** code written by AI agents runs on a home machine, and that machine holds a key to a paid service.

| Question | Threat | Protection | Proof (run record) |
|---|---|---|---|
| Can someone pretend to be another? (spoofing) | An agent uses another agent's Gitea or Mattermost account | Agensh's identity service gives each agent its own short-lived account and rotates it when the agent retires | |
| Can something be changed unnoticed? (tampering) | An agent changes the host or another stack | Each stack has its own Compose project and networks. Agents have no Docker socket: only Agensh's optional CI runner gets one, and the smoke run does not use it. The machine is rebuilt from code | |
| Can someone deny what they did? (repudiation) | Unclear which agent made a change | Every change is a Gitea commit or pull request by a named agent; Agensh keeps each agent's session archive | |
| Can something private be read? (information disclosure) | An agent reads the provider key, or reaches the home network | The key lives only in the proxy; workers get a placeholder. Containers cannot reach private ranges (host rule), and the VLAN reaches only the provider (pfSense) | |
| Can it be made unavailable? (denial of service) | A run uses all memory or processor time and slows the cluster | Agensh's memory slice caps stacks at 80% of the VM; low processor priority in OpenTofu; the VM is off unless in use | |
| Can someone gain more rights? (elevation of privilege) | Agent code escapes its container to the host | Worker containers are not privileged, and the Gitea and Mattermost pages are published on the machine's loopback address only. Even with the host taken, the VLAN reaches nothing private, and the VM can be destroyed and rebuilt | |

**Controls:** row added to `docs/controls.md`.

## Review trigger

- Agensh changes how workers reach the network or the model.
- The model route moves to LiteLLM or the Go gateway.
- A run needs more than 4 agents or more than 2 hours.
