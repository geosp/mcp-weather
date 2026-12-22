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

## 2026-12-21 · design-review · plan · round 2 · changes-requested
Reviewers: fresh reader ✅ · codebase fit ✅ · zoom out ✅ (run sequentially in fresh contexts)

Commit reviewed: `7f872fd` (fresh reader reviewed `e5ea6d2`)
Raw reports: `docs/reviews/2026-12-21-mcp-service-kit-upgrade/raw/design-review-02-fresh-reader.md`, `design-review-02-codebase-fit.md`, `design-review-02-zoom-out.md`

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| F20 | Major | fresh reader | Summary omitted rollout/image compatibility hazard and delivery scope | fixed: Summary states v0.4.0, Unlicense correction, docs/client updates, risks |
| F21 | Major | fresh reader | Gateway/network protection had no mechanism or check | fixed: D5, Assumptions, R4 loopback default, phase 03 localhost smoke |
| F22 | Major | fresh reader | Pre-tag images and `MCP_WEATHER_VERSION` handling were vague | fixed: launch paths no longer pass `--tool-discovery`; Rollout specifies unset/tag/default-branch behavior and PR rollback |
| F23 | Major | fresh reader | Launch paths hardcoded `--tool-discovery eager`, conflicting with env/CLI override precedence | fixed: R4/D2/phase 01 task 1.4 remove CLI flag; set `MCP_TOOL_DISCOVERY` env default |
| F24 | Major | fresh reader | No mechanism named for unexpected handler exceptions becoming `internal_error` | fixed: R6/D4/notes d4 state kit normalization handles uncaught exceptions |
| F25 | Major | codebase fit, zoom out | Provider-level failure branches were not exercised by tests; service mocks could hide `from e` and unsafe messages | fixed: D6/notes d6 and new phase 02 task 2.5; task 2.3 maps every provider branch and removes causes |
| F26 | Major | codebase fit | Contract tests could build a bare FastMCP server lacking kit middleware | fixed: D6/notes d6/phase 02 task 2.4 require `WeatherMCPServer.create_mcp_app()` |
| F27 | Minor | codebase fit, zoom out | Generic provider messages `"Weather service error"`/`"Geocoding service error"` not mapped to fixed messages | fixed: D4/notes d4/phase 02 task 2.3 map every provider failure to unavailable messages |
| F28 | Minor | codebase fit, zoom out | `.vscode/mcp.json` missing from task edits and `--no-auth` scope ambiguous | fixed: R4/phase 01 task 1.4 treat it as URL-only and require updates |
| F29 | Minor | codebase fit, zoom out | Stale launch guidance in `examples/README.md`, module/client docstrings, `README.md` v0.1.0, ports 3000 vs 3001, missing `/mcp`, setup-dev unpinned fastmcp | fixed: Terms launch docs, R8, phase 03 tasks 3.2–3.3 and checks |
| F30 | Minor | codebase fit, zoom out | Lock ordering (`uv lock --check` before lock) and missing relock after version bump | fixed: phase 02 task 2.4 and phase 03 task 3.4 use `uvx --from uv==0.13.5 uv lock` before checks |
| F31 | Minor | codebase fit, zoom out | Cache compatibility lacked `LocationData` legacy-shape tests and env coverage | fixed: phase 03 task 3.1 and notes d6 |
| F32 | Minor | codebase fit, zoom out | Outbound guard could break geocoding's session construction if it patched construction | fixed: D6/notes d6/phase 03 task 3.1 block only request methods and self-test both paths |
| F33 | Minor | codebase fit, zoom out | R4 had manual checks only while Risks claimed tests | fixed: R7/phase 01 task 1.4 add `tests/test_launch_paths.py` |
| F34 | Minor | zoom out | D5 and R4 disagreed on Kubernetes auth env vs flag | fixed: D5/R4 unify on `--no-auth` for launch paths; env path tested separately |
| F35 | Minor | zoom out | Post-tag reference updates and rollback were not concrete | fixed: Rollout & rollback name `MCP_WEATHER_VERSION`, default branch, PR-based revert and image/tag rollback |
| F36 | Minor | zoom out | Handler `ValidationError` could be confused with FastMCP's | fixed: D4/notes d4/phase 02 task 2.3 specify `pydantic.ValidationError` and replacing the old `except ValueError` |
| F37 | Minor | fresh reader | Safe message values/taxonomy and model role definitions missing | fixed: D4/R6/Terms list fixed messages and model roles |
| F38 | Nits | all | Duplicate geocoding model path, notes wording, AGENTS status line, `.vscode` comment, launch-doc list, cache wording | fixed: notes d3/d6, R7/R8, phase 03 tasks 3.2/3.3/3.5 |

