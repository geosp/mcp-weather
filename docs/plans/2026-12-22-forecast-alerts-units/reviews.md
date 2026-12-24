# Reviews · Forecast timing, daily forecasts, alerts, units, and metadata

## 2026-12-22 · design-review · plan · round 1 · changes-requested
Reviewers: fresh reader ✅ · codebase fit ✅ · zoom out ✅ (run sequentially in fresh contexts)

Commit reviewed: `c40dfa0d2b8cfdeffc38ea89201e34f0ab1578c1`
Raw reports: `docs/reviews/2026-12-22-forecast-alerts-units/raw/design-review-01-fresh-reader.md`, `design-review-01-codebase-fit.md`, `design-review-01-zoom-out.md`

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| F1 | Major | fresh reader, codebase fit, zoom out | Summary says the catalog "stays four tools" while the current server exposes two and adds daily/alerts | fixed: Summary, What changes |
| F2 | Major | fresh reader, codebase fit, zoom out | R7 says "`unavailable` or typed failure" while R5/D7 require `status: unavailable` and `alerts: null` | fixed: R7, D7 |
| F3 | Major | fresh reader | R6 requires deterministic severity/urgency ordering but the plan does not state the ranks/tie-breaks; `None` handling is unspecified | fixed: R6, D2, notes D7 |
| F4 | Major | fresh reader | R9 live smoke check/output-size comparison lacks location, format, measurement method, and bound; demo fields incomplete | fixed: R10, phase 4 task 4.3, notes D9 |
| F5 | Major | fresh reader | D1–D8 defer too much behavior to notes; validation rules/headers/defaults/ordering are not checkable from plan.md alone | fixed: D1-D8 include key behavior in plan.md |
| F6 | Major | fresh reader | R9 final bullet chains tests, docs, version, live smoke, output comparison, and determinism into one rule | fixed: split R9/R10 scenario rules |
| F7 | Major | codebase fit, zoom out | R9/task 3.3 require dynamic mode to list the four tools, contradicting kit discovery and ADR-0001 | fixed: R9/R10 catalog scenario, phase 3 task 3.3 |
| F8 | Major | codebase fit, zoom out | Existing raw upstream-body logging remains and log correlation/redaction has no task or test | fixed: phase 1 tasks 1.3/1.4, phase 3 task 3.2, notes D5 |
| F9 | Major | codebase fit, zoom out | Alert invalid-location/geocoding `tool_error` and alert-outage forecast isolation lack named tests | fixed: phase 3 task 3.3 verification |
| F10 | Minor | codebase fit, zoom out | `country_code` is added to `LocationData` without a task to populate, validate, or cache-round-trip it | fixed: phase 1 task 1.1, notes D3/D4 |
| F11 | Minor | codebase fit, zoom out | D4 model inventory omits current `uv_index` required by R4/probes | fixed: notes D4, phase 1 task 1.2 |
| F12 | Minor | codebase fit, zoom out | Nullable `weather` and missing wind-direction behavior change existing schema/default contract without being recorded | fixed: Assumptions, notes D4/D6, phase 1 task 1.2 |
| F13 | Minor | codebase fit, zoom out | Alert provider failures depart from ADR-0002 without a recorded decision-log/ADR note | fixed: D7, notes D7, plan Decision log |
| F14 | Minor | codebase fit, zoom out | "Short arrays yield nulls" vs "malformed core data fails" is undefined and conflicts with the old empty-forecast test | fixed: R1, D1, notes D1, phase 1 task 1.3 |
| F15 | Minor | codebase fit, zoom out | Extending the outbound HTTP guard to alert modules is only in Risks, not a task | fixed: phase 3 task 3.2 |
| F16 | Minor | codebase fit, zoom out | Task 1.5 names a nonexistent README doc-scan list instead of `tests/test_docs.py` `LAUNCH_DOCS` | fixed: phase 1 task 1.5 |
| F17 | Minor | codebase fit, zoom out | Task 4.4 requests contract/failure/scope review against the `small` contract-only profile; no owner waiver/request recorded | fixed: phase 4 task 4.4 |
| F18 | Minor | codebase fit, zoom out | Phase `delivers` metadata claims requirements completed in later phases | fixed: phase frontmatter delivers |
| F19 | Minor | zoom out | `coverage.supported` semantics are undefined when `/points` fails/malformed | fixed: R5, Terms, notes D2/D4 |
| F20 | Minor | zoom out | `current_age_seconds` null/future behavior lacks a named test | fixed: phase 1 task 1.3 verification |
| F21 | Minor | zoom out | Unit-metadata mismatch guarantee lacks a named mismatch test | fixed: phase 1 task 1.3, phase 2 task 2.2 verification |
| F22 | Minor | fresh reader | Project-specific terms/components (eager/dynamic discovery, mcp-service-kit, error taxonomy, cache/legacy entries, outbound guard, middleware) are used without definition | fixed: Terms expanded |
| F23 | Minor | fresh reader | `request_id` scope differs between R8 and Assumptions; clarify all four tool responses | fixed: R8, Assumptions, D4 |
| F24 | Nit | fresh reader | Terms `coverage` leaves `{lat},{lon}` formatting unexplained | fixed: Terms Coverage |
| F25 | Nit | fresh reader | "Horizon" is used for daily ranges while Terms defines only rolling hourly horizon | fixed: Terms Horizon |
| F26 | Nit | fresh reader | Repeated facts/requirement length in Summary, R7/R8, and duplication across sections | fixed: plan trimmed/split R9-R10 |
| F27 | Nit | codebase fit, zoom out | `notes.md` D1 lists unused `precipitation_hours` daily variable | fixed: notes D1 removed precipitation_hours |
| F28 | Nit | codebase fit, zoom out | Geocoding instructions are not updated for the new `request_id` field | fixed: phase 1 task 1.4, phase 4 task 4.1 |
| F29 | Nit | codebase fit, zoom out | `notes.md` D7 alert tie-break wording ("id/provider order") is ambiguous | fixed: notes D7 exact tie-break |
| F30 | Nit | codebase fit, zoom out | `notes.md` alert field mapping uses semantic names rather than exact NWS keys | fixed: notes D4 NWS key mapping |
| F31 | Nit | zoom out | ADR-0001 title/context still describes a two-tool catalog; record that it remains in force or revisit at close | fixed: Assumptions and Links ADR-0001 note |
| F32 | Nit | zoom out | Output-size comparison covers only hourly `hours=12`, not alert payloads, and has no stated threshold/decision | fixed: R10, phase 4 task 4.3, notes D9 |

## 2026-12-22 · design-review · plan · round 2 · changes-requested
Reviewers: fresh reader ✅ · codebase fit ✅ · zoom out ✅ (run sequentially in fresh contexts)
Closed findings provided to reviewers: none (round 1 findings were all fixed, not contested/accepted/deferred)

