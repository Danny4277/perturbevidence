# Phase 7B — corrections after independent review

Phase 7B separated research orchestration and report management from the Streamlit
interface (Phase 7A roadmap item E1). Four rounds of independent review, each with
offline reproduction, raised fifteen findings in all. This page records each one: what was
reproduced, whether the behaviour predates the extraction, the correction, and the
behavioural test that holds it. Findings 1-7 are the first round; the later
rounds follow them.

Everything below was reproduced **offline**, with deterministic fixtures, mocked provider
failures and synthetic credential markers. **None of it is an observed production
incident**, and no credential of any kind was ever handled. Total external expenditure for
this round: **$0**.

## What this work changed, in files

Phase 7B touches **fourteen files**: four in `app/`, five in `tests/`, five in
`docs/phase7b/`. The application files are `app/controller.py` (new), `app/report_store.py`
(new), `app/streamlit_app.py` and `app/access.py`. `app/streamlit_app.py` is the only file
that shrinks: the orchestration it held moved to the controller. Nothing outside `app/`,
`tests/` and `docs/phase7b/` is touched, and no runtime dependency was added.

**Line counts are deliberately not recorded here.** An earlier version of this page carried
a table of insertions and deletions, and it was wrong: the totals were computed before the
documentation commit that completed the branch, so the published figure under-counted this
very file and understated the branch by 251 lines. A count of a diff that includes the page
stating the count cannot be kept true. Read the figures from the pull request's own
comparison, or from `git diff --numstat origin/main`, both of which are computed from the
branch as it actually stands.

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

# Second review round

The independent review confirmed that findings 1-7 were substantially addressed, and
reproduced three further defects at head `5a436a2`, together with four gaps in the tests
themselves. Each was reproduced again here, offline and with synthetic markers, before
anything was corrected. **None of it is an observed production credential exposure**: every
credential in every reproduction and every test is a synthetic marker, and no live request
was made in this round either.

---

## Finding 8 — the configured model and the request's model could disagree

**Reproduced.** A controller configured for `model-a` generated a complete report, cached
it under an identity recording `model-b`, and a second controller configured for `model-b`
— sharing the same process-wide cache — was served that report, through `serve_cached()`
and through `run()` alike. `validate()` returned `None` throughout.

**Newly introduced by the extraction.** The identity was built from `settings["model"]`
while the provider was built from `status.model` or `status.personal_model`, and nothing
compared them. The submitted test harness itself supplied `"gemini-test"` as the shared
request model while the configured shared model was `"mock-model"`, so the disagreement was
never visible in a test, and the harness's mock provider reported its own default model
rather than the one it was asked for, which hid it a second time.

**Corrected.** `ResearchController.requested_model(mode)` derives the authoritative model
from the configured provider and the generation mode, and is now the single authority:

- the cache identity records **that** model, never the one a request claims;
- `check_request` refuses any request naming a different model, requires a nonempty string,
  and refuses a deployment with no model configured at all;
- the interface reads its model from `CONTROLLER.requested_model(mode)` too, rather than
  from `status` directly, so there is one source for both;
- `serve_cached()` runs the same check before it touches the cache.

A refusal happens before a provider, retrieval, a budget charge, a session allowance
charge, a report or a current pointer exists, which the tests assert item by item.

**The requested model and the returned model version stay distinct.** A provider alias that
answers with a dated build is legitimate: that value is still recorded as
`generation.returned_model_version`, still reaches the exports, and is still compared in the
parity tests, which fail if only it changes.

**Held by**: `test_a_request_naming_a_model_this_deployment_does_not_use_is_refused`
(shared, personal and local-environment scopes),
`test_a_request_without_a_usable_model_identity_is_refused`,
`test_a_deployment_with_no_configured_model_generates_nothing`,
`test_two_controllers_with_different_models_never_share_a_cached_report` (which also
asserts model A keeps its own cache hit), and
`test_a_provider_alias_reporting_a_dated_build_keeps_both_identities`. The cross-prediction
isolation tests of finding 2A are unchanged and still pass.

