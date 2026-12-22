## Findings

### Major

**M1 — Provider error-path tests can bypass the exact code the risk depends on**
**Where:** `docs/plans/2026-12-21-mcp-service-kit-upgrade/plan.md` — Risks; `phases/02-typed-tool-contracts.md` tasks 2.3–2.4; `notes.md` d6.
**What is wrong:** The contract tests are specified to monkeypatch `WeatherService.get_weather` / `GeocodingService.get_location_coordinates` to "return models or raise". A mocked service method that simply raises `ToolError("Geocoding service unavailable")` with `__cause__ is None` will pass even if the provider code still does `raise ... from e` (which kit classifies as `internal_error`) or still puts upstream text in the message. The plan's stated risk explicitly relies on R6 tests catching the `from e` cause rule, but the described test seam never executes the provider `except ClientError` / non-200 / generic-exception branches.
**Evidence:** `notes.md:114-116` ("monkeypatch `WeatherService.get_weather` / `GeocodingService.get_location_coordinates` to return models or raise"); `plan.md:225-226` ("Kit error classification turns `ToolError` with a cause into `internal_error` → R6 tests assert exact codes"); provider raise sites at `mcp_weather/weather_service.py:211,221,224` and `mcp_weather/geocoding_service.py:232,239,394,397`.
**Mitigation:** Require provider-level tests using a fake `ClientSession`/response for (a) non-200 with upstream body, (b) `ClientError`, and (c) unexpected exception, asserting the wire `error.code == "tool_error"` and the exact fixed message with no body/location text. Keep service-mock tests only for the wire/tool contract layer.

### Minor

**N1 — Provider failure sites are not mapped explicitly to the four fixed messages**
**Where:** `plan.md` D4/R6; `phases/02-typed-tool-contracts.md` task 2.3.
**What is wrong:** D4 lists only `"Invalid location"`, `"Location not found"`, `"Geocoding service unavailable"`, `"Weather service unavailable"`, but the current code has additional message literals (`"Location not found: {location}"`, `"Geocoding failed: {text[:100]}"`, `"Weather fetch failed: {text[:100]}"`, `"Weather service error"`, `"Geocoding service error"`). Task 2.3 only says to replace messages quoting raw location or upstream text, so a generic-exception branch could remain `"Weather service error"` and not match R6's fixed message. All provider failure sites must map to `"Weather service unavailable"` or `"Geocoding service unavailable"`.
**Evidence:** `plan.md:182-183`; `mcp_weather/weather_service.py:211,224`; `mcp_weather/geocoding_service.py:232,397`.

**N2 — R4 launch-path verification is manual, but Risks claims R4 tests exist**

**Where:** `plan.md` Risks and R7; `phases/01-kit-and-transport.md` task 1.4.
**What is wrong:** Risks says "R3/R4/R7 tests and the recorded phase 03 smoke check cover refusal, env overrides, and startup", while R7's suite coverage list omits R4 and task 1.4 verifies launch files only with `rg`. No automated test protects the security-relevant rule that every HTTP launch path passes `--no-auth`/sets `MCP_TOOL_DISCOVERY`. Also task 1.4's wording "every launch path has `--no-auth`" is false for the URL-only `.vscode/mcp.json`.
**Evidence:** `phases/01-kit-and-transport.md:45-50`; `plan.md:120-147,223-224`; `.vscode/mcp.json:12`.

**N3 — `examples/README.md` is excluded from the launch-doc update list and stale-pattern checks**

**Where:** `plan.md` Terms "launch docs"; R8; `phases/03-tests-docs-release.md` task 3.3.
**What is wrong:** R8 says "launch docs and example files" document `--no-auth`, discovery, typed models, and structured errors, but `examples/README.md` is absent from the Terms list and task 3.3 edit list. It currently shows HTTP launch commands with `--mode http` and no `--no-auth` (`examples/README.md:62,70`), so an operator copying them gets a startup refusal after the upgrade.
**Evidence:** `examples/README.md:62,70`; `plan.md:81-82,143-147`; `phases/03-tests-docs-release.md:36-42`.

**N4 — Compose host-port documentation remains contradictory**