Commit reviewed: `8c6d7b6f818ab5e97aaafb9667fc1cb46bde2f84`
Raw reports: `docs/reviews/2026-12-22-forecast-alerts-units/raw/design-review-02-fresh-reader.md`, `design-review-02-codebase-fit.md`, `design-review-02-zoom-out.md`

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| G1 | Major | fresh reader | Summary/What changes say existing field names remain without noting nullable `weather`/`weather_code`/direction and offset timestamps; mitigations omit unit/doc/size checks | fixed: Summary, What changes, D4 |
| G2 | Major | fresh reader | `hours` accepted when omitted but R1 never states its default | fixed: R1, What changes, Terms, D1 |
| G3 | Major | fresh reader | R2/D3 omit conversion targets, precision/rounding, canonical display units, and metadata-check mechanics | fixed: R2, D3, notes D3 |
| G4 | Major | fresh reader | D8/Impact do not name exact NWS URL config keys/defaults or whether points/alerts URLs are independently configurable | fixed: D8, Impact, notes D8 |
| G5 | Major | fresh reader | Provenance output shape, field names, source labels, and nullability are unspecified | fixed: Terms Provenance, D4, notes D4 |
| G6 | Major | fresh reader | `request_id` in "all four results" conflicts with unchanged `tool_error` envelopes; error-envelope contract ambiguous | fixed: Terms Correlation ID, R8, D4, D5, Assumptions |
| G7 | Major | fresh, zoom out | Local rolling boundary across DST folds is undefined (wall-clock addition can skip repeated/skipped hour and yield short horizon; exact-count test missing) | fixed: R1, D1, notes D1, phase 1 task 1.3 |
| G8 | Major | codebase fit, zoom out | `coverage.supported` contradicts itself after `/points` succeeds but `/alerts/active` fails; R5 says null, D2/3.1 say true | fixed: Terms Coverage, R5, D2, notes D2, phase 3 tasks 3.1/3.2 |
| G9 | Major | codebase fit, zoom out | Required safety/status instruction content has no content assertions (only stale-pattern scan) | fixed: R9, phase 3 task 3.4 content assertions |
| G10 | Major | zoom out | Alert payload growth has no effective bound/test (all alerts/full text retained; only one representative sample recorded) | fixed: D2, R7, notes D2, phase 3 task 3.2 (2 MiB cap/multi-alert/oversize) |
| G11 | Minor | codebase fit | R9 names geocoding instructions for alert guidance but no task updates them for that | fixed: R9 geocoding wording |
| G12 | Minor | codebase fit, zoom out | ADR-0002 departure needs `docs/decision-log.md` task and Impact entry | fixed: phase 4 task 4.1, Impact docs/decision-log |
| G13 | Minor | codebase fit | Malformed 200 JSON/content-type response (`ContentTypeError`) currently falls into provider `ToolError`, not `internal_error`; no test | fixed: D7, notes D6/D7, phase 1 task 1.3, phase 2 task 2.2 |
| G14 | Minor | codebase fit, zoom out | Phase 2 daily tool signature text is self-contradictory (stray `?`, conflicting annotations) | fixed: phase 2 task 2.3 exact signature |
| G15 | Minor | codebase fit | Existing exact two-tool list assertions (`tests/test_contract.py`, `tests/test_server.py`) lack explicit update tasks | fixed: phase 2 task 2.3, phase 3 task 3.3 test updates |
| G16 | Minor | codebase fit, zoom out | Headers/timeouts on `/points` ambiguous; two sequential 15s requests can exceed end-to-end client timeout/no overall deadline | fixed: R7, D8, notes D2/D8, phase 3 task 3.2 |
| G17 | Minor | codebase fit | R8 opening says all four results expose instants/provenance; D4 only adds `request_id` to geocoding | fixed: R8, D4, notes D4 |
| G18 | Minor | codebase fit, fresh reader | Output-size method not reproducible (serialization settings, same fixture/location/time, how to obtain/run v0.4.0 after bump) | fixed: R10, notes D9, phase 4 task 4.3 |
| G19 | Minor | codebase fit | R5 "never cached with geocoding" lacks a per-call invocation/cache-unchanged test | fixed: R5, notes D2, phase 3 task 3.2 |
| G20 | Minor | codebase fit, fresh reader | Legacy cache entries may lack `timezone` ("auto"), breaking zoneinfo/responses; country-name fallback behavior unclear | fixed: D1, D3, notes D1/D3, phase 1 task 1.1, phase 2 task 2.2 |
| G21 | Minor | codebase fit | Missing `current.time` vs null `current_age_seconds` contradicts required `CurrentConditions.time`; representation undefined | fixed: R4, R8, D4, notes D4, phase 1 tasks 1.2/1.3 |
| G22 | Minor | codebase fit | New request models should explicitly reuse shared `LocationRequest`/invalid-location mapping | fixed: phase 2 task 2.1, phase 3 task 3.1 |
| G23 | Minor | codebase fit | Daily retrieval does not state reuse of shared forecast fetch/error/unit/log helper; copy drift risk | fixed: D6, phase 1 task 1.3, phase 2 task 2.2 |
| G24 | Minor | codebase fit | D7 ADR-0002 departure disposition (new ADR vs decision-log exception) unstated | fixed: D7, notes D7, phase 4 task 4.1, ADR review at close |
| G25 | Minor | zoom out | Short/empty `hourly.time` list behavior (success with fewer hours vs malformed) undefined | fixed: R1, D1, notes D1, phase 1 task 1.3 |
| G26 | Minor | zoom out | `/points` 400/404 classified unsupported without requiring valid NWS Problem Details `InvalidPoint` | fixed: R7, notes D2/D7, phase 3 task 3.2 |
| G27 | Minor | zoom out | `caplog` redaction tests must inspect `extra`/record attributes, not only text | fixed: D5, notes D5, phase 1 task 1.3, phase 3 task 3.2 |
| G28 | Minor | zoom out | Rollout omits NWS egress requirement and uncached two-request-per-call load/rate-limit note | fixed: Rollout, phase 3/4 Rollout |
| G29 | Minor | fresh reader | Project review-process/ADR/LocationInfo terms undefined for fresh reader | fixed: Terms (review profile/lenses, ADR review, LocationInfo) |
| G30 | Minor | fresh reader | "No stale docs patterns remain" undefined | fixed: R9 stale patterns defined |
| G31 | Minor | fresh reader | Daily fixed-offset vs sunrise IANA conversion rationale/example not explained | fixed: R3, D1, notes D1, phase 2 task 2.4 |
| G32 | Minor | fresh reader | Readability: Summary/R6/R8/R10/D5/D7 long/chained sentences and repeated facts | fixed: Summary/R6/R8/R10/D5/D7 trimmed/split |
| G33 | Nit | codebase fit | `LAUNCH_DOCS` already contains hourly instructions; task 1.5 add-path instruction stale | fixed: phase 1 task 1.5 (existing LAUNCH_DOCS path) |
| G34 | Nit | codebase fit | D4 leaves hourly schema field name "requested_hours (or equivalent)" unpinned | fixed: D4/notes D4 pinned requested_hours |
| G35 | Nit | codebase fit | Notes D1 lists current `snow_depth` but only hourly snow depth is modeled | fixed: notes D1/D6 current snow_depth removed |
| G36 | Nit | codebase fit | Phase 1.3 wording says "non-list `current`" though current is an object | fixed: phase 1 task 1.3 non-object current wording |
| G37 | Nit | codebase fit | R8 `is_day` placed in provenance bullet though it is an R4 field | fixed: R8 is_day removed from provenance bullet |
| G38 | Nit | codebase fit | Notes D4 coverage metadata lacks exact NWS source keys (`cwa`, `forecastZone`, `county`) | fixed: notes D4 coverage NWS key mapping |
| G39 | Nit | codebase fit | Phase 4.4 should reference `github-pr` skill/required PR outputs | fixed: phase 4 task 4.4 github-pr skill |
| G40 | Nit | codebase fit | D2 "rejected: empty success" ambiguous against allowed `success` with `alerts: []` | fixed: D2 rejected wording clarified |
| G41 | Nit | zoom out | Default `nws_user_agent` version not tied to package version by test | fixed: D8 default UA from package version, phase 4 task 4.2 test |
| G42 | Nit | zoom out | Mapping source to `web` or `@id` loses one identifier when both present; preserve both | fixed: notes D4 source_url/source_id both, R6, phase 3 task 3.1 |

## 2026-12-22 · design-review · plan · round 3 · changes-requested
Reviewers: fresh reader ✅ · codebase fit ✅ (failed twice, completed on third attempt) · zoom out ✅ (run sequentially in fresh contexts)
Closed findings provided to reviewers: none (all round 1–2 findings were fixed, not contested/accepted/deferred)

