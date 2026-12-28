# Phase 7B — corrections after independent review

Phase 7B separated research orchestration and report management from the Streamlit
interface (Phase 7A roadmap item E1). An independent review of the extraction, with
offline reproduction, raised seven findings. This page records each one: what was
reproduced, whether the behaviour predates the extraction, the correction, and the
behavioural test that holds it.

Everything below was reproduced **offline**, with deterministic fixtures, mocked provider
failures and synthetic credential markers. **None of it is an observed production
incident**, and no credential of any kind was ever handled. Total external expenditure for
this round: **$0**.

## What this round changed, in files

Measured against `origin/main` at the corrected head.

| | Files | Insertions | Deletions |
|---|---|---|---|
| Application (`app/`) | 4 | 1,361 | 337 |
| Tests (`tests/`) | 5 | 3,381 | 0 |
| Documentation (`docs/phase7b/`) | 5 | 697 | 0 |
| **Total** | **14** | **5,439** | **337** |

`app/streamlit_app.py` changed by **+155 and −333 lines, a net reduction of 178 lines**.
(The figures published with the first draft — 12 files, `+135 / −321`, net −186 — described
the earlier head and are superseded by the table above.)

The application files are `app/controller.py` (new, 891 lines), `app/report_store.py`
(new, 267 lines), `app/streamlit_app.py` and `app/access.py`. Only `app/`, `tests/` and
`docs/phase7b/` are touched. No new runtime dependency was added.

---

## Finding 1 — a credential could reach a report through a typed provider error

**Reproduced.** With a synthetic marker standing in for a credential, a provider raising
`LLMError` produced a stored report whose **summary** carried the marker, and both the
Markdown (~4.4 kB) and JSON (~13.2 kB) exports carried it with them. `generation.error`
and the failure record were already clean. Every reproduction reached the provider
(`requests_sent: 1`) and produced nonempty exports, so none of it was a vacuous pass.

The path: `src/pipelines/research_pipeline.py` catches `LLMError`, puts `str(e)` in
`generation.error`, and then — when no report was produced — interpolates that same text
into the summary of the fallback report. The interface scrubbed `generation.error`
afterwards, by which time the summary had already been built.

**Inherited.** `git show f41759e1:app/access.py` scrubs only `error_message` before a bare
`raise`; `git show f41759e1:app/streamlit_app.py` scrubs `generation.error` after the fact.
The extraction carried the behaviour across unchanged.

**Correction.** Sanitization moved to the provider boundary, **before** the pipeline can
copy anything. `app/access.py` gained `scrub_all`, and `FailureRecorder` now takes
`extra_secrets` — every credential the process holds, not only this session's own key.
When a provider raises, the recorder sanitizes the classified failure's `message` and
`detail`, the recorded `error_message`, **and the exception's own `args`**, then re-raises
the same object. Re-raising rather than replacing preserves the exception's class
(`limits.HostingLimit` included), its `reason`, its `retryable` flag, its classified
`failure` and its traceback, so API failure classification, retryability, HostingLimit
reasons, quota-reset information, attempt accounting and provider lifecycle are all
unchanged. The production research pipeline and the Gemini provider are untouched.

This is a replacement of **known credential values**, never a pattern. It cannot alter an
identifier, a digest or any scientific content that merely looks sensitive;
`test_sanitization_leaves_legitimate_identifiers_and_hashes_alone` asserts a 64-character
prompt digest and every evidence key survives intact.

**Tests.** `test_no_credential_reaches_any_report_surface` (6 cases: classified, rejected
key and unclassified failures × key-shaped and formatless markers) and
`test_no_server_credential_reaches_any_report_surface` (the server's Gemini key and the
Hugging Face token) assert, for each case: the provider was reached, the status is
`llm_error`, a failed report exists in the store, the JSON export is nonempty and
parseable, the Markdown export is nonempty, neither export contains the marker, and
neither does the summary, `generation.error`, the failure record, the classified failure,
the result message, stdout or stderr. `test_a_classified_failures_own_details_survive_sanitization`
holds the classification. Through the running application,
`test_a_typed_provider_failure_leaks_no_personal_key_through_the_app` and its
server-credential twin assert the same over the rendered page, the session's reports,
failures and serving records, the captured logs and both exports; and
`test_a_failed_report_never_enters_the_cache_other_sessions_read` asserts the containment.