**Where:** `plan.md` R4; `phases/03-tests-docs-release.md` task 3.3.
**What is wrong:** R4 fixes compose's documented host port to `3001` and local runs to `3000`, but `README.md` and `QUICKSTART.md` still tell users... `http://localhost:3000/mcp/`, while `compose.yaml` publishes `${MCP_PORT:-3001}:3000`. Task 3.3's verification only checks `/mcp/` absence, not the port.
**Evidence:** `compose.yaml:35`; `README.md:64,76`; `QUICKSTART.md:37-41,65`.

**N5 — D5 and R4 disagree on how Kubernetes disables auth**

**Where:** `plan.md` D5 vs R4 and phase 01 task 1.4.
**What is wrong:** D5 says every HTTP launch path passes `--no-auth` or sets `MCP_AUTH_ENABLED=false` in Kubernetes env, while R4/task 1.4 require both Kubernetes manifests to pass `--no-auth`. An implementer could follow D5 literally and set only the env var, failing R4.
**Evidence:** `plan.md:110` vs `plan.md:188-190`; `phases/01-kit-and-transport.md:45-48`.

**N6 — Outbound-HTTP guard can break its own contract tests**

**Where:** `plan.md` D6; `notes.md` d6; phase 03 task 3.1.
**What is wrong:** `geocode_location` opens `async with ClientSession() as session:` before calling the (monkeypatched) service method (`mcp_weather/features/geocoding/tool.py:35-36`). If the global guard patches the imported `ClientSession` to raise on construction/entry, contract tests and cache-hit tests with a mocked service fail before reaching the stub. The guard must fail only on an actual request, or the tool must stop creating a session when the service is mocked; the plan specifies neither.
**Evidence:** `mcp_weather/features/geocoding/tool.py:35-36`; `plan.md:197-200`.

**N7 — Rollout's post-tag reference update and rollback are not concrete**

**Where:** `plan.md` Rollout & rollback.
**What is wrong:** The plan says "update deployment image/tag references to v0.4.0 then" but assigns no file list or task; the Kubernetes manifests run unpinned `git+https://github.com/geosp/mcp-weather` and `image: ghcr.io/geosp/mcp-weather:master`, so there is no identified deployable reference to update. Rollback says revert the phase merges and redeploy previous references, but any post-merge manifest pin to `v0.4.0` must also be reverted, and reverts on `master` must go through a PR/`ci-ok` per `AGENTS.md`.
**Evidence:** `plan.md:233-242`; `examples/kubernetes/manifests/mcp-dynamic/02-deployment.yaml:30-40`; `AGENTS.md` workflow rules.

**N8 — Ambiguous `ValidationError` class to catch in handlers**

**Where:** `notes.md` d4; phase 02 task 2.3.
**What is wrong:** The same unqualified term `ValidationError` is used first for FastMCP input-schema validation (`invalid_arguments`) and then for the handler catching the request model's error (`pydantic.ValidationError`). Catching FastMCP's `ValidationError` would not catch the request model's pydantic error, and a body-raised pydantic error is tagged by FastMCP as `_ToolBodyError`, not mapped to `invalid_arguments`. The existing `except ValueError` catches pydantic validation errors because `pydantic.ValidationError` subclasses `ValueError`.
**Evidence:** `notes.md` d4; `features/hourly_weather/tool.py:52-55`; installed `fastmcp/tools/function_tool.py`.
**Fix:** Specify `pydantic.ValidationError` explicitly and replacing/ordering the existing `except ValueError` branch.

### Nits

- Phase 2 task 2.4 lists `uv lock --check` before `uv lock`, which cannot pass after adding `pytest-asyncio`; reorder.
- Phase 3 task 3.4 changes `pyproject.toml` version without saying `uv all-lock`, although `uv sync --locked`/`uv lock --check` fail until relocked.
- `notes.md` d3 lists `mcp_weather/features/geocoding/models.py` and `features/geocoding/models.py` as two duplicate files; the second is a duplicate reference.
- `README.md` says installation "pulls mcp-service-kit v0.1.0"; no task updates this stale version reference.
- `.vscode/mcp.json` comment still says the HTTP server starts with `uv run mcp-weather --mode http`; no task explicitly updates that comment after `--no-auth` becomes mandatory.
- `plan.md` Terms (`model roles`) says component names mirror JSON fields; the class names (`WeatherResponse`, `Coordinates`) are schema definitions, not JSON field names.