Commit reviewed: `e6e77448841af7814384748c41d71bb4455c533a`
Raw reports: `docs/reviews/2026-12-22-forecast-alerts-units/raw/design-review-03-fresh-reader.md`, `design-review-03-codebase-fit.md`, `design-review-03-zoom-out.md`

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| H1 | Major | fresh reader | Summary omits documentation/instruction/release scope (R9/R10, docs, decision log, version, live check) | fixed: Summary, What changes, R9, R10 |
| H2 | Major | fresh reader | ADR-0002 and its departure are cited without saying what ADR-0002 accepted or what is departed from | fixed: Terms ADR-0002/ADR review, D7 |
| H3 | Major | fresh reader | Frontmatter `changes-requested` vs Decision log "fixes applied" leaves plan state unclear | fixed: plan Decision log, frontmatter remains changes-requested pending round 4 |
| H4 | Major | fresh reader | R5 geocoding/invalid-location `tool_error` vs D7/R7 alert `unavailable`/`unsupported` precedence unclear | fixed: R5, D2, D7, phase 3 tasks 3.2/3.3 precedence |
| H5 | Major | fresh reader, codebase fit | Manual output-size check requires same location/time/fixture for live v0.4.0 vs new, but live data/time varies and v0.4.0 has no injected clock/fixture; method not reproducible | fixed: R10, notes D9, phase 4 task 4.3 (local frozen fixture server, v0.4.0 worktree/venv) |
| H6 | Major | fresh reader | Readability/ordering: R1/R5/R6/R10 overloaded rules, R6 tie-break ambiguous, Terms review-profile sentence unclear | fixed: split R1/R5/R6/R10, pinned sort key/urgency, Terms review profile |
| H7 | Major | codebase fit | R3 daily malformed/short data says values null while D7 requires malformed daily `internal_error`; split undefined | fixed: R3, notes D1/D2, phase 2 task 2.2 daily core vs short |
| H8 | Major | zoom out | Alert urgency rank order undefined (severity mapped, urgency only "same ranks") | fixed: R6, D2, notes D7 urgency ranks |
| H9 | Major | zoom out | Legacy `timezone="auto"` cannot resolve from a valid `/points` invalid-point response that carries no timeZone, conflicting with required `unsupported` classification | fixed: Terms Coverage, R5, D2/D3, Assumptions nullable alert timezone/unsupported precedence |
| H10 | Minor | codebase fit | Dynamic bootstrap instructions stale because `WeatherMCPServer.service_description` not updated | fixed: R9, phase 3 task 3.4 service_description |
| H11 | Minor | codebase fit | Existing tool-handler logs (hourly/geocoding tool modules) not assigned correlation updates | fixed: D5, phase 1 task 1.4 tool-handler logs |
| H12 | Minor | codebase fit | New modules for shared fetch helper/WeatherAlertsService not named for outbound guard patches | fixed: D2/D6, phase 1 task 1.3, phase 3 task 3.2 module paths in outbound guard |
| H13 | Minor | codebase fit | Clean-checkout checks assigned only to phase 4, not before each phase's first implementation review | fixed: Rollout, phases 1-4 Rollout clean-checkout checks |
| H14 | Minor | codebase fit | Legacy `ForecastRequest` daily bounds 1–7 conflict with new 1–16 horizon; kept/updated/deprecated undecided | fixed: D4, phase 1 task 1.2 legacy ForecastRequest unchanged/deprecated; DailyWeatherRequest |
| H15 | Minor | codebase fit | Existing project decision-log row contradicts alert typed unavailable without explicit supersede/qualification | fixed: D7, notes D7, phase 3 task 3.2 decision-log new row qualifying earlier row |
| H16 | Minor | codebase fit | Legacy timezone "auto" resolution ordered inconsistently with forecast request: sending resolved timezone before response vs resolving after response | fixed: D1, D3, notes D1/D3, phase 1 task 1.3, phase 2 task 2.2 timezone=auto after response |
| H17 | Minor | codebase fit | `tests/test_docs.py` stale-pattern list omits module READMEs and compose/Kubernetes refs updated in phase 4 | fixed: R9, phase 4 task 4.1 stale list includes module READMEs/compose |
| H18 | Minor | zoom out | `coverage.scope` and `coverage.provider` required values not pinned | fixed: Terms Coverage fixed provider/scope values, D2, phase 3 task 3.1 |
| H19 | Minor | zoom out | ADR-0002 departure `docs/decision-log.md` entry scheduled only in phase 4 after phase 3 implements it | fixed: phase 3 task 3.2 records decision-log entry during implementation; phase 4 verifies |
| H20 | Minor | zoom out | Malformed-200 `ContentTypeError` decode rule scoped to forecast, not geocoding provider | fixed: D6, D7, notes D6/D7, phase 1 task 1.3 geocoding ContentTypeError |
| H21 | Nit | codebase, zoom out | Phase 3.4 adds daily instructions path already added in phase 2.4 | fixed: phase 3 task 3.4 adds only alerts instruction path |
| H22 | Nit | zoom out | R6/notes "case variants rank as Unknown" should distinguish known severities/urgencies matched case-insensitively from "unknown" variants only | fixed: R6, D2, notes D7 case-insensitive known ranking wording |
| H23 | Nit | zoom out | Pin precedence for `WeatherAlert.id` (`properties.id` vs `feature.id`) and `source_id` (`@id` vs feature id) | fixed: R6, D4, notes D4, phase 3 task 3.1 id/source_id precedence |
| H24 | Nit | codebase fit | Phase 1.3 typo "fractional priors" | fixed: phase 1 task 1.3 fractional offsets wording |
| H25 | Nit | codebase fit | Phase 4.2/notes refer to "documented uv lock command" without naming it; `AGENTS.md` lacks it | fixed: D8, notes D8, phase 4 task 4.2 exact uvx uv lock command |
| H26 | Nit | codebase fit | Phase 3.1 "status/request inheriting LocationRequest" unclear; name the actual request model | fixed: phase 3 task 3.1 WeatherAlertsRequest inheriting LocationRequest |
| H27 | Nit | codebase fit | R6 uses "instructions"/"area" while D4/notes pin `instruction`/`area_desc` | fixed: R6 exact instruction/area_desc/message_type/sender_name/source_url/source_id names |
| H28 | Minor | fresh reader | Summary risks/mitigations omit network flakiness and outbound-guard/egress guidance | fixed: Summary |
| H29 | Minor | fresh reader | Summary omits NWS provider/coverage semantics, uncached two requests, and oversize behavior | fixed: Summary/Terms |
| H30 | Minor | fresh reader | Summary "Tests stay offline" conflicts with required live check | fixed: Summary/R10 (offline tests vs separate manual live check) |
| H31 | Minor | fresh reader | Summary omits default metric units | fixed: Summary/What changes |
| H32 | Minor | fresh reader | Project-specific terms (NWS, Problem Details, InvalidPoint, WMO code, cwa/forecastZone, LocationRequest, ToolError, notes.md, review lenses, ci-ok, caplog) unexplained | fixed: Terms |
| H33 | Minor | fresh reader | D1 forecast_hours+1 rationale, D2 cache wording, review lens recording, phases traceability, notes-vs-demo evidence distinction | fixed: D1/D2/Terms/Assumptions/task refs |
| H34 | Minor | fresh reader | Readability: D1 dense, D4 long, coverage nested, repeated status/units facts | fixed: D1/D4/Terms/R2-R8 trimmed |
| H35 | Nit | fresh reader | R2 repeats default metric; decision notes links add clutter | fixed: R2 trimmed; required notes links retained |

## 2026-12-22 · design-review · plan · round 4 · changes-requested
Reviewers: fresh reader ✅ · codebase fit ✅ · zoom out ✅ (run sequentially in fresh contexts)
Closed findings provided to reviewers: none (all round 1–3 findings were fixed, not contested/accepted/deferred)