---

## Finding 9 — request validation was incomplete, and the identity was ambiguous

**Reproduced.** `view_models.request_key` builds its payload as the question under `"q"`
followed by the settings spread over it, so a settings field named `q` displaced the
question: two unrelated research questions produced one key (`c2a0f500fb3ad45a`), both
completed, and one report-store slot held whichever finished last. Alongside it: unknown
fields were accepted and ignored, `k=12.0` and the integers `0`/`1` for the boolean flags
were accepted, an empty or `None` model was accepted, and `k=±inf` raised `OverflowError`
and a non-string question raised `AttributeError` out of the controller.

**Inherited in part, newly reachable in part.** The identity's payload shape predates the
extraction; what is new is that the controller is now callable directly, so nothing in
front of it filters the settings first.

**Corrected** with one authoritative contract, `ResearchController.check_request`, used by
`build_request`, `validate` and `serve_cached`. It accepts exactly `k`, `fetch`, `save`,
`model` and `key_source`, and refuses anything else — an unknown configuration field and
the identity's own reserved names alike — rather than ignoring it. Each value is checked for
what it actually is, before any conversion: `k` must be a real `int` (`bool` excluded) in
the unchanged inclusive range 4-20, `fetch` and `save` must be real booleans, the model must
be a nonempty configured string, the key source must be the one the mode and deployment use,
the question must be text within the current limit, and the mode must be recognized. The
hosted and runtime retrieval constraints are enforced exactly as before.

Two further consequences:

- A request `check_request` refuses is built with **no key at all**, so it can neither be
  serialized nor stored under an existing report's key nor move its pointer.
- `ResearchRequest.settings` is a read-only view, so a caller cannot validate a request and
  then edit the configuration it runs with.

**`CACHE_VERSION` is unchanged, and no cache identity changed.** The payload shape of
`view_models.request_key` is untouched, so every identity a *valid* request produces is
exactly what it was; the correction removes the ability to present an *invalid* one. No
dependency on a cache identity change was found.

**Held by**: `test_a_settings_field_this_application_does_not_accept_is_refused`,
`test_two_different_questions_can_never_share_one_request_identity`,
`test_a_setting_of_the_wrong_type_is_refused_rather_than_converted`,
`test_a_missing_setting_is_refused`, `test_a_question_that_is_not_text_is_refused_safely`,
`test_a_valid_request_at_each_end_of_the_permitted_range_still_runs`,
`test_whitespace_in_a_question_is_normalized_into_one_identity`,
`test_a_requests_settings_cannot_be_changed_after_it_is_built`,
`test_a_malformed_request_never_displaces_an_existing_report`,
`test_the_public_cache_path_refuses_a_malformed_request_too`, and
`test_each_deployments_own_valid_request_is_still_accepted`.

---

## Finding 10 — credentials were removed after the text had been truncated

**Reproduced.** `_safe` called `api_errors.redact(e, 300)` — which collapses whitespace and
truncates — and only then replaced the known credential values. A synthetic marker placed
across the 300-character bound left its first thirteen characters behind as
`SYNTHSECRETab…`, where replacing the whole value could no longer match them. The same
ordering problem appeared on the unexpected-exception path and the provider-setup path. A
diagnostic that arrives **already** truncated showed the same thing from the other side: a
fragment of the marker survived sanitization because the full value was never there to
match. Separately, a classified failure's `reason` and `quota_id` kept their markers
completely: they are copied from the error envelope and nothing sanitized them, and `repr`
hides `detail`, so the fields have to be inspected by name to see it.

**Inherited.** The ordering, and the unsanitized structured fields, both predate the
extraction. The first round's `LLMError` correction is preserved in full and still tested.

**Corrected.**

- `access.safe_message` replaces every known value **first**, then applies the existing
  generic shape-based redaction and the length bound. The resource-failure path already did
  this; this session's own key now goes into that path's secret list too, so it cannot be
  cut there either.
- `FailureRecorder.sanitize_failure` sanitizes `message`, `detail`, `reason` and `quota_id`
  by name.
