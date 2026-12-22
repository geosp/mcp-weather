## From the Summary

The change implements issue #7 as the v0.5.0 contract: hourly forecasts become rolling upcoming hours in the resolved timezone, both forecast tools gain validated units, richer Open-Meteo variables, offset-aware timestamps, provenance, and per-call correlation IDs, while new daily-forecast and US NWS alert tools are added. Alerts report explicit success/unavailable/unsupported status so outages or unsupported locations cannot be mistaken for "no alerts." The main risks are DST/fixed-offset timestamp handling, alert misclassification, unit metadata drift, and stale instructions, mitigated by frozen clocks, provider fakes, and a recorded live smoke check.

## From the whole plan

The plan fixes rolling hourly selection (replacing midnight-based `forecast_days=1` slicing), adds typed `get_daily_weather` (1–16 days) and `get_weather_alerts`, adds explicit `metric`/`imperial`/`auto` units with an exposed effective `unit_system`, expands documented Open-Meteo variables, and adds RFC 3339 offset-aware timestamps, provenance, UTC `retrieved_at`, `current_age_seconds`, and a per-call `request_id`. It exists because the v0.4.0 server returned mostly elapsed hours in the morning and lacked daily forecasts, official alerts, imperial units, offset-aware instants, provenance, and correlation, so it could not support a five-day outlook or a "no alerts" claim. It also updates instructions, docs, examples, tests, and version to 0.5.0, with merge/tag/publication kept owner-only.

## How the existing system works, per this plan

The v0.4.0 `get_hourly_weather` requests `forecast_days=1` and slices the first 12 entries, producing midnight-based hours in a naive/assumed timezone. There is an existing geocoding cache and geocoding tool, an existing server with instructions and eager/dynamic tool-listing modes, and a typed-output/error contract extended from ADR-0002 (`tool_error`, `invalid_arguments`, `ToolError`). Forecast provider failures are currently fixed `ToolError`s and malformed forecasts map to `internal_error`; geocoding caches entries that lack `country_code`. The plan does not otherwise describe the existing code; mechanics are deferred to `notes.md`.

## Summary vs plan

- **Major — Summary / What changes**: "The catalog stays four tools" conflicts with adding `get_daily_weather` and `get_weather_alerts`; it should say the catalog *becomes* four tools (or state the pre-change count).
- **Minor — Summary vs R8/Assumptions**: The Summary omits that `request_id` is added to geocoding responses too; this appears only in Assumptions.
- **Minor — Summary vs R9**: The Summary says "recorded live smoke check" covers risks, but R9 also requires a "bounded output-size comparison against v0.4.0" that the Summary never mentions.
- **Major — R7 vs R5/D7**: R7 says malformed coverage/alerts yield "`unavailable` or typed failure", while R5 and D7 require `status: unavailable` specifically; the vague alternative contradicts the stricter rule.
- **Minor — R8 vs Assumptions**: R8 scopes `request_id` to "results and logs" when a call completes; Assumptions scopes it to all four tool responses including geocoding. These should state the same scope.

## Sections I could not paraphrase

- None. Every section (Summary, Why, What changes, Non-goals, Terms, R1–R9, D1–D8, Assumptions, Risks, Rollout & rollback, Open questions, Impact, Links, Phases) is paraphraseable.

## Unexplained project-specific terms, components, or decisions

- `eager and dynamic modes` (R9) — no definition or location of the mechanism.
- `server instructions` (R9) — not introduced; source/format unclear.
- `outbound guard` (Risks) — existing test mechanism never introduced.
- `WeatherMCPServer.create_middleware()` (D5) — component/method never introduced; middleware lifecycle unknown.
- `ToolError`, `invalid_arguments`, `internal_error`, `tool_error` (D7, R5) — error taxonomy assumed from an unquoted ADR.
- `ci-ok`, `Closes #7`, `v0.5.0` delivery conventions and Docker publication are referenced without explaining repository/CI setup.
- `legacy cache entries` and `geocoding TTL` (D2, Assumptions, D3) — cache shape and TTL semantics are never described.
- `doc-scan/version/lock tests` (Risks) — test mechanisms not introduced.
- `mcp-service-kit` is never mentioned despite being the project's base framework.

## Places where parts don't connect

- **Major — R6 ordering**: Requires "deterministic severity/urgency ordering" but never specifies the ordering, direction, tie-breakers, or unknown-severity placement; no decision or notes reference supplies it.
- **Major — R9 output-size comparison**: "bounded output-size comparison against v0.4.0 (`hours=12`)" has no bound, measurement method, or artifact location, so it cannot be verified.
- **Major — R9 live smoke check**: "recorded live smoke check" has no location or format in the plan; only a link to `docs/reviews/README.md`.
- **Major — D1–D8 details**: Every decision defers its mechanics to `notes.md#d1`–`#d8`, which is not part of the plan; behavior such as validation rules, header values, and middleware wiring cannot be checked from the plan alone.
- **Minor — Assumptions**: `country_code` on `LocationData` and geocoding `request_id` are introduced only in Assumptions/Impact, with no originating requirement or task list mapping.
- **Minor — R7**: "configurable `User-Agent`" maps to `WEATHER_NWS_USER_AGENT` only in D8/Impact; no validation or default value is given anywhere.
- **Minor — Risks**: "Payload growth → bounded variables and output-size comparison" has no quantitative cap beyond `hours≤48` and `days≤16`.

## Readability

- **Major — R9 final bullet**: Single sentence chains offline tests, docs/config/client/examples, version bump, live smoke check, output-size comparison, and "no live data in deterministic tests"; split into separate requirements.
- **Minor — R8 bullets 2–3**: Each bundles multiple independent rules (distinct time semantics plus null age; provenance plus `is_day` plus no invented IDs plus correlation plus redaction).
- **Minor — R1 final bullet**: Packs bounds/type rejection, short-array nulls, and malformed-data failure into one sentence.
- **Minor — R2 final bullet**: Combines null-measurement serialization with metadata-mismatch failure behavior.
- **Minor — R5 second bullet**: Covers timeout/HTTP/network/malformed and unsupported in one given/when/then.
- **Nit — Terms "Coverage"**: Refers to `/points/{lat},{lon}` without explaining `{lat},{lon}` substitution/format.
- **Nit — R3/R8 "horizon"**: Used for daily day-ranges and timestamp horizons though Terms defines only "Rolling horizon."
- **Nit — Repeated facts**: Unit enum/default appears in Summary, What changes, Terms, R2, and D3; alert status appears in Summary, Terms, R5, and D2; timestamp format change appears in Summary, What changes, R8, D4, and Assumptions.
- **Nit — Requirement length**: Summary sentence 2 and D1's first sentence are near the 40-word readability limit; R7 bullet 1 and R8 bullet 3 exceed it.