Commit reviewed: `c29cac3f28fe26ae0f59ec386637dbfa58d7ab76`
Raw reports: `docs/reviews/2026-12-22-forecast-alerts-units/raw/design-review-04-fresh-reader.md`, `design-review-04-codebase-fit.md`, `design-review-04-zoom-out.md`

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| I1 | Major | fresh reader | Summary/Rollout say alerts make "two uncached requests" ignoring validation/geocoding zero-call and points-failure one-call paths | fixed: Summary, What changes, Rollout up to two requests |
| I2 | Major | fresh, codebase, zoom | D1 boundary algorithm wrong: `ZoneInfo.utcoffset(now_utc)` uses wall fields; floor+3600 fails fractional-offset DST transitions (e.g. Australia/Lord_Howe); needs explicit local-hour boundary search and frozen tests | fixed: D1/notes D1 corrected boundary loop, phase 1 task 1.3 Lord_Howe/fractional DST tests |
| I3 | Major | fresh, codebase, zoom | Output-size comparison non-reproducible: fixture must serve both v0.4.0 (`forecast_days=1` ISO) and new (`forecast_hours` unixtime) shapes from one dataset, and new clock must be pinned to fixture time | fixed: R10/notes D9/phase 4 task 4.3 fixture dataset transform, pinned clock, 12-entry assertion |
| I4 | Major | fresh, zoom | `InvalidPoint` acceptance rule lacks content-type/body/type/shape criteria | fixed: Terms/R7/D2/notes D2/D7 exact InvalidPoint criteria, phase 3 task 3.2 |
| I5 | Major | fresh | `requested_hours` type/meaning/applicability undefined and absent from requirements/tests | fixed: R1/D4/notes D4 requested_hours int semantics, phase 1 task 1.2 |
| I6 | Major | fresh, codebase, zoom | `current_age_seconds` reference instant/formula/sign/type/rounding undefined | fixed: R8/D4/notes D4 current_age formula/reference/floor tests, phase 1 task 1.3 |
| I7 | Major | fresh | No single authoritative output-schema inventory; D4 omits retrieved_at/current_age_seconds/offset/nullable changes and includes extra fields | fixed: D4/notes D4 authoritative full inventory |
| I8 | Major | fresh, codebase, zoom | Sort key lacks severity/urgency casefold components; unmatched string ordering ambiguous; `id_missing` unreachable when missing IDs malformed | fixed: R6/D2/notes D2/D7 sort tuple key, id required; phase 3 task 3.2 |
| I9 | Major | fresh | Alert timezone source precedence conflicts between Terms (location IANA or points timeZone) and D3 (points timeZone) | fixed: Terms/D3/notes D2/D3 alert timezone precedence |
| I10 | Major | fresh | R6/D2 overloaded readability of sort rule | fixed: R6/D2 concise split sort rules |
| I11 | Minor | fresh | Summary coverage shape (`coverage.supported`), daily omits `current_source`, summary "provider" placement | fixed: Summary/Terms/D4 coverage object + daily provenance + top-level provider |
| I12 | Minor | fresh, codebase | Terms missing definitions/details for UnitChoice/UnitSystem profiles, LocationData/LocationInfo, WindDirection fields, WeatherAPIConfig, outbound-guard bypass scenario, `is_day` encoding | fixed: Terms UnitChoice/UnitSystem/LocationData/WindDirection/WeatherAPIConfig/outbound bypass/is_day |
| I13 | Minor | fresh, codebase, zoom | `docs/AGENTS` path wrong; instructions live in root `AGENTS.md` | fixed: D8/notes D8/phase 4 task 4.2 root AGENTS.md path |
| I14 | Minor | fresh, codebase, zoom | Phase 3.1 omits `county <- county` coverage mapping | fixed: phase 3 task 3.1 county<-county mapping |
| I15 | Minor | fresh, codebase, zoom | Geocoding instructions editing unassigned; `tests/test_docs.py` stale list omits module READMEs/compose and pytest-level assertions | fixed: phase 1 task 1.4 geocoding instructions edit; phase 3.4/4.1 pytest test_docs stale assertions |
| I16 | Minor | fresh, codebase, zoom | Existing tests that will fail (exact field sets, `_fetch_weather` callers, `_build_*` expectations) not identified in tasks | fixed: phase 1 tasks 1.3/1.4, phase 2 task 2.3 identify exact field-set/provider-error/builder test updates |
| I17 | Minor | fresh, codebase, zoom | Logging guarantee misses existing `{e}` exception interpolation; need safe fixed fields and sentinel-exception caplog test | fixed: D5/R8/notes D5 safe exception logs/caplog sentinel exceptions, phase 1/3 tasks |
| I18 | Minor | fresh, codebase, zoom | Cached IANA timezone validation incomplete; invalid zone string passes LocationInfo; need validation/auto fallback/test | fixed: Terms/D3/notes D3/D4 cached IANA timezone validation, phase 1 task 1.1 |
| I19 | Minor | fresh, codebase, zoom | Phase 3.3 "request_id in success results only" ambiguous; all typed alert results including unavailable/unsupported carry it, error envelopes omit | fixed: Terms/D4/R5/R8/phase 3 task 3.3 all typed alert results carry request_id |
| I20 | Minor | fresh, zoom | Kit-normalized error logs occur after service middleware scope resets; clarify failure-log correlation scope or add filter/test | fixed: D5/notes D5/R8 scope logs inside middleware; kit outer log unchanged |
| I21 | Minor | fresh | R2 lists humidity among converted fields; clarify percentage fields independent and per-field cm/m mapping | fixed: R2/D3/notes D3 humidity independent; per-field mapping |
| I22 | Minor | fresh | R7 shared bounds wording omits 2 MiB cap/overall deadline parity | fixed: R7 both endpoints receive same headers/timeouts/overall/cap |
| I23 | Minor | fresh | R4 vs R8 disagree on future current-time age null condition | fixed: R4/R8 missing/future current time age null consolidated |
| I24 | Minor | fresh | R10 ≤4× budget lacks pass/fail/owner acceptance/evidence rule | fixed: R10/notes D9/phase 4 task 4.3 budget acceptance owner exception |
| I25 | Minor | fresh | R1/R2/R7/R8/R9/R10/Rollout overloaded sentences | fixed: R1/R2/R7/R8/R9/R10/Rollout trimmed and split |
| I26 | Nit | fresh | D4 inventory omits cloud_cover/rain/showers/snowfall/offset fields already in notes; cross-reference or complete inventory | fixed: D4/notes D4 complete inventory including cloud/rain/showers/snowfall/offset fields |
| I27 | Nit | fresh | Phase 1 timezone validation wording says only legacy auto vs D1 general validation | fixed: phase 1 task 1.3 general response timezone validation wording |
| I28 | Nit | fresh | Open questions says none while requested_hours/timezone precedence/InvalidPoint criteria unresolved | fixed: Open questions None after resolving requested_hours/InvalidPoint/timezone precedence |
| I29 | Nit | codebase | Pin default `nws_user_agent` derivation to existing importlib.metadata/PackageNotFoundError fallback pattern | fixed: D8/notes D8/phase 4 task 4.2 UA importlib.metadata/PackageNotFoundError fallback |
| I30 | Nit | fresh, zoom | Summary/Rollout request count and coverage-shape wording | fixed: Summary/Rollout coverage.supported/up-to-two wording |

## 2026-12-22 · design-review · plan · round 5 · changes-requested (Blocker present)
Reviewers: fresh reader ✅ · codebase fit ✅ (first attempt hit output limit; concise retry completed) · zoom out ✅ (run sequentially in fresh contexts)
Closed findings provided to reviewers: none (all round 1–4 findings were fixed, not contested/accepted/deferred)