- `sanitize_detail` **drops** the optional raw diagnostic of a classified failure rather
  than keep part of a credential. (This round detected the cut by asking whether at least
  eight characters of a known value survived at the end; finding 14 replaced that with the
  truncation mark itself.) `ApiFailure.detail` is never rendered, never exported and never
  written to a report, and everything else about the failure is preserved.
- The generic defensive redaction, the classification, the retryability, the hosting-limit
  reason, the reset time and safe quota diagnostics are all unchanged.

The scrubbing remains a replacement of **known values**, never a pattern, so a prompt
digest, an evidence identifier, a gene symbol or any other legitimate content is untouched —
which `test_sanitization_leaves_legitimate_identifiers_and_hashes_alone` still holds.

**Held by** three boundary positions (before, across and after the cut) on each of the
message path, the provider-setup path and the pipeline backstop, each asserting the
distinctive **fragment** is absent and not merely the whole value;
`test_several_configured_credentials_in_one_exception_are_all_removed`;
`test_a_classified_failures_structured_metadata_keeps_no_credential`, which reads each
stored field individually; `test_a_diagnostic_already_truncated_upstream_is_dropped_rather_than_kept_in_part`;
and `test_every_credential_scope_is_removed_at_the_truncation_boundary` for the personal,
server Gemini and Hugging Face scopes. The same boundary and structured-field cases run
through the application itself with `AppTest`, so the rendered page is covered as well as
the reports, exports, failure records, logs, stdout and stderr.

---

## The test gaps the second round named

**Hugging Face credentials.** The application reads its token as
`hosting_mode.HF_TOKEN_NAME`, which is `HF_TOKEN`. The first round's test set
`HUGGINGFACEHUB_API_TOKEN` — a name this application does not read — and handed the value to
the controller directly, so it proved the sanitization but not the configuration path.
`test_the_configured_hugging_face_token_reaches_the_sanitization_boundary` now configures
`HF_TOKEN`, asserts `resources.secret_values()` returns it, gives the controller that real
reader rather than a value, and checks the marker survives no failure surface. The existing
test's parameters now name the variables the application actually reads.

**Failed refresh.** Both cases in the first round's test were setup failures: the provider
and the embedder are built in the same block, before the pipeline starts. They are now
labelled as such, and a third case fails **after** the pipeline has started — the mocked
provider raises during generation, so the retrieval has already run — with assertions that
the provider was reached and the retrieval happened. All three then assert that the earlier
report, its prediction digest, its current pointer and its cache-serving metadata survive.

**Local index.** The positive saving test contained `if result.report.retrieval.added_to_index:`,
which would pass on a run that added nothing. It now requires the addition: the count must
be exactly 1, the files on disk must differ, and the index is reloaded and the fresh paper
found in it. The two save-disabled tests are given a paper the fixture index does not hold,
so they prove that retrieval changed the working copy while the cached source object and the
index on disk stayed as they were. Every test still works on a throwaway index built in its
own temporary directory; no real index is read or written.

**Failed shared-cache containment.**
`test_a_cache_eligible_shared_request_that_fails_leaves_the_shared_cache_empty` uses a
predefined suggested question in hosted shared mode with the approved settings, asserts
through `cache_identity` that the request genuinely *would* have been cached, asserts the
provider was reached and the failure happened, and then asserts the shared cache is empty
and a second session asking the same question is not served the failure.

**The harness itself.** It supplies the configured model rather than a different one, and
its mock provider is built with the model it was actually asked for, so
`generation.requested_model` reflects the configured model. A double that answered for a
model nobody asked for is what let finding 8 go unnoticed.

---

# Third review round

The independent review confirmed that the model-consistency, request-identity,
report-replacement, store-contract, parity and local-index corrections are working, and
reproduced one remaining credential-handling defect together with two defensive gaps. All
three were reproduced again here before anything was corrected.

