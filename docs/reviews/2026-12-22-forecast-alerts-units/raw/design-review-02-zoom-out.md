# Review report — design plan at `8c6d7b6`

## Blocker

None.

## Major

### M1 · Rolling-hour boundary is not defined or tested across the DST fall-back fold

- **Where:** `plan.md` R1 (`L89–93`), D1 (`L163`); `notes.md` D1 (`L41–48`); `phases/01-shared-hourly.md` task 1.3 (`L43–53`).
- **What is wrong:** The plan requires “next local boundary” selection and requests only `forecast_hours=hours+1`, but does not specify how to find that boundary during a repeated hour. The tests call for DST fixtures but describe checking serialized offsets, not selecting the boundary at a fold. At `01:30 EDT` (`fold=0`) on 2026-11-01 in `America/New_York`, the next boundary is `01:00 EST` (`06:00Z`). A natural local-floor-then-add-one-wall-hour calculation produces `02:00 EST` (`07:00Z`), dropping both `01:00 EDT` and `01:00 EST`; because only `hours+1` entries were requested, the response has `hours-1` entries.
- **Evidence:** Verified with `zoneinfo`: `01:00 EDT + timedelta(hours=1)` is `02:00 EST`, while absolute-time addition gives `01:00 EST`. Neither the plan nor the test list requires fold-aware boundary selection or an exact-count assertion at the fold.

### M2 · `coverage.supported` contract contradicts itself when `/points` succeeds and alerts fail

- **Where:** `plan.md` Terms/Coverage (`L64–68`) and R5 (`L118–120`); `notes.md` D2 (`L70–77`); `phases/03-alerts.md` task 3.1 (`L26–29`).
- **What is wrong:** R5 requires `coverage.supported` to be `null` whenever a timeout, HTTP/network failure, or malformed response occurs for “coverage/alerts”. Terms and notes instead define `supported` as `true` on success, `false` on unsupported, and `null` only when `/points` coverage could not be verified. If `/points` succeeds but `/alerts/active` times out or is malformed, the notes’ rule permits `status: unavailable` with `coverage.supported: true`, while R5 requires `null`. Phase 3.1 repeats the notes’ rule and no case pins the post-points failure state.
- **Evidence:** Compare `plan.md:120` (“malformed or unverified coverage/alerts … coverage.supported null”) with `plan.md:66–68` (“null when unverifiable”) and `notes.md:75–77` (“null when `/points` coverage could not be verified”). An implementer can satisfy one and violate the other.

### M3 · Required safety instructions have no content verification

- **Where:** `plan.md` R9 (`L145–150`), Risks (`L202–210`); `phases/01-shared-hourly.md` task 1.5, `phases/02-daily.md` task 2.4, `phases/03-alerts.md` task 3.4, `phases/04-docs-release.md` task 4.1; `tests/test_docs.py` (`L6–24`).
- **What is wrong:** R9 requires model-visible instructions to direct agents to `get_weather_alerts`, explain status semantics, forbid claiming safety from no returned alerts, and document daily limitations, units, and correlation. The only listed verification for the new instruction files is adding paths to `LAUNCH_DOCS`, whose test checks only three stale-pattern strings (`/mcp/`, `Dictionary`, `MIT`). Nothing asserts the new required guidance is present. The Risks section nevertheless claims “instruction tests” mitigate alert misreading.
- **Evidence:** Existing `tests/test_docs.py:18–24` has no content assertions for instruction files; phases 1.5, 2.4, and 3.4 only name the doc scan. Wrong or missing safety wording can ship with all checks green.

### M4 · Alert payload growth has no effective mitigation

- **Where:** `plan.md` Risks (`L207`), R6 (`L124–129`), R10 (`L152–157`); `notes.md` D9 (`L211–215`); `phases/04-docs-release.md` task 4.3 (`L33–40`).
- **What is wrong:** Hourly payload growth has a concrete `≤4×` budget, but alerts retain every alert and every field without truncation, and the plan records only one “representative mapped alert payload”. Recording a representative size neither bounds nor mitigates growth from many alerts or long NWS descriptions/instructions. A busy severe-weather event can produce a response much larger than the representative sample, exceeding client transport or model-context limits.
- **Evidence:** R6 requires “many alerts … every alert is retained” and “without truncation”; R10 requires only one representative mapped alert payload; no maximum count, size budget, or large-multi-alert fixture is specified.

## Minor

### m1 · Short or empty `hourly.time` lists are accepted as success
- **Where:** `notes.md` D1 (`L44–48`), `plan.md` D1 (`L163`), R1 (`L93`).
- **What is wrong:** The core validation requires `hourly.time` to exist as a list of numeric epochs, but does not require enough epochs after filtering to satisfy `hours`. A valid but short/empty time list returns a success response with fewer than the requested hours. Only shorter *value* arrays are specified to produce nulls.
- **Evidence:** Notes state “shorter numeric value arrays produce null … extra values ignored; no timestamps are fabricated” but do not define behavior when `hourly.time` itself has fewer entries than `hours+1`.