The exports helper itself was a source of false confidence: it defaulted to live mode and
returned an empty string when there was no current report, so a test inspecting
personal-mode exports without naming the mode was inspecting nothing. It now **refuses** to
return an empty payload, and parses the JSON before returning it. Three existing tests
were reading that empty string; one is corrected to name the personal mode, and two run on
the controller's backstop path, where no report is stored at all — they now assert that
absence explicitly rather than quietly exporting nothing.

---

## Finding 2 — report identity and replacement semantics

### A. A caller-supplied cache identity could cross predictions

**Reproduced.** `serve_cached(identity, key)` was public and took the identity from its
caller. Passing an identity built for prediction A (digest `4c1a9f19…`) to a controller for
prediction B (digest `03d0b890…`) stored a report **about A** in B's session **under B's
digest**, and created a current pointer — so the stale-pointer sweep would never drop it.

**Introduced by the extraction.** No application path passed a foreign identity, but the
method was reachable and would accept one.

**Correction.** The identity is no longer accepted; it is derived.
`serve_cached(question, settings)` builds the cache identity from **this controller's own
verified selection**, and `canonical_key()` derives the request key from the question, the
settings and the verified prediction digest. `build_request()` is now the single
authoritative construction path, used by the interface too, and `run()` refuses any request
whose key is not the canonical one. All Phase 6B prediction-identity protections are
preserved — the digest is still part of the key, so two experiments never share a slot.

**Tests.** `test_a_cached_report_cannot_be_served_under_another_predictions_digest` builds
two independent selections with different biological contexts, populates the cache with A,
and attempts to serve that question through B: the result is a miss, nothing is stored, no
pointer is created, no provider request is made, and A's own cache entry still serves A.
`test_a_request_key_that_is_not_the_canonical_one_is_refused` covers a key for another
question, a key for other settings and a fabricated key.

### B. A failed refresh stripped the earlier report's serving record

**Reproduced.** After a cache hit, a refresh whose provider could not be built left the
report in place but with `serving` set to `None` — the report survived and lost its cached
provenance, so it was displayed as though it had just been generated.

**Inherited.**

**Correction.** The early `forget_serving(key)` is gone. Nothing under a key is touched
until a replacement exists to take its place, and the replacement is then written in a
single `save`.

**Tests.** `test_a_failed_refresh_leaves_the_cached_report_and_its_serving_record` covers
both a setup failure (no provider) and a pipeline exception, asserting the earlier report
is the same object and still carries its serving record.

### C. A successful report inherited a previous failure record

**Reproduced.** A request that failed and was then re-run successfully kept the earlier
failure record attached to the new, complete report.

**Inherited.**

**Correction.** `SessionReportStore.save()` is a **total** replacement: a record whose
`serving` or `failure` is `None` leaves no earlier serving or failure record behind. The
controller no longer records a failure separately; `_record_failure` builds the record and
sets the quota pause, and `run()` stores the report and its failure together in one
`StoredReport`. The "Clear generated reports" button's separately documented behaviour —
it clears reports and deliberately leaves failure history — is unchanged, and
`test_clearing_keeps_failure_records_as_the_application_always_has` still holds it. This is
not a redesign of failure history or persistence.

**Tests.** `test_replacement_is_consistent_for_every_piece_of_metadata` covers failed →
successful, cached → successful fresh and successful → failed refresh;
`test_a_successful_report_does_not_inherit_an_earlier_failure` covers the store directly;
`test_the_same_request_in_two_sessions_keeps_its_own_metadata` covers the same request in
separate sessions.

---

## Finding 3 — the declared store contract omitted methods its consumers used

**Reproduced.** An independent minimal implementation of the declared `ReportStore`
Protocol passed `isinstance(store, ReportStore)` and then failed during generation with
`AttributeError: 'MinimalStore' object has no attribute 'forget_serving'` — **after the
session allowance had already been charged** (allowance 1, budget 0, provider attempts 0).
Declared: `save, load, list, delete, clear, current_key, set_current, clear_current,
invalidate_stale_pointers`. Used but undeclared: `__contains__, current, failure,
forget_serving, record_failure, serving`.

