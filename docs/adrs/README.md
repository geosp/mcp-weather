# Architecture decision records

ADRs record decisions that should outlive the plan that made them. `impl-plan` proposes them when a
plan closes and writes them from its ADR template as `NNNN-<slug>.md`, numbered one past the highest
existing ADR.

- Never edit an accepted ADR. A changed decision gets a new ADR that supersedes it.
- Smaller decisions, and decisions made outside a plan, go in the [decision log](../decision-log.md).

## Accepted ADRs

- [ADR-0001](0001-eager-tool-discovery-default.md) — Default to eager tool discovery for the two-tool catalog
- [ADR-0002](0002-typed-tool-outputs-and-structured-errors.md) — Typed tool outputs with the kit structured error contract
- [ADR-0003](0003-auth-less-http-behind-gateway.md) — Auth-less HTTP behind the gateway with explicit no-auth
