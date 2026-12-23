# Terraform for all infrastructure, with state in Azure Storage

**Status:** Accepted, as built · **Decided:** April 2026 · **Recorded:** 16 December 2026 · **Project:** all

Written afterwards, from the code at commit `a5e7efa`. Reasons marked *(to confirm)* are reconstructed.

## Context

The platform creates things in three places: Azure, Proxmox and Cloudflare. Each needs code that describes the result, shared state, and a way to review changes. A diagram source already mentioned this record, but the file did not exist.

## Decision

Use Terraform everywhere, with state in Azure Storage. The storage account's name is kept in a file Git ignores. Provider versions: Azure `~> 3.100` and `~> 3.110`, Proxmox `0.66.3`, Cloudflare `~> 4.52`.

Only `projects/01-landing-zone` runs through a pipeline. The rest is applied from the operator's workstation.

## Reasons

- One tool and one place for state across three providers is simple to work with. *(to confirm)*
- Azure Storage was already there, and it locks state without anything extra. *(to confirm)*
- Terraform reaches Proxmox and Cloudflare, which Bicep cannot.

## Alternatives considered

- **Bicep:** Azure only, so a second tool would be needed.
- **OpenTofu:** compatible, not chosen. *(to confirm: no record that it was considered)*
- **State on the workstation:** rejected, because losing one machine would lose the state.

## Consequences

- One way of working and one set of checks.
- Three of the four sets of code have no plan in a pipeline, so only the operator sees changes before they happen.
- The Cloudflare tunnel secret and the Proxmox credentials pass through state. Access to the state storage is therefore the real protection for them.
- The Azure provider is behind by a major version.

## Review trigger

A second operator, or moving more of the code into a pipeline.
