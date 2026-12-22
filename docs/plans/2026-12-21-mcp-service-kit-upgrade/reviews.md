# Reviews · Upgrade mcp-service-kit to v0.4.1

## 2026-12-21 · design-review · plan · round 1 · changes-requested
Reviewers: fresh reader ✅ · codebase fit ✅ · zoom out ✅ (run sequentially in separate fresh contexts)

Commit reviewed: `d8211329e07699cb2427fbf75f30444e4febc94e`
Raw reports: `docs/reviews/2026-12-21-mcp-service-kit-upgrade/raw/design-review-01-fresh-reader.md`, `design-review-01-codebase-fit.md`, `design-review-01-zoom-out.md`

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| F1 | Major | fresh reader, codebase fit, zoom out | Provider `ToolError`s still used `from e`, so kit 0.4.1 would classify them `internal_error` instead of R6's `tool_error` | fixed: D4, notes d4, phase 02 task 2.3 |
| F2 | Major | fresh reader, codebase fit, zoom out | `geocode_location` had no request validation for empty/whitespace/over-100-character locations | fixed: R6, D3, phase 02 tasks 2.1–2.4 (`LocationRequest`/`GeocodingRequest`, tests) |
| F3 | Major | fresh reader, zoom out | The boundary between `invalid_arguments` (FastMCP signature validation) and `tool_error` (handler/request validation) was unstated | fixed: R6, D4, notes d4 |
| F4 | Major | fresh reader, codebase fit, zoom out | Model consolidation was partially specified and would break `tests/test_weather_service.py` imports | fixed: D3, notes d3, phase 02 task 2.1 (re-export every previously public name; modules named) |
| F5 | Major | fresh reader, codebase fit, zoom out | CLI `--tool-discovery dynamic` and `MCP_AUTH_ENABLED=false` paths were not required in tests | fixed: R2/R3/R7, phase 01 tasks 1.2–1.3 |
| F6 | Major | fresh reader, codebase fit | The server-side `/mcp` endpoint mechanism was unstated | fixed: Terms, notes d1, R3 (FastMCP default path, no server config) |
| F7 | Major | fresh reader | "Memory/none cache paths" in R7 were never defined | fixed: Terms (`cache paths`), notes d6, phase 03 task 3.1 |
| F8 | Major | fresh reader | Summary claimed a clean-checkout smoke check with no requirement/step defining it | fixed: R7 smoke scenario, phase 03 task 3.5 |
| F9 | Major | fresh reader | Version bump to 0.4.0 had no check | fixed: D7, phase 03 task 3.4, `tests/test_versions.py` |
| F10 | Major | fresh reader, codebase fit, zoom out | R5 said geocoding service returns canonical feature response, but it returns `LocationData` | fixed: R5, phase 02 task 2.2 (map `LocationData` → `GeocodingResponse` with `Coordinates`) |
| F11 | Minor | codebase fit, zoom out | Docs task scope was narrower than its verification; stale examples in K8s READMEs, `setup-dev.sh`, `test-mcp.sh`, embedded config | fixed: R8 launch docs list, phase 01 task 1.4, phase 03 task 3.3 |
| F12 | Minor | codebase fit, zoom out | Compose host port 3001 contradicted the documented `/mcp` URL using 3000 | fixed: R4, phase 01 task 1.4 (compose uses 3001; local runs 3000) |
| F13 | Minor | zoom out | Rollout/rollback did not cover old-tag incompatibility with `--tool-discovery`, pre-tag window, or runtime deployment references | fixed: Rollout & rollback |
| F14 | Minor | codebase fit, zoom out | Outbound HTTP guard suggested patching `aiohttp.ClientSession`, which does not intercept `from aiohttp import ClientSession` bindings | fixed: D6, notes d6, phase 03 task 3.1 (patch imported bindings + self-test) |
| F15 | Minor | codebase fit, zoom out | R1 version resolution had no automated test | fixed: phase 01 task 1.1 (`tests/test_versions.py`) |
| F16 | Minor | fresh reader, zoom out | Unlicense correction had no decision distinguishing it from a license change | fixed: D7, R8 |
| F17 | Minor | fresh reader, codebase fit | R4/R6/R7/R8 readability and multiple rules in one scenario; launch-path inventory mismatches | fixed: R4/R6/R7/R8 split; R4 covers `.vscode/mcp.json` as URL only |
| F18 | Minor | fresh reader, codebase fit | `/mcp` location list, `AppConfig`/`BaseServerConfig` relation, and notes.md discoverability were unclear | fixed: Terms, D2/D3, notes link in Links; notes.md linked from plan.md |
| F19 | Nit | fresh reader, codebase fit, zoom out | `rg /mcp` matched `/mcp/`; compose comment URL; run-server flag order; mypy does not check `tools/`; notes test count; optional-dev pytest-asyncio duplication; AGENTS status line; `.vscode` flags wording | fixed: phase 01 task 1.4, phase 03 tasks 3.2/3.5, notes d6; `run-server.sh` defaults before `"$@"`; `tests/test_versions.py` covers metadata |

All Blocker/Major findings are fixed in the revised plan; round 2 reruns the three lenses that raised them.
