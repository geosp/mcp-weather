## 1. From the Summary

The plan makes issue #7 the v0.5.0 contract: it grows the two-tool catalog to four tools (`get_hourly_weather`, `get_daily_weather`, `get_weather_alerts`, plus existing `geocode_location`), fixes hourly forecasts to return upcoming local periods, adds typed daily forecasts and US NWS alerts with explicit success/unavailable/unsupported status and coverage support (true/false/null), and adds units, documented Open-Meteo variables, offset-aware timestamps, provenance, and per-call `request_id`. It keeps existing field names while documenting nullable weather fields and times, updates docs/config/instructions/version/decision log, and leaves offline tests deterministic with a separate manual live check. Main risks are DST edge cases, alert status/ordering, unit drift, payload growth, log leakage, stale instructions, outbound-guard bypass, and NWS egress/load; the owner keeps merge/tag/publication control.

## 2. From the Whole Plan

The plan defines requirements R1–R10 and decisions D1–D8 covering rolling-hour boundary algorithms, unit metadata validation, daily records, alert semantics, NWS request bounds/classification, timestamp/provenance/correlation rules, documentation/release work, and verification. It deliberately departs from ADR-0002 for alert availability failures by returning typed `unavailable` results instead of raising `ToolError`, and adds a separate uncached `WeatherAlertsService` with explicit coverage/status handling. It specifies additive schema changes, new configuration keys/defaults, outbound-request limits, deterministic offline tests, a fixture-backed output-size comparison against v0.4.0, and a manual live-check record. Delivery is one PR linked to issue #7 with owner-only merge, tag, and publication.

## 3. How the Existing System Works (per this plan)

The existing v0.4.0 server has two tools, `get_hourly_weather` and `geocode_location`; hourly currently requests `forecast_days=1` and slices the first 12 entries, returning elapsed morning hours instead of upcoming periods. It lacks daily forecasts, official alerts, imperial units, offset-aware instants, provenance, and correlation, and geocoding uses a cached location model (`LocationData`/`LocationInfo`) backed by memory/Redis with legacy records potentially missing `country_code` or timezone. The server uses `mcp-service-kit` with eager/dynamic discovery, typed tool outputs/error envelopes per ADR-0002, shared configuration and middleware, and an autouse outbound guard in tests.

## 4. Summary vs Plan

- **Minor** — Summary lines 23–26: Says all four *successful* results carry `request_id`, but omits that typed alert failure results (`unavailable`/`unsupported`) also carry it and that kit error envelopes/logs omit it (R8, D4, D5).
- **Minor** — Summary lines 17–22: Omits the daily default of 7 days (`days=7`) while naming `hours=12` (R3); text only says “typed daily (1-16 local days, default metric).”
- **Minor** — Summary line 20: “a 2 MiB cap” does not say this is the NWS response cap (R6/R7/D2), so it reads as a general cap.
- **Minor** — Summary lines 23–26: Omits the fixture-backed output-size record, eager/dynamic four-tool discovery checks, ADR review/superseding-ADR decision, and output-size acceptance threshold (R9/R10/D7).
- **Minor** — Summary line 24: Lists `weather_code` among nullable existing fields, but D4 defines `weather_code` as a new field on `CurrentConditions`/`HourlyForecast`, not an existing name.
- **Nit** — Summary lines 17–21: “Expand the two-tool catalog … to four” names only three tools because `geocode_location` is left implicit.

## 5. Sections I Couldn’t Paraphrase

