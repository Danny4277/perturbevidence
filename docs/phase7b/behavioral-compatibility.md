# Phase 7B — Behavioural compatibility

Phase 7B moved code, not behaviour. This document records what the critical paths did
before the extraction and what they do now, and maps every preserved safeguard to the
behavioural test that would fail if it stopped holding.

Short names below: `char` = `tests/test_phase7b_characterization.py`, `store` =
`tests/test_report_store.py`, `ctrl` = `tests/test_research_controller.py`, `app` =
`tests/test_phase7b_app.py`, `parity` = `tests/test_phase7b_parity.py`.

## 1. The critical paths, before and after

| Path | Before | After |
|---|---|---|
| A cached suggested question | `generate()` called `serve_cached()` before any limit; the report went into `state.reports`/`state.served`, the pointer into `state.current[LIVE]` | `controller.run` gate 5–6 calls `serve_cached()` before any limit; the store writes the same five slices; the result is `kind="cached"` and the interface captions it as before |
| A fresh shared-key report | gates inside `generate()`, slot via `hosting.gate.slot()`, provider in `_run()`, `st.status` opened after setup | identical order inside `controller.run`; the slot is the same context manager; the progress box is opened by the interface's sink at the same point |
| A fresh personal-key report | a provider built per request from `state.personal_key.reveal()`, appended to `opened`, closed in `finally` | identical, inside the controller; the key is revealed from `SessionState` only at that moment and never copied onto a request or a result |
| An exhausted budget or allowance | `shared_blocker()` returned a `Notice`, drawn by `views.failure_panel` | `controller.blocker_for(mode)` returns the same `Notice`; the result carries it and the interface draws it with the same call |
| A busy slot | `views.failure_panel(access.hosting_notice("busy", …))` | `kind="refused"` with the same notice |
| A provider that cannot be built | `st.error("Live mode is not available: …")`, nothing counted | `kind="failed"` with the same message text, nothing counted |
| An unexpected pipeline error | `meter.finish("error")`, the box labelled "Report generation failed", `st.error("Unexpected error (…)")` inside the box | identical: the sink receives `finish("error", ok=False)` and the box stays entered until the interface has drawn the message |
| `llm_error` | the failure record stored, then auth → forget the key and rerun; exhausted → pause the right scope and rerun | identical, in `_record_failure`; the result asks the interface to clear the key and rerun |
| A rerun with a report on show | the pointer was checked against `state.report_digest` and dropped when stale | `store.invalidate_stale_pointers(DIGEST)` does exactly that |
| "Clear generated reports" | cleared `reports`, `served`, `report_digest` and `current`, and **not** `failures` | `store.clear()` does exactly that, failure records included in what it leaves |

### Messages and labels

The refusal texts, the icons, the severities and the progress labels are unchanged. The
synthetic refusal, `"Enter your personal API key first."`, `terms.NOT_ACCEPTED`,
`"Live mode is not available: {detail}"`, `"Unexpected error ({kind}): {detail}"`,
`"Report ready: {status}"` and `"Report generation failed"` are the same strings, now
constants in `app/controller.py` or in the interface's `StatusSink`. The stage labels still
come from `app/view_models.py`.

### End-to-end parity of the report itself

`parity` drives the real `run_research` twice over identical deterministic fixtures — once
directly, as the pipeline's own callers do, and once through the controller — and compares
the two reports. Compared: status, evidence identifiers and ordering, verified excerpts,
prompt version and hash, prediction identity, limitations and automatic limitations,
retrieval counts, validation summary, attempts, and the full normalized dump. Covered
cases: complete, insufficient evidence, invalid output, a classified provider failure, and a
retry that succeeds.

**Normalizations, in full.** Only three fields are removed before comparison, and a test
asserts each is one the report actually carries:

| Field | Why |
|---|---|
| `created_at` | wall-clock time the report was assembled |
| `generation.latency_s` | elapsed provider time |
| ~~`generation.returned_model_version`~~ | **withdrawn.** The justification was false: the mock's default is deterministic and both paths return `mock-model`, so the exemption hid any difference in the model a report says answered it. The field is now compared and asserted by value. See `review-corrections.md`, finding 5. |

Nothing else is normalized. A provider-call count alone is never the assertion: every
comparison also asserts the returned report's status and contents.

## 2. Preserved safeguards and their regression tests

### Prediction integrity

| Safeguard | Test |
|---|---|
| Verification on every rerun; failure stops the page | `app::test_a_prediction_that_cannot_be_verified_stops_the_application` |
| No silent fallback to the reference prediction | `app::test_a_prediction_that_cannot_be_verified_stops_the_application` (no tabs, no report, an explicit recovery selector) |
| Reports are bound to the verified digest | `char::test_a_stored_report_records_the_prediction_digest_it_was_made_for`, `store::test_a_report_with_no_recorded_digest_is_never_current` |
| An artifact replaced under the same id invalidates the pointer | `store::test_an_artifact_replaced_under_the_same_id_invalidates_the_pointer`, `app::test_a_report_made_for_a_replaced_artifact_stops_being_current` |
| One prediction's report never appears under another's banner | `app::test_switching_predictions_cannot_display_the_other_predictions_report`, `store::test_two_prediction_identities_do_not_share_a_session_report` |
| Synthetic fixture containment | `char::test_a_synthetic_fixture_is_refused_before_any_provider_or_search`, `ctrl::test_a_synthetic_prediction_is_refused_before_anything_is_built` |
| Reference-only historical example | `app::test_the_historical_example_still_renders_without_any_provider`, and the pre-existing Phase 6B tests |

