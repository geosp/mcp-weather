Reviewed `plan.md`, the three phase files, `notes.md`, `reviews.md`, and the current implementation. Round-1 findings recorded as fixed were treated as closed. No Blockers found; the main gaps are in test coverage of the provider error paths and in the docs/verification inventory.

## Findings

### 1. Major — Provider error translation is not tested at the provider layer

**Where:** Phase 02 tasks 2.3 and 2.4; `notes.md` d6; R6/R7.

Task 2.4 and `notes.md` d6 describe tests that monkeypatch `WeatherService.get_weather` and `GeocodingService.get_location_coordinates`. Those tests bypass the provider code in `weather_service.py` and `geocoding_service.py` where the unsafe messages and `from e` causes currently live:

- `mcp_weather/weather_service.py:211`, `:221`, `:224`
- `mcp_weather/geocoding_service.py:232`, `:239`, `:394`, `:397`

If those provider methods are replaced by mocks that directly raise `ToolError`, the tests can pass while the real provider still leaks upstream text or keeps `__cause__`, which would produce the wrong wire code. Task 2.3 says “focused tests call both tools with invalid and failing upstream paths” but does not require exercising the HTTP/provider branches rather than mocked service methods.

**Fix:** Add explicit provider-level tests using a fake aiohttp session/response (or patched `ClientSession` that raises `ClientError` / returns non-200) for both services, asserting `ToolError.__cause__ is None`, the fixed safe message, and no raw location/upstream text. Keep the wire contract tests separate.

### 2. Major — Contract tests must use the kit-created app, not a bare FastMCP server

**Where:** Phase 02 task 2.4; `notes.md` d6; `mcp_weather/server.py:91-100`.

`notes.md` d6 permits building the app with `WeatherMCPService.register_mcp_tools()` “or the server's `create_mcp_app()`”. `register_mcp_tools` only registers tools on a passed-in `FastMCP`; a bare FastMCP server does not provide the kit's output-validation, dynamic-discovery, or structured-error middleware. Such tests cannot exercise `search_tools`/`call_tool`, output schema validation, or the `invalid_arguments`/`tool_error`/`internal_error` envelopes required by R5/R6.

**Fix:** Require task 2.4 to build the app through the kit server/app factory (`WeatherMCPServer.create_mcp_app()` or the kit equivalent) with the test config/service, and remove the bare-`FastMCP` option from `notes.md`.

### 3. Minor — Generic provider error messages are not mapped to fixed messages

**Where:** Phase 02 task 2.3; D4; R6; `weather_service.py:222-224`; `geocoding_service.py:395-397`.

Task 2.3 says to replace provider messages that quote raw location/upstream text and remove `from e`. The generic branches currently raise `ToolError("Weather service error")` and `ToolError("Geocoding service error")`, which are not in D4's fixed-message list. After changing `from e` to `from None`, those branches would still produce `tool_error` with non-fixed text, contrary to R6's exact-message requirement for upstream failures.

**Fix:** State explicitly that every provider failure branch uses `"Weather service unavailable"` / `"Geocoding service unavailable"` (or an unexpected internal exception propagates to `internal_error`), and align tests.

### 4. Minor — `.vscode/mcp.json` role and verification wording contradict

**Where:** Terms “HTTP launch path”; R4; Phase 01 task 1.4; Phase 03 task 3.3; `.vscode/mcp.json:12`.

R4 and task 1.4 include `.vscode/mcp.json`, and it currently contains `http://localhost:3000/mcp/`. Phase 01 task 1.4 does not name `.vscode/mcp.json`; phase 03 task 3.3 omits it, even though its `rg` verification includes `.vscode`. Also, task 1.4 says "every launch path has `--no-auth`", which cannot apply to the URL-only `.vscode/mcp.json`.

**Fix:** Add `.vscode/mcp.json` explicitly to task 1.4 or 3.3 and scope `--no-auth` checks to server launch paths.

### 5. Minor — Docs update and verification still leave stale launch guidance

**Where:**
- `examples/README.md:16,62,70` has `uvx ... mcp-weather --mode http` examples without `--no-auth`.
- `mcp_weather/server.py:9` and `mcp_weather/__init__.py:15` document `mcp-weather --mode http --port 3000` without `--no-auth`.
- `tools/test_weather_mcp_client.py:8` documents `uv run mcp-weather --mode http` without `--no-auth`.
- `README.md:26` still says it pulls mcp-service-kit v0.1.0.
- `README.md:64,76` and `QUICKSTART.md` document Docker Compose endpoint on port 3000 while `compose.yaml` publishes host port 3001.
- `examples/kubernetes/weather-mcp-mcp.yml:418` and `examples/kubernetes/manifests/mcp-dynamic/README.md:86` show client URLs not ending in `/mcp`; `rg '/mcp/'` only catches trailing slashes, not missing `/mcp`.
- Task 3.2 verifies only lint and `--help`; it does not exercise new `structuredContent` or structured-error display behavior.

**Fix:** Expand task 3.3 and its checks to cover `examples/README.md`, module/client docstrings, port 3000 vs 3001, `v0.1.0` references, URLs ending in `/mcp`, and HTTP run examples with `--no-auth`.

### 6. Minor — `setup-dev.sh` can install an unsupported FastMCP version

**What is wrong:** `QUICKSTART.md` points developers to `./setup-dev.sh`, which runs `uv pip install -e .` and then unpinned `uv pip install fastmcp`, potentially replacing the kit-resolved FastMCP outside `>=4.1.3,<4.3`, undermining R1 on the documented setup path.

**Fix:** Change `setup-dev.sh` to use `uv sync`/the locked environment or remove the unpinned `fastmcp` install and pin it consistently with the kit.

### 7. Minor — Lock commands are ordered incorrectly and the version bump lacks a relock

**Where:** Phase 02 task 2.4; Phase 03 task 3.4.

- Task 2.4 lists `uv lock --check` before `uv lock`; the check fails until the lock is regenerated; `uv lock` is not pinned to uv 0.13.5.
- Task 3.4 changes `[project].version` to `0.4.0` but does not relock; `uv.lock` still records `mcp-weather` 0.3.0, so `uv sync --locked`/`uv lock --check` fail.

**Fix:** Specify `uvx --from uv==0.13.5 uv lock` before checks in task 2.4 and relock after the version bump in task 3.4.

### 8. Minor — Cache compatibility is not directly tested

**Where:** R7; Phase 03 task 3.1.

Task 3.1 covers `_create_cache()` backends and geocoding cache hit/miss but not a serialization/legacy-shape test for `LocationData.to_dict()`/`from_dict()` (including missing `cached_at` or the prior key shape). A round-trip test of newly generated dicts may not catch incompatibility with existing cached entries.

**Fix:** Add a direct round-trip test and a legacy dict test (including missing `cached_at`) for `LocationData`, plus `WEATHER_CACHE_BACKEND` env coverage.

### 9. Minor — Outbound HTTP guard semantics need to allow the geocoding handler's session setup

**Where:** Phase 02 task 2.4; Phase 03 task 3.1; `geocoding/tool.py:35-36`.

`geocode_location` opens `async with ClientSession()` before calling `geocoding_service.get_location_coordinates(...)`. If the suite-wide guard replaces each imported `ClientSession` with a class that raises on construction or context entry, contract tests that monkeypatch the service method fail before reaching the stub. State whether the guard blocks session construction or only outbound requests.

**Fix:** Specify that the guard blocks outbound request methods (`get`/`_request`) or otherwise allows session construction without network access, and include a guard self-test covering both the blocked request and the stub-based contract flow.
