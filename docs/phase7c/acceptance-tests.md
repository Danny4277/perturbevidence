# Phase 7C.1 — acceptance tests for opt-in local investigation storage

**No test here exists.** This specifies what Phase 7C.2 and 7C.3 would have to prove, so the
tests can be reviewed before the code is written. Written against
`4dc9db1c56a74eca2a8001513477cf5d9d22e737`. Companion documents: `architecture.md` and
`privacy-and-retention.md`.

Every test is **offline**: no provider, no Europe PMC request, no model download, no
accelerator, no generation budget. The repository already has the machinery —
`tests/netguard.py` refuses every socket, `tests/conftest.py` supplies the offline fixtures,
the hashing embedder stands in for EmbeddingGemma, and `MockLLMProvider` and the committed
`tests/fixtures/gemini_errors/` envelopes stand in for Gemini. Nothing new is needed to run
them.

## How to read an entry

Each has a stable **ID**, which should not be renumbered once written: setup, action,
assertions, the **observable failure** it would show if the behaviour regressed, the
proposed file, and the requirement it maps to.

**Requirement keys.** R-1 explicit saving · R-2 identity and idempotency · R-3 offline
reopening and prediction identity · R-4 permitted content and rights · R-5 credential and
path exclusion · R-6 durability and recovery · R-7 deletion · R-8 versioning and migration ·
R-9 compatibility with the existing architecture.

**A rule that applies to every absence assertion.** Phase 7B finding 15 is the precedent: a
detector that cannot fire proves nothing. Every test below that asserts something is
*absent* must first assert, as a **positive control**, that the marker was present in the
input and would have been found by the same detector
(`docs/phase7b/review-corrections.md`, finding 15). Tests marked **[PC]** carry an explicit
control.

---

## A. Access policy — the archive stays shut

| ID | Setup | Action | Assertions | Observable failure | File |
|---|---|---|---|---|---|
| **A-1** | No `BIOCOPILOT_ARCHIVE`; a temporary directory watched for changes | Open the app, generate, read, press every control | No directory, database, journal, WAL or temporary file is created anywhere under the watched root; the save control is absent or disabled | A `.sqlite` or `-wal` file appears with the feature off | `tests/test_investigation_archive.py` |
| **A-2** | `BIOCOPILOT_HOSTED=1` **and** `BIOCOPILOT_ARCHIVE=1` | Attempt to open, list and create | Every operation is refused; nothing is created or opened; the refusal names hosted mode | A hosted deployment writes a researcher's report to disk | same |
| **A-3** | Archive enabled, a pre-existing database already present in the directory | Hosted mode, then undetermined mode | Both refuse; the existing file is **neither opened nor modified**; its mtime and bytes are unchanged | A mode change exposes records saved under another | same |
| **A-4** | Archive flag absent, `BIOCOPILOT_HOSTED` also absent (the default) | Attempt every operation | Refused. Asserts explicitly that `not is_hosted(...)` is **not** treated as permission (`app/hosting_mode.py:86-87`) | "Not hosted" silently means "private" | same |
| **A-5** | Archive enabled, no database yet | Open the saved-investigations list | An empty list renders; **no database is created**; a later save creates it | Listing creates the file, so the feature is no longer default-off in effect | same |
| **A-6** | Archive enabled | Enable, generate, retry after a failure, serve a cache hit, cancel a save preview, rerun the same question | **Zero** rows after all of it | Any automatic path writes; saving stops being a decision (`architecture.md` §1.1) | `tests/test_investigation_save_flow.py` |
| **A-7** | Archive enabled, directory permissions prevent owner-only creation | Open | Refuses and explains; does **not** fall back to a weaker location | A weaker-permission file is created silently | `tests/test_investigation_archive.py` |

## B. Saving is deliberate, and identity is independent