**This is an offline defensive finding.** It is not an observed production credential
exposure and not a defect in the Gemini SDK: the provider's own bounding of an SDK
exception is sensible on its own terms, and what was missing is a check on this
application's side of the boundary. Every credential in every reproduction and test is a
synthetic marker, no live request was made, and total external expenditure for this round
is **$0**.

---

## Finding 11 — a diagnostic the provider had already shortened

**Reproduced, with the real provider.** `GeminiProvider.generate_json` reads `resp.text`,
and when that raises it composes

```
LLMError(f"Gemini returned no text ({finish}): {_short(e)}")
```

where `_short` has already bounded the SDK exception to 160 characters. That `LLMError`
carries **no classified failure**, so nothing examined it for a cut: `FailureRecorder`
replaced whole credential values in `str(e)`, and a credential cut at 160 characters no
longer contains its whole value to replace.

The reproduction used the real `GeminiProvider` with an injected offline fake client whose
response object has a `text` property that raises — no SDK, no transport, no network, no
credential. A 31-character synthetic marker placed across the bound left **fifteen
characters** in `report.summary`, `generation.error`, the stored failure message, the JSON
export and the Markdown export, in the shared and the personal scope alike. The complete
marker was removed correctly throughout, which is the point: replacing whole values is not
enough on its own, and neither is a minimum fragment length — a three-character beginning
of a key is still a beginning of a key.

**Inherited.** The provider composition and the recorder's whole-value replacement both
predate this round; what is new is the check in front of them.

**Corrected** at the application-side provider boundary. `access.truncated_upstream` asks
whether text carries the mark `api_errors.redact` leaves when it cuts — if it does,
something was removed before this application received it, and whatever was removed could
have been the rest of a credential. Where that is so, `FailureRecorder.vouch` does not try
to clean the text: it withholds it and substitutes one fixed description,
`access.WITHHELD_DIAGNOSTIC`. That happens before the research pipeline can copy the text
into `generation.error` and, through it, into the report's summary, and the same text
becomes this session's recorded failure message — so both surfaces the review named are
covered by one change.

Nothing the application acts on travels in that string. The classification, the
retryability, the hosting-limit reason, the quota information, the reset time and the
attempt accounting are all fields beside the message, and none is touched. A recognized
failure's own `ApiFailure.message` is composed by the classifier from an allowlist and is
never truncated, so it is unchanged in practice. The provider lifecycle and closure, the
existing credential protections and all legitimate scientific content and identifiers are
unaffected, and `src/models/llm.py`, `src/models/api_errors.py` and the research pipeline
were read but not changed.

**Held by** `test_a_diagnostic_the_provider_shortened_reaches_no_surface` (three cut
positions × both credential scopes, checking every surface the review named plus the logs,
stdout and stderr, and proving the provider path was reached and the shared cache stayed
empty); `test_no_fragment_length_at_all_survives_a_shortened_diagnostic`, which walks the
marker across the bound one character at a time so every prefix length from 1 to 31 lands
on the wrong side in turn, the shortest included (and see finding 15: the detector those
tests used was blind, and the coverage is real only after that correction);
`test_a_diagnostic_the_provider_shortened_is_withheld_in_one_fixed_description`;
`test_an_ordinary_response_text_failure_is_still_reported`;
`test_a_classified_api_failure_keeps_its_own_allowlisted_message`;
`test_a_hosting_limit_keeps_its_reason_through_the_boundary`; and an `AppTest` covering the
message the researcher actually sees.

Short fragments are distinguished from coincidence by a frame — `ZQXJV…VJXQZ` — that
appears nowhere in an ordinary report. Without it the reproduction showed a spurious
"length 1 survivor" in every export, which is simply the letter `S` occurring in ordinary
prose.

---

## Finding 12 — `safe_message` normalized before it replaced

**Reproduced.** The helper's documentation said the known values are replaced before
whitespace is collapsed; the implementation collapsed first. A credential holding a tab or
a run of spaces therefore reached the diagnostic in its normalized form:
`SECRET\tWITH\tTABS\tvalue000` was gone, and `SECRET WITH TABS value000` was there in full.

