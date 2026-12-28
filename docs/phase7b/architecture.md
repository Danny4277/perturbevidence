# Phase 7B — Architecture

**Status:** engineering refactor, behaviour preserving. No new capability.
**Date:** 2026-12-27.

Phase 7B separates research orchestration and report management from the Streamlit
interface. Nothing a researcher sees changes. No report is persisted. No scientific
surface moves.

## 1. The architecture before

Everything ran inside `app/streamlit_app.py`, top to bottom, on every rerun. The
orchestration lived in three functions in the middle of the script — `generate()`, `_run()`
and the three helpers `pipeline_config()`, `identity_for()` and `serve_cached()` — and
reached directly into five parallel `st.session_state` dictionaries. `docs/phase7a/architecture-audit.md`
documents that path end to end; this is only what Phase 7B moved.

```
app/streamlit_app.py
├─ page config, styles, session defaults
├─ sidebar: mode, status, diagnostics, advanced settings, "Clear generated reports"
├─ prediction selection and verification        (on every rerun; failure stops the page)
├─ stale-pointer sweep against the verified digest
├─ mode panels, prediction selector, banner
├─ body: pauses, blockers, terms, suggestions, question form
│    └─ generate()  ── synthetic → terms → key → cache → limits → slot → recheck
│         └─ _run() ── provider → recorder → embedder/index → st.status → run_research
├─ tabs: Report, Publications, Prediction, Provenance
└─ about, terms of use
```

The consequence that mattered: none of the policy could be exercised without starting
Streamlit, and `st.status`, `st.error`, `st.warning` and `st.rerun()` were interleaved with
the decisions they reported.

## 2. The architecture now

```
             Streamlit interface  (app/streamlit_app.py, app/views.py, app/styles.py)
                      │  layout, widgets, progress box, panels, messages, tabs, downloads
                      ▼
             Research controller  (app/controller.py)                 no Streamlit import
                      │  gate order, cache lookups, generation slot, provider lifecycle,
                      │  per-attempt accounting, failure recording, quota pauses
      ┌───────────────┼───────────────┬──────────────────────┐
      ▼               ▼               ▼                      ▼
 Session report   Access and     Existing shared      Existing research pipeline
 store            hosting        report cache         (src/pipelines/research_pipeline.py)
 (app/report_     policies       (app/limits.py)           │
  store.py)       (app/access.py,                          ├─ literature retrieval
                   app/limits.py,                          ├─ embedding and ranking
                   app/terms.py,                           ├─ LLM provider
                   app/hosting_mode.py)                    └─ report validation
```

`app/resources.py` keeps the `@st.cache_resource` singletons and is the only module on this
path that imports Streamlit besides the interface itself. The controller never imports it:
the interface passes the factories in.

## 3. Responsibilities

### The research controller — `app/controller.py`

Owns, for one request:

- the order of the gates, and the guarantee that none of them sends anything;
- the cache identity, the cache lookup, and the recheck inside the generation slot;
- acquiring and releasing the process-wide generation slot;
- building the provider — shared or personal — and closing a personal one on every path;
- the per-attempt guard that charges the daily budget and reads the administrator switches
  before every outbound attempt, retries included;
- counting outbound attempts and driving the diagnostics meter;
- calling the existing pipeline, unchanged, with the existing arguments;
- storing the report against the verified prediction digest;
- recording a failure, and setting the personal or shared quota pause.

It does not decide anything about presentation. Its `ResearchResult` reports one of four
outcomes and says what the interface should do about each.

| Outcome | Meaning |
|---|---|
| `generated` | The pipeline produced a report. Its own `status` may still be `invalid_output` or `llm_error`; `failure` is set for the latter. |
| `cached` | Served from the process-wide shared cache. Nothing was sent. |
| `refused` | A policy gate declined before sending anything. Carries a `Notice` or a plain message. |
| `failed` | Generation could not run or could not finish. There is no report. |

Injected rather than imported: the verified `PredictionSelection`, the process-wide
`limits.Hosting`, the live status, a `Resources` bundle of factories, a `Policy` describing
what this deployment allows, the report store, and a `SessionState` adapter.

Never held on a request or a result: a credential, a provider instance, or an unredacted
exception.

### The session report store — `app/report_store.py`

Owns the reports one browser session holds and everything kept about them: the
request-keyed reports, the display pointer per generation mode, the verified prediction
digest each report was made for, its failure record and its cache-serving record. It is a
*view* over the session's own mapping under the same five keys the application has always
used, so a session's lifetime and isolation are unchanged.

