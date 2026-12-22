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
