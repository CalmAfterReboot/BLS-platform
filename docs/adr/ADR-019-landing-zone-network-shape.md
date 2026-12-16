# ADR-019 — Landing-zone network shape and guardrails

| Field | Value |
|---|---|
| **Status** | Accepted (as-built) |
| **Date** | 2026-04 (decision); 2026-12-16 (recorded) |
| **Project** | BLS Project 1 — Azure Landing Zone |
| **Deciders** | BLS DevOps |
| **Kind** | Retrospective — reconstructed from code at `a5e7efa`. Rationale marked *(to confirm)* is inferred |

---

## Context

The landing zone defines the network and policy baseline that later Azure work would sit on. Several shape decisions in `modules/networking` and `modules/security` have no record.

## Decision (as built)

- **Address plan:** hub `10.0.0.0/16`, spoke `10.1.0.0/16`, bidirectional peering.
- **Reserved subnets:** `GatewaySubnet` (/27) and `AzureFirewallSubnet` (/26) created empty, so a VPN gateway or Azure Firewall can be added later without re-addressing. The hub peering sets `allow_gateway_transit = true` in advance.
- **NSGs:** management and workload subnets deny all inbound **and** outbound at priority 4096; Terraform ignores later rule changes (`ignore_changes = [security_rule]`).
- **Policy:** at resource-group scope, Allowed locations (UK South, UK West) and Require a tag on resources (`environment`, `managed_by`). The tag policy's effect is **Deny**, not Audit as the Terraform descriptions say.
- **Diagnostics:** VNet metrics and NSG logs to one Log Analytics workspace (30 days), created inside the networking module.

## Rationale

- Reserving the special subnets avoids a disruptive re-plan when hybrid connectivity arrives. *(to confirm)*
- Deny-all both ways makes every allowed flow an explicit decision. *(to confirm)*
- `ignore_changes` on rules lets rules be added out of band during experiments without Terraform reverting them. *(to confirm — this is the reading of the code, not a recorded reason)*
- RG-scope policy keeps the blast radius of a policy mistake to this project. *(to confirm)*

## Consequences

- Rule drift is invisible: a rule opened in the portal never appears in `terraform plan` or the drift job, which undercuts "deny by default" as a reviewable property. Consider removing `ignore_changes` and managing rules as separate `azurerm_network_security_rule` resources.
- Deny-all outbound means anything placed in the spoke has no egress until rules are added.
- The Deny tag policy blocks creation of untagged resources in the RG, including from the portal.
- `modules/observability` duplicates the workspace and is unused; `modules/compute` is empty.

## Review trigger

First workload placed in the spoke, or first hybrid connection.