**Introduced by the extraction.**

**Correction — the smallest coherent design.** The interface is now **record-oriented
throughout**: a `StoredReport` carries the report, its digest, its serving record and its
failure record together, and `save` replaces all of them at once. The partial-update
methods are gone rather than declared, because partial updates are what let a replacement
inherit a previous request's metadata (finding 2C). The consumers were refactored onto
`save` and `load`. Two read accessors the presentation layer genuinely needs are declared
explicitly — `current(mode)` for the record on show and `contains(key)` for the
already-generated check. `load` now accepts `str | None`, reconciling the optional-key
handling the consumers relied on. `__contains__` remains on `SessionReportStore` as a
spelling of the declared `contains` for `in`, and no consumer uses it. Nothing couples the
controller to `SessionReportStore` internals.

**The final contract:** `save`, `load`, `list`, `contains`, `delete`, `clear`,
`current_key`, `current`, `set_current`, `clear_current`, `invalidate_stale_pointers`.

**Tests.** `DictReportStore` in `tests/test_report_store.py` is a second, independent
implementation written against the declared Protocol alone. It does not subclass
`SessionReportStore`, does not hold one, and obtains nothing by delegation; it keeps its
records in its own shapes and records every call made against it. The **real controller**
is driven through it for successful generation, provider failure and failure metadata, a
cache hit, report replacement, current-report updates, stale pointer invalidation, deletion
and clearing — and each test asserts the controller reached **only declared methods**.
`test_the_independent_store_satisfies_the_interface_and_adds_nothing_undeclared` asserts
the store offers no public method the Protocol does not declare, and
`test_every_declared_method_exists_on_the_session_store` asserts the other direction. This
is an interface test only: no SQLite, no disk-backed store, no filesystem persistence, no
Phase 7C implementation.

---

## Finding 4 — the controller did not enforce request policy

**Reproduced,** by calling the controller directly:

| | Before | Attempts |
|---|---|---|
| Whitespace-only question `"   \n\t  "` | generated, complete | 1 |
| Unknown mode `"not-a-mode"` | fell through to **shared** generation | 1 |
| Shared mode recording `key_source: personal` | generated with personal provenance on the server's key | 1 |
| Active **personal** quota pause | generated, complete | 1 |
| Active **shared** quota pause | generated, complete, **budget charged** | 1 |

**Inherited in placement, newly reachable.** Each check existed in the interface — a
validated mode parameter, a form that cannot submit an empty question, settings passed
through `hosting_mode.enforce_settings`, a disabled button during a pause. The extraction
made the controller callable on its own, where none of that applies.

**Correction.** A single authoritative path. `build_request()` constructs a request and
`validate()` is the first gate in `run()`, refusing: an unrecognized generation mode (never
falling back to the shared provider), a question empty after trimming, a question over the
existing maximum length, missing settings, a recorded `key_source` that contradicts the
mode and this deployment — which keeps hosted shared, personal and local-environment
credentials distinct — settings outside the existing hosted retrieval settings or the
permitted k range, and a key that is not the canonical one. The quota pause for the
relevant credential scope is checked **after** the cache lookup, so an approved cached
report, which sends nothing, remains available under the existing policy. The existing
terms, synthetic prediction, administrator, budget, concurrency and session allowance
controls are unchanged and keep their order.

**Tests**, all driven directly against the controller rather than through disabled widgets.
Every rejected fresh request asserts, through `_assert_nothing_was_spent`: no provider was
constructed, no literature was retrieved, no shared daily budget was charged, no session
allowance was charged, no report was stored and no pointer was created.
`test_a_question_that_is_empty_after_trimming_is_never_sent` (3 cases),
`test_a_question_over_the_servers_limit_is_never_sent`,
`test_an_unrecognized_generation_mode_never_falls_through_to_the_shared_key` (4 cases,
also asserting neither provider was reached),
`test_a_request_whose_recorded_key_source_contradicts_its_mode_is_refused` (3 combinations)
and `test_settings_outside_what_this_deployment_allows_are_refused` (4 cases). The pauses
are tested per scope and per state: active and expired, personal and shared, plus
`test_one_scopes_pause_does_not_disable_the_other` and
`test_an_approved_cached_report_stays_available_while_a_scope_is_paused`, which pauses
both scopes at once, serves the cached report, and then shows the same request asked for
fresh is still refused.