- **Blocker** — Terms lines 82–84: The list is broken by a `---` line and an orphaned bullet fragment, ``provider: "NWS"` + `coverage` labels; no station/model-run/observation IDs are invented.`` It has no term label or subject (likely a truncated “Provenance” term) and cannot be reliably paraphrased or implemented.

## 6. Unexplained Project-Specific Terms/Components/Decisions

- **Minor** — R10 line 206 and D6 line 235: `ContentTypeError` is used without saying which library/type it is or why it maps to `internal_error`.
- **Minor** — R9 line 198: `service_description` is referenced without defining where it lives or what contract it has.
- **Minor** — Terms line 108–110 and R10 line 209: “failure/scope lenses” and “owner request” recording are process terms not defined in this plan beyond a link.
- **Minor** — D8 line 243: Hardcoded `uvx --from uv==0.13.5 uv lock` has no rationale or statement of the expected uv compatibility range.
- **Minor** — R3 line 147 / D1 line 215: “provider fixed-offset daily window/DST limitation is documented” does not state what limitation, exact behavior, or wording must be documented.
- **Minor** — Terms line 80–81 / R4: Known WMO-code labels are referenced but no label table/source is pinned; only the unknown-code format is specified.
- **Minor** — R10 line 208: The `<=4x` output-size threshold and owner-approval exception have no rationale or defined recording mechanism.
- **Nit** — Terms line 84: “coverage labels” is unexplained as a provenance concept without the missing term definition.

## 7. Disconnections Between Parts

- **Major** — R1 line 129 / D7 line 239 vs D4 line 227: Requirements specify `hours` 1–48 (default 12), but D4 says only “Keep legacy `ForecastRequest` deprecated (1–7)” without naming the new hourly request model/signature that accepts 1–48. The public tool schema is ambiguous.
- **Blocker** — R3 lines 143–145 vs D1 line 215: R3 promises one local calendar record per day with local `date` values, but D1 fixes daily labels to the request-time `utc_offset_seconds`. Across a DST transition inside a 1–16-day window, applying a fixed offset to daily epochs shifts times by an hour and can move labels to the previous local date; documenting the limitation does not satisfy R3’s result contract.
- **Major** — R3 line 145 / D4 line 227: The “authoritative” daily schema inventory does not name the top-level array field for records, does not give exact snake_case names for all record fields (“weather/code”, “max precip probability”, etc.), and does not say which base fields (`location`, `country`, `coordinates`, `timezone`, `data_source`) are included. The public daily response contract is incomplete.
- **Major** — Terms lines 97–99 / D3 line 223 / Assumptions line 249 vs R10: Invalid cached IANA timezone behavior is stated as “falls back to `"auto"` or fails validation,” leaving two different behaviors unspecified; no R1–R10 acceptance criterion or R10 test item forces a choice or covers malformed `LocationInfo`/legacy cache handling.
- **Major** — R5 line 166 vs D2 line 219: R5 requires that alerts never use the geocoding cache TTL and that repeated calls leave the geocoding cache unchanged, while D2 says alerts reuse geocoding and rejects only “geocoding-TTL caching.” It is unclear whether alert geocoding reads/writes the geocoding cache, only bypasses TTL expiry, or performs fresh geocoding.
- **Minor** — R10 line 207: Manual live check says NWS “supported/unsupported/empty lookups where available,” which makes the required live evidence conditional and non-deterministic without defining when omission is acceptable.
- **Minor** — R10 line 209 vs D7 line 239: Delivery requirements omit the close-time ADR review/superseding-ADR decision required by D7, so the delivery gate is incomplete.
- **Minor** — R9 line 199 vs D8: Docs/compose/Kubernetes updates are required, but the plan does not require the new `WEATHER_NWS_*` settings or defaults to appear in deployment manifests/config examples.
- **Minor** — Terms line 76–79 / R7: `Content-Type: application/problem+json` matching does not say whether media-type parameters (for example `charset=utf-8`) are accepted; strict comparison could misclassify a valid `InvalidPoint`.
- **Minor** — R10 line 208: “v0.4.0 from its tag/commit” does not identify the exact tag/commit or checkout procedure, and only the new service clock is said to be pinned; reproducibility depends on unstated setup.

## 8. Readability

- **Minor** — R6 line 174: The sort-key requirements pack two nested tuple schemes, casefold rules, missing-value buckets, ID precedence, and tie-breaking into one long sentence; split into a table or sub-bullets.
- **Minor** — R10 line 208: The output-size measurement and acceptance criteria are one dense sentence with nested clauses; split method, assertion, threshold, and exception handling.
- **Minor** — R1 line 130: One Given packs malformed core, shorter arrays, valid short/empty time, fabricated-value rules, and an old-test change; separate into atomic cases.
- **Minor** — D4 line 227: The full schema inventory is a single long paragraph; a field table per model would be easier to verify against R1–R8.
- **Minor** — D1 line 215: The boundary algorithm is embedded in prose with the rejected alternatives; an algorithm block plus separate rationale/rejections would be clearer.
- **Minor** — Plan-wide: Alert status/coverage/failure semantics appear in Summary, Terms, R5, R7, D2, Assumptions, Risks, Rollout, and Decision log; repeated normative text risks drift between copies.
- **Nit** — R9 line 198: “stale patterns (old two-tool catalog/launch paths/version refs/module READMEs/compose)” is too compressed to show what patterns must be tested.
- **Nit** — R1 line 130: “the old `{}` empty-forecast test becomes malformed” reads as if the test itself becomes malformed; specify the new expected error.
- **Nit** — Summary line 24: Slash-compressed “nullable `weather`/`weather_code`/direction/current `time`” makes grouping of nullable fields unclear.