### m2 · `/points` 400/404 are classified as unsupported without requiring valid NWS Problem Details
- **Where:** `notes.md` D2 (`L70–71`), `plan.md` R7 (`L134–136`), `phases/03-alerts.md` task 3.2 (`L30–36`).
- **What is wrong:** The plan says `/points` 400/404 “invalid point” maps to `unsupported`, but a status-code-only check also treats a gateway/proxy 404, a wrong configured `nws_points_url`, or a malformed NWS error as “unsupported” rather than `unavailable`. The live probe shows NWS returns structured Problem Details with `InvalidPoint`; the plan should require that body classification.
- **Evidence:** `notes.md:63–65` records the actual 404 body as Problem Details `InvalidPoint`; task 3.2 only says “classify unsupported (400/404 invalid point) vs unavailable (… malformed)”.

### m3 · Two sequential 15-second NWS requests can exceed an end-to-end client timeout
- **Where:** `plan.md` R7 (`L134`), `notes.md` D8 (`L196`), `phases/03-alerts.md` task 3.2 (`L30–42`).
- **What is wrong:** `ClientTimeout(total=15, connect=5)` bounds each request, but the provider performs two sequential requests (`/points`, then `/alerts/active`). A stalled provider can consume about 30 seconds before returning typed `unavailable`; clients or proxies with shorter timeouts will see a transport failure instead of the promised status. No overall deadline is specified or tested.
- **Evidence:** Notes describe per-request timeout semantics; task 3.2 has fake-session tests for individual timeouts but no end-to-end elapsed-deadline test.

### m4 · `caplog` redaction tests may not observe raw bodies logged through `extra`
- **Where:** `plan.md` D5 (`L177–179`), `phases/01-shared-hourly.md` task 1.3 (`L49–53`), `phases/03-alerts.md` task 3.2 (`L37–42`); `mcp_weather/weather_service.py` (`L203–209`), `mcp_weather/geocoding_service.py` (`L226–232`).
- **What is wrong:** Existing raw upstream-body logs are attached via `extra={"response": text[:200]}`. A `caplog` test that checks only `caplog.text` or `record.getMessage()` will not see extra fields, so the sentinel can remain logged while the test passes.
- **Evidence:** Both existing provider error paths put the body in `extra`; the plan says “caplog sentinel redaction” without requiring inspection of record attributes/all extra values.

### m5 · The promised ADR-0002 decision-log entry has no task or impact entry
- **Where:** `plan.md` D7 (`L185–188`), Impact (`L220–224`); `notes.md` D7 (`L179–188`); phase files.
- **What is wrong:** The plan deliberately extends ADR-0002’s provider-failure rule for alerts and says the departure is recorded in `docs/decision-log.md` during implementation, but no phase task updates that file and the Impact list omits it. The plan’s own Decision log section is not the repository decision log.
- **Evidence:** `notes.md:187–188` explicitly names `docs/decision-log.md`; no phase task mentions it and `plan.md:222` lists `docs/plans/`, `docs/demos/`, and `docs/reviews/` but not `docs/decision-log.md`.

### m6 · Rollout omits the new NWS egress dependency and uncached request load
- **Where:** `plan.md` Rollout & rollback (`L212–214`), D8 (`L189–191`), R7 (`L131–136`).
- **What is wrong:** Rollout covers merge/tag/revert and cache compatibility, but does not tell operators to allow outbound access to `api.weather.gov` (or a configured proxy endpoint) or note that each alert call makes two uncached NWS requests. In egress-restricted deployments alerts will consistently return `unavailable`, and repeated alert calls add upstream rate-limit/load pressure.
- **Evidence:** The plan adds `nws_points_url`/`nws_alerts_url`, explicitly avoids alert caching (`L214`), and changes no existing egress documentation or rollout step.

## Nit

- `phases/02-daily.md` task 2.3 (`L34–36`): the text asks `units=... ?` and then gives `days: int = 7` “with `Annotated` bounds”; the stray question mark and contradictory signature can lead an implementer to omit the bounds that produce `invalid_arguments`.
- `plan.md` D8 (`L191`) / `phases/04-docs-release.md` task 4.2 (`L29–32`): no test ties the default `nws_user_agent` version to the package version, so the User-Agent can drift on the next version bump while version tests pass.
- `notes.md` D4 (`L129–134`): mapping `source` to `web` *or* `@id` loses one distinct NWS identifier when both are present; preserve both if R6’s “source URL/ID” is meant to cover both fields.