---

## Finding 5 — the parity comparison hid the model identity

**Reproduced.** The normalization removed `generation.returned_model_version`, justified
in the docstring by each mock instance reporting its own model identity. That is **false**:
`DEFAULT_MODELS["mock"]` is `mock-model` and both paths returned it. Changing that field on
one side still let the comparison pass. The recursive deletion also stripped legitimately
same-named nested fields: a probe showed `{"created_at": …, "evidence": [{"created_at": …,
"evidence_id": "E1"}]}` normalized to `{"evidence": [{"evidence_id": "E1"}]}`.

**Introduced by the extraction.**

**Correction.** `returned_model_version` is compared, not normalized. Normalization is now
by **exact schema path** — `("created_at",)` and `("generation", "latency_s")` — so a
same-named field elsewhere in the report is still compared.

**Tests.** `test_a_successful_generation_reports_the_model_that_answered_on_both_paths`
asserts the actual value; `test_a_path_with_no_response_reports_no_returned_model_version`
asserts it is absent where the provider never answered, while the requested model is still
recorded; `test_a_provider_that_reports_a_different_model_is_compared_not_normalized` uses
a deterministic provider reporting `mock-model-001-server-side`, distinct from the model
requested, and compares both paths with it;
`test_changing_only_the_returned_model_version_fails_the_comparison` is the guard on the
exemption that was removed. `test_normalizing_is_by_path_and_leaves_same_named_fields_elsewhere`
covers the path change. The parity checks for complete reports, insufficient evidence,
invalid output, classified provider failures and successful retries are all retained and
now run with the model identity compared.

**The local index branch** is now covered too, with a throwaway on-disk index built in a
temporary directory per test; **no real index is read or written**. The tests assert the
branch reaches the same report as the pipeline, that with saving disabled the index on
disk is untouched byte for byte, that the cached source index object is not mutated, that
the handle's lock is held for the whole run rather than only the save, and that saving
happens only where this deployment permits it and only when the run actually added
something.

---

## Finding 6 — accounting

The file and line counts are corrected in the table at the top of this page and in the
pull request description. Nothing in this round is described as a production incident; the
findings were reproduced with synthetic markers and mocked provider failures.

**Behavioural parity is not claimed for the cases intentionally corrected here.** Findings
1, 2A, 2B, 2C and 4 each change behaviour on purpose, and the changes are deliberately
narrow:

- Finding 1 changes only *where* sanitization happens, not what is classified or retried.
- Finding 2A removes a parameter rather than validating one, so the unsafe call cannot be
  expressed.
- Findings 2B and 2C make replacement total; no other metadata semantics change.
- Finding 4 adds gates that refuse requests the interface could never have produced. No
  request the interface can produce is newly refused.

Finding 5 changes only what the tests compare. Finding 3 changes the declared interface and
the consumers that used undeclared methods.

## What the controller enforces, and what stays presentation-only

**The controller enforces**: the recognized generation mode; a nonempty trimmed question;
the maximum question length; the canonical request key; consistency between the mode, the
provider actually used, the configured model, the key source and the recorded provenance;
the hosted retrieval settings and the permitted k range; the quota pause for the relevant
credential scope; terms acceptance; the synthetic-prediction refusal; the administrator
switches; the shared daily budget; the process-wide concurrency slot; the per-session
allowance; the derivation of the cache identity; and the lifecycle and closure of a
personal provider.

**Presentation remains responsible for**: widget state and the disabled Generate button;
`st.status` progress; which mode's report is on show; the tabs, the notices and the
download buttons; the example mode's committed report; and prompting for a personal key.
None of it is a security boundary — each refusal above is asserted at the controller.

## Remaining limitations and Phase 7C readiness

Unchanged from `limitations.md` and `phase7c-readiness.md`, with two additions:

- `DictReportStore` shows the declared contract is sufficient to run the controller, which
  was the open question Phase 7C needed answered. A persistent store satisfying these
  eleven methods needs no controller change.
- `__contains__` survives on `SessionReportStore` as a convenience spelling of `contains`.
  It is not declared and no consumer uses it; a future store need not provide it.