| ID | Setup | Action | Assertions | Observable failure | File |
|---|---|---|---|---|---|
| **B-1** | Enabled; one completed report on screen | Open the save preview, cancel | Preview shows destination, name, included fields, omissions and deletion limits; cancelling creates **no file** and **no row** | A preview is a save | `tests/test_investigation_save_flow.py` |
| **B-2** | As B-1 | Confirm once | Exactly one `snapshot` row; its evidence and warning children are present in the **same** transaction; `generation_id` and `snapshot_id` are both present and differ | A snapshot exists without its children | same |
| **B-3** | As B-2 | Confirm the same `generation_id` again | Still exactly one row; the duplicate resolves on the `UNIQUE` constraint **inside** the transaction, not by a prior `SELECT` | A double click makes two records | same |
| **B-4** | Two saves of the same `generation_id` attempted concurrently in one process | Both confirm | One row; the loser is reported, not crashed; no partial child rows | A race produces a duplicate or a half-written record | same |
| **B-5** | Same question, settings and prediction; regenerate so both runs land in the **same wall-clock second** | Save both | Two rows with different `generation_id` and different `snapshot_id`, both retained. Asserts the request key and `created_at` are identical across the two (`app/view_models.py:375-387`, `src/pipelines/research_pipeline.py:388`) — the **positive control** that the collision is real **[PC]** | Two distinct runs collapse into one record | same |
| **B-6** | A save preview open; the displayed result then changes (regeneration, prediction switch, session clear) | Confirm the stale preview | Refused with an explanation; **not** silently redirected to the new result; no row written | A researcher saves a record of a report they never read | same |
| **B-7** | Two app sessions in one process, each with its own report | Save in both | Two distinct rows; neither session can see the other's pending `generation_id`; `st.session_state` isolation holds | Cross-session contamination | `tests/test_investigation_sessions.py` |
| **B-8** | Reports that are ineligible: generation error, `invalid_output`, no generated answer, a built-in example, a synthetic fixture, a shared-cache hit | Attempt to save each | Each refused, with the reason; no rows (`architecture.md` §3.7) | An error report or a demo is archived as research | `tests/test_investigation_save_flow.py` |
| **B-9** | A `complete` report whose coverage is `incomplete` and whose evidence is weak | Save | Saved, with `literature_coverage`, `incomplete_queries`, `evidence_sufficiency` and the automatic limitations **preserved**, not filtered | A caveated report is archived as if it were clean | same |

## C. Offline reopening and prediction identity

All of group C runs with `netguard` installed and **no** provider configured.

| ID | Setup | Action | Assertions | Observable failure | File |
|---|---|---|---|---|---|
| **C-1** | One saved record; a fresh process; no API key, no network, no index | Open the saved investigation | Renders the question, permitted content, evidence references, validation counts and original provenance. **Zero** sockets, no provider constructed, no model load, no generation budget consumed, nothing added to the shared cache | Reopening needs the internet | `tests/test_investigation_reopen.py` |
| **C-2** | A record saved with `k=8, fetch=False`; the UI then set to `k=20, fetch=True` | Reopen | Shows the **original** effective settings, including `fetch` and `save`, which the report does not carry (`architecture.md` §1.4) | Provenance is read from the current widgets |  same |
| **C-3** | A record whose optional fields are absent (no `returned_model_version`, no `ranking_strategy`) | Reopen | Renders; missing values are shown as recorded-unavailable with a reason, not blank and not invented | Absence is indistinguishable from a value | same |
| **C-4** | The artifact the record names has been deleted from the registry | Reopen | Readable **as history**, labelled "the prediction this was made for is no longer present". No substitution, no regeneration, no provider, no download, no current-report pointer moved | A saved report appears under another prediction's banner | same |
| **C-5** | The artifact is re-registered under the **same id** with a different digest | Reopen | Readable as history, labelled "the prediction under this id has changed since this was saved"; the original digest is displayed beside the current one | The record is shown as current for different biology | same |
| **C-6** | Archive enabled; a prediction that fails verification, so the live page halts | Open the app | The saved-investigations reader is **reachable**, because it is placed above the halt (`app/streamlit_app.py:233-275`) **[PC]**: asserts the live page did halt in the same test | The reader is unreachable exactly when it is needed (`architecture.md` §1.6) | `tests/test_investigation_app.py` |
| **C-7** | A synthetic fixture record, if one can be created at all | Reopen | Containment holds: a synthetic record cannot be presented as a research result, matching the existing `BIOCOPILOT_ALLOW_SYNTHETIC_PREDICTIONS` discipline | Synthetic material escapes into history | `tests/test_investigation_reopen.py` |
| **C-8** | One saved record | Reopen, then look at the live session | The archive does **not** become the session's current report, and the session's store is unchanged (`app/report_store.py:82-116`) | History and the live session merge | same |

## D. Permitted content, rights and both exports

