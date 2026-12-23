# Prioritized development roadmap

The proposed software milestone is a local investigation that a researcher can
save, reopen and inspect. Keep Streamlit. Review one change at a time. All estimates
are indicative single-developer effort, excluding review and deployment. No item
here authorizes implementation, data collection, model calls or publication.

## Delivery order

| Stage | Benefit and boundary | Dependencies and risk | Estimate and acceptance test |
|---|---|---|---|
| 7B · E1 | Move orchestration behind a controller and a session-backed report store. Keep the UI and existing session lifetime. | First. Gate order, failure paths and session isolation are the main risks. | 1–2 weeks. Verify the same returned reports, errors, attempts and cache behavior through the controller and Streamlit. No new disk writes. |
| 7C · E2 | Save and reopen a report locally by explicit choice. | Review after E1. Storage adds privacy, corruption and migration risks. | At least one week, subject to the contract below. Restart, reopen offline, export and delete. Prove disabled and hosted modes create no investigation database. |
| 7D · E4A | Search, sort and filter the selected publications, including uncited papers. | Existing report data suffices. Display order must preserve original ranks and citation IDs. | 3–5 days. Test historical, live-shaped, empty and partial-coverage fixtures. Reset restores original order. Zero network calls on filter changes. |
| 7E · E7 | Make model judgments and experimental limitations visible beside counts and charts. Improve mobile reading and record actual embedding device where available. | Separate UI copy from any backward-compatible provenance extension. Preserve device selection and historical records. | About one week. Inspect narrow and wide layouts, chart labels and exports. Old reports load with device unknown. Verify the resolved device with a test double. |
| 7F · E3 | Group independent reports into an ordered investigation. | E1 and E2. A reader might expect the model to remember earlier answers. | 1–2 weeks. Label each question standalone, preserve both turns across restart and prove no history reaches the provider. |

Review E1 on its own before adding a durable backend. Keep prediction verification,
digest-bound pointers, synthetic containment, terms checks, restricted cache eligibility,
fresh-run switches, pauses, session limits, the generation slot and per-attempt accounting.
Test cache hits, explicit regeneration, two sessions, an artifact replaced under one ID,
a failed attempt, a retry and an exception. Assert slot release and personal-provider
closure on all applicable paths. Never silently switch key source. Existing index writes
and browser downloads keep their current semantics.

## Local storage contract

- Default off. Limit the first version to one trusted local user. Explain the location,
  fields, retention and deletion before saving. Disable on hosted or shared installations.
  Use a private user directory and restrictive file permissions outside the repository.
- Store a versioned, allowlisted report snapshot and provenance in SQLite. Never serialize
  the session, credentials, provider objects, personal keys or raw exceptions. Review rights
  before retaining or exporting abstracts. If omitted, retain identifiers and flag what
  cannot be independently rechecked offline.
- Validate on write and read. Make saves transactional, preserve the last good version
  through interruption and test schema migration and rollback. Isolate malformed or
  unsupported rows. Surface disk and lock failures without losing the session report.
- Reopen historical records without network access. Display the original digest and
  settings. A missing or changed prediction cannot resume under the old identity.
  Detect duplicate saves and keep regenerations distinct. Never insert private history
  into the shared cache.
- Test deletion across restart and describe database sidecars, backups and independent
  downloads. Do not promise secure erasure. Verify that secrets are absent from stored
  fields, error paths and exports using synthetic markers.

## Publication scope

**E4A** operates on the selected evidence in the report (default *k* = 12, local
range 4–20 where configurable). Preserve links, coverage and the distinction between
similarity, citation, excerpt matching and human relevance. The historical example
omits abstracts. Never advertise full-text search over unavailable content.