**Corrected.** The raw text is scrubbed before a single character of it is changed, again
once whitespace is collapsed, and again after the length bound.
`access.secret_variants` supplies each configured value in both shapes — as stored and as
it appears once whitespace is collapsed — and `FailureRecorder` uses it too. This widens
*what* is looked for, never *how*: the replacement is still of exact known values, never a
pattern. The generic defensive redaction and the protection against upstream fragments are
both preserved.

**Held by** `test_a_credential_holding_whitespace_is_replaced_in_both_its_shapes` (a tab,
runs of spaces, a newline and a mixture) and
`test_a_credential_holding_whitespace_reaches_no_report_surface`, which runs a whole
generation rather than the helper alone.

---

## Finding 13 — the settings container itself

**Reproduced.** The ordinary invalid-settings cases of finding 9 are refused correctly, but
three programming-error cases still raised out of the controller: `settings=None` gave
`TypeError: 'NoneType' object is not iterable`, and a settings field named by something
other than text gave `TypeError: sequence item 0: expected str instance, int found` from
the join that builds the refusal message. A plain string gave `ValueError` as well. Both
`run()` and `serve_cached()` raised.

**Corrected.** `check_request` judges the container before anything iterates, converts,
sorts, joins, hashes or serializes it: it must be a `Mapping`, and every field name must be
text. `ResearchRequest.__post_init__` leaves a non-mapping exactly as it arrived rather
than converting it, so gate 0 can report what is wrong instead of raising on the way in,
and `build_request` no longer converts before the contract has judged. Valid requests are
unchanged and their settings are still a read-only view. No settings field was added and no
new request schema was introduced.

**Held by** `test_a_settings_container_this_application_cannot_read_is_refused` (none at
all, a list of pairs, a string, an integer, a field named by an integer, and string and
integer names mixed), `test_the_public_cache_path_refuses_an_unreadable_settings_container`,
`test_an_unreadable_settings_container_never_displaces_an_existing_report`, and
`test_a_valid_request_is_unaffected_and_its_settings_stay_read_only`. Each asserts no
provider, no embedder, no retrieval, no budget or allowance charge, no report, no pointer
movement, no overwrite and no uncaught exception.

---

# Fourth review round

Phase 7B passed independent architectural review. Findings 11, 12 and 13 were confirmed
resolved in their original reproduction cases, including 62 independent
upstream-truncation checks across both credential scopes. Two tightly bounded corrections
remained, and both were reproduced here before being corrected.

---

## Finding 14 — the same rule was not applied to a classified failure's diagnostic

**Reproduced.** `FailureRecorder.sanitize_detail` still used the earlier
`split_credential` test, which ignores a surviving run shorter than eight characters. The
classifier builds `ApiFailure.detail` as `redact(raw_message)`, bounded at 200 characters,
so a credential across that bound leaves a shorter beginning there.

With the real `GeminiProvider` over an offline fake client raising classified HTTP 400 and
HTTP 429 errors, and the cut placed at each of the 31 positions in turn, prefix lengths
**1 to 7** were retained in `ApiFailure.detail` — in the shared and the personal scope
alike. For daily exhaustion the same diagnostic was also retained in the quota-pause
record. Lengths of 8 and above were already removed, which is the whole point: seven
characters of a key are still seven characters of a key.

**Contained, and checked rather than assumed.** The fragments reached `detail` only: the
report summary, `generation.error`, the stored failure message and both exports were
clean at every length. This is diagnostic retention inside the session, **not an observed
production incident**.

**Corrected** by applying the rule the exception's own message already goes through:

```python
if not detail:
    return detail
if truncated_upstream(detail):
    return None
return self.sanitize(detail)
```

`split_credential` and `MIN_FRAGMENT` were removed with it. Nothing called them any more,
and a helper that weighs *how much* of a credential survived is exactly what this round
established is not a safe question to ask. No boundary here asks it now.

An ordinary diagnostic that was not cut is still kept, with every known value replaced.
The classification, the retryability, the quota classification and reset time, the
personal/shared pause isolation, the hosting-limit reasons, the attempt accounting and all
existing report and export behaviour are unchanged.

