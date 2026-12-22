## From the Summary

The change upgrades the weather MCP server from `mcp-service-kit` v0.1.0 to v0.4.1 to gain typed output validation, structured errors, and the kit's discovery interface. The server retains its two tools, defaults to eager discovery, returns typed outputs with unchanged field names, and explicitly disables authentication on HTTP launch paths while targeting `/mcp`. The main risks are missing a launch path, network-reaching tests, incorrect error codes, FastMCP drift, and stale docs, all addressed by tests and a clean-checkout smoke check.

## From the whole plan

The plan configures the kit's auth refusal, discovery override, typed output schemas, and structured error envelopes; moves duplicate models to canonical feature/shared modules; updates launch paths, docs, client script, tests, and release version; and adds offline tests plus a manual smoke check. Rollout is staged in three PRs with owner-owned tagging and rollback that reverts the phase merges.

## How the existing system works, per this plan

The project pins `mcp-service-kit` v0.1.0 and package version 0.3.0, exposes `get_hourly_weather` and `geocode_location`, duplicates model classes across modules, returns dictionaries from tools, and lacks config/server tests. The plan states the server defines no auth provider and relies on gateway/network protection; stale `/mcp/`, MIT, and "Dictionary" wording exists in docs.

## Summary vs plan

- **Major — Summary vs Rollout & rollback:** Summary omits the pre-tag/compatibility hazard around `MCP_WEATHER_VERSION` and old images; the rollout section explains the order and why old tags cannot be used. (Fixed in revision: launch paths no longer pass `--tool-discovery` CLI flag; rollout now documents pre-tag behavior and reverts via PR.)
- **Minor — Summary vs Terms/R4:** "passes explicit no-auth and `/mcp` through every HTTP path" implies `.vscode/mcp.json` carries flags; it is URL-only and `/mcp` is FastMCP's default path. (Fixed: R4 separates server launch paths from the URL-only VS Code config.)

## Unparaphraseable sections

None.

## Unexplained project-specific terms or components

- **Minor — Terms/D3/R5:** Model roles and `LocationData` vs `GeocodingResponse` are named without explaining fields. (Fixed in revision: model roles added; notes d3 details layout.)
- **Minor — D4/R6:** Error-code taxonomy and fixed message values were not fully stated. (Fixed: D4/R6 list exact messages and layer boundaries.)
- **Minor — Terms/R4/R8:** The exact Kubernetes manifest paths and launch-doc set were only descriptive. (Fixed in revision: names expanded; phases list exact paths.)
- **Minor — D5/Non-goals:** Gateway/network protection is named without a mechanism. (Fixed: D5/Assumptions state loopback compose default, cluster gateway, and localhost smoke check.)

## Disconnected parts

- **Major — D5/Non-goals/R3–R4:** Gateway protection had no verification mechanism. (Fixed: D5/Assumptions + R4 compose loopback default + smoke check localhost.)
- **Major — Rollout vs R4/D1:** Pre-tag images and `MCP_WEATHER_VERSION` handling were vague. (Fixed: launch paths no longer add `--tool-discovery`; Rollout states unset runs checkout, manifests follow default branch, owner tags v0.4.0.)
- **Major — R2 vs R4/D2:** Launch paths hardcoded `--tool-discovery eager`, conflicting with env/CLI overrides and precedence. (Fixed: launch paths pass no `--tool-discovery`; they set `MCP_TOOL_DISCOVERY` env default; D2 explains precedence.)
- **Major — R6 vs D4:** Unexpected handler exceptions had no stated mechanism. (Fixed: R6/D4 state kit error normalization produces `internal_error` for uncaught exceptions.)
- **Minor — R6/D4:** Fixed safe messages were referred to without values; now listed.
- **Minor — R7 cache paths:** Now defined in Terms and tied to cache compatibility tests.
- **Minor — D1–D6/Phases:** Notes links added and task counts are in phase files.

## Readability

- **Minor — Rollout & rollback:** Long compatibility sentence split and clarified (updated in revision).
- **Minor — D4:** Cause rule repeated in two phrasings; rewritten to one statement.
- **Minor — D6:** Guard description named modules and the self-test; clarified in revision.
- **Minor — R4/R7/R8:** Rules split into separate bullets.
- **Nit — Rollout/Impact:** Duplicate cache statements trimmed in revision.
- **Nit — R5:** Field list retained as separate clause; acceptable.