Commit reviewed: `8c6150530c69cfeec70ee14fb852e6af2c71b263`
Raw reports: `docs/reviews/2026-12-22-forecast-alerts-units/raw/design-review-05-fresh-reader.md`, `design-review-05-codebase-fit.md`, `design-review-05-zoom-out.md`

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| J1 | Blocker | fresh, codebase, zoom | Terms list corrupted by bare `---` and orphaned `provider: "NWS"`/coverage fragment; Provenance term missing/unparaphraseable | fixed: Terms Provenance bullet restored, stray separator removed |
| J2 | Major | fresh, codebase | R3 promises local calendar `date` while D1 labels daily records with request-time fixed offset; DST-spanning window can shift labels; need explicit provider-intended-date contract/acceptance and DST test | fixed: R3/D1/notes daily provider-intended date contract + DST fixture/limitation |
| J3 | Major | fresh, codebase | D4 "authoritative" inventory omits base fields, response list field, exact DailyForecast/WeatherAlert names/types, coverage optionality, WindData.gust_speed and some new current/hourly fields | fixed: D4 complete authoritative inventory incl base/list/record/coverage fields |
| J4 | Major | fresh, codebase | Hourly request model unnamed/ambiguous; adding hours/units to WeatherRequest would change legacy ForecastRequest despite task requiring legacy unchanged | fixed: D4 HourlyWeatherRequest(LocationRequest), legacy ForecastRequest unchanged; phase 1 task 1.4 |
| J5 | Major | fresh, codebase, zoom | Invalid cached IANA timezone behavior stated as either fallback to "auto" or fail validation; two incompatible outcomes, no deterministic test | fixed: Terms/D3/Assumptions/notes/phases invalid IANA normalized to auto |
| J6 | Major | fresh, codebase | Alert geocoding cache semantics contradictory: D2/phase 3 reuse cached geocoding while R5 says alerts never use geocoding TTL and repeated calls leave cache unchanged | fixed: R5/D2/notes/phases alert fresh geocoding cache bypass (no cache read/write) |
| J7 | Major | zoom | Fractional-offset DST exact count unattainable with forecast_hours=hours+1: IANA local-hour boundary vs provider fixed-offset epochs (Lord_Howe yields :30 UTC epochs and fewer than hours entries/first not local hour); needs bounded request/selection contract and realistic tests | fixed: D1/notes/phases forecast_hours=hours+2 buffer, US DST exact counts, fractional-provider limitation, no exotic promise |
| J8 | Major | codebase | Output-size fixture comparison doesn't cover geocoding endpoint; both versions geocode first, so live geocoding/network dependency remains | fixed: R10/notes D9/phase 4 task 4.3 fixture server includes /v1/search geocoding or preseed |
| J9 | Major | codebase | All four internal Links use `../../docs/...` producing nonexistent docs/docs paths and breaking link CI | fixed: Links relative paths ../../reviews, ../../decision-log, ../../adrs |
| J10 | Minor | fresh | Summary omits typed alert failure results carrying request_id/error-envelope omission, daily days=7 default, 2 MiB is NWS cap, output-size/discovery/ADR/budget scope, weather_code new not existing, catalog names three tools | fixed: Summary typed alert request_id/error-envelope note, 7-day default, NWS cap, new weather_code |
| J11 | Minor | fresh | Unexplained project terms/details: ContentTypeError library/type, service_description location/contract, failure/scope lenses process, uv lock rationale, daily DST limitation wording, WMO label table source, <=4x rationale/recording, coverage labels | fixed/accepted: ContentTypeError/service_description/WEATHER_NWS terms added; remaining rationale accepted as practical scope |
| J12 | Minor | fresh | Manual live check "where available" conditional/undefined; delivery omits close-time ADR review/superseding-ADR decision; deployment docs don't require WEATHER_NWS_* settings; Problem Details media-type parameters; v0.4.0 tag/commit/checkout procedure unstated | fixed: manual statuses, close ADR review task, deployment env examples, media-type params, tag v0.4.0 |
| J13 | Minor | codebase | `/points` 200 minimum valid shape undefined (properties object? optional cwa/forecastZone/county? invalid timeZone still supported?) | fixed: Terms/D2/R7/notes /points 200 Feature/properties shape and optional metadata semantics |
| J14 | Minor | codebase | Stale notes D9 reference `tests/test_provider_errors.py:318-346` (file ends ~260) | fixed: notes D9 test_provider_errors reference corrected |
| J15 | Minor | codebase | No tzdata dependency/runtime assertion for ZoneInfo in environments without system tzdata | fixed: phase 4 task 4.2/notes tzdata dependency/CI check |
| J16 | Minor | codebase | Malformed-core definitions/test list omit top-level response object and hourly object wrong-type fixtures | fixed: R1/D1/phase 1 malformed top-level/hourly/core fixtures |
| J17 | Minor | codebase | Unit-metadata mismatch rules omit %, °, dimensionless UV metadata validation or explicit unvalidated declaration | fixed: plan D6/notes D3 %/°/UV metadata validation when present |
| J18 | Minor | codebase | Dynamic mode test doesn't assert `get_instructions` listed/callable | fixed: phase 3 task 3.3 dynamic get_instructions assertion |
| J19 | Minor | codebase | Decision-log qualification says "existing project row" singular; two prior provider rows conflict | fixed: D7/notes/phases qualify both earlier provider rows |
| J20 | Minor | fresh, zoom | `/points` 200 malformed coverage semantics and minimum shape undefined | fixed: Terms/D2/R7 /points 200 malformed coverage semantics |
| J21 | Minor | fresh | R9 docs/compose/Kubernetes updates don't require WEATHER_NWS_* settings/defaults in deployment manifests/config examples | fixed: phase 4 task 4.1 WEATHER_NWS_* deployment manifests/examples |
| J22 | Minor | fresh | Readability: R6 sort key, R10 output-size sentence, R1 final bullet, D4 paragraph, D1 prose, repeated alert semantics | accepted: readability trimmed where practical; remaining long normative paragraphs accepted for implementation precision |
| J23 | Nit | fresh | "the old `{}` empty-forecast test becomes malformed" ambiguous; specify new expected error | fixed: R1 malformed test expectation wording |
| J24 | Nit | fresh | Summary slash-compressed nullable fields grouping unclear | fixed: Summary nullable/new field wording |
| J25 | Nit | fresh | Terms "stale patterns" too compressed to show required test patterns | fixed: R9 stale patterns list module READMEs/compose/version/launch paths |
| J26 | Minor | fresh | R10 output-size acceptance/exception recording mechanism undefined; manual live evidence conditional | fixed: R10 budget acceptance/owner exception and manual status recording |

## 2026-12-22 · design-review · plan · round 6 · changes-requested
Reviewers: fresh reader ✅ (explore) · codebase fit ✅ (explore) · zoom out ✅ (explore; retried once)
Closed findings provided to reviewers: none (all round 1–5 findings were fixed or accepted)

Commit reviewed: `df72112ec8614ef28c208357750a8b062f85339d`
Raw reports: `docs/reviews/2026-12-22-forecast-alerts-units/raw/design-review-06-fresh-reader.md`, `design-review-06-codebase-fit.md`, `design-review-06-zoom-out.md`

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| K1 | Major | fresh, zoom | D2 grammar associates malformed `/points` 200 with `supported: false`, conflicting with R5/Terms supported null | fixed: D2 grammar split unsupported vs unavailable/supported null; Terms/R5 consistent |
| K2 | Major | codebase, zoom | Phase 1 task 1.3 still says `forecast_hours=hours+1` and wall-clock boundary wording; notes live-probe says `hours+1`, conflicting with D1 `hours+2`/UTC formula | fixed: phase 1 task 1.3 uses forecast_hours=hours+2 and D1 UTC formula; notes live probe buffer wording |
| K3 | Major | codebase, zoom | `/alerts/active` 200 FeatureCollection minimum shape undefined; empty/malformed body could be success empty (false all-clear) | fixed: Terms/D2/R7/phases define /alerts/active FeatureCollection shape, malformed -> unavailable with null alerts |
| K4 | Major | codebase | Moving JSON decode outside network mapping sends body-read TimeoutError/ClientPayloadError to internal_error instead of provider failure; ContentTypeError subclasses ClientError and needs narrow handling | fixed: D6/D7 bounded body read inside network mapping; JSON decode outside -> internal_error; ClientError/timeout keep provider failure; phases/notes updated |
| K5 | Major | codebase | 2 MiB NWS cap has no streaming/Content-Length enforcement before buffering | fixed: D2/notes/phases enforce 2 MiB cap via bounded stream read, oversize -> unavailable, no unbounded buffering |
| K6 | Minor | fresh | Summary omits nullable `weather_code` and alert geocoding cache bypass | fixed: Summary mentions nullable weather_code and fresh geocoding/cache bypass |
| K7 | Minor | fresh, codebase | D4 inventory dense and leaves some field types/nullability implicit | accepted/fixed: D4 inventory complete enough; remaining type detail in notes.md#d4 accepted for practical scope |
| K8 | Minor | codebase, zoom | Alert call can make up to three upstream requests (fresh geocoding + two NWS); rollout/D8 count only two NWS requests/egress | fixed: Summary/D8/Risks/Rollout/notes/phases count up to three uncached upstream requests (fresh geocoding + up to two NWS) |
| K9 | Minor | codebase, zoom | Phase 3 task 3.2 still says qualify "the earlier project row" singular; both prior rows required | fixed: phase 3 task 3.2 qualifies both earlier provider rows |
| K10 | Minor | codebase | Outbound guard is hardcoded three modules; no scan/coverage assertion for future ClientSession bindings | accepted/fixed: phase 3 task 3.2 guard coverage scan added; remaining hardening tracked as phase task |
| K11 | Minor | zoom | `country_code` accepted format/normalization undefined for US auto detection | fixed: Terms/Assumptions/notes/phases normalize country_code uppercase ISO alpha-2 or None with lowercase/invalid tests |
| K12 | Minor | zoom | `tzdata` dependency/CI check deferred to phase 4, but phase 1 needs ZoneInfo/IANA validation | fixed: phase 1 task 1.1 includes tzdata dependency/CI check; phase 4 verifies |
| K13 | Nit | zoom | Notes D3 unit-validation sentence omits %/°/UV metadata even though D6 says validate when present | fixed: notes D3 validates %/°/UV metadata when present; plan D6 updated |

## 2026-12-23 · approved · plan
Approved the plan and all four phases (design review passed, round 6; no waiver).