`ReportStore` is a Protocol, and it declares **every** operation its consumers perform:
`save`, `load`, `list`, `contains`, `delete`, `clear`, `current_key`, `current`,
`set_current`, `clear_current`, `invalidate_stale_pointers`. It is deliberately
record-oriented: a `StoredReport` carries the report, its digest, its serving record and
its failure record together, and `save` replaces **all** of them at once, so no
replacement can inherit a previous request's metadata. There is no separate "attach a
failure" or "forget the serving record" call.

`SessionReportStore` is the only implementation the application ships. A second,
independent one — `DictReportStore` in `tests/test_report_store.py` — exists to prove the
declared contract is sufficient: the real controller is driven through it, and it shares no
code with `SessionReportStore`. There is no SQLite and no file.
See `review-corrections.md`, finding 3.

### The interface — `app/streamlit_app.py`

Keeps: the page configuration and styling, the sidebar, the prediction selector and banner,
the question form and suggestions, the terms widget, the progress box, the failure panels
and messages, the four tabs, the downloads, forgetting a rejected key, and `st.rerun()`.

Progress reaches it through a small sink: `start`, `progress`, `event`, `finish`. Its
`StatusSink` opens `st.status` only when generation actually begins — so a provider that
cannot be built still shows its error with no progress box above it — and keeps the box
entered until the result has been drawn, so an unexpected pipeline error still appears
inside it. The stage-label mapping stays here, in `app/view_models.py`.

## 4. Dependency relationships

| Module | Imports Streamlit | Depends on |
|---|---|---|
| `app/streamlit_app.py` | yes | everything below |
| `app/views.py`, `app/styles.py` | yes | `view_models`, `content` |
| `app/resources.py` | yes | `limits`, `hosting_mode`, pipelines |
| `app/controller.py` | **no** | `access`, `diagnostics`, `hosting_mode`, `limits`, `report_store`, `terms`, pipelines |
| `app/report_store.py` | **no** | nothing in `app/` |
| `app/access.py`, `app/limits.py`, `app/terms.py`, `app/hosting_mode.py`, `app/diagnostics.py`, `app/view_models.py`, `app/content.py` | no | unchanged |

`app/report_store.py` imports nothing from `app/`, which is what lets the controller and the
interface share it without a cycle.

## 5. State ownership and lifetime

| State | Owner | Lifetime | Scope |
|---|---|---|---|
| `reports`, `current`, `report_digest`, `failures`, `served` | `SessionReportStore` | the browser session | one session |
| `personal_key`, `key_nonce` | the interface, read by `SessionState` | the browser session; never serialised | one session |
| terms acceptance, `question_text`, `question_nonce`, `show_intro`, `prediction_id` | the interface | the browser session | one session |
| `generation_count`, `shared_reports_used`, `pauses`, `shared_pause_key` | `SessionState` | the browser session | one session |
| generation slot, daily budget, shared pause, report cache | `limits.Hosting` | the process | every session |
| prediction artifacts, literature index | `app/resources.py` caches | the process | every session |

A new session starts with none of the first four rows. A process restart clears every row.

## 6. Sequences

### A cached request

```
interface → controller.run(request, sink)
              1 synthetic?            no
              2 terms accepted?       yes
              3 personal key needed?  no (shared)
              4 question length       within the limit
              0 validate(request)     mode, question, length, settings, canonical key
              5 cache_identity(...)   derived here, from this controller's own verified
                                      selection; eligible for a suggested question with the
                                      approved settings
              6 hosting.cache.get     HIT
                store.save(report, digest, serving); store.set_current(LIVE, key)
            ← ResearchResult(kind="cached", report, serving)
interface   show_intro = False; the tabs render the report; the cache notice is captioned
```
Nothing is sent. No slot is taken, no budget is charged, the session allowance is untouched,
and the progress box never opens.

### A successful fresh request

```
interface → controller.run(request, sink)
              1-5 as above
              6  cache          MISS (or use_cache False: an explicit fresh report)
              7  blocker_for(mode)    administrator switches, then on a hosted deployment
                                      the daily budget, then the per-session allowance
              10 hosting.gate.slot()  acquired
              11 cache recheck        still a MISS
                 session allowance charged (hosted only)
                 attempt guard built (shared: charges the budget per attempt)
                 (nothing already stored under this key is touched yet: a replacement that
                  never arrives must not relabel the report that is there)
              12 provider built; FailureRecorder wraps it; embedder/index built
                 session.count_generation()          ← only now, after setup succeeded
                 sink.start()                        ← the progress box opens here
              13 run_research(...)                   the existing pipeline, unchanged
              14 count_request() before every attempt, retries included
              15 finally: the personal provider is closed; the slot is released
              17 _record_failure: builds the failure record, sets any quota pause
              16 store.save(report, digest, failure)  ← one record, one write
                 store.set_current(mode, key)
                 hosting.cache.put(identity, report)  (refused unless clean and complete)
                 status == "llm_error"? no
            ← ResearchResult(kind="generated", report, requests_sent)
interface   show_intro = False; the box reads "Report ready: complete"; the tabs render it
```

