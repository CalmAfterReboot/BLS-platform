# Shape and rules of the landing zone network

**Status:** Accepted, as built · **Decided:** April 2026 · **Recorded:** 16 December 2026 · **Project:** 1, Azure landing zone

Written afterwards, from the code at commit `a5e7efa`. Reasons marked *(to confirm)* are reconstructed.

## Context

The landing zone sets the network and policy that later Azure work builds on. Several choices in `modules/networking` and `modules/security` have no record.

## Decision

- **Addresses:** hub `10.0.0.0/16` and spoke `10.1.0.0/16`, linked both ways.
- **Reserved subnets:** `GatewaySubnet` (/27) and `AzureFirewallSubnet` (/26) exist but are empty. `allow_gateway_transit` is already on.
- **Network security groups:** all traffic in **and out** is blocked. Terraform ignores later rule changes (`ignore_changes = [security_rule]`).
- **Policy:** only UK South and UK West are allowed, and `environment` and `managed_by` tags are required. The tag policy **refuses** untagged resources, although its description says it audits them.
- **Logs:** network metrics and security group logs go to one workspace for 30 days.

## Reasons

- Reserving the subnets avoids changing addresses later. *(to confirm)*
- Blocking everything makes each allowed flow a decision. *(to confirm)*
- Ignoring rule changes allows experiments in the portal without Terraform undoing them. *(to confirm)*
- Policy on one resource group limits the damage from a mistake. *(to confirm)*

## Consequences

- A rule opened in the portal never appears in a plan, which weakens "blocked by default". Consider tracking each rule in Terraform.
- Nothing in the spoke can reach anything until rules are added.
- Untagged resources cannot be created in the resource group, even in the portal.
- `modules/observability` repeats the log workspace and is unused. `modules/compute` is empty.

## Review trigger

The first workload in the spoke, or the first connection to another network.