**E4B** would expose a wider candidate pool. Defer it to a separate data design.
Acquisition counts cannot recover discarded papers or their ranking. Define which
fetched, indexed, scored and excluded records are retained, with query membership,
timestamps, stable IDs, ranking inputs, deduplication, failure states, provenance,
rights and retention limits. Review versioning, cache identity, export size and
compatibility with older reports. Test that candidates absent from the model input
cannot be presented as cited sources. Estimate after scoping.

## Independent evaluation work

| Item | What would be learned | Required evidence and stopping rule |
|---|---|---|
| E5A · Feasibility | Can reviewers apply the rubric? | The 144-pair pilot covers 45–50% of each ranker's top five. Report time, missingness and ambiguity. An owner walkthrough can check usability. It cannot establish independent relevance judgments or rank methods. |
| E5B · Retrieval | How do methods compare on this question set? | The deduplicated 316-pair sheet covers all five methods' top five. Require qualified blinded judgments and sufficient returns under the frozen plan. Report ties, disagreement and insufficient information. No automatic default change. |
| E5C · Interpretation | Do generated claims and labels stand up to human review? | Phase 5C has synthetic tests, a taxonomy and a design. It still needs fresh questions, qualified reviewers, an authorized cap and a shared-evidence harness. No live comparison or quality score exists. |
| E6 · Fresh evaluation questions | Can a new proposal be tested without selecting on spent data? | Freeze independent development and reserved questions, overlap review, metrics and decision rules before testing alternatives. Prior splits remain useful for regression checks. Keep a record of access and use. |

For E5A the reviewer package is the instructions and pilot only. Keep unblinding keys
separate. Transfer eligible labels by `(question_id, paper_key)` through the analyst
keys. The same `row_id` identifies different pairs on the two sheets. Apply the
[frozen analysis plan](../../benchmarks/phase5b/human_label_analysis_plan.md),
including coverage, missingness and abstention rules. E5B requires separate approval
for distribution. Review effort and timing depend on recruitment. E5C has its own
[protocol design](../../benchmarks/phase5c/live_protocol.md) and execution requirements.

## Optional work

- **O1** Context-aware prompts require E3, fresh evaluation questions and a separately
  reviewed comparison with fixed evidence. Treat evidence reuse and topic-aware acquisition
  as separate proposals. See [four distinct changes](conversational-research-design.md#four-changes-to-review-separately).
- **O2** Test bounded query concurrency against offline fixtures before considering
  deployment. Preserve ordering and failures. No speedup has been demonstrated.
- **O3–O4** Citation exports and gene filters can follow E4A. Preserve stable links
  and distinguish literal mentions from experimental support.
- **O5–O6** A newer historical example requires authorization and content review.
  A light theme requires chart contrast and accessibility checks.
- **O7** A public deployment requires a separate operational decision on budgets,
  restart behavior, privacy, limits and monitoring. Keep local investigations private.

Defer frontend migration, new infrastructure, live inference, accelerator benchmarking,
semantic citation scoring and in-app prediction comparison. No additional genuine
prediction may be activated until its token semantics are independently established.

## Three separate decisions

1. **Software v1.0 readiness.** Demonstrate the local E1 → E2 → E4A → E7 → E3 workflow
   on the reference and offline test fixtures. Verify save, restart, two standalone
   turns, filter and reset, provenance, export, deletion, refusal cases and privacy
   controls. Require installation checks on supported systems, green CI and visible
   scientific limitations. Release remains a separate decision.
2. **Scientific evaluation of the software.** Report retrieval and interpretation
   results separately when their respective designs and reviewer requirements are met.
   A successful install, passing suite or completed feasibility exercise cannot answer
   these questions. There is no committed timeline for human review.
3. **Independent biological validation.** Remains unestablished. The [Phase 6D.1
   protocol](../phase6d1/biological-evaluation-protocol.md) governs eligibility. No
   qualifying dataset was identified in the documented search. The scientific endpoint
   E1 remains external proxy agreement, E2 remains blocked and Phase 6D.2B remains
   unauthorized. These endpoint names are independent of the engineering item IDs.
