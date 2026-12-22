## From the Summary

The change upgrades the weather MCP server's mcp-service-kit dependency from v0.1.0 to v0.4.1 and adapts it to the newer kit: HTTP requires explicit no-auth, eager tool discovery becomes the default for the two-tool catalog, tools return typed Pydantic models validated against their output schemas, and failures use structured error codes. It also updates deployment files, tests, docs, and the project version. The main risks are a launch path that fails to start because a flag is missing, tests reaching Open-Meteo, and errors mapped to the wrong code; typed tests and a clean-checkout smoke check are meant to cover them.

## From the whole plan

The plan pins mcp-service-kit at v0.4.1, relocks FastMCP into `>=4.1.3,<4.3`, defaults discovery to `eager` through a config subclass while allowing `MCP_TOOL_DISCOVERY=dynamic`, and sets `--no-auth` or `MCP_AUTH_ENABLED=false` on every HTTP launch path. It consolidates duplicate models so the two tools return canonical `WeatherResponse` and `GeocodingResponse` models directly, maps request and provider failures to fixed safe `ToolError` messages while relying on FastMCP for `invalid_arguments`, and adds offline in-process tests, docs updates, and a 0.4.0 version bump. This is needed because v0.1.0 lacks the kit's tool contracts, output validation, structured errors, and discovery interface. Issue #3 tracks the work; tagging and publishing stay owner-only.

## How the existing system works, per this plan

The current project pins mcp-service-kit v0.1.0 (FastMCP resolves to 4.1.3 today) and version 0.3.0. Response models are duplicated between `mcp_weather/models.py` and the feature modules, with a class mismatch that mypy flags. The tools currently return plain dicts (the weather tool calls `model_dump()`; geocoding builds a dict), so no output schema validation applies. Existing launch paths (compose, run-server.sh, Kubernetes manifests, `.vscode/mcp.json`) do not carry the new no-auth/eager flags and use `/mcp/`. Docs still have stale `/mcp/`, MIT, and "Dictionary" wording. The geocoding cache stores entries in an existing dict format.

## Summary vs plan

- **Major — Summary (lines 21–23), Risks, Rollout & rollback, R7:** The Summary claims a "clean-checkout smoke check" covers the missed-launch-path and wrong-error-code risks, but no requirement or phase task defines such a check. R7 defines only an offline pytest suite and an outbound HTTP guard; R1 uses a clean checkout only for lock resolution; R4/R8 rely on inspection; Assumptions mention only an Open-Meteo-reachability caveat. Add a requirement or phase task naming the smoke-check commands, expected results, and runner.
- **Minor — Summary vs R3/R4/D5:** The Summary says every HTTP launch path is pinned to `--no-auth`, while the body allows `MCP_AUTH_ENABLED=false` as an alternative. A reader implementing from the Summary may miss the environment-variable path.
- **Minor — Summary vs Risks:** The Summary calls three risks "main," while Risks lists five, omitting FastMCP version drift and stale docs/examples. Both affect release or client behavior.
- **Nit:** The Summary says "progressive tool discovery" while Terms and the rest of the plan call the same mode "dynamic discovery."

## Unparaphraseable sections

No findings. All sections can be paraphrased from the plan text alone.

## Unexplained project-specific terms, components or decisions

- **Major — D2, D3:** "Components live in `shared/models.py`" is undefined (what components), and the modules that will own each response model are not named. The plan also says `mcp_weather/models.py` keeps `LocationData` while D3 says "each feature owns its request/response models"; a reader cannot determine the target layout without notes.md.
- **Minor — D2, R2, D5:** `AppConfig`, `BaseServerConfig`, `WeatherServerConfig`, and `server.tool_discovery` are used without saying where they are defined or how the current config classes relate.
- **Minor — D4, R6:** `ToolError`, `invalid_arguments`, `tool_error`, `internal_error`, the kit's auth configuration error, and the kit's generic bounded text are named without stating which kit API or exception types produce them. The plan gives expected outcomes but not the mechanism behind the codes.
- **Minor — R1, R4, R8, Rollout, Impact:** "both mcp-service-kit references," "both Kubernetes manifests," "feature `instructions.md` files," `MCP_WEATHER_VERSION`, and `MCP_AUTH_ENABLED` refer to unnamed or unlocated objects and variables.
- **Nit:** D2 uses `mcp-weather --mode http` and "release-bound" without explaining the CLI mode or the release constraint.
- **Nit:** Terms defines "launch docs," but R8 never uses the label and lists the files directly.

