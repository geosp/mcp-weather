## Contract matrix (R7/R8, D6/D7, phase 03 tasks)

- R7 offline guard: tests/conftest.py:8-38 patches ClientSession in the only three import sites; tests/test_outbound_guard.py:4-18; full suite 117 passed offline.
- R7 versions R1: tests/test_versions.py:8-28; pyproject.toml:3,28.
- R7 config/eager listing: tests/test_config.py:8-33, tests/test_server.py:69-78, tests/test_contract.py:91-155.
- R7 auth refusal/no-auth/env: tests/test_server.py:30-66.
- R7 launch paths: tests/test_launch_paths.py:40-97.
- R7 typed outputs/errors: tests/test_contract.py:91-380, tests/test_provider_errors.py:57-121.
- R7 cache paths: tests/test_cache.py:13-88, malformed cache test provider_errors:124-153.
- R7 manual smoke: docs/demos/2026-12-21-mcp-service-kit-upgrade/README.md.
- R8 docs/client/license: manual only (F2).

## Findings

### 1. Minor — R7/D6/task 3.1: guard self-test covers only geocoding tool binding and has no stub-success self-test
- Location: tests/test_outbound_guard.py:4-18, tests/conftest.py:32-36.
- Failure scenario: removing weather_service/geocoding_service targets from conftest still leaves 117 tests green; later test could reach network. Task/notes also promise stub-based contract call success under guard; only blocked path asserted.
- Evidence: phase task 3.1; notes.md:133-137. Expose: parametrize over all three module bindings and add a success-path stub call.

### 2. Minor — R8/tasks 3.2-3.3: doc and client promises not pinned by automated tests
- Location: README.md:138-140, QUICKSTART.md:41-44,74-76, tools/test_weather_mcp_client.py:74-92,134-136, test-mcp.sh:5.
- Failure scenario: reintroducing /mcp/ in README, restoring MIT in QUICKSTART, or changing client default to /mcp/ still passes suite; no test exercises structuredContent parsing or error formatting.
- Evidence: R8 plan.md:143-147; phase verification manual.

### 3. Minor — R8/task 3.3: README .env example MCP_PORT=3000 disagrees with Compose host port default 3001
- Location: README.md:38-44 vs README.md:64,76 and compose.yaml:35.
- Failure scenario: operator copies .env example and runs compose; host port is 3000, documented endpoint localhost:3001/mcp unreachable.

### Nits
- Nit R8: typed-output/structured-error wording appears in README/feature instructions, not QUICKSTART/examples.
- Nit demo record: uv 0.9.4 recorded; clean-checkout lock check uses uv 0.13.5; record should name both.
- Nit tests/test_cache.py:71 stub duplicates Paris/LocationData stub pattern in provider_errors/contract tests.

## Universal-claim check
Only three ClientSession bindings exist in repo imports; all patched. All launch paths checked. No stale docs wording found; README port sample ambiguous. R1-R6 covered; R8 manual only.

## Reuse and placement
Guard fixture correctly placed in conftest; no duplicate. Cache tests reuse existing service/cache/LocationData; malformed-cache test covers distinct branch. No duplicate guard; version test reuses metadata import. Demo record new/required. setup-dev reuses uv sync --locked. No excess production code.