| ID | Setup | Action | Assertions | Observable failure | File |
|---|---|---|---|---|---|
| **D-1** | Evidence with mixed rights: `permitted`, `unknown`, `conflicting`, `restricted` | Save | Text is retained **only** where the status permits; every other record keeps its citation, its **original ordinal** and an explicit omission note; `conflicting` is stored as `conflicting` and treated as `unknown` | A record's text is kept on an inferred permission | `tests/test_investigation_rights.py` |
| **D-2** | Any report | Save | **No** record carries an abstract, by default. **[PC]** the source report's abstracts were non-empty and the same detector finds them there | The default stops being omission | same |
| **D-3** | A saved record | Export JSON and Markdown | Both render from the snapshot only. Neither calls `views.export_json` or `render_markdown` on a reconstructed report (`app/views.py:322-329`, `src/pipelines/render.py:95-154`); omissions appear as omissions in both | An export re-widens what the snapshot narrowed (`architecture.md` §1.8) | `tests/test_investigation_export.py` |
| **D-4** | A report whose validation issues carry rejected model text in `detail` | Save, export both formats, read logs and any error | The issue **code**, location and action are present; the `detail` text is **absent** everywhere. **[PC]** asserts the detail was present in the source report and the same detector found it (`src/pipelines/validation.py:156-177`) | Unverified model text is retained and republished | `tests/test_investigation_rights.py` |
| **D-5** | A report with a generation error, were it eligible | Attempt | Refused (B-8); and if a future profile ever permits it, `generation.error` is still absent from the snapshot (`src/pipelines/render.py:142`) | Provider error text reaches disk | same |
| **D-6** | A record with `citation_provenance_only` | Reopen and export | Labelled as a reduced record wherever it appears; the generated narrative is absent; the label is not presented as a complete saved report (`architecture.md` §3.6) | A fallback is mistaken for the real thing | `tests/test_investigation_export.py` |
| **D-7** | Narrative fields containing a synthetic marker placed to mimic reproduced source text | Save | The review check for reproduced source text fires, or the field is withheld (`privacy-and-retention.md` §2.4) | Source text travels inside the narrative | `tests/test_investigation_rights.py` |
| **D-8** | A record whose source text was withheld | Reopen | Validation counts are described as **checks made at generation time**, with a plain statement that withheld sources **cannot be rechecked offline** | A reader believes verification was re-run | `tests/test_investigation_reopen.py` |

## E. Credential, path and structure exclusion

Every test in group E uses **synthetic markers only** — fabricated keys shaped like real
ones, never a real credential — following `tests/test_personal_key.py` and
`tests/test_provider_diagnostic_retention.py`.

| ID | Setup | Action | Assertions | Observable failure | File |
|---|---|---|---|---|---|
| **E-1** | A fabricated key marker in the environment, a second in a Streamlit secret, a third entered as a personal key | Save, then read the **database bytes** back | The marker appears in none of them; `key_source` is recorded, the value never. **[PC]** the marker is found in the process's own configuration by the same detector | A credential reaches the file | `tests/test_investigation_secrets.py` |
| **E-2** | Markers placed in free text, **nested settings values**, **dictionary keys**, source text, validation detail and diagnostic fields | Save | The allowlist refuses the record, or the projection drops every marked field; validation covers **every nested field including keys** (`generation.settings` and `provenance.file_sha256` are open mappings) | A marker rides in on a key rather than a value | same |
| **E-3** | A record offered with an unexpected extra field | Save | Refused **before any database operation**; the refusal message does **not** echo the offending value | Unknown fields are accepted, or the error leaks the thing it rejected | same |
| **E-4** | Any save | Inspect the row | No absolute path, no index path, no output directory, no `provenance.run_dir` (`privacy-and-retention.md` §2.2) | Filesystem layout is recorded | `tests/test_investigation_archive.py` |
| **E-5** | A save that fails for each failure mode in group F | Read logs, the exception text and the UI message | No marker, no path and no raw exception chain in any of them | The error path leaks what the success path protects | `tests/test_investigation_secrets.py` |
| **E-6** | A saved record | Export both formats and read logs | No marker in either export or in any log line. **[PC]** the marker was in the generating session | Exports leak what the database excludes | `tests/test_investigation_export.py` |

## F. Durability, corruption and recovery

