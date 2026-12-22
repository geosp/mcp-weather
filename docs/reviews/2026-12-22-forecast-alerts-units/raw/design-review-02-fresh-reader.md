# Review report

## From the Summary

The plan implements issue #7 as the v0.5.0 contract, expanding the two-tool server to four by fixing hourly forecasts to return upcoming local hours, adding daily forecasts, and adding typed NWS alert results whose `success`/`unavailable`/`unsupported` statuses prevent outages or unsupported locations from looking like an all-clear. Both forecast tools gain explicit metric/imperial/auto units, more documented Open-Meteo variables, offset-aware timestamps, provenance, and per-call correlation IDs; existing field names remain and all four responses carry `request_id`. It is needed because the current hourly tool often returns elapsed hours from midnight and the server lacks daily forecasts, alerts, imperial units, offset-aware instants, provenance, and correlation. The main risks are DST/fixed-offset handling, alert misclassification, unit metadata drift, log leakage, and stale instructions, with offline tests and a recorded live smoke check as stated mitigations and merge/tag work reserved for the owner.

## From the whole plan

The plan expands the catalog to four tools: rolling hourly forecasts with bounded `hours`, typed daily forecasts for 1–16 local days, and a separate NWS alerts tool with typed availability, coverage, and deterministic ordering, while adding units, documented Open-Meteo variables, offset-aware timestamps, provenance, current-condition age, and per-call request IDs. It also tightens input bounds and error classification, preserves existing field names while making some values nullable, updates instructions/docs/config/client/examples to v0.5.0, and requires offline deterministic tests plus a recorded live check and payload-size comparison. It exists because the current hourly implementation requests `forecast_days=1` and slices the first 12 entries, so morning calls return elapsed hours and the server cannot provide daily outlooks, official alerts, imperial units, offset-aware instants, provenance, or request correlation; a forecast without an alert field also cannot justify “no alerts.” The main mechanisms are `forecast_hours` with clock-injected local-boundary selection and `zoneinfo`, explicit provider unit-metadata validation, a separate geocoding-reusing alert provider without alert caching, shared typed models, tool-signature validation, middleware correlation with raw-log removal, and NWS point coverage with documented headers and timeouts.

## How the existing system works, per this plan

The existing catalog has two tools, `get_hourly_weather` and `geocode_location`, with eager discovery as the default tool mode under ADR-0001. `get_hourly_weather` requests `forecast_days=1` and slices the first 12 entries, so after midnight it returns mostly elapsed hours; the cited 09:53 evaluation received only 00:00–11:00. Existing responses use defaults for `weather`/`weather_code` and wind direction, and malformed forecast core data is associated with an old empty-forecast expectation; the server lacks daily forecasts, official alerts, imperial units, offset-aware timestamps, provenance, current-condition age, and request correlation. Geocoding uses a memory/Redis `LocationData` cache whose legacy entries lack `country_code`; errors use the kit's structured taxonomy, forecast/geocoding providers currently log raw upstream bodies, and tests already patch module `ClientSession` bindings through an outbound guard.

## Summary vs plan

- **Major — Summary (heading `Summary`, no ID) vs `R4`, `R8`, `D1`, `D4`:** The Summary says “existing field names remain” without noting that `weather`/`weather_code` and wind direction become nullable, old defaults disappear, and timestamps gain offsets. A reader could approve this as additive-only and miss the documented public-schema change; `D4` compounds this by saying “Preserve existing JSON names/shapes” immediately before describing a nullable schema change.
- **Minor — Summary (heading `Summary`, no ID) vs `Risks` and `R10`:** The Summary omits the payload-growth risk and its ≤4× size budget, and its list of mitigating mechanisms omits the unit-metadata validation tests and doc-scan/version/lock checks. It also says the named mechanisms “cover them,” which overstates their coverage.
- **Nit — Summary vs `Rollout & rollback`:** Summary assigns only merge/tag work to the owner, while the whole plan also leaves Docker publication and publication decisions to the owner.

## Sections that could not be paraphrased

No findings. Every section has a recoverable meaning; undefined terms are listed below rather than making a whole section unparaphraseable.

## Unexplained project-specific terms, components, and decisions

- **Minor — `R10` (`### R10`):** “profile implementation review” and “failure/scope lenses” are project review-process terms not defined in Terms; a fresh reader cannot tell what those review modes require or which reports block delivery.
- **Minor — `Assumptions`, `D7`, `Links` (`### D7`):** ADR-0001 and ADR-0002 are cited as binding authorities, and “ADR review at close” is required, but their constraints are only partly restated and the ADR-review process is not explained.
- **Minor — `Assumptions` (`## Assumptions`):** `LocationInfo` appears only as the validation layer for `LocationData`; its ownership, relationship to the cache model, and relevant fields are not explained.