All Blocker/Major findings are fixed; design review passes.

## 2026-12-21 · approved · plan

Design review passed (round 2); plan and its three phases are approved.

## 2026-12-21 · impl-review · phase 01 · round 1 · changes-requested
Diff base: `ed603bb6207b62ba0880bbcfdfc2851c6427f604`; reviewed `0bf9cdef` (fix commit `c9e9bd8` reviewed after fixes)
Reviewers: contract ✅ · failure ✅ · scope ✅ (run sequentially in fresh contexts)

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| IR1-1 | Major | contract, scope | Launch-path tests asserted whole-file substrings; deployment args/env and URL could regress while embedded VS Code config kept tests green | fixed: `tests/test_launch_paths.py` parses YAML and scopes to deployment args/env, compose service, VS Code block |
| IR1-2 | Minor | failure, scope | `apply_cli_args_to_environment` leaked env vars past tests | fixed: `tests/test_config.py` replaces `os.environ` under monkeypatch; `tests/test_server.py` autouse fixture isolates env |
| IR1-3 | Minor | failure, scope | Compose `${MCP_TOOL_DISCOVERY:-eager}` interpolation was not asserted | fixed: exact interpolation assertion in `tests/test_launch_paths.py` |
| IR1-4 | Minor | contract, failure, scope | R2 eager listing of both tools and absence of discovery tools was untested | fixed: `tests/test_server.py::test_eager_server_lists_both_weather_tools` via in-process FastMCP client |
| IR1-5 | Minor | contract, scope | `tests/test_versions.py` read `pyproject.toml` relative to CWD | fixed: resolves from `__file__` |
| IR1-6 | Minor | failure, scope | Plan phase table said phases 02/03 draft while frontmatter approved; approved fields null | fixed: table and phase metadata aligned |
| IR1-7 | Minor | failure | Compose comments still show `MCP_WEATHER_VERSION=v0.3.0`, incompatible with `--no-auth` | deferred: phase 03 task 3.4 (release examples update) |
| IR1-8 | Nit | all | Pointless `app is not None` assertions; packaging import transitively from pytest; module/README docs assigned to phase 03; extra env isolation | fixed/removed assertions, env fixture added; packaging accepted via pytest; doc items deferred to phase 03 tasks 3.3/3.4 |

All Blocker/Major findings are fixed; phase 01 implementation review passes.