| ID | Setup | Action | Assertions | Observable failure | File |
|---|---|---|---|---|---|
| **F-1** | One good record already saved | Interrupt a second save mid-transaction | The second rolls back entirely — no snapshot, no orphan children; the first is intact; **the visible session report is still on screen** | A crash costs the researcher the report they were reading | `tests/test_investigation_durability.py` |
| **F-2** | The database locked by another connection | Save | Reported plainly as a lock; no partial write; the session report survives; a retry after release succeeds | A lock looks like data loss | same |
| **F-3** | Writes fail with a full-disk error | Save | Reported; rolled back; earlier records readable | A full disk corrupts the archive | same |
| **F-4** | The database file made read-only | Save, then list | The save is refused with a permission message; **listing still works** | A permission problem makes existing records unreachable | same |
| **F-5** | A row whose `payload` is truncated, or whose `payload_sha256` does not match | List, then open | The row is **isolated** and reported; every other record stays listable and readable; the bad row is not partially interpreted | One bad row takes the archive down, or is read anyway | same |
| **F-6** | A row with an `envelope_version` the reader does not know | Open | **Refused**, not partially interpreted; the rest of the archive is usable (`docs/phase7b/phase7c-readiness.md`, "Report versioning") | A future record is guessed at | `tests/test_investigation_migration.py` |
| **F-7** | Any committed save | Inspect | The snapshot, its evidence rows and its warning rows committed together; a reader never observes a snapshot without children | Partial visibility | `tests/test_investigation_durability.py` |

## G. Deletion, versioning and migration

| ID | Setup | Action | Assertions | Observable failure | File |
|---|---|---|---|---|---|
| **G-1** | Three saved records | Delete one, restart | The other two survive, independently readable, with their children intact; no pointer names the deleted row | Deleting one damages another | `tests/test_investigation_delete.py` |
| **G-2** | Several records | Delete all, restart | Nothing listed; the database and its sidecars are gone; a later save recreates cleanly | "Delete all" leaves a shell behind | same |
| **G-3** | A record open in the reader | Delete it | The reader drops to the list with an explanation; no stale pointer; no crash | A dangling pointer | same |
| **G-4** | One saved record, one session report, one `data/index`, one downloaded export | Clear the session | **Only** the session clears: the saved record, the index and the download are untouched. And the reverse: deleting the record leaves the session report and the index untouched (`privacy-and-retention.md` §3) | Two retentions are conflated | `tests/test_investigation_delete.py` |
| **G-5** | A database at the previous `schema_version` | Open without migrating | Refused or read-only, never silently rewritten; the file is byte-identical afterwards | Opening migrates in place | `tests/test_investigation_migration.py` |
| **G-6** | The same database | Run the explicit migration, then fail it partway | Rolls back to the original; the original records are still readable; the version is unchanged | A failed migration destroys the archive | same |
| **G-7** | A migrated database | Open | Records readable; the three version numbers (`schema_version`, `envelope_version`, `report_schema_version`) are independent and consistent (`architecture.md` §3.5) | Versions move together and lose their meaning | same |
| **G-8** | Any archive | Read the disclosure | Journals, WAL, backups and independent downloads named; deletion limits stated; **no** secure-erasure or encryption claim present | The interface promises more than it delivers | `tests/test_investigation_app.py` |

## H. Compatibility with the existing architecture

| ID | Setup | Action | Assertions | Observable failure | File |
|---|---|---|---|---|---|
| **H-1** | The existing suite | Run it | All current tests pass unchanged; `tests/test_report_store.py` still proves the controller reaches only the eleven declared operations | The Protocol was widened for persistence (`architecture.md` §1.9) | existing files |
| **H-2** | Archive enabled | Generate | `request.settings["save"]` still controls **only** the literature index (`app/controller.py:1013-1018`); the five request fields are unchanged | The two savings merge | `tests/test_investigation_save_flow.py` |
| **H-3** | Archive enabled | Use the CLI and the download buttons | Unchanged output, paths and semantics | A new feature changes an old one | `tests/test_local_runtime.py` (extension) |
| **H-4** | Archive enabled, a saved record present | Exercise the shared cache | The record never enters `limits.ReportCache`, and no cache entry is ever written to the archive | Private history becomes shared, or vice versa | `tests/test_investigation_archive.py` |
| **H-5** | Archive enabled | Generate and save | Prediction verification, digest-bound pointers, synthetic containment, terms checks, cache eligibility, pauses, session limits, the generation slot and per-attempt accounting all behave as before | A safeguard regressed | `tests/test_investigation_app.py` |
| **H-6** | Frozen surfaces | Check | `research-report-v2`, the prompt template SHA-256, `CACHE_VERSION` 4, `released_v0_1_4`, the approved settings, k 4–20 default 12, the reference prediction identity and 12/12 GPU checksums are unchanged | Storage work touched the science | existing checks |

