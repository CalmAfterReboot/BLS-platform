# ADR-031: Manage Proxmox through a private GitHub pipeline

**Status:** Proposed

## Context

Machines are made by hand in the Proxmox web interface or from code run on the
workstation. The operator wants to add and grow them without signing in, without
weakening the home network. The target design already places this pipeline in a
private repository with a limited token.

## Decision

A form in the private repository edits a machine list, a runner at home plans
it, and a second, manual run applies the saved plan. The public repository holds
the code; the private one holds values and calls it at a pinned commit.

## Alternatives

- **Buttons on the website holding a Proxmox key.** A web flaw would become
  control of the host. A later page may start these workflows instead, holding
  no infrastructure key.
- **Publish the Proxmox web interface through a tunnel.** Still clicking, and it
  exposes the management interface.
- **GitHub-hosted runners over a tunnel.** Needs a stored route into the network.

## Consequences

The GitHub account becomes as sensitive as the Proxmox administrator for virtual
machines. State sits on the runner until it moves to Azure Storage.
