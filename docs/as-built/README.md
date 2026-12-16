# As-built baseline — December 2026

> What this repository actually contains and does, as read from the code at commit `a5e7efa` (30 May 2026), and every design decision that code embodies. Written on 2026-12-16 as a review baseline. Nothing in the infrastructure, charts or workflows was changed to produce it.

## Why this exists

The portfolio moved faster than its documentation. Between April and May 2026 the build reached P1–P5 plus the start of P6, but several decisions were made in code, in a terminal, or in a README troubleshooting section without an ADR. Some docs now describe intentions rather than what was built. This baseline fixes the record before any further roadmap work, so that the next plan starts from what exists.

## How to read it

| Document | What it answers | Read time |
|---|---|---|
| [01-inventory.md](01-inventory.md) | What exists, where in the repo, how it got onto the platform, how strong the evidence is, and the three open P6 PRs that are not on `main` | 10 min |
| [02-decision-register.md](02-decision-register.md) | Every design decision found, with its ADR (existing or retrospective) and whether the code still matches it | 10 min |
| [03-contradictions.md](03-contradictions.md) | Every place where a document says one thing and the code does another, ranked, with a proposed resolution | 15 min |
| [`../adr/`](../adr/) | Existing ADRs, plus the retrospective ADRs added with this baseline (ADR-001 and ADR-020 to ADR-027) | as needed |

## Evidence levels used throughout

| Level | Meaning |
|---|---|
| **Code** | Declared in this repo and applied by a tool (Terraform, Argo CD, Ansible, a workflow). Reproducible from Git. |
| **Manual** | Done by hand; the repo holds only a description or a command in a README. Not reproducible from Git alone. |
| **Claimed** | Stated in a README, ADR or CLAUDE.md, with no code or command found in the repo. |
| **Unknown** | Live state that cannot be read from the repo (for example, whether the Azure landing zone is still deployed). |

## Retrospective ADRs

ADRs marked **retrospective** were written after the fact by reading the code. Their *Decision* and *Consequences* sections describe what the code does. Their *Rationale* sections are partly inferred and are marked **(to confirm)** where the reasoning is a reconstruction; the operator delegated those calls, and [../target-design.md](../target-design.md) settles each one with a verdict. A retrospective ADR that records a decision now judged wrong keeps the status *Accepted (as-built)* and names the ADR or change that should supersede it, so the history stays honest.

## Out of scope

- Fixing anything. Defects found are logged in [03-contradictions.md](03-contradictions.md) with a proposed fix, for separate pull requests.
- Live-state verification. Items marked **Unknown** need a check against the cluster or the Azure subscription.
- The 24-month roadmap. This baseline is its input, not part of it.