## 2026-12-21 · impl-review · phase 02 · round 1 · changes-requested
Diff base: `e9d095d2564e6a5fc75a6d1f243952713dd48d72`; reviewed `1b8fdae` (fix commit `6a20435` reviewed after fixes)
Reviewers: contract ✅ · failure ✅ · scope ✅ (run sequentially in fresh contexts)

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| IR2-1 | Major | contract, failure, scope | Broad `except ValidationError` wrapped service calls and response construction, mapping malformed upstream/cache data to `tool_error` "Invalid location" instead of `internal_error` | fixed: both handlers validate the request model in a narrow try/except before the handler body; tests cover bad `LocationData` coordinates and service `ValidationError` mapping to `internal_error` |
| IR2-2 | Minor | contract, failure, scope | Dynamic mode coverage omitted `geocode_location` | fixed: `tests/test_contract.py::test_dynamic_call_tool_supports_geocode_location` validates fields |
| IR2-3 | Minor | contract, failure, scope | Wire error contracts were weather-only for `invalid_arguments`, upstream failure, and unexpected exceptions | fixed: parametrized over both tools in `tests/test_contract.py` |
| IR2-4 | Minor | contract | Re-export identity of `mcp_weather.models` was not pinned | fixed: `test_compat_models_reexports_are_canonical` |
| IR2-5 | Minor | contract, failure | Internal-error wire test did not assert generic bounded text | fixed: generic message prefix/suffix and length asserted |
| IR2-6 | Minor | failure | Malformed/poisoned geocoding cache entries repeated failures forever | fixed: `get_location_coordinates` validates cached entries, deletes malformed keys, re-geocodes; test added |
| IR2-7 | Minor | contract, scope | Duplicate location validation in `WeatherService._validate_location` vs `LocationRequest` | accepted: kept for direct service callers; request models validate MCP requests |
| IR2-8 | Minor | contract, scope | LocationData moved to `mcp_weather/location_data.py` although D3 names `mcp_weather/models.py` | accepted: `mcp_weather.models` re-exports `LocationData`; public imports preserved |
| IR2-9 | Nits | all | ForecastRequest example lost; instructions omitted geocoding-unavailable message; jsonschema not declared; test helper duplication; provider raises without literal `from None` | fixed: ForecastRequest example restored, instructions updated, `jsonschema` added to dev deps; helper duplication deferred to phase 03 task 3.1 conftest; provider raises have `__cause__ is None` (verified by tests) |

All Blocker/Major findings are fixed; phase 02 implementation review passes.

## 2026-12-21 · impl-review · phase 03 · round 1 · changes-requested
Diff base: `7ce43d3718f5ac1963b22b70e726aa3509bc9eea`; reviewed `554e100` (fix commit `0fa4874` reviewed after fixes)
Reviewers: contract ✅ · failure ✅ (no findings) · scope ✅ (run sequentially in fresh contexts)

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| IR3-1 | Minor | contract, scope | Guard self-test covered only one of three patched ClientSession bindings; no standalone stub-success self-test | fixed: parametrized over all three module bindings; contract suite runs under the autouse guard; guard now raises a BaseException sentinel so error normalization cannot swallow it |
| IR3-2 | Minor | contract | R8 docs/client promises were manual-only and not pinned by tests | fixed: `tests/test_docs.py` scans launch docs for stale `/mcp/`, MIT, Dictionary and checks interface terms; `tests/test_client.py` tests parser default URL, `structuredContent`, and structured-error rendering |
| IR3-3 | Minor | contract, scope | README `.env` sample set `MCP_PORT=3000` while Compose host default is 3001 | fixed: sample comments out `MCP_PORT` with Compose host-port note |
| IR3-4 | Minor | scope | Cache expiry wording promised 30 days with no implementing expiry mechanism | fixed: feature instructions now state caching behavior without a false expiry promise |
| IR3-5 | Minor | scope | Memory cache max-entries/namespace wiring from `_create_cache()` was unverified | fixed: added `CacheConfig(max_entries=1)` eviction test; namespace uses the configured default collection |
| IR3-6 | Minor | scope | Guard assertion (`AssertionError` subclass of Exception) could be swallowed by kit error normalization in wire tests | fixed: guard raises `OutboundHttpBlockedError(BaseException)` and self-tests it |
| IR3-7 | Minors/Nits | contract, scope | Legacy cache dict only tested at serialization scope; uv version mismatch in demo record; docs collective coverage; stub duplication | fixed: legacy dict read-path cache hit test added; demo record notes uv 0.13.5 lock and 0.9.4 runtime; QUICKSTART mentions typed output/error codes; stub duplication accepted (distinct cache branches) |

All Blocker/Major findings are fixed; phase 03 implementation review passes.

## 2026-12-21 · ADR review

ADRs in force reviewed: none (no ADRs existed).
ADRs created:
- `docs/adrs/0001-eager-tool-discovery-default.md` — eager discovery default and env override boundary.
- `docs/adrs/0002-typed-tool-outputs-and-structured-errors.md` — canonical typed outputs and kit error contract.
- `docs/adrs/0003-auth-less-http-behind-gateway.md` — explicit no-auth HTTP behind gateway protection.