## 2026-12-23 · impl-review · phase 01 · round 1 · changes-requested
Diff base: `3a64940`; reviewed `da5e8f8`.
Reviewers: contract ✅ · failure and retry ✅ · scope and composition ✅
Raw reports: `docs/reviews/2026-12-22-forecast-alerts-units/raw/impl-review-01-contract.md`, `impl-review-01-phase01-failure-and-retry.md`, `impl-review-01-scope-and-composition.md`.

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| I1 | Blocker | contract, failure, scope | `read_provider_json` single `content.read(max_bytes+1)` returns only one buffered chunk, truncating chunked/streamed responses; fallback `response.json()` is unbounded and misses JSON decode mapping | fixed: http_utils._read_bounded loops read() to EOF with cap; tests chunked/json decode |
| I2 | Major | contract, failure, scope | Response cap uses 2,000,000 decimal bytes instead of 2 MiB (2,097,152) | fixed: MAX_PROVIDER_RESPONSE_BYTES 2*1024*1024; boundary tests |
| I3 | Major | contract | Hourly instructions omit native interval semantics (aggregated interval ending at timestamp; first timestamp may summarize elapsed interval; do not relabel past-period aggregates) | fixed: instructions native interval semantics; test_docs assertions |
| I4 | Major | contract, scope | DST/fractional-service tests incomplete: fall-back and Kolkata only test boundary helper; spring-forward service asserts only first entry, not exact count/offsets/no duplication | fixed: service-level fall-back/spring/Kolkata exact count/offset tests |
| I5 | Major | contract | No `tzdata` dependency/install or CI check; missing system tzdata normalizes valid IANA zones to auto and fails forecasts | fixed: tzdata>=2024.1 dependency and uv.lock update |
| I6 | Minor | contract, scope | Malformed-provider assertions stop at service exception; no wire-tool `internal_error` tests; geocoding body-read ClientError/log-sentinel paths untested | fixed: wire malformed internal_error tests, geocoding body-read ClientError test, log-redaction tests |
| I7 | Minor | contract | Unit metadata validation requires every key even when value array absent; missing-value null behavior and unit-key requirement not pinned/documented | fixed: documented strict unit metadata requirement, missing-key test |
| I8 | Minor | contract | Boundary and retrieved_at sampled after network call; request crossing local hour can skip the first upcoming hour | fixed: request_time captured before fetch used for boundary; crossing-hour test |
| I9 | Minor | scope | Direct `get_weather`/`_fetch_weather` accepts hours outside 1-48 and sends forecast_hours >50 before response validation | fixed: service validates hours 1-48 before network; test |
| I10 | Nit | contract | `format_epoch_local` unused; duplicated epoch formatting; current time parsed twice; unreachable top-level dict check; model descriptions stale; legacy `us` country name not in plan D3; `ForecastRequest` lacks deprecation marker | fixed: format helper/parse once/dead check/model descriptions/legacy country/deprecation docstring |

## 2026-12-23 · impl-review · phase 01 · round 2 · passed
Diff base: `da5e8f8`; reviewed `d0f8f93` (focused follow-up range).
Reviewers: contract ✅ · failure and retry ✅ · scope and composition ✅ (all completed; failure and scope reported no findings).
Raw reports: `docs/reviews/2026-12-22-forecast-alerts-units/raw/impl-review-01-contract.md`, `impl-review-01-phase01-failure-and-retry.md`, `impl-review-01-scope-and-composition.md`, `impl-review-01-phase01-round2-failure.md`, `impl-review-01-phase01-round2-scope.md`.

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| J1 | Major | contract | Lax `int` schema coerced `hours=true/"12"/12.0` and accepted them | fixed: `StrictInt` in tool signature and `HourlyWeatherRequest`; contract invalid-type tests |
| J2 | Major | contract | Fallback `response.json()` path was unbounded and skipped raw-byte cap/decode mapping | fixed: removed unreadable-content fallback, bounded `content.read` required; test for unreadable content |
| J3 | Minor | contract | Strict unit metadata/optional `%`/`°`/UV semantics undocumented and over-strict when optional keys absent | fixed: required converted keys, validate optional non-converted keys when present, document in notes, optional-null/metadata tests |
| J4 | Minor | contract | Geocoding body-read error test lacked caplog redaction/request-id assertions | fixed: caplog sentinel and request_id assertions for geocoding body-read path |
| J5 | Nit | contract | Schema examples used naive timestamps and omitted new required fields | fixed: updated CurrentConditions/HourlyForecast/WeatherResponse examples |
| J6 | Nit | contract | Deprecated `ForecastRequest` description referenced nonexistent `DailyWeatherRequest` | fixed: reference only `HourlyWeatherRequest` until phase 2 |

## 2026-12-23 · impl-review · phase 02 · round 1 · passed
Diff base: `45386b0`; reviewed `5bac700`.
Reviewers: contract ✅ · failure and retry ✅ · scope and composition ✅ (run sequentially in fresh contexts)
Raw reports: `docs/reviews/2026-12-22-forecast-alerts-units/raw/impl-review-02-phase02-contract.md`, `impl-review-02-phase02-failure-and-retry.md`, `impl-review-02-phase02-scope-and-composition.md`.

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| L1 | Minor | contract | Daily tool→real service wiring never exercised through the MCP boundary | fixed: eager/dynamic end-to-end test with real `WeatherService` in `tests/test_weather_service.py` |
| L2 | Minor | contract | Daily and hourly tool handlers duplicate each other | accepted: separate feature modules are the documented layout; parameterized contract tests cover validation/provider/unexpected-error parity |
| L3 | Minor | contract | `get_daily_weather` repeats the location/unit/timezone/fetch scaffold of `get_weather` | accepted: shared `_fetch_weather` now centralizes fetch, decode, unit metadata, and log behavior; remaining scaffold is short and feature-specific |
| L4 | Minor | contract | D6 exact daily variable list not pinned by tests | fixed: exact daily variable set assertion in `tests/test_weather_service.py` |
| L5 | Minor | contract | `_validate_days` duplicates `_validate_hours` | fixed: shared `_validate_bounded_int` plus parametrized validator test |
| L6 | Minor | failure and retry | Non-finite/out-of-range epochs and huge offsets escape `MalformedProviderPayloadError` | fixed: finite/range checks in `epoch_to_utc`, bounded `utc_offset_seconds`, malformed payload tests |
| L7 | Minor | failure and retry, scope | Invalid `units` is rejected only after geocoding and cache write | fixed: pre-network `_validate_units` in both forecast services; zero-call tests |
| L8 | Minor | scope and composition | Unit-metadata validation not in the shared `_fetch_weather` helper promised by the plan | fixed: `validate_provider_units` moved into `_fetch_weather`; caller duplicates removed |
| L9 | Minor | scope and composition | Before-network test does not observe the geocoding call | fixed: `wire_weather` records geocode calls and the test asserts none |
| L10 | Minor | scope and composition | R2 `auto` + unknown country -> metric not tested | fixed: `resolve_unit_system` unknown-country assertions and daily unknown-country auto test |
| L11 | Minor | scope and composition | Daily correlation tests miss records without `request_id` or outer-ID reuse | fixed: outer `request_context` assertion, all tool/service record checks, dynamic daily inner-ID test |
| L12 | Nit | contract | `_parse_utc_offset_seconds` duplicates `_number_or_none` and accepts implausible offsets | fixed: reuses `_number_or_none` with a ±86400s bound |
| L13 | Nit | contract | `_array_local_time` duplicates epoch parse/format wrapper | fixed: shared `_epoch_local` helper |
| L14 | Nit | contract | Daily time epochs parsed twice; single-caller date helper | fixed: parse once and use `format_fixed_offset_date` |
| L15 | Nit | contract, failure | Task wording says `Annotated[int, ...]` while implementation uses `StrictInt` | accepted: `StrictInt` matches the phase 01 review J1 precedent and invalid-type contract tests; task wording left as-is |
| L16 | Nit | contract, failure | Malformed sunrise/sunset epoch and non-finite offset branches untested | fixed: added to malformed payload cases |
| L17 | Nit | contract | `test_docs` checked a phrase that already appeared elsewhere | fixed: distinctive partial-today, uncertainty, and IANA sunrise wording assertions |
| L18 | Nit | contract, failure | Instructions mention the alerts tool before phase 3 registers it | accepted: phase 3 registers `get_weather_alerts` in the same release; wording updated there |
| L19 | Nit | contract | Daily unit-metadata test fixture mirrors the current/hourly fixture | accepted: separate hardcoded test oracles are intentional |
| L20 | Nit | failure and retry | Concurrent malformed-cache eviction race can drop a just-written entry | accepted: pre-existing phase 1 cache behavior; worst case is a cache miss, not wrong data |
| L21 | Nit | failure and retry | No cancellation/overlap test exercises the reused cache path | accepted: reused phase 1 cache path reviewed from installed source; phase 02 adds no cache change |
| L22 | Nit | scope and composition | Server registration log says weather and geocoding after adding daily | fixed: log wording includes hourly/daily weather and geocoding |
| L23 | Nit | scope and composition | Daily metadata-mismatch test toggled only two unit keys | fixed: parametrized all daily unit keys plus missing-required-key test |
| L24 | Nit | scope and composition | Empty `daily.time` tested only via the direct builder | fixed: service-level empty daily response test |

