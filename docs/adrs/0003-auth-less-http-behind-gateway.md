---
status: accepted
date: 2026-12-21
supersedes: null
plan: docs/plans/2026-12-21-mcp-service-kit-upgrade
---

# ADR-0003: Auth-less HTTP behind the gateway with explicit no-auth

## Context

The server has no identity provider and relies on the deployment gateway or network for access
control. mcp-service-kit v0.4.1 refuses to start HTTP without an auth provider unless `--no-auth`
or `MCP_AUTH_ENABLED=false` is passed, and this repository's launch paths previously omitted those
settings. Defaulting auth off silently would hide accidental public exposure; adding a JWT or
identity provider is out of scope for a public weather service behind agentgateway. We chose
explicit no-auth flags in every launch path while keeping `BaseServerConfig.auth_enabled=True`.

## Decision

We will keep the server without an auth provider, require `--no-auth` (or `MCP_AUTH_ENABLED=false`)
for HTTP startup, serve MCP at `/mcp`, and keep compose's loopback publish default and gateway
protection for cluster deployments.

## Consequences

- A launch path that forgets `--no-auth` fails fast instead of serving unexpectedly.
- Operators exposing HTTP outside loopback must rely on the gateway/network; this repository does
  not verify that external protection.
- Adding server-side auth later means implementing `create_auth_provider()` and removing the
  explicit no-auth assumptions from launch paths and docs.