### Cache behaviour

| Safeguard | Test |
|---|---|
| `CACHE_VERSION = "4"`, prediction and prompt identity | `tests/test_limits.py` (unchanged), `ctrl::test_an_unapproved_request_is_not_cacheable_at_all` |
| Eligibility: a suggested question, approved settings, shared key only | `ctrl::test_an_unapproved_request_is_not_cacheable_at_all` |
| A session hit consumes no fresh generation | `char::test_a_session_report_is_reused_without_a_second_outbound_attempt`, `app::test_asking_the_same_question_again_reuses_the_session_report` |
| A shared-cache hit consumes no budget and no allowance | `char::test_a_cached_suggestion_serves_a_second_visitor_without_charging_the_budget`, `ctrl::test_a_shared_cache_hit_builds_no_provider_and_spends_no_budget` |
| Explicit fresh generation still goes through the limits | `char::test_explicit_regeneration_replaces_the_session_report_and_is_charged`, `ctrl::test_an_explicit_fresh_request_skips_the_cache_but_not_the_limits` |
| The recheck inside the slot prevents a duplicate generation | `ctrl::test_a_cache_filled_while_waiting_for_the_slot_prevents_a_second_generation` |
| Shared and personal requests stay separate | `ctrl::test_a_personal_request_is_never_cached_or_served_from_the_cache` |
| Clearing a session does not clear the shared cache or the counters | `char::test_clearing_reports_leaves_the_shared_cache_and_the_usage_counters_alone` |

### Provider and access behaviour

| Safeguard | Test |
|---|---|
| Terms acceptance on a hosted deployment | `char::test_a_hosted_session_that_has_not_accepted_the_terms_sends_nothing`, `ctrl::test_hosted_generation_without_accepted_terms_is_refused` |
| Administrator switches | `char::test_the_administrator_switch_stops_every_key`, `ctrl::test_the_administrator_switches_stop_both_key_sources` |
| Daily budget | `char::test_an_exhausted_daily_budget_never_reaches_the_provider`, `ctrl::test_an_exhausted_daily_budget_refuses_before_the_provider` |
| Per-session allowance, hosted only | `char::test_an_exhausted_session_allowance_refuses_a_fresh_report`, `char::test_the_session_allowance_is_charged_only_on_a_hosted_deployment`, `ctrl::test_the_session_allowance_is_charged_only_on_a_hosted_deployment` |
| Generation concurrency limit | `char::test_a_busy_generation_slot_refuses_without_sending`, `ctrl::test_a_busy_generation_slot_refuses_without_sending` |
| Per-attempt accounting, retries included | `char::test_every_outbound_attempt_is_counted_including_a_retry_after_invalid_output`, `ctrl::test_a_successful_retry_returns_the_report_and_counts_both_attempts` |
| One generation deadline shared by every attempt | `ctrl::test_every_attempt_of_one_report_shares_one_generation_deadline` |
| Quota pauses in the right scope | `ctrl::test_a_personal_daily_quota_failure_pauses_only_the_personal_scope`, `ctrl::test_a_shared_daily_quota_failure_pauses_every_session` |
| A personal provider is closed on every path | `char::test_a_personal_provider_is_closed_after_a_successful_request`, `char::test_a_personal_provider_is_closed_when_a_later_resource_fails`, `ctrl::test_a_personal_provider_is_built_from_the_session_key_and_closed`, `ctrl::test_a_personal_provider_is_closed_when_a_later_resource_fails` |
| The slot is released on every exit path | `ctrl::test_a_pipeline_exception_releases_the_slot_and_sanitizes_the_message`, `ctrl::test_a_provider_that_cannot_be_built_fails_without_searching` |
| A failed personal request never falls back to the shared key | `ctrl::test_personal_mode_without_a_key_never_reaches_the_shared_provider`, `ctrl::test_a_rejected_personal_key_is_reported_for_clearing_and_never_retried_shared`, `app::test_a_personal_provider_failure_never_falls_back_to_another_provider` |
| A rejected key is cleared | `ctrl::test_a_rejected_personal_key_is_reported_for_clearing_and_never_retried_shared` |
| Credential redaction | `ctrl::test_a_secret_quoted_by_an_exception_never_reaches_the_result`, `app::test_a_personal_key_quoted_by_a_failure_reaches_no_visible_surface`, `app::test_a_formatless_server_secret_quoted_by_a_failure_is_scrubbed_too`, and the whole of `tests/test_personal_key.py`, unchanged |
| A setup failure charges no generation | `char::test_a_provider_that_cannot_be_built_charges_no_generation_and_runs_no_search`, `ctrl::test_a_personal_provider_is_closed_when_a_later_resource_fails` |