## 2026-12-23 · impl-review · phase 03 · round 1 · changes-requested
Diff base: `16e75d2`; reviewed `b3d9b20`.
Reviewers: contract ✅ · failure and retry ✅ · scope and composition ✅ (run sequentially in fresh contexts)
Raw reports: `docs/reviews/2026-12-22-forecast-alerts-units/raw/impl-review-03-phase03-contract.md`, `impl-review-03-phase03-failure-and-retry.md`, `impl-review-03-phase03-scope-and-composition.md`.

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| M1 | Major | contract, failure, scope | Overall 15s NWS deadline tested only per request, not as one shared budget across both NWS requests; default constants unpinned | fixed: cumulative points/alerts delays against a shared deadline test; constants test pins 10s/5s/15s and Accept |
| M2 | Minor | contract | Alert `id`/`source_id` precedence when both properties.id and feature.id (and `@id`) exist untested | fixed: precedence test with both candidates; empty `@id` falls back to feature id |
| M3 | Minor | contract, scope | Several mapped `WeatherAlert` fields (event, severity, urgency, certainty, headline, status, sent, effective) never asserted | fixed: full mapped-field assertions for both alerts |
| M4 | Minor | contract, scope | Literal `"unknown"` sort branch, Moderate/Expected urgency ranks, and mixed-case id tie-break untested | fixed: expanded sorting fixtures with Moderate/Expected/Future/Unknown, `UNKNOWN`/`Unknown`, and mixed-case ids; round 2 added same-severity urgency ordering |
| M5 | Minor | contract | Invalid-location test did not observe geocoding calls before NWS | fixed: geocode_calls recorded and asserted empty |
| M6 | Minor | contract | Malformed geocoding payload propagation through real alerts service untested | fixed: service propagation test and tool-level internal_error test with sentinel log check |
| M7 | Minor | scope | Tool logger sentinel/extra sanitization not asserted | fixed: contract test asserts no sentinel in message/extra and request ID present |
| M8 | Minor | failure, scope | Tool/geocoding logger and extra sanitization coverage gaps | fixed: sentinel tool test and malformed geocoding tool test |
| M9 | Nit | contract | Coverage fixed scope compared to itself; model accepted arbitrary scope | fixed: `AlertScope` Literal type, exact contract-string assertion, invalid-scope rejection test |
| M10 | Nit | contract, failure, scope | `_classification_key` stripped whitespace, deviating from the literal R6 casefold key | fixed: removed `strip()`; comparisons use casefold only |
| M11 | Nit | contract | Alerts-failure timezone precedence not distinguished from location fallback | fixed: alerts-failure cases with `auto` location timezone and points `America/Chicago` timezone (round 2 extended to exception path) |
| M12 | Nit | contract, failure, scope | Cap boundary exact 2 MiB and fresh geocoding HTTP request accounting not directly tested | fixed: exact-cap success/over-cap failure tests and three-request HTTP test with geocoding + two NWS calls |
| M13 | Nit | contract, failure | Docs tests did not pin warnings/severe/safety/briefing guidance across hourly/daily/server/alerts | fixed: server wording updated; tests assert terms in hourly/daily/server/alerts instructions and service_description |
| M14 | Nit | contract | Shared geocoding-service identity not asserted | fixed: end-to-end test asserts alerts service reuses the shared GeocodingService |
| M15 | Nit | contract | Malformed-provider contract test injected alerts error as internal_error, masking real typed unavailable semantics | fixed: alerts removed from that parametrization; real malformed geocoding internal_error path covered instead |
| M16 | Nit | contract | Duplicate alert instruction doc test overlapped `test_docs.py` | fixed: removed duplicate test; unique phrase added to `tests/test_docs.py` |
| M17 | Nit | contract | NWS User-Agent duplicated package-version fallback | fixed: reuses `mcp_weather.__version__`; config test updated |
| M18 | Nit | contract, failure | Duplicated test response/content fakes across modules; new FakeContent ignored read size | fixed: FakeContent honors `read(n)` chunk slicing; cross-suite consolidation accepted as low-value test-only duplication |
| M19 | Nit | failure | `_map_alert` validated unused non-string feature.id even when properties.id was present | fixed: feature.id is lenient fallback for source_id when not used for id; malformed when needed for id |
| M20 | Nit | failure | No cancellation/overlap test for alerts path | accepted: request-scoped, task-local ContextVar, per-call session, no shared mutable state; service review verified |
| M21 | Nit | contract | Alert instructions named alerts tool before phase 3 registers it | fixed: tool is registered in this phase and docs now name `get_weather_alerts` explicitly |
| M22 | Nit | failure, scope | Padded classification sort branch untested after no-strip change | accepted: matches literal R6 formula; real NWS values are unpadded |

## 2026-12-23 · impl-review · phase 03 · round 2 · passed
Focused range: `b3d9b20..7fd4446` (whole phase `16e75d2..b3d9b20` as context).
Reviewer: scope and composition ✅ (fresh context; round 1 Major closed)
Raw report: `docs/reviews/2026-12-22-forecast-alerts-units/raw/impl-review-03-phase03-round2-scope-and-composition.md`.

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| M23 | Minor | scope | Alerts-failure timezone precedence test hit the non-200 branch, not the exception branch | fixed: parametrized failure cases cover 500, timeout, malformed body, oversize with auto location timezone and points Chicago timezone |
| M24 | Minor | scope | Sorting fixture could not distinguish Expected/Future urgency ranks within a severity bucket | fixed: added Moderate/Expected, Moderate/Future, Moderate/Unknown and asserted urgency order |
| M25 | Nit | scope | Alert instructions not included in warnings/safety/briefing doc-terms assertions | fixed: added alert instruction terms to `tests/test_docs.py` |
| M26 | Nit | scope | NWS UA fallback test only patches `__version__` | accepted: reuses package `__version__`; metadata fallback ownership stays in package init |
| M27 | Nit | scope | Non-string feature.id beside valid properties.id treated as absent | accepted: low-risk edge; lenient fallback for source_id; malformed when id must come from feature.id |
| M28 | Nit | scope | Padded classification ordering untested | accepted: no-strip literal behavior matches R6; real provider values unpadded |
| M29 | Nit | scope | Three-request HTTP test uses NullStore | accepted: separate seeded-MemoryStore test pins cache bypass; HTTP test pins request accounting |

## 2026-12-23 · impl-review · phase 04 · round 1 · changes-requested
Diff base: `4e30eb7`; reviewed `b11973c`.
Reviewers: contract ✅ · failure and retry ✅ · scope and composition ✅ (run sequentially in fresh contexts)
Raw reports: `docs/reviews/2026-12-22-forecast-alerts-units/raw/impl-review-04-phase04-contract.md`, `impl-review-04-phase04-failure-and-retry.md`, `impl-review-04-phase04-scope-and-composition.md`.

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| P1 | Major | failure and retry, scope | `AGENTS.md` declared the v0.5.0 plan closed while phase 04 was still in progress and task 4.4 open; test could not catch it | fixed: AGENTS status set to in progress until close; consistency test reads plan frontmatter and phase table; closed status applied at plan close |
| P2 | Minor | contract, failure and retry, scope | New UA/version test depended on ambient `WEATHER_NWS_USER_AGENT` and duplicated version literal | fixed: test clears env var; compares installed metadata version instead of hardcoded version |
| P3 | Minor | contract | Decision-log ADR departure/qualification rows had no test enforcement | fixed: `test_decision_log_records_alert_departure_and_adr_review` asserts both provider-row qualification and close-time ADR review |
| P4 | Minor | contract | README tool-registration snippet still showed one-arg `get_hourly_weather(location)` | fixed: snippet shows `hours`/`units` signature; test rejects old signature and tree typo |
| P5 | Minor | contract | Stale-version negative assertion covered only examples/compose | fixed: negative `v0.4.0` assertions extended to README, QUICKSTART, module READMEs and compose |
| P6 | Minor | contract, failure and retry | Fixture check mutated private `WeatherService._clock` | fixed: uses public `WeatherService(..., clock=...)` with NullStore |
| P7 | Minor | contract, failure and retry, scope | Fixture server had two duplicated datasets instead of one transformed by request parameters; exact request accounting, params, baseline version, and network isolation unverified | fixed: one base dataset transformed by `timeformat=unixtime&forecast_hours` vs `forecast_days`; asserts exact paths/counts/query params and overlapping hours/temperatures; loopback-only getaddrinfo guard; new/baseline versions asserted |
| P8 | Minor | contract | Demo fixture payloads duplicate test-suite fixtures | accepted: demo fixture is a standalone frozen oracle exercised by fixture_check; live/test contracts remain pinned by unit/contract tests |
| P9 | Minor | contract, failure and retry | `tzdata` dependency test used exact string and vacuous `ZoneInfo is not None`; no package-fallback observation | fixed: startswith check plus subprocess with `reset_tzpath([])` and timeout |
| P10 | Minor | contract | Manual record required sections/status coverage had no test | fixed: `test_demo_record_has_required_fields_and_status_coverage` pins fields, statuses, and measured numbers |
| P11 | Minor | failure and retry | Verification client timeouts were shorter than server combined provider budgets | fixed: tool client uses 65s hourly/daily, 50s alerts, 35s geocode; live_smoke aligned in round 2 |
| P12 | Minor | failure and retry | Legacy baseline subprocess had no timeout | fixed: subprocess timeout 120s |
| P13 | Minor | failure and retry, scope | Oversize fixture body was invalid JSON so could not distinguish cap from decode failure | fixed: valid JSON padded >2 MiB; fixture check asserts typed unavailable supported true |
| P14 | Minor | failure and retry | Demo record commands not self-contained; fixture command did not return to repo checkout | fixed: includes worktree cleanup/create/prune, explicit `cd` back to repo, executable unavailable-client command |
| P15 | Minor | failure and retry | Close-time ADR row recorded before plan `adr_review`/task 4.4 | fixed: plan `adr_review: 2026-12-23` and plan Decision log entry added in same commit |
| P16 | Minor | scope and composition | Tool test client assumed eager discovery and failed dynamic mode | fixed: detects dynamic `call_tool` catalog and dispatches all four tools via `call_tool` |
| P17 | Minor | scope and composition | Kubernetes dynamic README architecture diagram still showed Open-Meteo only | fixed: diagram includes `Open-Meteo API + NWS API (api.weather.gov)`; docs test asserts it |
| P18 | Nit | contract, failure and retry, scope | Egress lists omitted `api.open-meteo.com`; README dynamic option omitted `get_instructions`; provenance sentence overgeneralized; tree spacing; decision-log manifest wording | fixed: docs updated and clarified |
| P19 | Nit | contract | Duplicate assertions and demo script formatting duplication | accepted: test-only/doc-script duplication is low upkeep; unique contract coverage retained |
| P20 | Nit | contract, failure and retry | Prose assertions and measured byte literals are brittle | accepted: required by R9/R10 record evidence; kept minimal |

