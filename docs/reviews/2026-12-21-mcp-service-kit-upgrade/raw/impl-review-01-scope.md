Findings

- **Minor** — Process-global env state is not restored by the CLI/path tests.
  - **Location:** `tests/test_config.py:23-30`, `tests/test_server.py:27-47`
  - **Requirement/decision:** R2, R3, R7, D2, D5
  - **Failure scenario:** On a clean environment, `test_cli_flag_overrides_discovery_to_dynamic` leaves `MCP_TOOL_DISCOVERY=dynamic`; `test_http_startup_accepts_no_auth_cli_flag` leaves `MCP_TRANSPORT=http` and `MCP_AUTH_ENABLED=false`. A later test in the same session that builds `AppConfig()` without setting env observes dynamic discovery and auth disabled instead of the promised eager/auth-enabled defaults.
  - **Evidence:** Kit `apply_cli_args_to_environment` writes to `os.environ` directly (`.venv/lib/python3.13/site-packages/mcp_service_kit/server.py:520-533`), while `monkeypatch.delenv(..., raising=False)` records no undo when the variable is absent. Confirmed by running `pytest.main(["tests/test_config.py"])` and inspecting `os.environ`.
  - **How to expose:** Run pytest programmatically and inspect `os.environ`, or run a default-app test after these tests. Restore env by replacing `os.environ` under `monkeypatch.setattr`.

- **Minor** — Launch-path assertions test file-level substrings, not per-command/per-URL occurrences.
  - **Location:** `tests/test_launch_paths.py:23-48`
  - **Requirement/decision:** R4, D2, D5
  - **Failure scenario:** `examples/kubernetes/weather-mcp-mcp.yml` has both Deployment args/env (`:97`, `:105-106`) and an embedded VS Code config (`:411-412`, `:421`). If Deployment loses `--no-auth` or its `MCP_TOOL_DISCOVERY` changes to `dynamic`, all tests still pass because strings remain elsewhere. Reverting the exact URL at `:421` back to `.../weather-mcp-dynamic/` also passes because `/mcp` appears at `:355`, `:374`, `:399`.
  - **Evidence:** `assert "--no-auth" in text`, `assert '"eager"' in text`, and substring URL assertions are whole-file checks. Mutation of `:106` or `:421` leaves tests green.
  - **How to expose:** Scope assertions to YAML deployment `args`/`env` blocks and the VS Code client URL (parse YAML/JSON or scoped extraction).

- **Minor** — R2 eager listing behavior is untested in this diff.
  - **Location:** `tests/test_config.py:6-30`, `tests/test_server.py:16-61`
  - **Requirement/decision:** R2)
  - **Failure scenario:** A regression in eager discovery wiring would pass every phase 01 test; only config field is asserted, not the resulting tool catalog.
  - **Evidence:** No wire-client tools/list assertion; phase 02 task 2.4 schedules it. Acceptable sequencing gap; smallest check is in-process client list_tools.

### Nits
- Plan phase metadata is inconsistent after the diff: phases 02/03 frontmatter `status: approved` while `plan.md` table still labels them `draft` and their `approved:` fields remain `null`.
- `tests/test_versions.py:18` reads `Path("pyproject.toml")` relative to CWD, unlike `tests/test_launch_paths.py:3` using repo root; pytest launched from another directory fails.