### A failed request

```
interface → controller.run(request, sink)
              12 provider or embedding model cannot be built
                 the personal provider, if one was created, is closed in `finally`
                 no generation is counted; sink.start() is never called
            ← ResearchResult(kind="failed", message=<redacted>, icon=…)
interface   st.error(message) in the page body, with no progress box above it

              — or —

              13 the pipeline raises
                 meter.finish("error"); sink.finish("error", ok=False)
            ← ResearchResult(kind="failed", message="Unexpected error (…): <redacted>")
interface   st.error(message) inside the still-open status box, as before

              — or —

              17 the report's status is "llm_error"
                 _record_failure builds FailureRecord(classification, message, limit);
                 the report and that record are stored together in one save
                 personal + auth      → clear_personal_key=True, rerun=True
                 personal + exhausted → the personal pause is recorded, rerun=True
                 shared  + exhausted  → the shared pause is recorded, rerun=True
            ← ResearchResult(kind="generated", report, failure, rerun=…)
interface   the failure panel; forget_personal_key(); st.rerun()
```

## 7. The verified execution order

The seventeen components Phase 7B was asked to characterize, in the order the code runs
them. The order was read off the implementation, not assumed, and
`tests/test_phase7b_characterization.py` pins it.

| # | Component | Where it runs now |
|---:|---|---|
| 1 | Prediction selection and verification | interface, top of every rerun; failure stops the page |
| 2 | Research question and settings validation | interface: `hosting_mode.enforce_settings`, then the length check (`controller.question_too_long`) |
| 3 | Session report lookup | interface: `key in store` short-circuits before the controller is called |
| 4 | Synthetic prediction restrictions | controller, gate 1 |
| 5 | Terms acceptance | controller, gate 2 |
| 6 | Personal-key requirement | controller, gate 3 |
| 7 | Shared-cache eligibility and lookup | controller, gates 5–6 |
| 8 | Administrative switches and generation restrictions | controller, gate 7 (`blocker_for`, switches first) |
| 9 | Budget and session allowances | controller, gate 7 (budget, then allowance) |
| 10 | Generation-slot acquisition | controller, gate 10 |
| 11 | Cache recheck inside the slot | controller, gate 11 |
| 12 | Provider initialization | controller `_generate` |
| 13 | Research pipeline execution | controller `_run_pipeline` → `research_pipeline.run_research` |
| 14 | Retry and request accounting | controller: the attempt guard and `count_request` |
| 15 | Resource cleanup | controller: `finally` closes every opened provider; the slot context releases |
| 16 | Report storage and presentation | controller stores; the interface renders |
| 17 | Failure recording and quota pauses | controller `_record_failure` builds the record and sets the pause; step 16 stores both together |

Gate 0, added after independent review, is the request validation the interface used to be
the only thing performing. It is `ResearchController.check_request`, the one authoritative
request contract, plus the canonical-key comparison:

- a recognized generation mode;
- a question that is **text**, nonempty when trimmed, within the server's length limit;
- exactly the five permitted settings fields — `k`, `fetch`, `save`, `model`, `key_source` —
  with anything else refused rather than ignored, the identity's own reserved names
  included;
- each value checked for what it actually is before any conversion: `k` a real `int`
  (`bool` excluded) in the inclusive range 4-20, `fetch` and `save` real booleans;
- a model that is a nonempty string **and** the one
  `requested_model(mode)` says this deployment will actually request, so the identity the
  report is cached under describes the model that wrote it;
- a key source consistent with the mode and the deployment;
- this deployment's retrieval settings;
- and the canonical request key.

The same contract guards `build_request` — a request it refuses is given no key at all, so
it can neither be serialized nor displace an existing report — and the public
`serve_cached()`. A request's settings are a read-only view once it is built, so the
configuration it runs with cannot be changed after it was validated and keyed.

The quota pause for the request's credential scope is checked after the cache lookup, so an
approved cached report stays available while that scope is paused. See
`review-corrections.md`, findings 4, 8 and 9.

Three paths deliberately bypass the terms check, because none of them sends anything: the
session report lookup (3), the "already generated" toast, and the cached-report offer.

Two findings recorded while characterizing, documented rather than changed:

- Streamlit clamps the question box to `max_chars` on the server, so the application's own
  length check is unreachable through the form. It is a backstop for a request built another
  way; `tests/test_research_controller.py` now exercises it directly.
- The interface disables Generate whenever generation is blocked, so the server-side
  refusals behind it are likewise only reachable through the controller. They are tested
  there.