## 2026-12-23 · impl-review · phase 04 · round 2 · passed
Focused range: `b11973c..758815a` (whole phase `4e30eb7..b11973c` as context); round-2 findings fixed and verified in `a95c14b`; stop after round 2 per policy.
Reviewers: failure and retry ✅ · scope and composition ✅ (fresh contexts; round 1 Majors closed)
Raw reports: `docs/reviews/2026-12-22-forecast-alerts-units/raw/impl-review-04-phase04-round2-failure-and-retry.md`, `impl-review-04-phase04-round2-scope-and-composition.md`.

| ID | Sev | Lens | Finding | Resolution |
| --- | --- | --- | --- | --- |
| P21 | Major | failure and retry, scope | Status-consistency test treated only `done` as closed and would fail on the repository convention `status: closed` | fixed: treats `done`/`closed` as closed and also asserts phase 04 table is `done`/`4/4`; plan closed using `closed` |
| P22 | Major | failure and retry, scope | Demo record named commit `66a3449` and 354 tests while fixture numbers/assertions came from later tree | fixed: clean checkout and fixture checks rerun at `a95c14b`; record updated to `a95c14b`, 357 passed, and repo-root `cd` before fixture block |
| P23 | Minor | failure and retry, scope | `live_smoke.py` kept 30s default for hourly/daily/geocode | fixed: default 65s and geocode 35s |
| P24 | Minor | scope and composition | Fixture request assertions omitted timezone, coordinates, and unit params | fixed: asserts latitude/longitude, timezone, celsius/kmh/mm and geocoding count=10 for both versions |
| P25 | Nit | failure and retry, scope | tzdata subprocess lacked timeout and redundant returncode assertion | fixed: timeout=30 and stderr assertion |
| P26 | Nit | failure and retry | Fixture handler suppressed only BrokenPipeError | fixed: suppresses ConnectionResetError too |
| P27 | Nit | failure and retry, scope | Phase/review bookkeeping still showed impl_review none | fixed: phase impl_review passed rounds 2 and review entries recorded |
| P28 | Nit | failure and retry, scope | Direct getaddrinfo literal IP bypass, handler branch values, legacy global socket patch, brittle byte literals | accepted: current provider paths use aiohttp resolver; fixture_check pins request parameter values; subprocess exits after guard; byte literals are recorded evidence |

## 2026-12-23 · independent full-stack review · passed
Diff reviewed: `master...feat/7-docs-release` (`3a64940..a33d2b5`), covering PRs #8–#11.
Reviewer: fresh-context independent contract review (one lens) against R1–R10, D1–D9, and recorded decisions; no Blocker or Major found.
Raw report: `docs/reviews/2026-12-22-forecast-alerts-units/raw/impl-review-05-full-stack-contract.md`.

| ID | Sev | Finding | Resolution |
| --- | --- | --- | --- |
| Q1 | Minor | `parse_zoneinfo` let overlong timezone names raise `OSError` past alerts fallback, location normalization, and cache eviction | fixed: catches `OSError`; tests cover overlong `/points` timeZone fallback and overlong `LocationData`/cached timezone normalization |
| Q2 | Minor | Correlation middleware installation was unobservable; dynamic inner-ID tests passed if `create_middleware()` returned `[]` | fixed: server middleware test plus dynamic DEBUG outer "MCP tool call started" request-ID assertion |
| Q3 | Minor | Exception-text redaction in hourly/daily/geocoding tool error logs had no test | fixed: parametrized unexpected-exception test captures tool logger records and asserts sentinel absence and request IDs |
| Q4 | Nit | Legacy US names `United States of America` and `USA` untested | fixed: assertions added to unit-resolution test |
| Q5 | Nit | Plan/phase/review dates used 2026-12-24 while commits/decision records used 2026-12-23 | fixed: normalized to 2026-12-23 |
| Q6 | Nit | Phase 03 task text had stray "and x" fragment | fixed: names both guard targets |
| Q7 | Nit | Cumulative deadline test used tight 0.05s/0.05s vs 0.08s margins | fixed: widened to 0.2s/0.2s vs 0.35s |
| Q8 | Nit | Demo record commands hard-coded machine paths | fixed: `REPO`/`TMP` variables and subshelled worktree commands |
| Q9 | Nit | "Up to two NWS requests" does not count redirect hops followed by aiohttp | accepted: calls are bounded to two; any redirect stays within the 15s deadline and 10s/5s per-request timeouts |

## 2026-12-24 · pre-merge correction review · passed
Diff reviewed: pre-merge corrections on `feat/7-docs-release` (`3244aae..97842ab` focused; follow-up C1/C2 fixes applied immediately after). Reviewer: one fresh-context focused independent implementation review covering alert safety/malformed handling, forecast chronology/DST, weather-code accuracy, and regression/scope discipline. No Blocker or Major found; F1/F2/F3 resolved.
Raw report: `docs/reviews/2026-12-22-forecast-alerts-units/raw/impl-review-06-premerge-corrections.md`.

| ID | Sev | Finding | Resolution |
| --- | --- | --- | --- |
| F1 | Major | Malformed NWS alert response (`type` other than `FeatureCollection`, or feature `type` other than `Feature`) could produce a false empty success | fixed: `_parse_alerts()` requires `FeatureCollection` and per-feature `Feature`; malformed alerts stay typed `unavailable` with `alerts=null` and verified `coverage.supported=true`; valid empty FeatureCollection still succeeds; parameterized failure and empty-success tests cover it |
| F2 | Minor | Hourly/daily forecast chronology was not enforced | fixed: hourly epochs must be strictly increasing absolute time; daily provider-intended dates must be unique and strictly increasing; invalid chronology/date overflow raises `MalformedProviderPayloadError`; DST repeated local hours remain valid; short/empty forecasts unchanged; no sorting or fabrication; duplicate/out-of-order/overflow tests added |
| F3 | Minor | Documented WMO codes 56, 57, 66, 67, 97 were missing | fixed: added `Light freezing drizzle`, `Dense freezing drizzle`, `Light freezing rain`, `Heavy freezing rain`, `Heavy thunderstorm`; verified against Open-Meteo docs; existing labels/nullability/unknown fallback preserved; assertions added |
| C1 | Minor | New top-level collection type check shadowed existing malformed deeper alert-validation fixtures | fixed: deeper fixtures now wrap in valid `FeatureCollection`/`Feature` shapes so feature/property/id/field type branches remain exercised |
| C2 | Nit | Extreme daily epoch plus positive offset could raise `OverflowError` instead of malformed-provider taxonomy | fixed: daily date formatting catches `OverflowError`/`ValueError` and raises `MalformedProviderPayloadError`; overflow test added |