## Disconnected parts

- **Major — R6.1 vs D4:** R6 expects missing or non-string arguments to produce `invalid_arguments`, while D4 says invalid request input raises `ToolError` and is classified as `tool_error`. The plan never states the boundary — presumably FastMCP schema validation versus handler validation — so an implementer could raise `ToolError` for missing arguments or rely on unstated framework behavior and deliver the wrong public error code.
- **Major — R3, R4, D5, R7:** The plan requires `MCP_AUTH_ENABLED=false` to permit startup on some launch paths, but R3's success case only exercises `--no-auth` (and R8 only documents it in passing), while R7 covers "no-auth success" without mentioning the environment variable. R4's inspection checks only that text is present, not that the env var works. The guarantee at risk is that an env-configured launch path reliably starts without auth; a misspelled variable or precedence bug would fail startup and existing tests would miss it. Add an R3/R7 test that builds the app with `transport=http` and `MCP_AUTH_ENABLED=false` and asserts startup, `/mcp` service, and the no-auth warning.
- **Major — D3, Assumptions:** Assumptions say compatibility re-exports cover the package's public imports, but D3 only specifies re-exporting `WeatherResponse` from `mcp_weather/models.py`. If `GeocodingResponse` or another removed duplicate was importable from `mcp_weather/models.py`, external imports break with no mechanism stated. R7 covers tool outputs but not public imports. The smallest check is a test importing each previously public model from `mcp_weather.models`.
- **Major — R3, R4, R8:** The server is expected to serve MCP at `/mcp`, but no decision or requirement says whether that is a kit default or requires server configuration, and no phase task sets the endpoint. R4 only makes clients target `/mcp`; the server-side mechanism is unstated.
- **Major — R7:** "Memory/none cache paths" appear only in the test requirement and are never introduced, defined, or connected to a requirement or decision. The test task cannot be scoped from the plan.
- **Minor — D1–D6:** Each decision points to `notes.md#dX`, but `notes.md` is not listed in Links or Impact, and its content is unavailable in the plan. Decisions rely on detail elsewhere.
- **Minor — R8, Risks:** R8 requires `QUICKSTART.md` to state the Unlicense and Risks calls MIT wording stale, but no decision says whether this corrects documentation to an existing license or changes the license itself.
- **Minor — D7, What changes, R1–R8:** The version bump to 0.4.0 is a decision and rollout tag, but no requirement or test checks `[project].version`; a release could be tagged 0.4.0 while pyproject still declares 0.3.0.
- **Minor — D3, Assumptions:** `LocationData` cache format is asserted unchanged, but no test in the plan exercises serialization compatibility; a field change would break cached entries without a named guard.

## Readability

- **Minor — R8 (line 112):** A roughly 65-word sentence carries three separate rules—documentation contents, client behavior and default URL, and the Unlicense statement. Split into one rule per sentence so partial completion is visible.
- **Minor — R4 (line 86):** One sentence binds three rules: flag, eager discovery, and exact URL form. Split them into separate acceptance checks.
- **Minor — R6.2 (line 99):** Empty/overlong input, geocoder miss, and upstream failure are grouped in one long sentence under a single code, hiding that these are distinct failure paths. State each path's expected mapping separately.
- **Minor — R7.2 (line 106):** A single sentence lists six coverage obligations, including the undefined cache paths, making the suite's scope hard to verify. Split into a checklist.
- **Minor — Rollout & rollback (lines 187–192):** "Upgrade merge commits" and "including the `--tool-discovery` arguments" require rereading: unclear whether rollback reverts all three phase PRs together and whether arguments are removed or reverted. Name the commits and files to revert.
- **Minor — R5.1 (line 91):** The acceptance sentence exceeds 40 words and embeds the full field list alongside error and schema checks. Move the field list to a separate assertion or table.
- **Nit:** "Eager discovery," the no-auth requirement, and typed outputs are each restated across Summary, What changes, Requirements, Decisions, and Risks, giving multiple places to drift.
- **Nit:** "kit envelope" and "structured error envelope" name the same object; use one term.
- **Nit:** "Given no `MCP_TOOL_DISCOVERY` value or CLI flag" and "Given `MCP_TOOL_DISCOVERY=dynamic` or `--tool-discovery dynamic`" test two mechanisms in one clause, making failures harder to attribute.
- **Nit:** R3's "startup fails ... before serving" and R7's "HTTP auth refusal" restate the same auth-refusal guarantee without adding detail.
