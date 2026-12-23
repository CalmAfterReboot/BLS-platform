# The platform as it is today

> What this repository contained and did on 30 May 2026 (commit `a5e7efa`), read from the code, with every design decision that code embodies. Written on 16 December 2026. Nothing in the infrastructure, charts or workflows was changed to produce it.

## Why this exists

The build moved faster than its documentation. Between April and May 2026 several decisions were made in code, in a terminal, or in a troubleshooting note, without a decision record. Some documents describe intentions and not what was built. This corrects the record, so that the next plan starts from what exists.

## How to read it

| Document | What it answers |
|---|---|
| [Inventory](01-inventory.md) | What exists, where it is, how it got onto the platform, and how strong the evidence is |
| [Decision register](02-decision-register.md) | Every design decision found, its decision record, and whether the code still matches it |
| [Mismatches](03-contradictions.md) | Every place where a document says one thing and the code does another, with a proposed fix |
| [Decision records](../adr/) | The original records, plus nine written afterwards |

## Evidence levels

| Level | Meaning |
|---|---|
| **Code** | Declared here and applied by a tool. It can be reproduced from Git |
| **Manual** | Done by hand. The repository holds only a description or a command |
| **Claimed** | Stated in a document, with no code or command found |
| **Unknown** | Live state that cannot be read from the repository, such as whether something is still running |

## Decision records written afterwards

Nine records were written in December 2026 by reading the code. Their decisions and consequences describe what the code does. Some of the reasons are reconstructed and marked **(to confirm)**; the [target design](../target-design.md) settles each one with a verdict. A record of a decision now judged wrong keeps its status and says what should replace it, so the history stays honest.

## Not covered

- Fixing anything. Faults are listed as [mismatches](03-contradictions.md) and fixed in separate pull requests.
- Checking what is live. Rows marked **Unknown** need a check on the cluster or in Azure.