**Held by** `test_a_shortened_classified_diagnostic_is_dropped_from_the_failure_and_the_pause`,
which walks all 31 cut positions in each scope, asserts through the classifier that the
fixture really was cut through the credential, and then reads the stored `failure.detail`
**and** the quota pause's `failure.detail` by name — `repr` hides `detail` deliberately —
while checking the kind, retryability, reset time, allowlisted message and scope isolation
are intact. `test_an_ordinary_classified_diagnostic_that_was_not_cut_is_kept` holds the
other side.

---

## Finding 15 — the fragment regression test could not see what it was looking for

**Reproduced.** The tests wrapped the marker in `FRAME = "ZQXJV{}VJXQZ"` and searched for
the whole wrapper. Truncating through the credential removes everything after the surviving
characters — the closing `VJXQZ` included — so the search could never succeed, whatever was
there. A positive control confirmed the upstream text genuinely ended with the opening
frame, the intended prefix and the truncation mark at every length tested, and the detector
reported **none** of them.

**The production correction was never in doubt**; the regression test's sensitivity was.
The loop also stepped padding by hand and so exercised only some of the partial lengths.

**Corrected.** The marker is exactly 32 characters and its length is asserted, not assumed.
`upstream_padding(prefix_len, limit)` computes the padding from the provider's limit, the
opening frame's length and the prefix wanted, so each of the 31 positions is placed
deliberately. `_fragments_in` looks for the **opening frame followed by a beginning of the
marker** and no closing frame. Each case asserts, before the application sanitizes
anything, that the text it receives ends with the opening frame, exactly `prefix_len`
characters of the marker and the truncation mark, and that the detector reports that length.

Each case then asserts the provider was reached and an attempt counted, that
`generation.error` and the stored failure message **equal** `access.WITHHELD_DIAGNOSTIC`,
that the report summary and both real exports contain the withheld description and none of
the original diagnostic, and that no fragment of any length reaches any surface, the logs,
stdout or stderr. Both credential scopes are covered: 31 lengths × 2 scopes = **62 cases**.
The `AppTest` was corrected the same way, with its own positive control.

---

## What the controller enforces, and what stays presentation-only

**The controller enforces**: the recognized generation mode; a question that is text,
nonempty when trimmed and within the maximum length; exactly the five permitted settings
fields, each of the type it must actually be; the canonical request key; consistency between
the mode, the provider actually used, the configured model, the key source and the recorded
provenance; the hosted retrieval settings and the permitted k range; the quota pause for the relevant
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

After the second round, three more:

- The sanitization boundary can only remove credentials this process **holds**. A value the
  application was never configured with cannot be replaced, and a diagnostic cut through one
  is dropped rather than partly kept. This is the deliberate trade against a pattern-based
  scrubber, which could mangle a prompt digest, an evidence identifier or a gene symbol.
- `check_request` **refuses** a request it cannot accept; it never repairs one. An interface
  that wants a usable default has to supply it before building the request.
- Complete behavioural parity is not claimed for findings 8, 9 and 10, each of which changes
  behaviour deliberately: a contradictory model, an unknown or wrongly typed setting and a
  question that is not text were all accepted before and are refused now.

After the third round, two more:

- **A diagnostic the application cannot vouch for is withheld, not cleaned.** Where a
  provider's text was shortened before this application received it, the researcher is
  shown a fixed description instead. A genuine diagnostic is occasionally given up to keep
  that guarantee — the alternative is showing text that may begin with a credential.
- **The settings contract refuses a container it cannot read.** A request whose settings
  are not a mapping of text-named fields is refused with a message rather than repaired.

After the fourth round, one more:

- **No boundary weighs how much of a credential survived.** The fragment-length test is
  gone. A diagnostic that carries the truncation mark is dropped or withheld whatever is
  left of it, because a one-character beginning of a key is still a beginning of a key.
  The cost is that an occasional safe-but-shortened diagnostic is given up.
