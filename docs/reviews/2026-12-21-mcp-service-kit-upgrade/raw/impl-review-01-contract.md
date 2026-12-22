## Verification run
`uv run pytest` (67 passed), `ruff check`, `ruff format --check`, `mypy`, and `uv lock --check` all pass.

## 1. Promise inventory

| Promise (R/D) | Enforced at | Test that would fail without it |
|---|---|---|
| R1/D1 both `mcp-service-kit` pins at v0.4.1, redis extra kept | `pyproject.toml:28`, `pyproject.toml:37` | `tests/test_versions.py:17-22` |
| R1 installed kit 0.4.1 and FastMCP in `>=4.1.3,<4.3` | `uv.lock` | `tests/test_versions.py:8-14` |
| R1 `uv lock --check` / `uv sync --locked` pass | CI uv sync | CI sync catches stale lock; no pytest asserts it |
| R2 default `tool_discovery=eager` via `WeatherServerConfig` | `mcp_weather/config.py:64-73,84` | `tests/test_config.py:6-14` |
| R2 env `MCP_TOOL_DISCOVERY=dynamic` overrides | config env inheritance | `tests/test_config.py:17-20` |
| R2 CLI `--tool-discovery dynamic` re-applies after CLI | kit parser/apply | `tests/test_config.py:23-30` |
| R2 eager server lists two tools and omits `search_tools`/`call_tool` | kit `create_mcp_app` driven by config/wiring | **none in this diff** (phase 02 task 2.4; F3) |
| R3 HTTP + auth_enabled=true refuses startup | `mcp_weather/server.py:108-138`, kit raises | `tests/test_server.py:16-24` |
| R3 `--no-auth` succeeds, `/mcp`, warning logged | kit parser/apply + `create_mcp_app` | `tests/test_server.py:27-47` |
| R3 `MCP_AUTH_ENABLED=false` succeeds and serves `/mcp` | kit config env + `create_mcp_app` | `tests/test_server.py:50-61` |
| R4 compose/run-server/both k8s manifests pass `--no-auth`, no `--tool-discovery` CLI | launch files | `tests/test_launch_paths.py:23-27` (weak, F1) |
| R4/D2 compose and k8s set `MCP_TOOL_DISCOVERY` eager default | compose/k8s env | `tests/test_launch_paths.py:30-34` (weak, F1/F2) |
| R4 URLs end `/mcp`, no trailing slash; compose 3001, local 3000 | compose/.vscode/k8s URLs | `tests/test_launch_paths.py:37-48` |
| R4/D5 compose keeps loopback publish default | `compose.yaml:35` | `tests/test_launch_paths.py:51-52` |
| D5 every HTTP launch path no-auth; env disabling tested; no auth provider | server/launch files | `tests/test_server.py`, `tests/test_launch_paths.py` |
| D2 config overrides remain effective | config + launch files | `tests/test_config.py`, `tests/test_launch_paths.py` (compose interpolation unprotected, F2) |

## 2. Findings

### F1 — Major · `tests/test_launch_paths.py:23-34` · R4 / D2 / D5
The launch-path tests match file-wide substrings, so the deployment manifest is not actually verified. Editing the deployment in `examples/kubernetes/weather-mcp-mcp.yml:97` to remove `--no-auth`, or changing the env value at `:105-106` to `"dynamic"`, still passes because the embedded VS Code snippet at `:411-412` contains both `"--no-auth"` and `"eager"` and `MCP_TOOL_DISCOVERY`. Comments satisfy the substring checks too. The pod would refuse to start or serve dynamic discovery while the only R4 test stays green.
- **Evidence:** `tests/test_launch_paths.py:26,33-34`; duplicate strings at `examples/kubernetes/weather-mcp-mcp.yml:411-412` vs deployment check at `:97,105-106`.
- **How to expose/fix:** Parse the YAML files with `yaml.safe_load` and assert the deployment's `args` include `--no-auth` and no `--tool-discovery`, and env `MCP_TOOL_DISCOVERY` is `eager`. Separate embedded debug config checks from deployment checks.

### F2 — Minor · `tests/test_launch_paths.py:30-34` and `compose.yaml:38` · R4 / D2
The test does not protect compose's host-environment override syntax. Changing `MCP_TOOL_DISCOVERY: ${MCP_TOOL_DISCOVERY:-eager}` to literal `eager` still passes, losing the env override R4/D2 promise for compose. Assert the exact interpolation in compose.

### F3 — Minor · `mcp_weather/config.py:64-84` / `mcp_weather/server.py:145-151` · R2 scenario 4
The wire-level eager listing scenario has no test in this phase; configuration value only is asserted. Phase 02 task 2.4 plans `tests/test_contract.py` eager-listing coverage, so this is a known deferral; the smallest check is an in-process client `list_tools` against `WeatherMCPServer.create_mcp_app()`.

### F4 — Minor · `tests/test_versions.py:18` · R1 / D1 reuse
The test reads `Path("pyproject.toml")` relative to CWD, unlike `tests/test_launch_paths.py:3` and `tests/test_ci_gate.py:15`. Running pytest from another working directory fails with `FileNotFoundError`. Use `Path(__file__).resolve().parent.parent / "pyproject.toml"` or shared fixture.

### Nits
- `tests/test_launch_paths.py:3-20` duplicates the root/file-reading pattern at `tests/test_ci_gate.py:15-17`; consolidate in `tests/conftest.py` later (task 1.4).
- `tests/test_server.py:41,59` assert `app is not None`; `create_mcp_app()` returns FastMCP or raises (task 1.3).
- `tests/test_config.py:28` and `tests/test_server.py:34` call `apply_cli_args_to_environment`, writing `LOG_LEVEL` to `os.environ` without a monkeypatch marker (task 1.2/1.3).
- `tests/test_server.py:16-24` exercises `create_mcp_app()` directly but not `WeatherMCPServer.run()` / `create_main_with_modes` SystemExit path; manual CLI check is the only verification (task 1.3).
- `tests/test_versions.py:5` imports `packaging.version` although `packaging` is not declared in dev group; arrives via pytest (task 1.1).
- `tests/test_launch_paths.py:37-48` does not check `.vscode/mcp.json` HTTP entry stays URL-only (task 1.4).
- `plan.md` phase table labels phases 02/03 `draft` while frontmatter is `approved` (bookkeeping).