Not recorded as ADRs: D1 (dependency pin), D3 compatibility re-export mechanics, D6 test-suite guard details, and D7 release/license correction; these are tactical or already captured in ADR-0002 and the project decision log.

## 2026-12-22 · independent review · PR #4 · disposition (external findings F1-F5)

Reviewed commit: `ba98ac5` (PR #4, v0.4.0). Corrections verified at `f2f5c78`.

| ID | Sev | Finding | Disposition | Supporting evidence and resolution |
| --- | --- | --- | --- | --- |
| F1 | Major | Incomplete malformed geocoding cache recovery (`mcp_weather/geocoding_service.py:427-446`) | confirmed | Reproduced `{"latitude": 48.85, "longitude": 2.35, "name": "Paris", "country": null, "timezone": "Europe/Paris"}` as a cache hit returning `country=None`, then failing `GeocodingResponse` construction while the entry stayed cached; fresh provider results were cached before validation. `LocationData` now validates complete records through shared `LocationInfo`/`Coordinates`, malformed cached records are evicted and re-geocoded (even when re-geocoding fails), and invalid fresh provider records are rejected before `cache.put`; pydantic `ValidationError` keeps malformed-provider data on the existing unexpected-error/`internal_error` path. Tests: `tests/test_provider_errors.py::test_malformed_cache_entry_is_evicted_and_regeocoded` (country/name/timezone null, missing name, booleans/NaN, `{}`), `...::test_malformed_cache_entry_is_evicted_when_regeocoding_fails`, and `...::test_malformed_provider_result_is_not_cached`; legacy cache tests in `tests/test_cache.py` remain green. |
| F2 | Major | Provider timeout classification (`weather_service.py:215-222`, `geocoding_service.py:392-399`) | confirmed | Installed aiohttp 3.11.11 raises a total-request timeout as `TimeoutError` (same object as `asyncio.TimeoutError`), not `ClientError`; both services caught only `ClientError`, so a timeout escaped to kit normalization as `internal_error` with generic text. Both services now catch `(ClientError, TimeoutError)` and raise the fixed `ToolError` with `from None`; cancellation (`CancelledError`) is not caught, and unexpected exceptions still propagate to `internal_error`. Tests: `tests/test_provider_errors.py::test_weather_provider_error_returns_fixed_tool_error_without_cause` and `...geocoding...` parameterized over `ClientError` and `TimeoutError`; unexpected-error propagation and contract `internal_error` tests still pass. |
| F3 | Minor | Stale PR scope and verification description | confirmed | PR #4 described Phase 01 and 70 tests at `ba98ac5` while the branch contained phases 01-03 and the v0.4.0 bump. PR #4 title/body now describe the completed migration with final observed results (139 passed) and link `Closes #3`; plan Rollout & rollback matches delivery through PR #4 and the stacked #5/#6 branch merges (not separate merges to `master`), states PR #4 already carries v0.4.0 release examples and that the tag/image appear only after merge/tag/publish, and records rollback as reverting PR #4's merge commit via a PR behind `ci-ok`. |
| F4 | Minor | Ineffective test parameterization (`tests/test_contract.py:319-337`) | confirmed | `test_bad_location_data_coordinate_maps_to_internal_error` ran the geocode path twice via its unused `tool_name` parameter. Removed the parameterization; the single geocode case uses a malformed service record (`SimpleNamespace`) and asserts `internal_error`; both-tool coverage remains in `test_validation_error_map_key_errors_to_internal_error` and `test_unexpected_exception_generic_message`. |
| F5 | Minor | Redundant contract tests | confirmed | Removed `test_argument_schema_errors_use_invalid_arguments`, `test_upstream_failure_maps_to_tool_error`, and `test_unexpected_exception_maps_to_internal_error`, each duplicated by broader both-tool parameterized tests; preserved distinct cases (`Location not found`, generic bounded message/length, schema errors for both tools) without removing coverage merely to lower the test count. |

## 2026-12-22 · correction-review · round 1 · changes-requested
Diff base: `ba98ac5`; reviewed `bed5fe7`. Reviewers: contract ✅ · failure ✅ · scope ✅
Raw reports: `docs/reviews/2026-12-21-mcp-service-kit-upgrade/raw/correction-review-01-contract.md`, `correction-review-01-failure.md`, `correction-review-01-scope.md`.

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| CR1-1 | Major | failure (also contract, scope Minor) | Malformed-cache test did not observe `cache.delete`; regression passes because later `cache.put` overwrites the key | fixed: added `test_malformed_cache_entry_is_evicted_when_regeocoding_fails` in `tests/test_provider_errors.py`; later added `{}` falsy-entry case |
| CR1-2 | Major | failure, scope | Plan D4 / notes d4 / decision logs still described only `ClientError`, not the new `TimeoutError` classification | fixed: plan D4, notes d4/d6, phase 02 tasks 2.3/2.5, plan decision log, `docs/decision-log.md` (`eecc17e`, `f2f5c78`) |
| CR1-3 | Minor | contract, scope | `LocationData` hand-rolled `isinstance` validation duplicated shared `LocationInfo` | fixed: validate through `LocationInfo` and check `cached_at`; tests assert pydantic `ValidationError` (`77f8986`, `a73b158`) |
| CR1-4 | Minor | contract | Rollout said release examples are updated after PR #4 merges although phase 03 already updated them in the PR | fixed: rollout now states PR #4 already carries v0.4.0 examples and tag/image exist only after merge/tag/publish (`eecc17e`, `f2f5c78`) |
| CR1-5 | Minor | failure, scope | `Coordinates` accepted booleans and non-finite values in cache/provider records | fixed: reject booleans/non-finite values; malformed cache/provider parametrizations cover them (`a73b158`) |
| CR1-6 | Minor | failure | Malformed upstream 200 payloads map to `internal_error` while R6/instructions wording was broad | accepted as existing taxonomy (required by F1) and clarified in R6, D4/notes, feature instructions, decision log (`f2f5c78`) |
| CR1-Nits | Nit | all | Redundant `ServerTimeoutError` rows and implied assertions; empty plan decision log; cached_at rejection; aiohttp timeout subclass inheritance; `from None` cause/context; helpers | fixed/removed in `77f8986`, `a73b158`, `eecc17e`; remaining Nits accepted |

## 2026-12-22 · correction-review · round 2 · passed
Diff base: `e8d3391`; reviewed `eecc17e`. Reviewers: failure ✅ · scope ✅ (contract did not run; no Major from contract)
Raw reports: `docs/reviews/2026-12-21-mcp-service-kit-upgrade/raw/correction-review-02-failure.md`, `correction-review-02-scope.md`.

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| CR2-1 | Minor | failure, scope | Lax `Coordinates` still accepted booleans/non-finite values | fixed in `a73b158` |
| CR2-2 | Minor | scope | Phase 02 task 2.3 Verify promised tool-level timeout tests that did not exist | fixed: reworded provider timeout tests + contract wire code/message tests (`f2f5c78`) |
| CR2-3 | Minor | failure | `LocationInfo` reuse not mutation-protected; `cached_at` check untested | fixed: provider test asserts pydantic `ValidationError`; added `test_location_data_rejects_non_datetime_cached_at` (`a73b158`) |
| CR2-4 | Minor | failure | R6/feature instructions broader than D4 for malformed payloads | fixed: clarified R6 and both feature instructions (`f2f5c78`) |
| CR2-Nits | Nit | failure, scope | `if cached:` skipped falsy malformed entries; decision-log F1/F2 wording ambiguous; K8s README/rollout pre-tag wording; dropped `ServerTimeoutError`; lenient cached_at; timeout catch scope | fixed: `if cached is not None` + `{}` case, decision-log wording, rollout wording (`a73b158`, `f2f5c78`); remaining Nits accepted |

Final local gates after corrections (`uv sync --locked`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`, `uv run pytest` 139 passed, `uv run .agents/sync_agents.py --check`, `uvx --from uv==0.13.5 uv lock --check`): all pass.

