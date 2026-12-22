---
status: accepted
date: 2026-12-21
supersedes: null
plan: docs/plans/2026-12-21-mcp-service-kit-upgrade
---

# ADR-0002: Typed tool outputs with the kit structured error contract

## Context

The tools used to return plain dictionaries, so nothing validated their results against an
advertised schema and duplicate model classes had drifted apart. mcp-service-kit v0.4.1 validates
typed tool results against `outputSchema` and normalizes failures into structured error codes
(`invalid_arguments`, `tool_error`, `internal_error`). Its classifier maps a `ToolError` with an
explicit `__cause__` to `internal_error`, so provider failures must be raised without a cause while
diagnostics stay in logs. We chose a single canonical model set and fixed safe error messages over
untyped dicts and exception text on the wire.

## Decision

We will return canonical Pydantic feature models directly from both tools, keep `LocationRequest`
validation in the shared layer, and raise `ToolError` with fixed safe messages and `from None` so
kit error classification stays deterministic.

## Consequences

- Tool outputs gain `structuredContent` validated against `outputSchema`; JSON field names stay stable.
- Adding a provider failure branch requires using the fixed service-unavailable messages and no
  explicit cause; a broad validation catch must not cover response construction.
- `mcp_weather/models.py` remains a compatibility re-export module; new code imports canonical
  feature and shared modules.