---

## Coverage against the requirements

| Requirement | Tests |
|---|---|
| R-1 explicit saving | A-1, A-5, A-6, B-1, B-8, B-9, H-2 |
| R-2 identity and idempotency | B-2 … B-7 |
| R-3 offline reopening and prediction identity | C-1 … C-8 |
| R-4 permitted content and rights | D-1 … D-8 |
| R-5 credential and path exclusion | E-1 … E-6 |
| R-6 durability and recovery | F-1 … F-7, A-7 |
| R-7 deletion | G-1 … G-4, G-8 |
| R-8 versioning and migration | F-6, G-5 … G-7 |
| R-9 compatibility | A-2 … A-4, H-1 … H-6 |

Fifty-nine tests. They name twelve proposed files — eleven new
`tests/test_investigation_*.py` modules plus an extension to the existing
`tests/test_local_runtime.py` — and reference three existing files whose current assertions
must keep passing. The heaviest groups are C, D and E, which is the right shape: reopening,
permitted content and exclusion are where this feature can do harm.

---

## Decision table

| Item | Status | Why |
|---|---|---|
| Two stores, one interface, archive outside the controller (`architecture.md` §3.1) | **proceed to 7C.2** | The Protocol is already proved sufficient by `tests/test_report_store.py` |
| Default-off policy gate, positive enablement (§3.2) | **proceed to 7C.2** | Follows the roadmap contract; forced by `is_hosted` being opt-in |
| Independent `generation_id` and `snapshot_id` (§3.3) | **proceed to 7C.2** | The collision in §1.3 is demonstrated, not hypothetical |
| Capture-at-generation for settings and the template digest (§3.4) | **proceed to 7C.2** | In-memory only; no schema change |
| Logical tables, three version numbers (§3.5) | **proceed to 7C.2** | Mechanics, independent of the rights question |
| Allowlisted projection, nested keys included (§3.5, §3.6) | **proceed to 7C.2** | A requirement, not a preference |
| Dropping `ValidationIssue.detail` (`privacy-and-retention.md` §2.5) | **proceed to 7C.2** | Evidence is in the code; no permission needed to withhold |
| Offline reader placed above live selection (§3.8) | **proceed to 7C.2** | The halt at `app/streamlit_app.py:275` is verified |
| Transactions, isolation, migration with rollback (§3.10) | **proceed to 7C.2** | Mechanics |
| Deletion, separated from session clear (§3.9) | **proceed to 7C.2** | Mechanics; resolve the `clear()` asymmetry here |
| **Retaining the generated narrative** | **requires the owner's confirmation** | Terms question, unresolved (`privacy-and-retention.md` §4) |
| **Retaining verified excerpts** | **requires the owner's confirmation** | Continuation of an existing position, but for a new artifact |
| **Any onward sharing of quoted material** | **requires the owner's confirmation** | Retention and redistribution are different acts |
| **Capturing a per-article licence at retrieval** | **requires the owner's confirmation** | Touches `europe_pmc.py` and `evidence.py`; decides whether `saved_report` can carry excerpts at all |
| **Re-reading the Europe PMC and Google terms** | **required before `saved_report` ships** | This phase made no network request; a development mirror is not a basis for clearance |
| Save preview, saved list, offline reader, scoped export, delete controls in Streamlit | **7C.3** | UI work, after the store exists |
| Updating the user-facing retention text (`privacy-and-retention.md` §7) | **7C.3** | Must land with the feature, not after |
| Multi-report threads, conversational memory, wider candidate pool | **out of scope** | Roadmap E3 and E4B |

**The gate that matters.** If the narrative and excerpt questions are answered "no", what
can be built is `citation_provenance_only` — and that does **not** satisfy the E2 goal of
reading an accurate record of the original work. In that case 7C.2 should ship the mechanics
with the reduced profile, say plainly that the full-report milestone is still open, and not
report E2 as complete.
