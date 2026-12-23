# Decision log

Decisions about constraints, interfaces, tooling and process that are not recorded in an ADR. Newest first. Plans keep their own decision logs; add a line here only when a decision applies to the project as a whole.

| Date | Decision | Reason |
| --- | --- | --- |
| 2026-12-23 | Close-time ADR review for the v0.5.0 plan: ADR-0002 remains accepted for forecast/geocoding error handling; NWS alert provider availability returns typed `unavailable`/`unsupported` with null alerts as the narrow recorded departure, so no superseding ADR is opened | Records the close-time ADR decision without editing accepted ADRs and qualifies the 2026-12-21 ADR-0002 error contract for alert lookups |
| 2026-12-23 | Release examples use `v0.5.0`; pre-`v0.5.0` tags do not include the four-tool contract, daily forecasts, units/auto, or NWS alert settings and are not paired with the v0.5.0 launch paths | Launch/config examples must match the v0.5.0 contract promoted by this plan |
| 2026-12-23 | Alert provider failures return typed `unavailable` with null alerts in successful tool results; invalid location/geocoding keep `ToolError` behavior, and only valid NWS `InvalidPoint` returns `unsupported`. This supersedes/qualifies the 2026-12-21 provider mapping and 2026-12-22 timeout/malformed-provider rows for alert lookups; hourly/daily/geocoding behavior is unchanged | R5-R8/D7 require explicit alert availability so outages and unsupported locations are not confused with no active alerts |
| 2026-12-22 | Provider timeouts (`TimeoutError`, including aiohttp timeout subclasses) map to fixed service-unavailable `ToolError`s alongside `ClientError`; malformed provider payloads remain unexpected `internal_error`; `LocationData` validates complete records through `LocationInfo` before cache reads/writes | Keeps R6 timeout classification on `tool_error`, preserves the existing malformed-data taxonomy, and prevents malformed cache poisoning while reusing the shared model |
| 2026-12-21 | Reviews follow the `small` profile in `docs/reviews/README.md` | Sized to the project; change it here and in that file if the project grows |
| 2026-12-21 | The project is licensed Unlicense | Owner's choice at setup. Revisit before inviting contributions or publishing a package. |
| 2026-12-21 | Setup commits use the repository's existing Git configuration | Adoption doesn't change who commits or how |
| 2026-12-21 | Agent harnesses: Claude Code, Codex CLI, GitHub Copilot (`ENABLED_HARNESSES` in `.agents/sync_agents.py`) | Owner's choice. Adding a harness is a one-line change plus the tooling table in `AGENTS.md`. |
| 2026-12-21 | The Claude Code deny list (`.claude/settings.json`) arrived in the first pull request of the adoption, before any other agent tooling | Guardrails exist before any agent works in the repository |
| 2026-12-21 | `LocationData` lives in `mcp_weather/location_data.py` and is re-exported from `mcp_weather/models.py` | Avoids import cycles while preserving existing imports |
| 2026-12-21 | Provider failure branches map to fixed service-unavailable `ToolError` messages with `from None`; handlers catch `pydantic.ValidationError` only around request construction | Keeps kit error classification deterministic and avoids leaking upstream text |
| 2026-12-21 | Contract tests run through `WeatherMCPServer.create_mcp_app()` and an autouse guard blocks outbound HTTP with a `BaseException` sentinel | Exercises kit middleware and keeps the suite offline deterministic |
| 2026-12-21 | Release examples use v0.4.0; pre-v0.4.0 tags are not paired with the new no-auth launch paths | Old tags predate kit v0.4.1; the owner tags v0.4.0 after merge |
