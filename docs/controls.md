# Control mapping

Links each decision record to three public security frameworks. **This is a mapping, not a claim of compliance or certification.**

- **Cybersecurity Framework:** version 2.0, from the United States National Institute of Standards and Technology. Give the category, for example `PR.AA`.
- **ISO 27001:** the 2022 edition, Annex A. Give the control, for example `A.8.5`.
- **Cyber Assessment Framework:** from the United Kingdom National Cyber Security Centre. Give the outcome, for example `B2.a`.
- **Status:** *Designed* (written down), *Built* (in code and deployed), or *Proven* (a run record in `docs/runs/` shows it working). *Proven* needs a link.

Check each reference against the published framework before adding a row. Rows are added with each new decision record; nothing is mapped yet.

| Decision record | What it protects | Cybersecurity Framework | ISO 27001 | Cyber Assessment Framework | Status | Proof |
|---|---|---|---|---|---|---|
| [ADR-030](adr/ADR-030-agent-team-lab.md) | Home network, cluster and Proxmox from code written and run by AI agents | PR.IR | A.8.22 | B4.a | Designed | |
