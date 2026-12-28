# Tado X Enhanced — Development and Release Record

**Repository:** https://github.com/rleatherb/ha-tado-x-enhanced  
**Integration domain:** `tado_x`  
**Version described by this package:** `1.5.0`  
**Stable branch:** `main`  
**Development branch:** `develop`  
**Updated:** 28 December 2026

## v1.5.0 published · DEV-008 complete · 28 December 2026

[Release v1.5.0](https://github.com/rleatherb/ha-tado-x-enhanced/releases/tag/v1.5.0) was published as the latest stable release at 08:30:43 GMT following [PR #21](https://github.com/rleatherb/ha-tado-x-enhanced/pull/21). This entry supersedes earlier plans and outstanding candidate checks below.

- The approved RC1 archive has SHA-256 `fb73480a9e09df2ecb5c78c9221b83c31b5d8ed3c6a346fdd5d3f8332a697216`. Its 69 files matched the published Git tree `5c5fd8c90ba6d38d2ff42c151fcaa4213c43d301`. The tag, main and synchronised develop pointed to `6b0740f89b5754e7e329af78975989289f51bdc1` before this documentation-only update on develop. No runtime or version change.
- The exact archive passed 21 standalone scripts and 12 additional function checks. The repository documentation review and static checks covered 44 Python files, eight JSON files, services YAML, 31 actions, five translation sets, 20 CK04 entities, 76 local links and anchors, and 39 parsed examples.
- The maintainer accepted RC.1–RC.12 on the two-home installation, with RC.5 qualified. Child Lock occasionally showed a transient reversal in Home Assistant. In one case Off → On occurred in the same second and Off returned 11 seconds later at a 30-second polling interval. Cause unconfirmed. RC.6 was consistent and RC.12 passed overnight with no issues reported. No claim of 24 hours of observation or live coverage of every write path.
- [Issue #20](https://github.com/rleatherb/ha-tado-x-enhanced/issues/20) closed as completed after publication. The Panasonic Aquarea validation below applies to the unchanged functional code. Six maintainer comments now direct readers to the latest release in place of obsolete build and guide links. Preserve contributor reports. Removing links does not establish deletion of hosted files.

### Maintenance carry-forward

Monitor [#16](https://github.com/rleatherb/ha-tado-x-enhanced/issues/16) and the Child Lock observation separately. Seek reproducible timings and redacted diagnostics before changing refresh behaviour. COP month rollover feedback is welcome. Existing hardware validation limits remain. Heating Optimization and conventional programmer handling on CK04 systems are deferred. No further hardware-dependent changes without evidence and a realistic validation opportunity.

## DEV-009 · Room Temperature Reference (RTR)

Begin with DEV-009.1, baseline verification and the evidence record in section 2 of the agreed implementation specification. Project Sources contain RTR_Architecture_and_Design_Principles.md (revision 2) and DEV-009_RTR_Implementation_Specification.md (revision 1), both dated 26 December 2026. They are planning references outside the published repository.

Trace temperature and offset semantics, timestamp provenance and device inventory completeness before implementation. Distinguish an explicit zero offset from missing or invalid data. Record unresolved questions by model. Use existing observations only. Preserve per-home isolation, all existing interfaces, polling costs and native heating. RTR scope excludes adaptive control, modulation, pre-heating and schedule changes. Implementation and a target release version remain unassigned.

## DEV-008 closeout and v1.5.0 RC1 — 27 December 2026

The agreed release scope supersedes the historical plans below. Publication and approval are recorded separately. The development baseline is DEV-008.8AB r2 (SHA-256 `0b0d5f18153d41f9aef4573b4e1fda86b7ea25c72c8c4219eb80f8e7e41e6b7b`) plus the four-document update (`84d4edebc569563532638bb54f32236ea2c1f9859fdfd20f277a087011a70630`). Only release metadata and documentation change from that baseline. No functional changes or migration.

- DEV-008.3, .7 and .8A/B complete for read-only monitoring. [Huub’s acceptance report](https://github.com/rleatherb/ha-tado-x-enhanced/issues/20#issuecomment-8119285940) covers multiple days with one CK04 and Panasonic Aquarea. All 20 entities discovered with 17 enabled. Standby, recovery, water schedule transitions, COP rounding, 60 s / 1× / 5× polling and reload persistence passed. Conventional programmer polling was off. Room Feedback Mode and Hot Water Manual Off were discovered but live activation was not reported. Overlay and load shifting remained off during an observed Balance window. No universal inference about Balance or curve shift follows.
- DEV-008.5 and .6 complete for the agreed scope. Maintainer tests covered device naming, VA04 Child Lock reversals and PR04 Control Mode with RELAY on two homes. One transient Child Lock bounce was reported on a later first toggle. Recheck switches on the candidate. No live final-candidate acceptance claimed here.
- DEV-008.1, .2 and .4 remain evidence-dependent. Keep #16 open for recurrence. Carry forward the hardware limitations recorded below, including untested cooling, other heat pump makes, positive intervention flags and COP month rollover. Defer Heating Optimization and conventional programmer handling on CK04 systems separately. No additional work is assigned to the historical .8C label.
- Close #20 after publication. RTR belongs to DEV-009. Test the exact candidate, then retain the approved contents unchanged.

Documentation review includes README, CHANGELOG, CONTRIBUTING, all seven docs guides and licence notices. Six existing actions use their English descriptions in services.yaml without separate translation entries, as in v1.4.1. The three additional polling fields are covered across all five languages. The changelog links to the version tag without guessing the publication date.

### Historical release and development records

## v1.4.1 publication and DEV-007 completion — 19 December 2026

Version **1.4.1** was published at 14:42 GMT on 19 December 2026 as the latest stable release: [release notes and source archives](https://github.com/rleatherb/ha-tado-x-enhanced/releases/tag/v1.4.1). The tag `v1.4.1`, `main` and `develop` were independently verified to resolve to the same commit, `4785ed670e18323f1df827f21941e63a3e4b6eea`, with zero differing files. All 61 Git-tracked release files had been verified against the exact approved publication-ready RC1 before publication. The archived RC1 has SHA-256 `26511307620bbfa6e14a440609611d5c5abae4b39024a991862b33a9aa179b8e`. Its contents are the published baseline; preserve that archive and the release tag unchanged.

DEV-007 is complete for the agreed maintenance-release scope. This entry supersedes earlier pre-publication and outstanding-test statements below where later evidence is recorded; the earlier development history remains intact.

| Work package | Published outcome |
|---|---|
| DEV-007.1 | Failed supplementary requests respect configured retry cadence; same-day Heating Running Times handling corrected. |
| DEV-007.2 | Safe optional failure classification and HTTP-status diagnostics; existing authentication and rate-limit handling retained. |
| DEV-007.3 | Endpoint-specific cold-start Flow Temperature and Hot Water suspension after two consecutive qualifying HTTP 404 results, scoped per home and retried on reload or re-enablement. |
| DEV-007.4 | Suspended-capability attributes, availability/write guards, theoretical API estimate correction and preservation of preferences and entity identities. |
| DEV-007C | Distinct Healthy with warnings state (`healthy_with_warnings`) with existing higher-priority states and translated labels retained. |

Validation and approval: the publication-ready RC1 passed 17 standalone regression scripts, 12 explicitly invoked test functions, syntax and format checks (36 Python, eight JSON and services YAML), archive integrity and the mandatory public-documentation consistency review (31 actions, 61 internal links/anchors and 37 examples). The maintainer reported A.1–A.14, B.1–B.8 and RC.1–RC.7 PASS for the applicable maintenance and final-candidate checks, including the final reload/recovery checks. B.9 had not been tested on DEV-007B itself; reload was subsequently verified on the exact final candidate. Active Holiday Mode was not exercised directly during A.14. Midnight rollover has simulated coverage; A.15 live rollover and A.16 extended operation were not reported as tested at the release gate. B.10 (unsupported Hot Water) was not applicable. The maintainer approved publication with the remaining limitations. No new Home Assistant or live Tado API testing is claimed by this housekeeping entry.

The remaining hardware-dependent limitations are retained: supported Flow Temperature operation, unsupported Hot Water suspension/recovery, OpenTherm relay-control default disablement, live mobile-device monitoring and physical battery depletion. OpenTherm setpoint operation had been reported working externally. Exceptional API failure paths have simulated rather than deliberately induced live coverage. These are limitations of validation, not evidence of unresolved defects in all such configurations.

## DEV-008 — Post-v1.4.1 development and maintenance (19 December 2026)

The initial working baseline is the exact published v1.4.1 source plus this development-record-only update. The published archive remains unchanged. The new development ZIP differs from the publication-ready archive only in this file. After the maintainer adopts and commits this record on `develop`, that branch may be one documentation-only commit ahead of `main`; verify its actual tip before further development. No functional change, version increment, target release version or release date has been agreed.

### Initial conditional work programme

These provisional items carry forward the unfinished investigations and evidence-dependent implementation possibilities from DEV-007. They are permitted subjects for investigation, not commitments to implement them now. Reassess scope when collaborating users provide useful, reproducible evidence and agree to test any hardware-specific changes.

| Work package | Proposed scope | Conditions for progression |
|---|---|---|
| DEV-008.1 | Continue investigation of [Enhanced issue #16](https://github.com/rleatherb/ha-tado-x-enhanced/issues/16): stale temperatures, heating demand and `hvac_action` after commands. | Await reproducible recurrence on the current version, actual polling/Auto-Assist settings, timestamps, pre-reload Coordinator Health attributes/logs, affected rooms and comparison with Tado app. Correct code only if evidence identifies a defect; retain existing coordinator diagnostics and avoid indiscriminate refresh/reload requests. |
| DEV-008.2 | Review further capability-aware optional polling where justified, particularly mobile devices. This is a provisional enhancement, independent of any closed issue. | Progress only if collaborating users provide reproducible evidence of an unsupported capability or unnecessary/error-producing polling, relevant hardware/configuration and endpoint-specific response evidence. A valid empty mobile-device list is not an error or proof of unsupported capability; keep future discovery possible. Only extend suspension to another dataset if the evidence supports safe classification, recovery and per-home API accounting. Require appropriate live validation before accepting changes. |
| DEV-008.3 | Investigate [upstream issue #101](https://github.com/exabird/ha-tado-x/issues/101): Heat Pump Optimizer X (CK04) read-only power consumption and, optionally, operating mode. | Await a willing collaborator with compatible hardware and redacted response evidence. Establish whether the measurements are in an existing `roomsAndDevices` response or a separate Care & Protect endpoint; verify field semantics, units, availability and home/device association. Prefer reuse of existing polling. If a distinct endpoint is needed, assess capability and quota costs before design. A verified instantaneous power value in watts could be exposed as a Home Assistant power sensor with measurement state class; operating-mode sensor only if supported and meaningful. No inferred API fields/endpoints, speculative sensors, temporary diagnostics in a final release, or unverified hardware claims. Require collaborator live validation before acceptance. |
| DEV-008.4 | Conditional validation of outstanding hardware/device scenarios from v1.4.0/v1.4.1. | Seek cooperating users for supported Flow Temperature, unsupported Hot Water, OpenTherm default relay disablement and mobile tracking; retain accepted limitations if unavailable. Do not deliberately exhaust batteries or disrupt working systems merely to exercise a failure path. Additional fixes require actual evidence and design agreement. |

### Issue and contributor status at handover

GitHub was checked on 19 December 2026. Issue #16 is open: the later reporter corrected their own polling/configuration settings and reported recovery; the original reporter's root cause remains unconfirmed. [Issue #19](https://github.com/rleatherb/ha-tado-x-enhanced/issues/19) was closed as Completed by the maintainer on 19 December 2026 at 14:54 GMT, after publication of v1.4.1. The release addresses the likely explanation for the reported warnings, and the unsupported Flow Temperature scenario was reproduced and successfully tested locally. No further reporter feedback or independent confirmation of the original cause or resolution was received. The issue is no longer active or a basis for DEV-008.2. If a recurrence is reported on v1.4.1 or later, review the new evidence and reopen the issue if appropriate. Issue #18 was closed by the maintainer on 19 December because the reported countdown behaviour matches the Tado app's manual-control settings and the existing `set_climate_timer` action can specify the termination mode; no code change is warranted on the available evidence. Upstream issue #101 is open; the maintainer asked for redacted API response evidence and an Enhanced test collaborator on 19 December; no reply was present at handover.

### DEV-008.5 — Device recognition and capability consistency (21 December 2026)

Internal test build r1 from develop dc899c0. Manifest remains 1.4.1. No target release selected. The [CK04 investigation](https://github.com/rleatherb/ha-tado-x-enhanced/issues/20) continues separately. Its diagnostic hooks, monitoring controls and network requests are excluded.

- A/B/F. Nine models and six families in const.py. device_info.py supplies model and model_id consistently to sensors, binary sensors and child lock switches. Keep the former default names, including raw-code defaults for PR04, CK04, RU05 and SU05. The integration does not write user-defined names. No registry migration, new entity, service, polling or quota change.
- C. Existing eligibility is VA04 and TR04. TR04 is a receiver and the otherDevices path lacks a child lock reading. The default false value is insufficient evidence of capability. Keep the switch for compatibility while seeking a redacted TR04 capability report and registry evidence. Do not infer support for wired devices or request experimental control writes.
- D. TR04 with no valid room inherits the room with the most devices when available. Changing to a home parent would affect via_device_id, the default name and room device membership. Preserve the existing fallback pending separate agreement. PR04 does not inherit it.
- E. The maintainer reports PR04 in both homes, a functioning second-generation wireless sensor and no child lock for either wireless sensor generation. Confirm actual codes during live checks. RU05 remains unverified. Earlier evidence predates this build.
- Offline verification covers real coordinator processing with simulated API and registry inputs, all nine models plus an unknown code, advertised identification, TR04 fallback and explicit room, peer numbering, unchanged identifiers and overlapping room IDs. Live Home Assistant upgrade, naming and hardware checks remain outstanding.

#### DEV-008.5 r2 — Receiver corrections and r1 validation (21 December 2026)

The maintainer reported all four r1 live checks passed across two homes, covering general operation, model descriptions with codes, identity preservation and controls. Observed models include VA04, SU04, SU05, IB02 and PR04. These checks apply to r1 only.

This revision supersedes the r1 decisions on C and D above. Child Lock is restricted to VA04. TR04 and PR04 follow explicit same-home room references. Missing, invalid and stale references in otherDevices resolve to the home. Serial identifiers remain unchanged. No registry migration or deletion. No heat pump power calls, experimental monitoring, new actions, translations or version change.

Offline coverage includes two TR04 receivers and PR04, changing room populations, malformed and stale references, room membership, serial identity and actual switch setup with simulated Home Assistant and API calls. Live r2 validation is pending. Physical TR04 behaviour and the handling of a previously registered TR04 switch remain unverified.

#### DEV-008.5G r3 — Acknowledged switch states (21 December 2026)

R2.3 live observations on VA04 confirmed delivery in both directions. The control briefly reverted while Developer Tools retained the old value until polling. No intervening state change appeared in Activity. Refresh an already-open Tado web page before comparing. Other r2 live checks have not been separately reported.

After a successful write, Child Lock, Open Window and Flow Temperature Auto-Adaptation publish the new local value and still request the existing monitored refresh. No retries, artificial delays, pending-state windows or additional refresh requests. Holiday Mode and other controls are unchanged. Flow changes update the cached flag without marking a successful read and invalidate the attempt timestamp. A valid contradictory read wins immediately, including an in-flight response. This may produce real state changes and automation triggers if the backend returns stale data.

Offline checks exercise failed writes, ordered publication and refresh, rapid sequential reversals, expiry clearing, failed supplementary reads, stale readback and recovery. Live r3 validation pending. Compare the switch, Developer Tools, Activity and the refreshed Tado app in both directions. Check the two homes independently and test optional controls only where available. No heat pump telemetry included.

#### DEV-008.5G r4 — Delayed confirmation trial (21 December 2026)

On r3 the maintainer observed an immediate Child Lock reversal in Activity, with both transitions attributed to the user and the intended value returning around 30 seconds later. Stale readback is plausible but the raw response timing was not measured.

Retain immediate publication and schedule one monitored refresh five seconds after the most recent successful Child Lock, Open Window or Flow Temperature Auto-Adaptation acknowledgement per home. Apply at every primary interval. Flow invalidation moves to dispatch. Do not delay service completion, suppress periodic reads, or discard contradictory results. A poll in flight can still reverse a state. Pending timers are cancelled at unload. No CK04 telemetry or release version change.

Live test pending. Change Child Lock shortly after a scheduled poll. Compare Activity, Developer Tools and command refresh request time against the next successful read. Repeat in reverse, test a rapid pair and check both homes. Separate the timing of the request from the fetch. Review whether five seconds suffices before choosing a permanent policy.

#### DEV-008.8A/B r2 — standby and controller temperature, 24 December 2026

Based on complete r1 archive SHA-256 49bcd05579248544ba661562e078483670d9990d596fe4367ea666090ac28ce3. [Active water report](https://github.com/rleatherb/ha-tado-x-enhanced/issues/20#issuecomment-8032801771) shows 900 W, TARGET 49°C, next FALLBACK 40°C at 16:00 UTC and COP 5.59/2.51. Space operation stayed HEATING with standby true and controller power OFF, temperature null.

Enable Heating Standby Active for new registrations. Preserve existing registry preferences. Treat explicit OFF plus null as an available controller setting with an unknown numeric value. Retain all existing polling costs and entity identities. Regression coverage includes both observed scenarios, missing fields, stale data and recovery. Live checks on homes with and without CK04 remain pending. No release version assigned.

#### DEV-008.8A/B r1 — combined functional monitoring, 23 December 2026

Based on the complete DEV-008.7 r2 archive SHA-256 4ed1b07ae4d53b6b80e48d55ee2077328a8f6eb2291eb33029f7f4a1401f80f6. GitHub develop remained at dc899c0e9c9dd9052d2125589ac968f964274361 during preparation. No release version assigned.

[Issue #20 r2 evidence](https://github.com/rleatherb/ha-tado-x-enhanced/issues/20#issuecomment-8003007424) confirmed actual 48°C, FALLBACK 40°C, TARGET 49°C, next block 12:00 UTC and 5.58/2.48 COP consistent with app rounding. The controller setting differed from the schedule. The causes and COP period remain unconfirmed. The subsequent active-water snapshot is recorded above.

Remove the diagnostic download and its temporary tests. Preserve the state pair and add up to 18 entities. Independent details polling defaults to 5×. The COP timer uses one read approximately every six hours where supported, reusing a recent result across entry reloads. No changes to programmer controls or capability detection for conventional hot water. Handle that separately in DEV-008.8C. Updated options, action, five translations, documentation, health and API estimates. Offline testing uses simulated responses. Live non-CK04 and CK04 acceptance of this build pending.

#### DEV-008.7 r2 — temporary CK04 diagnostic, 23 December 2026

Built from DEV-008.7 r1 (SHA-256 bff110d558633e24d097ab790732329d197a388ce6fed610ce521c25b76021c2). The maintainer passed r1 checks on both homes. Issue #20 r1 snapshots matched the app at 617 W and 42°C during room heating and 920 W and 40°C during scheduled hot water production. The two circuit activity readings reversed between 100/0 and 0/100. Preserve intermediate percentages if observed. Both programmer reads returned NONE with null setpoint, constraints and next change. This evidence covers one Panasonic installation.

Only the two manual CK04 reads use expanded, bounded filtering. Review before sharing. The programmer filter remains strict. A fourth manual request checks heating and domesticHotWater under home.heatPump.consumption.cop, following the field selection in [Felix’s Energy IQ implementation](https://github.com/Head/ha-tado-x/blob/main/custom_components/tado_x/api.py). No billing data requested. Check availability and the aggregation period against Care & Protect. No periodic query, new entities, Panasonic dependency or change to controls. Remove the temporary COP query with the trial diagnostics before release unless separately approved. Live r2 validation pending.

#### DEV-008.7 r1 — temporary diagnostic build, 22 December 2026

Based on accepted DEV-008.6 r1 (SHA-256 9213fbc1b51f9266f50c3343be579d714e706b13187b54ab81cec05945e716a2). Maintainer confirmed all six live checks on both homes, including PR04 Gas boiler and RELAY. Issue #20 reports successful CK04 creation, matching power, and an Idle observation at 0 W. The earlier diagnostic session identified DOMESTIC_HOT_WATER. Functional long-run validation and cooling evidence remain outstanding. Ordinary Hot Water polling showed Unknown mode without a reported warning. The three buttons and mode selector are unverified on CK04.

Align activity display labels with Care & Protect and use Heat Pump Power Consumption for watts. Preserve state codes and identities. On request, read a single connected optimizer's state, details and the home's programmer DHW state. A selected download explicitly requests these reads even with normal polling disabled. There is no new periodic read, action or command. Inspect safe field subsets only. Match against app observations. No independent efficiency endpoint has been verified. No calculated COP. The three reads are sequential and the response times are retrieval timestamps.

Before any release remove the trial diagnostics.py, ck04_snapshot.py, get_heat_pump_details if unused and the temporary tests. Reassess validated fields and capabilities independently of the discovery build. See the r2 entry for subsequent r1 results.

#### DEV-008.6 r1 — 21 December 2026

Built on DEV-008.3D r1. The maintainer confirmed no heat pump settings or sensors, unchanged usage projections and healthy coordinators on two homes without CK04. One brief Child Lock reversal was observed on first use and did not recur. CK04 live sensor validation remains pending.

Adapted [donalfenwick’s PR #66](https://github.com/exabird/ha-tado-x/pull/66) for room and other devices independently of battery status. Control Mode is read-only with an optional interface attribute. The PR04 app shows Gas boiler and Relay. Live API field availability and HA display await confirmation. No control writes or new API requests.

#### DEV-008.5 r4 acceptance and DEV-008.3D sensor trial r1 — 21 December 2026

The maintainer reports stable Child Lock behaviour on r4 for immediate reversals, reversals around five seconds and later reversals. The five-second per-home delay is retained. Physical TR04, RU05, Open Window and Flow Temperature testing remains outstanding. Accepted development baseline is DEV-008.5 r4, SHA-256 0853ef29b804c611b85a9c1e6b654efbeecc84659deba709368c709eaf9f8906.

Issue #20 collaborator Huub confirmed a single CK04 in otherDevices and supplied three diagnostic readings (787 W and 854 W heating, 82 W NONE). Head provided the endpoint lead. Only one sample came from the timed session. The approximately 45-minute observed interval does not prove account tier or source freshness. Idle consumption remains visible. Cooling and domestic hot water mappings are provisional pending field evidence.

The trial introduces two opt-in sensors, independent polling and API accounting. The additional details and Energy IQ endpoints are excluded. No diagnostic trial code, automatic quota adjustment or version increment. Offline tests use simulated payloads and HA stand-ins. Live testing on homes with and without CK04, app comparisons and independent accuracy checks remain outstanding. No publication approval.

### Working and acceptance principles

- Begin from the complete development ZIP and verify its relationship to GitHub. Keep the source archive, release tag and public release documents unchanged until a separately approved future release requires updates.
- Screen fresh reports for configuration or expected behaviour before developing fixes. Ask for minimal redacted logs/response fields; exclude tokens, credentials, serials and private identifiers. Use on-demand read-only diagnostics only if needed and agree their scope.
- Preserve all supported functions and interfaces, multi-home isolation, existing identities, home-scoped schedules and API quotas. Keep provisional hardware-specific work outside release scope until evidence and a practical validation route exist.
- Record decisions, evidence, changes and limitations in this file; distinguish simulation/static validation from actual Home Assistant/Tado testing. No version or further release is assumed.
- Any substantive future release requires agreement on scope, full documentation audit, static and regression checks, appropriate live testing, exact publication-ready package approval and verification of the published tag and synchronised branches.


## DEV-007 — Post-v1.4.0 development and maintenance (20 November 2026)

- Version 1.4.0 was published on 20 November 2026, as confirmed by the maintainer. DEV-006 is complete. The historical pre-publication statement in the release record below is superseded by this entry; the approved release tag remains unchanged.
- The maintainer confirms that `main` and `develop` have been synchronised. The published tag and branch commit IDs have not been independently retrieved during this housekeeping exercise.
- Both supplied complete source ZIPs are byte-identical, with SHA-256 `a0536e3254fda24e925a5a3c72d81f23d76afd3fa7ac96d1a80376d5f47b1797`. Both pass archive integrity checks, contain 58 files and manifest version 1.4.0. All 12 individual documentation/licence files match the archive after line-ending normalisation. Python syntax and JSON/YAML parsing passed.
- The initial DEV-007 change is confined to this development record. No functional changes, version increment, target release version or publication date are agreed. The published source archive remains unchanged.
- Review and prioritise candidate work before allocating DEV-007.1 onwards. Issue #16 remains unconfirmed in root cause; retain existing coordinator diagnostics and review new evidence if available. OpenTherm relay-control default disablement, mobile-device monitoring and physical battery depletion remain accepted live-testing limitations. Exceptional API failures have simulated coverage. These are not automatic commitments for this cycle.
- Review the live issue tracker and outstanding contributions when accessible. No new live Home Assistant or Tado API tests are claimed. Preserve the historical record and apply the mandatory documentation and exact-package release gates for any future release.

### DEV-007 — Agreed initial work programme (2 December 2026)

The maintainer has agreed the following initial work packages, superseding the earlier planning-only status. Further fixes and enhancements may be added as evidence emerges. No implementation, target release version or publication date is agreed yet.

| Work package | Scope | Priority |
|---|---|---|
| DEV-007.1 | Investigate and correct supplementary polling retry cadence after failed requests; distinguish attempt timing from successful-data freshness. | High |
| DEV-007.2 | Improve safe API error classification and diagnostics, including HTTP status where available; preserve authentication and rate-limit handling. | High |
| DEV-007.3 | Capability-aware optional polling: distinguish configured preference, confirmed support and operational failure; issue a single informative warning and suspend routine requests for confirmed unsupported features. | High |
| DEV-007.4 | Review entity creation/availability, configuration behaviour and theoretical API usage accounting for unsupported features; preserve existing identities and user preferences. | Medium |

Issue #19 reports a Flow Temperature optional dataset failure and Degraded Coordinator Health. The underlying cause is not yet established; reporter feedback is awaited. Disabling an unused Flow Temperature option is a possible interim workaround, not a confirmed resolution. The latest follow-up report on issue #16 was withdrawn as a mistake, according to the maintainer; the original root cause remains unconfirmed.

Design direction: review all optional datasets, initially focusing on Flow Temperature, Hot Water and Mobile Devices. Confirmed unsupported features should produce one concise warning per home at startup or subsequent enablement, not repeated errors or routine polling, and should not count as operational failures in Coordinator Health. Preserve the configured checkbox preference and reassess on reload or re-enablement. Proposed warning: “Flow Temperature is enabled but is not supported by this heating system. Polling suspended.” WARNING level is recommended for this configuration condition. Do not infer permanent lack of support from a generic HTTP error or a transient failure. A valid empty mobile-device list is not itself evidence of unsupported capability; discovery of subsequently added devices must remain possible. Review endpoint-specific evidence and agree detailed detection and recovery rules before implementation.

All changes must remain home-scoped, preserve existing entities and action interfaces, and avoid additional unnecessary API traffic. Validate failure cadence, capability classification, recovery, health reporting, API estimates and multi-home isolation; distinguish simulated tests from live Home Assistant/Tado testing. No functional changes or new tests are claimed by this planning entry.

### DEV-007 — Maintenance release scope and first implementation (19 December 2026)

The maintainer has agreed to proceed with a v1.4.1 maintenance release. Issue #18 was closed by the maintainer; no integration change is required on the evidence available. Issue #19 has not provided further evidence of the Flow Temperature failure; the latest follow-up on #16 was withdrawn and the original cause remains unconfirmed. The upstream heat-pump data enhancement ([issue #101](https://github.com/exabird/ha-tado-x/issues/101)) is deferred pending meaningful hardware/API evidence and a tester. The published v1.4.0 source remains the baseline. GitHub tag v1.4.0 resolves to commit `cc71a38ab52f9a4fe966c5edc8542f54f5c20023`; remote develop was one development-record-only commit ahead when checked. This package incorporates the later agreed work programme from Project Sources.

**DEV-007.1 — Supplementary retry cadence:** record the time of each attempted supplementary read independently of successful-data freshness. Ordinary failures respect the 2×/5×/10× multiplier; 1× retains the existing every-main-update behaviour. Heating Running Times attempts once on the first eligible update of a new date and then uses the configured cadence even if no same-day cache is available. Previous-day values are not reused. Explicit Holiday Mode refreshes and flow-control refreshes retain their existing bypass rules. Settings changes and explicit invalidation make the relevant reads eligible again.

**DEV-007.2 — Safe failure diagnostics:** retain the existing exception-type diagnostic and add `failed_optional_dataset_details` to Coordinator Health with error category and HTTP status where available. Log transitions in exception type, category or HTTP status rather than repeated identical failures. Classify HTTP, timeout, network and invalid-response errors without including raw HTTP response bodies in the new diagnostics. Preserve whole-update handling for authentication and HTTP 429, and retain cached optional values where appropriate. A generic HTTP status does not establish unsupported hardware.

Files changed: coordinator, API transport, coordinator health, Holiday Mode manager, regression test harnesses and the relevant documentation. All 15 standalone regression scripts exited successfully, including the new DEV-007A simulated tests, and 12 zero-argument regression test functions were invoked explicitly and passed. Simulated coverage includes supplementary retry intervals, midnight rollover, recovery, immediate refreshes, main-frequency optional polling, per-home isolation and HTTP classification. Live Home Assistant/Tado testing remains outstanding for this package.

**Next:** DEV-007.3/4 remain open. Review endpoint-specific evidence for Flow Temperature, Hot Water, Mobile Devices and other optional datasets before suspending routine polling. The agreed warning must identify the particular dataset, e.g. “Flow Temperature is enabled but is not supported by this heating system. Polling for Flow Temperature suspended.” No automatic suspension or preference/entity/API-estimate changes are implemented in this first build. A valid empty mobile-device list remains supported. Validate the first build on the maintainer's homes, then agree detection and recovery rules for confirmed unsupported capabilities.

The integration manifest remains 1.4.0 during development testing. This is not a release candidate. The intended v1.4.1 version metadata and publication-ready documentation will be applied only at the agreed release-candidate stage, followed by the full release gate and explicit approval.

### DEV-007A — Live validation (19 December 2026)

Maintainer reported PASS for A.1–A.14 across the two homes: installation, existing entities, room readings, commands, hot water, schedules, supplementary sensors, health, API monitoring, normal polling, unsupported Flow Temperature, multi-home isolation, recovery and Holiday Mode refresh (inactive holiday, so limited direct confirmation). Observed-rate API estimate was initially unknown and subsequently calculated normally. A.15 midnight rollover and A.16 extended operation had not yet been tested. Exact failed supplementary request cadence was not independently established live; the simulated test remains the evidence for this.

On enabling Flow Temperature on a known non-supporting home, the coordinator reported Degraded, `failed_optional_datasets: {flow_temp: TadoXApiError}` and `failed_optional_dataset_details: {flow_temp: {category: not_found, http_status: 404}}`. Core successful refreshes continued (37 successes, zero failed refreshes at the recorded snapshot). The other home remained Healthy. Disabling Flow Temperature restored Healthy status. This is consistent with, but does not establish the cause of, issue #19.

### DEV-007B — Agreed capability suspension and effective polling (19 December 2026)

Working baseline: the live-tested DEV-007A ZIP (SHA-256 `fdad7df23db6707cca6d2f9e9772d0b80a1738bdde8a9f5839316011309d3e29`). The maintainer agreed to require two consecutive endpoint-specific HTTP 404 results before suspending routine Flow Temperature or Hot Water polling. Independent evidence: [Tado Hijack changelog](https://github.com/banter240/tado_hijack/blob/main/CHANGELOG.md) documents 404 caching for both Tado X read endpoints. The absolute false-positive rate is unknown. The design therefore describes the endpoint as apparently unavailable, not a positive hardware determination.

**DEV-007.3:** two consecutive `not_found`/404 results from the existing specific read endpoint, before any successfully processed response for that home/dataset during this coordinator's lifetime, suspend only that dataset. The first failure is Degraded and uses ordinary transition logging; the second issues one suspension warning identifying that feature, clears its operational failure, and stops routine calls until reloading or disabling then re-enabling. The second attempt uses the existing cadence (main for Hot Water, supplementary for Flow Temperature). Other errors, token refresh errors (including 404), auth/rate-limit/cancelled attempts and successes interrupt the streak; a previously successful feature continues normal retry behaviour. Core errors that do not reach the optional read do not count as a new endpoint attempt. No cached capability decision is persisted; no new endpoint, request, timer or periodic recheck is introduced. Config changes reset probe state and invalidate obsolete in-flight results without discarding positive session evidence. Mobile Devices, including a valid empty list, and all other datasets retain their existing polling behaviour.

**DEV-007.4:** separate configured flags from effective polling; expose `suspended_optional_datasets` with reason `endpoint_unavailable` and HTTP status 404 on Coordinator Health. Suspended datasets no longer degrade otherwise successful health, count in theoretical ongoing API usage, or allow their associated controls to make writes. Associated loaded entities report unavailable; no new IDs or registry deletions, no automatic checkbox changes. Existing capability-based platform entity creation and existing reload requirement for newly discovered entities are retained. The shared polling settings reconciliation also preserves the OpenTherm default-disabled relay controls when applying unrelated settings, matching the existing platform/options guard (previously enabled entries and user-disabled entries remain respected). No action schema or translation changes.

Validation: all 16 standalone regression scripts and 12 explicitly invoked zero-argument test functions passed. DEV-007B simulation covers two-home isolation, 404 streaks and interruptions, cold/warm support, timing, repeated warning suppression, multi-home core updates, toggles/reload, obsolete in-flight results, API projection changes (576 Flow Temperature and 2,880 Hot Water calls/day at 30 s and 5×), registry preservation and unavailable entity/write guards. Home Assistant live validation of this build is outstanding, including unsupported Flow Temperature and supported Hot Water; unsupported Hot Water has independent implementation evidence and simulation, not maintainer live evidence. A.15–A.16 remain outstanding unless subsequently reported. Keep v1.4.0 manifest until consolidation and the explicit release-candidate gate.

### DEV-007B — Live validation (19 December 2026)

Maintainer reported B.1–B.8 PASS: normal operation, Flow Temperature suspension, cessation/warning, theoretical API usage, two-home independence, preference preservation, disable recovery and re-enable recovery. B.9 reload recovery was not tested; B.10 unsupported Hot Water was not applicable. Coordinator Health transitioned Healthy → Degraded → Healthy with `failed_optional_datasets: {}`, `failed_optional_dataset_details: {}` and `suspended_optional_datasets: {flow_temp: {reason: endpoint_unavailable, http_status: 404}}`. At the observed snapshot 13 core refreshes succeeded and none failed. One suspension warning logged at 10:46:37. The maintainer requested a distinct visible health state for this otherwise successful but adjusted configuration.

### DEV-007C — Health-state refinement and v1.4.1 consolidation (19 December 2026)

Agreed user-facing label **Healthy with warnings**, machine state `healthy_with_warnings`. In an otherwise Healthy coordinator, a non-empty suspended-dataset mapping produces this state. An active optional failure still gives Degraded; higher-priority states retain original ordering. The local watchdog and existing entity unique IDs are retained. Fetch and command outcome attributes remain unchanged (a core success with only suspended datasets is still a successful fetch/command refresh). The transition into Healthy with warnings is logged at INFO because the endpoint-specific suspension already logs one warning. Added the enum option and corresponding English/German/French/Italian/Spanish labels. Existing exact-state automations may need to accept the new state when appropriate.

Baseline: DEV-007B (SHA-256 `bca18f5fbb9f91676c6c10490a5dbb0b5ee84b1e535b6990485c364c5a5fdcee`). The change is limited to health state selection, sensor enum/logging, translations, regression tests and documentation/version metadata. No new requests, endpoints, scheduling logic, actions, configuration migration or entity IDs. All DEV-007 work packages are implemented; A.15/A.16 and B.9 remain outstanding as of this record; B.10 not applicable on the maintainer's installation. Recheck the new state and reload on the exact release candidate, plus normal operation and overnight timing as applicable. Supported Flow Temperature, unsupported Hot Water, OpenTherm relay default disablement, mobile monitoring and depleted batteries retain prior live-test limitations.

Release-candidate static and regression gate: all 17 standalone scripts (including new DEV-007C) and 12 explicitly invoked test functions passed. All 36 Python files parse; all eight JSON files and services YAML parse. Checked README, CHANGELOG, CONTRIBUTING, DEVELOPMENT, LICENSE and all seven docs files against the consolidated source and relevant unchanged architecture; corrected current-release references while preserving feature-introduction version history. Checked all 31 action names against the action schema/source, 61 local links/anchors, 37 YAML/JSON example blocks and 32 Tado action examples against the action fields. Public documentation contains final release wording, no DEV/candidate/unreleased markers. Only the exact candidate approved after the live checks may be published.

The intended release is v1.4.1, dated 19 December 2026. This publication-ready candidate includes final manifest version, changelog and public documentation. Publication requires explicit maintainer approval of the exact package after live validation. No repository or tag has been changed.

## v1.4.0 release record

The DEV-006 cycle is complete for feature development. Version 1.4.0 consolidates OpenTherm domestic hot-water setpoint support, depleted battery handling, room and home schedule controls, heating duration sensors and historical actions, coordinator health and refresh reliability, and physical-device identification. There are 31 registered actions. The integration domain, existing action interfaces and home-scoped storage are retained.

| Work package | Acceptance and validation |
|---|---|
| DEV-006.1 | OpenTherm setpoint operation reported working externally; latest default relay-control disablement not confirmed on OpenTherm hardware. Accepted with qualification. |
| DEV-006.2 | Depleted battery interpretation and translation coverage checked in standalone tests; physical exhaustion not live-tested. Accepted with qualification. |
| DEV-006.3 | Room and home schedule controls validated live. |
| DEV-006.4 | Heating duration sensors, room IDs and historical actions validated live. |
| DEV-006.5A | Eight live checks passed. |
| DEV-006.5B | Nine applicable live checks passed; mobile-device monitoring not used or live-tested. |
| DEV-006.5C | Eleven live checks passed. |
| DEV-006.6 | Blink Display validated on VA04 and SU04 devices. |
| Consolidation | All ten live checks passed on the maintainer's non-OpenTherm homes; 14 standalone regression scripts previously reported passing. |

The exceptional API failure paths have simulated rather than deliberately induced live coverage. The root cause of issue #16 remains unconfirmed. Battery exhaustion testing is disproportionate to the narrow change; unsupported OpenTherm relay-control calls may still produce API errors if controls remain enabled. These limitations were explicitly accepted by the maintainer. See CHANGELOG.md for public release details and contributor credits.

The last confirmed published baseline during this development cycle was v1.3.0 (10 November 2026), commit `d12fe8ef55b899af5169dbde3354a47a60807bac`. This record does not assert that a v1.4.0 tag has been created. Publication requires approval and validation of the exact final package. Changes after approval require renewed validation. Preserve previous release tags.

## Historical development records

The following records preserve decisions and evidence as recorded at the time, including superseded designs and interim testing status. They are not descriptions of outstanding work in v1.4.0.

## v1.3.0 release record

Published 10 November 2026 after DEV-005 and its documentation/release-readiness review. The release includes five home-wide actions, the Schedule profile status sensor, updated temperature selectors, Holiday Mode polling-default handling and the Marketplace/HACS installation guide. The release tag is immutable for this development cycle. Consult `CHANGELOG.md` for the published feature inventory and the precise scope of reported tests.

## DEV-006 — Post-v1.3.0 maintenance and enhancement planning (10 November 2026)

- Baseline: published v1.3.0 source and documentation, with the `main`, `develop` and release tag verified as synchronised before housekeeping.
- Initial task: update only the current development status and establish DEV-006 while retaining DEV-001 through DEV-005 history as an audit trail.
- Next task: collect, investigate and prioritise candidate work packages before functional editing.
- No version bump, release date, release-candidate package, Home Assistant functional test or Tado API test is implied by this record.

## v1.2.0 release record

Published 9 November 2026 after completion of DEV-004. The release includes 20 registered actions, coordinator-driven supplementary Holiday Mode polling (rather than an independent Holiday Mode periodic timer), the 5× default multiplier, and observed and theoretical daily API usage estimates. The published v1.2.0 tag must remain unchanged. Refer to `CHANGELOG.md` for the public release record and its validation limitations.

## DEV-005 — Documentation reconciliation (9 November 2026)

The v1.2.0 source was reviewed before editing. This documentation-only package corrects the current development status in this file, the registered action count and `set_polling_options` inventory in `docs/ARCHITECTURE.md`, and outdated Holiday Mode polling descriptions in `docs/ENTITIES.md`, `README.md` and the architecture lifecycle section. The architecture diagram also identifies the Holiday Mode manager and its coordinator-driven polling/boundary callbacks. Public documentation was reviewed for contradictory descriptions. No integration code, manifest, translations, action schemas, API requests, entity identities or stored settings were changed. Static validation results are reported with the accompanying DEV-005 package; no additional live Home Assistant test is claimed.

## Next-cycle verification priorities

1. Establish future changes against the latest accepted `develop` baseline and complete source package.
2. Verify both configured homes, entity identities, device associations and existing automations when changes could affect them.
3. Regression-test schedule profiles, extended climate timer, hot-water selection, Holiday Mode, historical data, API monitoring and setup/unload as appropriate to the change.
4. Check translations, Home Assistant action selectors and labels after user-facing changes.
5. Measure or assess additional Tado API calls before introducing new polling or verification requests.

These are ongoing development verification priorities, not claims that all scenarios were tested for `v1.4.0`.

## Development rules

1. Preserve the integration domain `tado_x`, existing config entries, entity identities, action interfaces and supported behaviour unless a change is explicitly agreed.
2. Keep all state and operations scoped to the correct Tado home, including where room IDs overlap.
3. Preserve schedule profiles, Home/Away settings, climate timers, hot water, historical data and API monitoring.
4. Avoid unnecessary Tado API calls; consider both main and schedule polling and account quotas.
5. Discuss architectural implications before implementation. Make minimal, focused changes.
6. Update `services.yaml`, `strings.json`, relevant `translations/*.json`, documentation and `CHANGELOG.md` when behaviour changes.
7. Validate Python syntax, JSON/YAML parsing, package layout, ZIP integrity and internal consistency. Record live Home Assistant/Tado API tests separately; static validation is not runtime verification.
8. Do not bump the version or publish a release without explicit approval.

## Working procedure

1. Start from the latest complete integration source and check its relationship to the `develop` branch.
2. Investigate an issue, agree the design and record decisions in this file.
3. Implement minimal changes and produce complete replacement files or an updated complete development ZIP.
4. Perform and report static validation, then install and test in Home Assistant as appropriate.
5. Record test results, unresolved problems and any follow-up corrections.
6. Commit accepted changes to `develop`, with descriptive commit messages.
7. Replace the Project's development ZIP and update this file and relevant individual documentation Sources to match the accepted baseline.
8. When release scope and testing are agreed, prepare release notes, agree a semantic version, merge to `main`, tag and publish. Do not do this automatically.

## Previous investigations

DEV-001 introduced Holiday Mode entities and state management in `v1.1.0`; DEV-002 corrected date updates in `v1.1.1`. The Stage C–G diagnostic builds and associated Home Assistant logs are historical evidence rather than release-facing changelog entries. The `CHANGELOG.md` records published changes and their stated validation scope.

## DEV-003 — Authentication reliability (v1.1.2)

A consolidated implementation based on community PRs #5 (rotating refresh-token race), #6 (Home Assistant SSL context and authorisation-code logging) and #7 (transient refresh failures). Contributions by @cmatte are acknowledged in PR #9 and the v1.1.2 changelog. DEV-003 was incorporated into v1.1.2 following PR #9.

- `api.py`: per-client refresh lock covers explicit, expiry-triggered and HTTP-401-triggered refreshes; a 401 retries once using the current token, avoiding duplicate rotations. Refresh errors distinguish known rejected credentials from transient network/server conditions. The existing token persistence callback remains in place. Device authorisation uses Home Assistant's SSL context and no longer logs the user code.
- `__init__.py`: setup refreshes only when the access token is missing or close to expiry; initial coordinator update still checks connectivity. Transient refresh errors become `ConfigEntryNotReady` rather than reauthentication requests.
- No config-entry, entity-ID, unique-ID, integration-domain, schedule, hot-water, Holiday Mode or action-interface changes. Per-home API instances and credentials remain independent. Same-account multi-home refresh-token behaviour remains unverified.
- Logging enhancement: debug-only success entries identify `home_id`, refresh `reason` (`expiry`, `missing_token`, `http_401`, or `explicit`) and `expires_in`; token persistence logs identify `home_id`. No credentials or device codes are logged. The home ID is assigned before startup refresh.
- Maintainer confirmed live token refresh and persistence for both homes with the enhanced logging build on 2026-11-07: home_id=2243481 at 22:53:37 UTC and home_id=1985739 at 22:54:08 UTC, both reason=expiry and expires_in=599s. Normal operation was also reported. Live error-path recovery, revoked-token handling and same-account multi-home behaviour remain unverified.
- `tests/test_dev003.py`: standalone mocked tests; no Home Assistant or live Tado API exercised. Run `python tests/test_dev003.py` from the package root.

Validation scope: standalone mocked tests covered concurrent refresh and HTTP 401 recovery. The maintainer confirmed routine live refresh and persistence for both homes. Live revoked-token handling, transient failure recovery, reauthentication, and same-account multi-home behaviour were not verified. These are known limits of the evidence, not claims of successful live testing.

Community contribution: DEV-003 draws on PR #5 (serialised refresh), PR #6 (SSL context and authorisation-code logging) and PR #7 (transient refresh failures), submitted by @cmatte. This work is acknowledged in PR #9 and the changelog; the consolidated implementation contains additional changes and should not be described as a direct merge of those PRs.

## v1.1.2 release record

Version 1.1.2 contains DEV-003 authentication reliability improvements. The release retains the existing integration domain, configuration-entry model, entities, actions, schedule profiles, climate timers, hot-water controls, Holiday Mode, historical data and API monitoring.

Validation evidence includes static checks, standalone mocked authentication tests and the maintainer's successful live refresh/persistence observations for both independently authenticated homes. A complete Home Assistant regression run and live authentication-failure injection were not reported. Future maintenance should verify those scenarios when practical without exposing credentials or generating unnecessary API traffic.

## DEV-004 — API polling and configuration (unreleased development build)

- DEV-004.1: Schedule and Holiday Mode polling share the existing check interval, with independent enable/disable checkboxes. Holiday polling defaults to enabled for existing entries and supports live interval reconfiguration. Initial read, manual refresh, boundary events and action-triggered refresh are preserved.
- DEV-004.2: Correct the coordinator per-update API accounting to include optional flow-temperature requests.
- DEV-004.3: Explain three mandatory main-update requests, per-feature costs and theoretical scheduled daily usage; distinguish these from server-reported API usage. Detailed investigation of the historical predicted/observed discrepancy is deferred.
- DEV-004.4: Optional reduced supplementary polling for weather, air comfort and running times, approximately every five main intervals. Off by default. Retain cached values between updates; discard running-time values from prior dates. Debug-only coordinator logs mark each actual supplementary API request (weather, air comfort, running times) with its home ID for live polling-cadence verification, without adding API calls.

No release version change, GitHub commit or live Home Assistant/Tado API testing is implied by this development record.

### DEV-004 Check 3 — polling diagnostics (unreleased)

- Debug-only schedule and Holiday Mode polling configuration messages show enabled state, interval and home ID, including on live options changes.
- Separate scheduled callbacks log `Schedule polling started` and `Holiday Mode polling started` only for periodic checks. Initial/manual schedule comparisons, Holiday Mode manual refreshes and Holiday Mode boundary-triggered refreshes do not emit these periodic markers.
- No additional API requests or entity/configuration interface changes. These markers report the start of a check, not successful API completion.
- Live verification of all four checkbox combinations remains pending.

### DEV-004 consolidated design update (unreleased)

- The supplementary reduction checkbox is replaced with a per-home selector of 1×, 2×, 5× or 10× (default 1×). No migration code is introduced for unpublished DEV-004 builds.
- Supplementary features: Weather, Air Comfort, Heating Running Times, Flow Temperature and Holiday Mode. Mobile Devices and Hot Water remain on the main cadence; schedule checking remains independent. Holiday Mode no longer has a periodic timer separate from the coordinator.
- Flow-temperature control actions invalidate the cached dataset before requesting a coordinator refresh. Holiday Mode initial/manual/boundary refreshes remain independent of periodic checks.
- DEV-004.5: `tado_x.set_polling_options` action, using the standard optional Home device selector, with partial updates, shared live options logic, persistence and validation.
- Earlier Check 3 Holiday Mode cadence results apply to the superseded shared-interval design and must be repeated for the new coordinator-driven polling.
- No actual Home Assistant runtime testing of this consolidated design is claimed.

### DEV-004 options UI correction (unpublished)

- Main polling, Supplementary polling and Schedule checking are now native Home Assistant sections on one options page.
- Supplementary multiplier is an explicit 1×/2×/5×/10× dropdown with 1× preselected for entries without a stored multiplier; existing selected values are retained.
- Section form submissions are flattened before applying the existing shared polling configuration logic; stored entry keys and action parameters remain unchanged. No migration code is included.
- Home Assistant frontend rendering and live persistence require user verification; static validation does not constitute a live HA test.

- DEV-004 action UI correction: `set_polling_options` now shares the existing home-device resolution convention, requiring a Tado X Home device only for multi-home installations; the unpublished numeric `home_id` argument was removed.

### DEV-004 Check 7 diagnostic logging (unpublished)

Added source-labelled debug logs around Holiday Mode API reads (initial, periodic, button, action and boundary), including success and failure. The manual refresh button continues to bypass the supplementary polling cadence. No polling frequency, action interface or API request count is intentionally changed. This is static validation only; repeat Check 7A in Home Assistant.

### DEV-004 default supplementary multiplier decision (unpublished)

- Adopt **5×** as the supplementary polling default for new installations and upgrades from published releases without this option. At 30-second main polling, supplementary datasets are normally checked approximately every 150 seconds.
- Preserve an explicitly stored multiplier, including 1×. No migration is required: absent values resolve to 5× in runtime and options, and the options form saves 5× when submitted.
- Keep earlier DEV-004 notes describing the original 1× development default as historical context; the final intended default is now 5×.
- This change does not affect the main polling interval, schedule checking interval, or immediate Holiday Mode reads. Home Assistant live testing of the new default remains pending.

### DEV-004 Check 8C and regression review (unpublished)

- Maintainer confirmed in Home Assistant that the 5× default is described in options and that existing explicit multipliers (1× for home 2243481 and 5× for home 1985739) were preserved after installing the default-5× build and restarting.
- API monitoring source review: current usage uses the server-reported quota/remaining headers when available; estimated daily usage extrapolates observed consumption since the quota reset to a 24-hour rate. Neither sensor directly computes a forecast from the configured supplementary multiplier.
- Corrected the source-level `tests/test_dev004.py` translation assertion to inspect the new three-section options schema. This fixes an obsolete test assumption, not a runtime issue. Standalone DEV-003, DEV-004, DEV-004.5 and default-5× checks pass. No new Home Assistant test is implied.

### DEV-004 — Rolling API usage estimate (unpublished)

- Replaced since-quota-reset daily extrapolation with a rolling 60-minute projection, based on existing API rate-limit response headers. No extra requests.
- A minimum 10-minute observation period provides a provisional estimate; full-window stabilization takes 60 minutes. History is per API client/home, bounded, in memory only, and cleared on quota changes or counter decreases.
- Existing API estimated daily usage sensor identity retained; current usage and remaining quota sensors unchanged. Live HA testing pending.

### DEV-004 — complementary theoretical API usage projection (unpublished)

Added the **API theoretical daily usage** sensor, preserving existing API sensor identities. The new home-scoped diagnostic projects the current periodic API workload immediately from the applied coordinator settings, supplementary multiplier, enabled features, independent schedule interval and discovered room count. Attributes separate main, supplementary and schedule contributions. The existing 60-minute observed estimate is unchanged except that its freshness tolerance now follows slower main polling. Live option changes notify sensors without issuing a Tado API refresh. No migration or new API requests. Requires Home Assistant verification; theoretical model excludes manual actions, retries, startup and API-specific variation.

### DEV-004 — Configuration wording refinement (9 November 2026)

Updated the Configure dialogue introduction to recommend quota-conscious starting settings for both subscription tiers, clarified that Auto-Assist does not automatically change a configured polling interval, standardised “API request” terminology, and shortened Weather, Air Comfort and Heating Running Times descriptions. Updated all five shipped translations and `docs/CONFIGURATION.md`. No polling logic or entity identities changed.

### DEV-004 — Final Configure dialogue wording (9 November 2026)

- Corrected quota warning Markdown so the full phrase “Keep actual usage below 100%” is bold. Home Assistant frontend rendering still requires visual verification.
- Clarified that larger supplementary multipliers reduce polling frequency and API requests; removed the multiplier default from the Configure description without changing the actual 5× default.
- Simplified Flow Temperature description and removed upgrade/default wording from schedule checking description.
- Aligned `strings.json` and the five shipped translation files with the agreed options text. No functional code, entity identities, polling behaviour or API request counts changed.

## DEV-005 — Whole-home actions (development, not released)

Implemented `set_climate_timer_home`, `set_away_schedule_home`, `save_schedule_profile_home`, and `restore_schedule_profile_home` with home-device resolution, preflight profile-name validation, sequential room processing, aggregated failure reporting, and a startup-room/Normal-profile eligibility guard. Per-room restore retains its rollback logic; bulk restores use one final coordinator refresh. Dynamic room addition is explicitly out of scope. Live Home Assistant/Tado testing remains outstanding.

### DEV-005 Fix 2 — whole-home enhancements (2026-11-10)

Following live maintainer testing of the four whole-home actions (successful startup, save/restore profiles, invalid-name rejection, timer modes and Away settings), added `set_hvac_mode_home` (`auto`, `heat`, `off`), a home-level Schedule profile status sensor (`Custom` takes precedence over `Mixed`), and corrected all four action temperature selectors to 0.1 °C increments, with 5–30 °C Away UI sliders. The backend Away validation remains unchanged. Reviewed bulk restore: room-level schedule and Away requests are sequential and the batch already requests one coordinator refresh; no speculative parallelisation was introduced. Fix 2 requires live Home Assistant validation.

### DEV-005 post-test and Marketplace migration review (10 November 2026)

- Maintainer reported all DEV-005 Fix 2 Home Assistant functional tests passed. This does not include a real new-room addition (explicitly out of scope).
- Home Assistant 2026.11 Marketplace migration from original Exabird Tado X to Enhanced was repeated twice in a disposable VirtualBox installation. The original integration was explicitly deleted through two destructive warnings; Enhanced required new setup and Tado authorisation. Four checked device IDs and five deliberately renamed entity IDs were retained in those tests. This is not a general preservation guarantee.
- Added `docs/INSTALLATION.md` with separate Marketplace/HACS fresh and replacement instructions, strongly emphasised backup and recovery requirements, and a conservative account of the observed migration results.
- Corrected absent-value Holiday Mode periodic polling defaults to follow Auto-Assist (enabled with subscription, disabled without); explicitly stored values remain unchanged. The initial/manual/action/boundary reads remain unaffected.
- Documented initial Custom profile status when automatic schedule checking is off. No automatic API requests were added.
- These changes are development-stage pending static checks and maintainer confirmation; they are not yet a publication-ready v1.3.0 candidate.

## v1.3.0 publication-readiness review (10 November 2026)

Prepared a publication-ready candidate from the DEV-005 Marketplace Review development package. Version metadata and public documentation were reconciled with the 25 registered actions, the home profile status sensor, 0.1 °C selectors, the Holiday Mode polling default and the tested Marketplace migration procedure. Public DEV/Fix labels were removed; historical development notes above remain as an audit trail. The API Reset Time timestamp sensor remains unchanged by decision. Candidate status and any outstanding approval or live verification are recorded here rather than in public-facing release documentation.



### DEV-006.3 validation iteration 4 (local test package)

- Established descriptive unique IDs for the three newly introduced home-device schedule controls, to generate distinct entity IDs on fresh registration. Existing room entities and all service action names are unchanged.
- Clarified that saving profiles already reads fresh Home and Away data per room, with no prerequisite refresh.
- Device-registry correction from iteration 3 retained. Home Assistant runtime verification pending.

## DEV-006.4 — Temporary Minder response diagnostic (19 November 2026)

- Test-only `tado_x.inspect_running_times` action returns the raw Minder response for a selected Tado X Home and optional inclusive date range (defaults to today; maximum 31 days). One explicit read-only API request per invocation; no new background polling or persistent data. A Home device must be selected when multiple homes are configured.
- This diagnostic exists solely to verify the actual home-level Minder summary structure and support retrospective comparisons before implementing the home Heating Time Today sensor.
- **Remove the action, schema, handler and `services.yaml` entry before a public release.** The current ZIP is for live diagnostic testing only. No heating sensor behaviour has been changed yet.

## DEV-006.4 — Heating durations validation package (19 November 2026)

- Two-decimal existing room duration, new home duration from Minder summary, new room-ID diagnostic sensor, and three read-only response actions implemented for Home Assistant validation. The temporary `inspect_running_times` action is replaced by `get_running_times`.
- The maintainer's real Minder response for home 2243481 (2026-11-19) confirmed `summary.totalRunningTimeInSeconds` and matching daily home `runningTimeInSeconds`. Retrospective queries have been observed to exceed the final daily maximum in Home Assistant history. No automated Yesterday sensor or additional routine polling is added.
- Validation so far: static Python/JSON/YAML and ZIP checks only. Live Home Assistant testing of the new actions, entities, date-range response shape, and multi-home behaviour remains outstanding.

### DEV-006.4 validation iteration 2 — response simplification (19 November 2026)

- Maintainer confirmed existing room sensor precision, home sensor, room-ID diagnostic sensor, all three actions, single-room comparisons, and both-home isolation in Home Assistant.
- Simplified all three action responses to seconds only; removed rounded `running_time_hours`.
- Detailed `get_running_times` now returns the original Minder structure, adding `name` to known zones only, without duplicating processed and raw data.
- No changes to polling, sensors, or API request counts. Runtime testing of iteration 2 remains outstanding.


### DEV-006.6 experimental identification validation package (19 November 2026)

- Added an experimental `tado_x.identify_device` response action to the DEV-006.4 validated baseline. It selects an existing Tado X physical-device entity, validates home ownership and model (VA04/RU04/IB02), and issues one GraphQL identify mutation. It returns success status but hardware blinking must be confirmed independently.
- No physical-device buttons are included yet; the API endpoint and mutation remain unverified on actual Tado X hardware. No automatic identification or extra background polling.
- If the experiment fails, remove the action and API method before publication. If successful, retain the action and implement buttons only for confirmed device types.

### DEV-006.6 device selector correction

The experimental identify_device action now selects a physical device_id instead of an entity_id. The device registry identifier is matched against the owning home coordinator’s serial-number dictionary; room and Home devices are rejected. No API or polling changes.

### DEV-006.6 — Final metadata investigation (temporary test build)
- VA04 and IB02 identify requests returned `NOT_FOUND` in live tests.
- Temporary `inspect_device_metadata` action performs one read-only `roomsAndDevices` request and returns field names/types for a selected physical device; no serials, identifiers, or credentials.
- Remove diagnostic action before publication. No additional background polling.

### DEV-006.6 — Metadata follow-up (19 November 2026)

- Live VA04 and IB02 metadata revealed a boolean `supportsIdentify` field; previous diagnostic returned only field types.
- This test iteration returns the actual `supports_identify` boolean (or null if missing/invalid) without exposing serial numbers or credentials.
- Added `SU04` (Temperature Sensor X, used as a wireless room temperature sensor/thermostat) to the **experimental** `identify_device` device-type allowlist, alongside VA04, RU04 and IB02. This is not evidence that the GraphQL identification request works for SU04.
- No new automatic polling. `inspect_device_metadata` remains a read-only, on-demand API request. No permanent Blink Display buttons have been added.

### DEV-006.6 — HOPS identification experiment (19 November 2026)

- Experimental `tado_x.identify_device` checks the selected physical device's live `supportsIdentify` field and, only if true, sends a single `POST` to candidate HOPS path `/homes/{home_id}/roomsAndDevices/devices/{serial}/identify`.
- **Endpoint is inferred, not verified.** Test with one VA04 first; HTTP success also requires physical confirmation.
- Previous GraphQL experiment returned `NOT_FOUND` for VA04 and IB02; no GraphQL fallback.
- On-demand action performs one read-only metadata GET and one POST; no scheduled requests, button entities, or device setting changes. Shared transport retains its existing 401 authentication retry.

### DEV-006.6 — GraphQL LINE_X and capability-driven test

- Official Tado web application network capture established the working `identifyDevice` GraphQL mutation and `{home_id}:LINE_X:{serial}` identifier for a VA04 device. The previous `PRE_LINE_X` identifier returned `NOT_FOUND`; the experimental HOPS `/identify` endpoint returned HTTP 404.
- Restored GraphQL using `LINE_X`. Store `supportsIdentify` in `TadoXDevice` from the existing coordinator `roomsAndDevices` response for room and other devices; default false. The action uses the stored capability without additional API reads and without a device-type allowlist.
- No buttons yet. Test the existing physical-device action with a VA04 first, then other capability-advertising devices. GraphQL success and physical display response both require confirmation.

### DEV-006.6 — Permanent identification buttons (20 November 2026)

The maintainer confirmed `identify_device` returned `success: true` and the physical displays flashed for VA04 and SU04 in home 2243481 using GraphQL `LINE_X`. The permanent implementation creates physical-device **Blink Display** buttons for cached `supportsIdentify: true` devices, retains the action without experimental labelling and removes the temporary `inspect_device_metadata` action. The new buttons require live Home Assistant testing. No automatic API requests, configuration migrations, or existing entity identity changes. Earlier experimental notes remain as history.

## DEV-006.5A — Coordinator health diagnostics (20 November 2026)

Baseline: DEV-006.6 Blink Display Final Fixes; maintainer confirmed button/icon/action tests. Issue #16 root cause remains unconfirmed. Instrument actual coordinator fetches, distinguish cached rate-limit returns from fresh snapshots, record timing/counters and existing isolated optional failures, add per-home diagnostic sensor with independent 30-second local watchdog and transition logging. No additional API requests or changes to command, failure, or retry semantics. Staleness threshold is max(90 seconds, three main intervals); error categories are exception class names only. Post-command attribution and optional failure isolation are deferred to B/C. Sensor watchdog runs while entity is enabled and loaded. Live testing outstanding.

### DEV-006.5A — Live validation (20 November 2026)

Maintainer reported PASS for all eight tests: installation, entity registration on both homes, normal operation, attribute updates, polling configuration, command refreshes, diagnostic logging and independent integration reload. Exceptional conditions were not deliberately induced live.

## DEV-006.5B — Refresh reliability (20 November 2026)

Ordinary optional request or parsing failures retain cached values and permit fresh core snapshots. Existing polling cadence is unchanged; running-time cache remains same-day only. Authentication and HTTP 429 exceptions propagate from optional requests to whole-update handlers. Rate limiting returns a replacement cached snapshot without advancing fresh-success timestamps. Repeated 401 after token refresh triggers authentication failure. Mandatory API response shapes are validated. Optional warning logs report error-category transitions. No added polling or automatic reloads. Simulated regression and static checks passed; live validation outstanding. Issue #16 root cause remains unconfirmed.

### DEV-006.5B — Live validation

Maintainer reported PASS for all applicable live checks (installation, health, heating data and commands, hot water, weather, supplementary data, polling/API usage, multi-home independence). Mobile device monitoring was not used and remains unverified live.

## DEV-006.5C — Post-command refresh monitoring

Track existing post-command coordinator requests with a per-home sequence. A fetch must start after the latest request to resolve it; requests made before the same fetch are coalesced. An already-running fetch cannot resolve a later request. Record pending, success, degraded, error, rate_limited, authentication_required or cancelled; normal read-only refreshes and holiday boundary refreshes are not labelled as commands. A subsequent scheduled fetch can resolve a pending request. Refresh request exceptions are logged separately from successful writes; cancellation propagates. No added API calls. Existing dedicated schedule/holiday read-back operations are unchanged. Static and simulated attribution tests passed; live validation pending. Issue #16 root cause remains unconfirmed.

## v1.4.0 pre-release consolidation — 20 November 2026

All DEV-006 work packages accepted for intended release. OpenTherm implementation restored from DEV-006.1 Relay Validation v2; contributor @gmagniez reported setpoint discovery/read/write/app synchronisation and MANUAL_ON, with a relay resume 404. The follow-up default-disablement guard is retained and extended to options reconciliation. Existing enabled entries and user choices are preserved. Live OpenTherm retest remains outstanding. Depleted battery handling accepted on narrow scope and standalone tests; physical exhaustion not tested. DEV-006.5A: eight live checks passed; 5B: nine applicable checks passed, mobile devices not tested; 5C: eleven live checks passed. Issue #16 root cause remains unconfirmed.

Setpoint constraints now travel with cached hot-water data and writes use command refresh monitoring. Historical test fixtures and action counts updated; all standalone scripts executed successfully. The merged package requires live non-OpenTherm regression testing and the full documentation audit before release candidate preparation.

## v1.4.0 release candidate review — 20 November 2026

Maintainer reported PASS for CON.1–CON.10 (installation, non-OpenTherm compatibility, capability detection, hot water, options, health, heating controls, schedule management, other enhancements and multi-home independence). The maintainer reported successful live tests of schedule controls, heating durations, device identification, coordinator diagnostics and command refreshes, and all ten combined-system checks on two non-OpenTherm homes. OpenTherm setpoint operation was reported working by an external tester; the latest relay-control default-disablement behaviour has not been confirmed on OpenTherm hardware. Physical battery depletion and mobile device monitoring were not live-tested. Exceptional API failure conditions have simulated coverage. The root cause of [issue #16](https://github.com/rleatherb/ha-tado-x-enhanced/issues/16) remains unconfirmed.

Hot-water temperature control builds on [upstream PR #74 by lchovanec](https://github.com/exabird/ha-tado-x/pull/74), with integration testing and feedback from [@gmagniez](https://github.com/gmagniez). Depleted-battery handling addresses [upstream issue #72](https://github.com/exabird/ha-tado-x/issues/72) and [PR #87 by @Somberland](https://github.com/exabird/ha-tado-x/pull/87).

RC1 used the validated consolidation code unchanged except for the manifest version. The subsequent documentation review reorganised README, added action version history, expanded entity and diagnostic guidance, updated examples and adopted the maintainer’s revised schedule guide. This documentation-only review does not constitute new live testing.