## Disconnections and gaps between parts

- **Major — `R1` (`### R1`; also `## What changes`):** `hours` is accepted when omitted, but the plan never states the default count. Daily has `days=7`, and units default to metric, but hourly omission has no defined result; a builder could choose 12, 24, or another value and change the public contract.
- **Major — `R2` / `D3` (`### R2`, `### D3`):** Conversion targets, precision, and rounding are not specified in the plan. “Validated conversions” and “shared units enum/profiles” do not say the exact imperial display units for each field or how metadata is checked, and `D3` defers the mechanics to `notes.md#d3`; different implementations could expose different `unit_system` values.
- **Major — `D8` / `Impact` (`### D8`, `## Impact`):** NWS base URLs are said to be configured and `WEATHER_NWS_*` config exists, but only `WEATHER_NWS_USER_AGENT` is named. The exact URL configuration keys, defaults, and whether points and alerts URLs are independently configurable are left unspecified.
- **Major — `R3` / `R8` / `D4` (`### R3`, `### R8`, `### D4`):** “Provenance” is required as typed output, but its object shape, field names, allowed source labels, and nullability are never specified. An implementer can satisfy the prose with incompatible JSON schemas, so the public contract and its tests are not anchorable.
- **Major — `R5` / `R8` / `D4` (`### R5`, `### R8`, `### D4`):** The plan says all four “responses” or “results” carry `request_id` while also preserving existing structured `tool_error` behavior, but it never says whether error envelopes include `request_id`. Failure correlation and the error-envelope contract are therefore ambiguous.
- **Minor — `D5` (`### D5`):** The plan says to reuse the middleware UUID for nested dynamic calls and fall back in direct service calls, but it does not state how the ID is propagated across `call_tool` and the inner tool so that only one ID is generated per request.
- **Minor — `R6` (`### R6`):** The ordering rule lists `Unknown` and `other`, but it does not define whether missing/null values, literal `"Unknown"`, case variants, or unrecognized strings map to `Unknown` or `other`; the deterministic order is therefore underspecified.
- **Minor — `R10` (`### R10`):** The live record must compare serialized `structuredContent` bytes for v0.4.0 and the new hourly response, but the plan does not say how to obtain or run v0.4.0 after the tree is bumped to 0.5.0.
- **Minor — `R9` (`### R9`):** “No stale docs patterns remain” is required to be checked, but “stale patterns” is never defined, so the doc-scan test promised in `Risks` has no identifiable target set.
- **Minor — `D3` / `Assumptions` (`### D3`, `## Assumptions`):** The legacy geocoding fallback says “country-name normalization then metric”; it is unclear whether a legacy entry whose country name normalizes to the US uses imperial or falls straight through to metric.
- **Minor — `D1` / `R3` (`### D1`, `### R3`):** Daily labels use request-time `utc_offset_seconds`, while sunrise/sunset use IANA conversion and R3 says provider-intended dates must be preserved; the plan does not explain why the two paths differ or give a DST/fixed-offset date-label example, despite this being a named main risk.

## Readability

- **Minor — `Summary`:** The first sentence is over 60 words and bundles catalog expansion, three tool changes, and alert-status safety; split the catalog change from the safety contract.
- **Minor — `R6` third bullet:** The sentence is over 40 words and packs value preservation, non-coercion, retention, and a three-level sort; split the ordering rule into sub-bullets or a table.
- **Minor — `R8` third bullet:** The sentence is about 48 words and states five separate guarantees (provenance, `is_day`, no invented IDs, `request_id`, and log redaction); split them.
- **Minor — `R10` second bullet:** The sentence is roughly 68 words and combines manual-check contents, output-size measurement, the ≤4× budget, and the no-compact-format rule; split the manual verification from the size-budget requirement.
- **Minor — `D5`:** The sentence is about 45 words and lists six implementation actions; split middleware/correlation from log removal and tests.
- **Minor — `D7`:** The sentence is about 45 words and combines input bounds, location errors, forecast errors, alert errors, and an ADR exception; split the error mapping by tool or failure domain.
- **Minor — `D1` vs `R1`:** “Filter epochs from the next local boundary” reads as strictly after the current hour, while R1 requires the exact 10:00 boundary to include 10:00; say “smallest boundary at or after now.”
- **Nit — `R3`:** The phrase “precipitation-maximum meaning” is vague; name whether it means maximum precipitation probability or the daily total.
- **Nit — `R10` third bullet:** The final-delivery sentence is about 41 words and mixes review execution, extra lenses, PR linkage, and owner handoff.
- **Nit — Repeated facts:** `request_id`, unit rules, nullability, timestamp rules, and alert statuses are restated across Summary, What changes, Terms, Requirements, Decisions, Assumptions, and Risks; centralize the normative rule and cross-reference it.