### Retrieval and index behaviour

| Safeguard | Test |
|---|---|
| Index locking and copy-on-read when saving is off | `tests/test_hosting_mode.py`, `tests/test_phase6b_app.py` (unchanged; the controller calls the index exactly as the script did) |
| Runtime in-memory retrieval and bounded search | `tests/test_hosting_mode.py` (unchanged), and every controller test runs in runtime retrieval |
| Hosted settings restrictions | `tests/test_hosting_mode.py` (unchanged) |
| Saving a literature index is not saving an investigation | no report is written anywhere: `store::test_the_store_writes_nothing_to_disk`, `app::test_no_report_is_written_to_disk_by_a_whole_generation` |

### Session isolation

| Safeguard | Test |
|---|---|
| One session cannot read another's reports | `store::test_two_sessions_share_nothing`, `char::test_one_session_cannot_read_or_repoint_another_sessions_reports`, `app::test_a_new_session_cannot_reach_another_sessions_private_reports` |
| One session cannot change another's current report | `store::test_two_sessions_share_nothing` |
| Personal-key reports stay isolated | `store::test_a_personal_key_report_stays_in_the_session_that_made_it`, `app::test_a_personal_key_never_crosses_sessions` |
| Failure and cache-serving records are per session | `store::test_failure_records_are_isolated_per_session`, `store::test_cache_serving_records_are_isolated_per_session` |
| Unrelated session settings survive a clear | `store::test_clearing_touches_nothing_else_in_the_session` |
| No new session recovers a previous one's reports | `app::test_a_new_session_cannot_reach_another_sessions_private_reports` |

## 3. The user experience

No intentional visual or interaction change. The introduction, theme, historical example,
suggested questions, question form, progress indicators, the four tabs, the charts and
tables, the Markdown and JSON downloads, the personal-key entry and removal, the error
panels, the cache notices and the mobile behaviour are untouched. Nothing was added: no
navigation, no chat, no conversation history, no saved investigations, no database, no
accounts, no new prediction controls, no literature-only mode, no new framework.

## 4. Test counts

| | Before Phase 7B | After |
|---|---:|---:|
| Tests collected | 986 | 1104 |
| Passing locally | 986 | 1104 |
| Skipped locally | 0 | 0 |

New test functions: 20 characterization, 29 report store, 35 controller, 22 application
integration, 7 parity — 113 in total. Two are parametrized (five session slices, two secret
shapes), which is the remaining 5 of the 118 collected. No existing test was deleted, and no
assertion was weakened. Two existing tests
drove changes in the new code rather than the other way round: `tests/test_personal_key.py`'s
scrubbing test required the controller to reach `run_research` through its module, and the
generation record required `PipelineConfig.key_source` to be passed through.


## Corrections after independent review

Phase 7B's first draft claimed complete behavioural parity. That claim does **not** hold
for the cases deliberately corrected after independent review: a credential could reach a
report's summary and its exports through a typed provider error; a caller-supplied cache
identity could cross predictions; a failed refresh stripped the earlier report's serving
record; a successful report inherited a previous failure record; and the controller
enforced none of the request policy the interface enforced. Each of those behaviours
changed on purpose, narrowly, and `review-corrections.md` records what changed, why, and
the behavioural test that holds it. Everything in the tables above is still compatible.

A second review round corrected three more, and the same caveat applies to each: a request
naming a model this deployment does not use was accepted and its report cached under that
model's identity; an unknown settings field was ignored, a field of the wrong type was
coerced or raised, and a settings field named `q` displaced the question in the request
identity; and a credential straddling the message length bound left a fragment behind that
no later replacement could remove. All three are refused or removed now. The request
identity of every **valid** request is unchanged, and `CACHE_VERSION` stays at 4.

A third round corrected one more credential-handling defect and two defensive gaps: a
provider diagnostic shortened before this application received it could leave a credential
fragment behind, and is now withheld in favour of one fixed description; a credential
holding whitespace reached the diagnostic in normalized form, and both shapes are now
replaced; and `settings=None` or a settings field named by something other than text
raised out of the controller, and is now refused. An ordinary provider diagnostic, a
recognized classification and a hosting limit are each unchanged, and so is every valid
request.

A fourth round applied the same upstream-truncation rule to the optional diagnostic of a
classified failure, which had been kept when fewer than eight characters of a credential
survived the classifier's own 200-character bound, and corrected a regression test whose
detector required a closing frame that truncation had already removed. An ordinary
untruncated diagnostic is still kept; the classification, the quota information, the
pause isolation and the report and export behaviour are unchanged.

The test counts above describe the first round. The branch now collects **1,319** tests,
all passing locally; none of the earlier tests was deleted and no assertion was weakened.
