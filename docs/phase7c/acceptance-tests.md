# Phase 7C.1 — acceptance tests for opt-in local investigation storage

**No test here exists.** This specifies what Phase 7C.2 and 7C.3 would have to prove, so the
tests can be reviewed before the code is written. Written against
`4dc9db1c56a74eca2a8001513477cf5d9d22e737`. Companion documents: `architecture.md` and
`privacy-and-retention.md`. Every case below is **planned**, not executed; what this phase
actually ran is reported under "Checks executed in this phase".

Every test is **offline**: no provider, no Europe PMC request, no model download, no
accelerator, no generation budget. The repository already has the machinery —
`tests/netguard.py` blocks connections, `tests/conftest.py` supplies the offline fixtures,
the hashing embedder stands in for EmbeddingGemma, and `MockLLMProvider` and the committed
`tests/fixtures/gemini_errors/` envelopes stand in for Gemini. Nothing new is needed to run
them.

**Netguard allows loopback**, deliberately: Streamlit's own test harness builds an asyncio
socket pair through `127.0.0.1` (`tests/netguard.py:1-38`). So "zero sockets" is **not** a
provable assertion, and no test below claims it. The provable assertion is **zero
application network attempts and zero provider calls** — no non-loopback connection
attempted, no provider constructed, no provider method invoked — each with a positive
control showing the same detector fires when a call is deliberately made.

Revised 2026-12-29 after independent review. Original IDs are kept; affected cases are
extended in place and new IDs appended within their group.

## How to read an entry

Each has a stable **ID**, which should not be renumbered once written: setup, action,
assertions, the **observable failure** it would show if the behaviour regressed, the
proposed file, and the requirement it maps to.

**Requirement keys.** R-1 explicit saving · R-2 identity and idempotency · R-3 offline
reopening and prediction identity · R-4 permitted content and rights · R-5 credential and
path exclusion · R-6 durability and recovery · R-7 deletion · R-8 versioning and migration ·
R-9 compatibility with the existing architecture.

**A rule that applies to every absence assertion.** Phase 7B finding 15 is the precedent: a
detector that cannot fire proves nothing. Every test that asserts something is *absent* must
first assert, as a **positive control**, that the marker was present in the input and would
have been found by the same detector (`docs/phase7b/review-corrections.md`, finding 15).
Tests marked **[PC]** carry an explicit control.

**A second rule, added by the review.** Unchanged bytes and unchanged modification times
**also occur after a read**, so they cannot prove an archive was never opened. Tests that
assert "never opened" must instrument the filesystem and SQLite entry points — `sqlite3.connect`,
`open`, `os.stat`, `pathlib.Path.exists` against the archive path — count the calls, and show
the **same instrumentation registering calls on an authorized read**. Tests marked **[IC]**
(instrumented control) carry this.

---

## A. Access policy — the archive stays shut

| ID | Setup | Action | Assertions | Observable failure | File |
|---|---|---|---|---|---|
| **A-1** | No `BIOCOPILOT_ARCHIVE`; filesystem and SQLite entry points instrumented | Open the app, generate, read, press every control | **[IC]** Zero `sqlite3.connect`, `open`, `stat` or `exists` calls against the archive path; no directory, database, journal, WAL or temporary file created; the save control absent or disabled | A `.sqlite` or `-wal` file appears, or the path is touched, with the feature off | `tests/test_investigation_archive.py` |
| **A-2** | `BIOCOPILOT_HOSTED=1` **and** `BIOCOPILOT_ARCHIVE=1`, **and** a pre-existing database present | Attempt open, list, read, export, delete, migrate | **[IC]** All six refused; the conflict is reported and **never** resolved in favour of the archive; zero instrumented calls against the file | A hosted deployment reaches a researcher's saved records | same |
| **A-3** | A pre-existing database, under each denied mode in turn: hosted; **shared with enablement set**; single-user declaration absent; declaration malformed | Attempt every operation | **[IC]** Every mode refuses, naming which input failed; zero instrumented calls. Byte and mtime equality is asserted **in addition**, never instead | A mode change exposes records saved under another | same |
| **A-4** | Archive flag absent, `BIOCOPILOT_HOSTED` also absent (the default) | Attempt every operation | Refused. Asserts explicitly that `not is_hosted(...)` is **not** treated as permission (`app/hosting_mode.py:86-87`) | "Not hosted" silently means "private" | same |
| **A-5** | Archive enabled and declared, no database yet | Open the saved-investigations list | An empty list renders; **no database is created**; a later save creates it | Listing creates the file, so the feature is no longer default-off in effect | same |
| **A-6** | Archive enabled | Enable, generate, retry after a failure, serve a cache hit, cancel a save preview, rerun the same question | **Zero** rows after all of it | Any automatic path writes; saving stops being a decision (`architecture.md` §1.1) | `tests/test_investigation_save_flow.py` |
| **A-7** | Archive enabled, directory permissions prevent owner-only creation; separately, a path that exists but is a file, and one that is a world-readable directory | Open | Each refuses and explains; **no fallback to a weaker location**; an existing wrong-permission directory is a denial, not a repair | A weaker-permission file is created silently | `tests/test_investigation_archive.py` |
| **A-8** | Archive flag set to each of `maybe`, `0`, `""`, `" "`, and absent | Attempt every operation | **[IC]** Each **fails closed** — not enabled — with no instrumented call against the archive path. A **blank environment value with a positive fallback in secrets** is a separate row and also denies, because the archive keeps "explicitly empty" distinct rather than falling through (`architecture.md` §3.2). Contrasted in the same test with `is_hosted`, where a malformed value means "not hosted" (`app/hosting_mode.py:56`) | A typo or a blank enables persistence | same |
| **A-9** | **Both conflict directions**: hosted `0` in the environment with `1` in secrets, and hosted `1` in the environment with `0` in secrets; then the archive flag positive in one source and negative in the other, each way round | Resolve the policy | **Any positive hosted indication, from any source, denies.** A conflict on the archive flag is **unresolved** and denies before any archive filesystem access. **[PC]** the test asserts `hosting_mode.is_hosted` still returns false for env `0` / secrets `1` — the reproduced helper behaviour — and that the archive does **not** rely on it, proving the archive resolves its own configuration while existing hosting behaviour is untouched | A positive hosted indication is lost, or a conflicting opt-in is read as permission | same |
| **A-11** | A configured secrets file that **cannot be read**, versus **no secrets file at all** | Attempt every operation | **[IC]** The unreadable file is a configuration error and denies; the missing file is "not configured" and denies for want of an opt-in. The two are **distinguished**, which `hosting_mode.setting` cannot do — **[PC]** the test shows both return `None` through that helper and that the archive's own resolution tells them apart | An unreadable configuration looks like an absent one | same |
| **A-12** | Archive properly enabled and declared | Open and list | The **allowed control** for A-1 through A-11: the same filesystem and SQLite instrumentation **registers calls**, proving the detector works | Every denial test passes vacuously | same |
| **A-10** | A save preview computed and shown, then the policy changes (archive disabled, or hosted set) before confirmation | Confirm | Refused; no row; the pending `generation_id` is not spent | A policy change mid-flow still writes | `tests/test_investigation_save_flow.py` |

## B. Saving is deliberate, and identity is independent

| ID | Setup | Action | Assertions | Observable failure | File |
|---|---|---|---|---|---|
| **B-1** | Enabled; one completed report on screen | Open the save preview, cancel | Preview shows destination, display name, included fields, omissions with reasons, the policy version and deletion limits; cancelling creates **no file** and **no row** | A preview is a save | `tests/test_investigation_save_flow.py` |
| **B-2** | As B-1 | Confirm once | Exactly one `snapshot` row; its item, evidence and warning children all present in the **same** transaction; `generation_id` and `snapshot_id` both present and different | A snapshot exists without its children | same |
| **B-3** | As B-2 | Confirm the same `generation_id` again | Still exactly one row; the duplicate resolves on the `UNIQUE` constraint **inside** the transaction, not by a prior `SELECT` | A double click makes two records | same |
| **B-4** | Two saves of the same `generation_id` attempted concurrently in one process | Both confirm | One row; the loser is reported, not crashed; no partial child rows | A race produces a duplicate or a half-written record | same |
| **B-5** | Same question, settings and prediction; regenerate so both runs land in the **same wall-clock second** | Save both | Two rows with different `generation_id` and `snapshot_id`, both retained. **[PC]** asserts the request key and `created_at` are identical across the two (`app/view_models.py:375-387`, `src/pipelines/research_pipeline.py:388`) — the control that the collision is real | Two distinct runs collapse into one record | same |
| **B-6** | A save preview open; then in turn: the displayed result regenerated; the prediction switched; the session cleared; the **display name** changed; the **projected contents** changed; the **policy version** changed | Confirm the stale preview in each case | A changed name re-shows a recomputed preview. Every other case is refused with an explanation and writes no row; **never** silently redirected to the new result or contents (`architecture.md` §3.3) | A researcher saves a record of a report they never read | same |
| **B-7** | Two app sessions in one process, each with its own report | Save in both | Two distinct rows; neither session sees the other's pending `generation_id`; `st.session_state` isolation holds | Cross-session contamination | `tests/test_investigation_sessions.py` |
| **B-8** | Ineligible results, one per row: `REFUSED`; `FAILED`; `llm_error`; `invalid_output`; a built-in example; a synthetic fixture; a **shared-cache hit whose status is `complete`** | Attempt to save each | Each refused, with the reason. The cache-hit case proves that **`complete` alone is not eligibility** — origin, generation success and a verified selection are all required (`architecture.md` §1.1 and `architecture.md` §3.7) | An error report, a demo, or someone else's cached report is archived as the researcher's own research | `tests/test_investigation_save_flow.py` |
| **B-9** | A `complete` report whose coverage is `incomplete`, whose `evidence_sufficiency` is `limited`, and which carries both model-authored and automatic limitations | Save under **each** profile | Saved. `literature_coverage`, `incomplete_queries`, `evidence_sufficiency` and the **automatic** limitations survive in **both** profiles, as reviewed codes with fixed descriptions; model-authored limitations survive in `saved_report` only (`privacy-and-retention.md` §2.5) | A caveated report is archived as if it were clean, or the reduced record loses every caveat | same |
| **B-10** | A generation whose metadata was created, then the Streamlit script reruns several times without changing the result; then the result is replaced | Inspect the pending generation metadata | It survives the reruns, keyed to the result's identity rather than rebuilt from the widgets; it is **invalidated** on replacement, and the spent id is never reused | A rerun loses the save, or a stale id attaches to a new result | same |
| **B-11** | A record saved and then deleted; the old confirmation replayed. Separately: a confirmation that **failed and rolled back**, then retried | Confirm each | **[corrected]** A deleted row no longer enforces `UNIQUE`, so the refusal cannot come from the database. It comes from the **originating session**, which consumes its pending confirmation **when the transaction commits**: the `generation_id` is marked spent in `st.session_state` at commit, so a replay finds nothing pending and is refused without a lookup. On a **rollback** nothing is consumed, so a retry of the same pending confirmation is allowed and is the intended recovery path (`architecture.md` §3.3). A stale submission therefore cannot recreate a deleted row, and **no deleted report data is retained** to achieve it — the spent marker is an opaque id in memory, not a tombstone row and not a copy of the record | A deleted record silently reappears, or a rollback cannot be retried, or deletion leaves report data behind | same |

## C. Offline reopening and prediction identity

All of group C runs with `netguard` installed and **no** provider configured. Each asserts
**zero application network attempts and zero provider calls**, with **[PC]** controls, not
"zero sockets" (loopback is allowed, `tests/netguard.py:1-38`).

| ID | Setup | Action | Assertions | Observable failure | File |
|---|---|---|---|---|---|
| **C-1** | One saved record; a fresh process; no API key, no network, no index | Open the saved investigation | Renders the question, permitted content, item structure, evidence references, validation counts and original provenance. **[PC]** No non-loopback connection attempted, no provider constructed, no provider method called, no model load, no generation budget consumed, nothing added to the shared cache — each proved by a control that deliberately makes the call and sees the detector fire | Reopening needs the internet | `tests/test_investigation_reopen.py` |
| **C-2** | A record generated with `k=8, fetch=False`; the widgets **and the available prompt template** are then changed **after generation but before the save is confirmed**; repeated for **both** variants, `research-report-v2` and `research-report-v2-context` | Save, then reopen | Shows the **original** effective settings, including `fetch` and `save`, and the template digest of the variant actually used — `7eb77e88…` or `bd787b67…` respectively. The change between generation and save is what exposes capture at the wrong time; a change made only *after* saving could not. **[PC]** asserts the current widgets and template would yield different values | Provenance is read from the current widgets, or the template is reconstructed at save time (`architecture.md` §1.5, §3.4) | same |
| **C-3** | A record whose optional fields are absent (no `returned_model_version`, no `ranking_strategy`) | Reopen | Renders; missing values shown as recorded-unavailable with a reason, not blank and not invented | Absence is indistinguishable from a value | same |
| **C-4** | The artifact the record names has been deleted from the registry; separately, one present but **unreadable**, and one whose identity **cannot be verified** | Reopen | Readable **as history**, labelled "the prediction this was made for is no longer present". No substitution, **no default selected**, no regeneration, no provider, no download, no current-report pointer moved | A saved report appears under another prediction's banner | same |
| **C-4a** | The artifact present but unreadable, or its identity unverifiable | Reopen | Readable **as history**, labelled as unverifiable — distinct from "missing" and from "changed". The validated snapshot content stays readable; a prediction that cannot be checked never blocks the record it describes, and never causes a default to be selected | An unreadable artifact makes validated history unreachable | same |
| **C-5** | The artifact is re-registered under the **same id** with a different digest | Reopen | Readable as history, labelled "the prediction under this id has changed since this was saved"; the original digest displayed beside the current one | The record is shown as current for different biology | same |
| **C-6** | Archive enabled; a prediction that fails verification, so the live page halts | Open the app | The saved-investigations reader is **reachable**, because it sits above the halt (`app/streamlit_app.py:233-275`). **[PC]** asserts the live page did halt in the same test | The reader is unreachable exactly when it is needed (`architecture.md` §1.6) | `tests/test_investigation_app.py` |
| **C-7** | A synthetic fixture record, if one can be created at all | Reopen | Containment holds: a synthetic record cannot be presented as a research result, matching the existing synthetic-prediction discipline | Synthetic material escapes into history | `tests/test_investigation_reopen.py` |
| **C-8** | One saved record | Reopen, then look at the live session | The archive does **not** become the session's current report, and the session's store is unchanged (`app/report_store.py:82-116`) | History and the live session merge | same |
| **C-9** | The artifact present under `origin: reference` where the record says `artifact`, and the reverse | Reopen | Readable as history, labelled as a **different artifact bearing the same id**; origin is part of the identity check, not only the digest (`src/pipelines/prediction_selection.py:71`) | Two different artifacts with one id are treated as the same prediction | same |
| **C-10** | A record whose `envelope_version` is unknown; separately, one whose `policy_version` is **newer** than the reader knows | Open each | Both **refused**, not partially interpreted; the rest of the archive stays usable. A newer policy is refused because the reader cannot establish what the payload was allowed to contain | A future record is guessed at | `tests/test_investigation_migration.py` |

## D. Permitted content, rights and both exports

| ID | Setup | Action | Assertions | Observable failure | File |
|---|---|---|---|---|---|
| **D-1** | Evidence with mixed rights: `permitted`, `unknown`, `conflicting`, `restricted`, `unreviewed` | Save | Text retained **only** where the status permits; every other record keeps its citation, its **original ordinal** and an explicit omission note; `conflicting` is stored as `conflicting` and treated as withholding, **never** resolved toward the permissive | A record's text is kept on an inferred permission | `tests/test_investigation_rights.py` |
| **D-2** | Any report | Save | **No** record carries an abstract, by default. **[PC]** the source report's abstracts were non-empty and the same detector finds them there | The default stops being omission | same |
| **D-3** | A saved record | Export JSON and Markdown | Both render from the snapshot only. Neither calls `views.export_json` nor `render_markdown` on a reconstructed report (`app/views.py:322-329`, `src/pipelines/render.py:95-154`); omissions appear as omissions in both | An export re-widens what the snapshot narrowed (`architecture.md` §1.9) | `tests/test_investigation_export.py` |
| **D-4** | A report whose validation issues carry rejected model text in `detail`, **including an `excerpt_too_short` case whose quote exceeds 160 characters** | Save, export both formats, read logs and any error | The issue `source`, `code`, `location` and `action` are present; the `detail` text is **absent** everywhere, at any length. **[PC]** asserts the detail was present in the source report, unsliced, and the same detector found it there (`src/pipelines/validation.py:161`) | Unverified model text is retained and republished | `tests/test_investigation_rights.py` |
| **D-5** | A report with a generation error, were it eligible | Attempt | Refused (B-8); and if a future profile ever permits it, `generation.error` is still absent from the snapshot (`src/pipelines/render.py:142`) | Provider error text reaches disk | same |
| **D-6** | A record with `citation_provenance_only` | Reopen and export | Labelled as a reduced record wherever it appears; the generated narrative absent; **structure present** — positions, relationships, prediction links, evidence references, reviewed caveats; never presented as a complete saved report | A fallback is mistaken for the real thing | `tests/test_investigation_export.py` |
| **D-7** | Narrative fields containing a synthetic marker placed to mimic reproduced source text | Save | The review check for reproduced third-party text fires, or the field is withheld (`privacy-and-retention.md` §2.5). A warning alone does **not** satisfy this: the test asserts the text is absent, not that a notice was shown | Source text travels inside the narrative | `tests/test_investigation_rights.py` |
| **D-8** | A record whose source text was withheld | Reopen | Validation counts described as **checks made at generation time**, with a plain statement that withheld sources **cannot be rechecked offline**; and the `no_verified_excerpt` explanation does **not** claim the statement has no source anywhere | A reader believes verification was re-run, or that a dropped claim was disproved | `tests/test_investigation_reopen.py` |
| **D-9** | A **synthetic** record modelled on the fixture's structure — four published findings, relationships `supports, supports, contextual, contextual`, references `[E7], [E4,E10], [E3], [E12]` — with **every quotation withheld**; then a second copy in which **only** the E7 and E3 references are swapped between items 1 and 3 | Reopen and export both copies | Positions, relationship labels and related predictions are **held constant** across the two copies: only `evidence_refs` and the reverse links derived from them differ. The reader and **both** exports show that difference, even though the ordered publication list, the cited-id set and the relationship totals are identical (`architecture.md` §1.8). Uses synthetic data; the **built-in example stays ineligible for saving** | A rights-driven omission silently changes which source supported which claim | `tests/test_investigation_rights.py` |
| **D-10** | A record where one source is cited by two items, one evidence record is cited by none, coverage is incomplete and sufficiency is `limited` | Save and reopen, both profiles | Repeated references are preserved per item; `cited_by_items` makes the uncited record visibly uncited; coverage and sufficiency survive in both profiles | Structure is flattened into a bibliography | same |
| **D-13** | A synthetic record with **four published findings, three interpretations and two hypotheses** — nine items whose positions **overlap across kinds** (three at position 1, three at 2, two at 3, one at 4) — and one source cited from all three kinds | Save and reopen, both profiles, and export both formats | Nine distinct rows under `(snapshot_id, kind, position)`. **[PC]** asserts that `(snapshot_id, position)` alone would yield **four** keys for nine rows, the collision this key exists to prevent (`architecture.md` §3.5). `relationship` is present only on the published findings. `cited_by_items` names `(kind, position)` pairs and agrees with `evidence_refs` in both directions. The kind appears in the canonical order and in both exports | Two items of different kinds collide, or a reverse link is ambiguous | same |
| **D-14** | A report with a **dropped middle item**: three published findings of which the second is removed for want of a verified excerpt | Save and reopen, both profiles, and export both formats | Only the two survivors have rows, at positions 1 and 2. The drop survives as the `items_dropped` count, the `no_verified_excerpt` code, its **`validation_location`** `published_evidence[1]` labelled as a zero-based pre-filter coordinate, its action and a fixed explanation — with **no** relationship, predictions or evidence reference reconstructed. **[PC]** asserts that two runs differing only in the dropped item's relationship and cited source produce identical cleaned reports and summaries, so the links genuinely cannot be recovered. A **surviving** item whose quotation is withheld keeps all its structural links, proving the two cases are distinguished | A dropped item is invented back, or a withheld quotation is treated as a drop | same |
| **D-15** | An imported artifact whose manifest `scientific_limitations` contain a synthetic marker | Save under both profiles | `saved_report` may carry the text; `citation_provenance_only` carries **no raw manifest text** — only a reviewed code, or a fixed disclosure naming that a limitation exists and where to read it. **[PC]** the marker is present in the manifest and found there by the same detector. Where the caveat is **essential**, the reduced save is **declined** rather than reduced to a pointer (`architecture.md` §3.5) | Operator-written text is treated as code-authored and kept | same |
| **D-11** | A field whose decision is `retain: yes, display: yes, export_json: yes, export_md: yes, share: no` | Export, then inspect the export's notice | The field is present in the researcher's own export, the sharing restriction is recorded with its basis and policy version, and the notice is documented as **informational, not a control** once the file is downloaded (`privacy-and-retention.md` §2) | A per-action decision collapses into one permission, or a notice is treated as enforcement | `tests/test_investigation_export.py` |
| **D-12** | A record written under policy version 1; the current policy is version 2 and **stricter** for one field | Open and export | The stricter current policy applies: the field is withheld from display and both exports, with the omission shown, even though the payload holds it. Separately, a **more permissive** current policy does **not** re-license a field omitted at write time, nor one stored under an older basis (`architecture.md` §3.5) | An upgrade infers new permission | `tests/test_investigation_migration.py` |

## E. Credential, path and structure exclusion

Every test in group E uses **synthetic markers only** — fabricated keys shaped like real
ones, never a real credential — following `tests/test_personal_key.py` and
`tests/test_provider_diagnostic_retention.py`.

| ID | Setup | Action | Assertions | Observable failure | File |
|---|---|---|---|---|---|
| **E-1** | A fabricated key marker in the environment, a second in a Streamlit secret, a third entered as a personal key | Save, then read the **database bytes** back | The marker appears in none of them; `key_source` is recorded, the value never. **[PC]** the marker is found in the process's own configuration by the same detector. Asserts the exclusion holds even though the key legitimately reaches the Streamlit server and the request-scoped failure recorder (`app/content.py:120-126`, `app/controller.py:888-906`) | A credential reaches the file | `tests/test_investigation_secrets.py` |
| **E-2** | Markers placed in free text, **nested settings values**, **dictionary keys**, source text, validation detail, diagnostic fields, the user-chosen **display name**, a **warning `location`** string, an `omission_reason`, a `rights_basis` note and a **link field** | Save | The allowlist refuses the record, or the projection drops every marked field; validation covers **every nested field including keys** (`generation.settings` and `provenance.file_sha256` are open mappings). The scanning rule and its stated limits are `privacy-and-retention.md` §2.7 | A marker rides in on a key, a display name or a coordinate string | same |
| **E-3** | A record offered with an unexpected extra field | Save | Refused **before any database operation**; the refusal message does **not** echo the offending value | Unknown fields are accepted, or the error leaks the thing it rejected | same |
| **E-4** | Any save | Inspect the row | No absolute path, no index path, no output directory, no `provenance.run_dir` (`privacy-and-retention.md` §2.2) | Filesystem layout is recorded | `tests/test_investigation_archive.py` |
| **E-5** | A save that fails for each failure mode in group F | Read logs, the exception text and the UI message | No marker, no path and no raw exception chain in any of them | The error path leaks what the success path protects | `tests/test_investigation_secrets.py` |
| **E-6** | A saved record | Export both formats and read logs | No marker in either export or in any log line. **[PC]** the marker was in the generating session | Exports leak what the database excludes | `tests/test_investigation_export.py` |
| **E-7** | A high-entropy string that matches no known credential shape, typed into the question and the display name | Save | Documents the **limit**: the allowlist still governs what is stored, and the test asserts the field's permitted status rather than claiming the secret was detected. The documentation's detection-limit statement is asserted to be present | The project claims to catch arbitrary secrets | `tests/test_investigation_secrets.py` |
| **E-8** | A save preview containing a field that policy omits | Render the preview | The preview **displays** the omission and its reason and does not render the omitted value; patient data, credentials and confidential material are excluded from what is shown, not only from what is written | The preview shows what the record will not keep | `tests/test_investigation_app.py` |

## F. Durability, corruption and recovery

| ID | Setup | Action | Assertions | Observable failure | File |
|---|---|---|---|---|---|
| **F-1** | One good record already saved | Interrupt a second save mid-transaction | The second rolls back entirely — no snapshot, no orphan children; the first intact; **the visible session report still on screen**. Distinguished in the same file from **process termination**, where only committed records survive and the session report is gone with the process (`architecture.md` §3.10) | A recoverable failure costs the researcher the report they were reading | `tests/test_investigation_durability.py` |
| **F-2** | The database locked by a **second connection** | Save | Reported plainly as a lock; no partial write; the session report survives; a retry after release succeeds | A lock looks like data loss | same |
| **F-3** | Writes fail with a full-disk error | Save | Reported; rolled back; earlier records readable | A full disk corrupts the archive | same |
| **F-4** | The database file made read-only | Save, then list | The save is refused with a permission message; **listing still works** | A permission problem makes existing records unreachable | same |
| **F-5** | A row whose `payload` is truncated; a row whose `record_digest` does not match; and a row that **rehashes correctly but is invalid** — it references an `evidence_id` no child row defines | List, then open each | Every case is **isolated** and reported; other records stay listable and readable. Validation of structure, values, required children and references runs on **every** read **including the list preview**, so the correctly-rehashed invalid row is caught too (`architecture.md` §3.5) | A valid checksum is mistaken for a valid record | same |
| **F-6** | A single field corrupted **outside** the payload — the question, the prediction digest, a rights status, an item's `relationship`; and separately a **missing child row** and an **inconsistent reference** | Open each | Each is detected, because `record_digest` covers one canonical representation of the whole record, not the payload text alone (`architecture.md` §3.5). **[PC]** the first draft's payload-only digest is shown not to detect them | A changed question or rights decision passes the integrity check | same |
| **F-7** | Any committed save | Inspect | Snapshot, item, evidence and warning rows committed together; a reader never observes a snapshot without children | Partial visibility | same |
| **F-8** | Cascading deletes relied upon, with `PRAGMA foreign_keys` left at its default | Delete a parent | The test asserts the pragma is **enabled per connection** and fails if it is not; SQLite defaults it to off (<https://www.sqlite.org/foreignkeys.html>, confirmed `0` on SQLite 3.51.3 in this environment) | Parents are deleted and orphans remain | `tests/test_investigation_delete.py` |

## G. Deletion, versioning and migration

| ID | Setup | Action | Assertions | Observable failure | File |
|---|---|---|---|---|---|
| **G-1** | Three saved records | Delete one, restart | The other two survive, independently readable, children intact; no pointer names the deleted row; no orphan rows | Deleting one damages another | `tests/test_investigation_delete.py` |
| **G-2** | Several records | Delete all, restart | **All saved rows and their dependencies are removed in one transaction, and an empty private database remains in place.** Nothing is listed; a later save writes into the same database. The test asserts the file still exists and that **no sidecar was removed by hand** (`architecture.md` §3.11) | Files are unlinked under a live connection, risking committed data (<https://www.sqlite.org/wal.html>) | same |
| **G-3** | A record open in the reader | Delete it | The reader drops to the list with an explanation; no stale pointer; no stale cached view of the deleted record; no crash | A dangling pointer or a stale view | same |
| **G-4** | One saved record, one session report, one `data/index`, one downloaded export | Clear the session | **Only** the session clears: the saved record, the index and the download are untouched — and the session store's pinned `clear()` behaviour is unchanged (`tests/test_report_store.py:192-203`). The reverse also holds: deleting the record leaves the session report and the index untouched | Two retentions are conflated, or a storage change alters pinned session behaviour | same |
| **G-5** | A database at the previous `schema_version` | Open without migrating | Refused or read-only, never silently rewritten; the file byte-identical afterwards | Opening migrates in place | `tests/test_investigation_migration.py` |
| **G-6** | The same database | Run the explicit migration, then fail it partway | Rolls back to the original; the original records still readable; the version unchanged | A failed migration destroys the archive | same |
| **G-7** | A migrated database | Open | Records readable; the **four** version numbers — `schema_version`, `envelope_version`, `policy_version`, `report_schema_version` (a **string**) — are independent and consistent (`architecture.md` §3.5) | Versions move together and lose their meaning | same |
| **G-8** | Any archive | Read the disclosure | Journals, WAL, backups and independent downloads named; deletion limits stated; the archive described as **not a security boundary**; **no** secure-erasure, encryption or tamper-evidence claim present | The interface promises more than it delivers | `tests/test_investigation_app.py` |
| **G-9** | A retention-policy change from version 1 to 2 | Apply it | **No SQLite layout change is required**: `policy_version` is a column value, the table definitions are unchanged, and existing rows remain readable under D-12's rules | A policy change forces a schema migration | `tests/test_investigation_migration.py` |
| **G-10** | A deletion attempted with a second connection open, then rolled back, then restarted | Delete and inspect | The rollback leaves every record intact; after restart the surviving records are independently readable with no orphans and no stale views | A rollback leaves the archive inconsistent | `tests/test_investigation_delete.py` |

## H. Compatibility with the existing architecture

| ID | Setup | Action | Assertions | Observable failure | File |
|---|---|---|---|---|---|
| **H-1** | The existing suite | Run it | All current tests pass unchanged; `tests/test_report_store.py` still proves the controller reaches only the eleven declared operations | The Protocol was widened for persistence (`architecture.md` §1.10) | existing files |
| **H-2** | Archive enabled | Generate | `request.settings["save"]` still controls **only** the literature index (`app/controller.py:1013-1018`); the five `REQUEST_SETTINGS` fields are unchanged (`app/controller.py:100`) | The two savings merge | `tests/test_investigation_save_flow.py` |
| **H-3** | Archive enabled | Use the CLI and the download buttons | Unchanged output, paths and semantics | A new feature changes an old one | `tests/test_local_runtime.py` (extension) |
| **H-4** | Archive enabled, a saved record present | Exercise the shared cache | The record never enters `limits.ReportCache`, and no cache entry is ever written to the archive | Private history becomes shared, or vice versa | `tests/test_investigation_archive.py` |
| **H-5** | Archive enabled | Generate and save | Prediction verification, digest-bound pointers, synthetic containment, terms checks, cache eligibility, pauses, session limits, the generation slot and per-attempt accounting all behave as before | A safeguard regressed | `tests/test_investigation_app.py` |
| **H-6** | Frozen surfaces | Check | `research-report-v2`, the prompt template SHA-256, `CACHE_VERSION` 4, `released_v0_1_4`, the approved settings, k 4–20 default 12, the reference prediction identity and 12/12 GPU checksums unchanged | Storage work touched the science | existing checks |
| **H-7** | Archive enabled | Inspect `src/retrieval/europe_pmc.py` and `src/pipelines/evidence.py` | **Unchanged.** No licence parsing is added in 7C; rights stay `unreviewed` and the dependent text stays withheld (`architecture.md` §3.12) | A storage phase changes the retrieval pipeline | `tests/test_investigation_rights.py` |

---

## Coverage against the requirements

| Requirement | Tests |
|---|---|
| R-1 explicit saving | A-1, A-5, A-6, A-10, A-12, B-1, B-8, B-9, E-8, H-2 |
| R-2 identity and idempotency | B-2 … B-7, B-10, B-11 |
| R-3 offline reopening and prediction identity | C-1 … C-9, C-4a |
| R-4 permitted content and rights | D-1 … D-15, H-7 |
| R-5 credential and path exclusion | E-1 … E-8 |
| R-6 durability and recovery | A-7, F-1 … F-8 |
| R-7 deletion | G-1 … G-4, G-8, G-10 |
| R-8 versioning and migration | C-10, D-12, G-5 … G-7, G-9 |
| R-9 compatibility | A-2 … A-4, A-8, A-9, A-11, H-1 … H-7 |

**Eighty-two planned tests**, every one mapped, and all 59 IDs from the first draft still
present and unrenumbered. They name **twelve proposed files** —
eleven new `tests/test_investigation_*.py` modules plus an extension to the existing
`tests/test_local_runtime.py` — and reference three existing files
(`tests/test_report_store.py`, `tests/test_personal_key.py`,
`tests/test_provider_diagnostic_retention.py`) whose current assertions must keep passing.
The heaviest groups are D (15), A (12), B and C (11 each) and F and G (18 together):
permitted content, access policy, identity and durability are where this feature can do harm.

---

## Checks executed in this phase

Planned tests above are **not** executed. What Phase 7C.1 actually ran, in the prepared
environment with no dependency installation, is reported in the pull request and summarized
here: the existing offline pytest suite, `ruff check`, `ruff format --check`,
`scripts/verify_offline.py`, `scripts/phase6c_examples.py --check` and `git diff --check`.
No product or test code changed in this phase, so the suite result is expected to be
identical to the baseline; any difference would itself be a finding.

---

## Decision table

| Item | Status | Why |
|---|---|---|
| Two stores, one interface, archive outside the controller (`architecture.md` §3.1) | **proceed to 7C.2** | The Protocol is already proved sufficient by `tests/test_report_store.py` |
| The four-input access policy, failing closed, gated at every entry point (`architecture.md` §3.2) | **proceed to 7C.2** | Mechanics; the inputs the app cannot verify are documented as the operator's |
| Independent `generation_id` and `snapshot_id`, with a bound confirmation (`architecture.md` §3.3) | **proceed to 7C.2** | The collision in `architecture.md` §1.3 is demonstrated, not hypothetical |
| Capture-at-generation for `fetch`, `save` and the template digest (`architecture.md` §3.4) | **proceed to 7C.2** | In-memory only; no schema change, five request fields preserved |
| Five tables, four independent versions, `snapshot_item` (`architecture.md` §3.5) | **proceed to 7C.2** | Mechanics, independent of the rights question |
| Canonical whole-record digest plus revalidation on every read (`architecture.md` §3.5) | **proceed to 7C.2** | Corrects a real gap; no permission needed |
| Per-field, per-action decisions (`architecture.md` §3.6) | **proceed to 7C.2** | The *mechanism* proceeds; the *values* for narrative and excerpts do not |
| Allowlisted projection, nested keys included, detection limits stated (`architecture.md` §3.6) | **proceed to 7C.2** | A requirement, not a preference |
| Dropping `ValidationIssue.detail` (`privacy-and-retention.md` §2.6) | **proceed to 7C.2** | Evidence is in the code; no permission needed to withhold |
| Offline reader above live selection, origin in the identity check (`architecture.md` §3.9) | **proceed to 7C.2** | The halt at `app/streamlit_app.py:275` is verified |
| Transactions, isolation, per-connection foreign keys, migration with rollback (`architecture.md` §3.10) | **proceed to 7C.2** | Mechanics |
| Row-based deletion leaving an empty database (`architecture.md` §3.11) | **proceed to 7C.2** | Mechanics, on SQLite's WAL semantics |
| **Retaining the generated narrative** | **requires the owner's confirmation** | Hold retention and sharing pending a documented basis for each (`privacy-and-retention.md` §4) |
| **Retaining verified excerpts** | **requires the owner's confirmation** | Continuation of an existing position, but for a new artifact |
| **Any onward sharing of quoted material** | **requires the owner's confirmation** | Default to omission; retention and redistribution are different acts |
| **Capturing licence evidence at retrieval** | **a separate scoped review, later** | Would touch `europe_pmc.py` and `evidence.py`; decides whether `saved_report` can carry excerpts at all. No retrieval or schema change in 7C |
| **Re-reading the Europe PMC copyright page** | **still open** | Unavailable to both reviews; a development mirror is not a basis for clearance |
| **Physical removal of the database file** | **requires the owner's confirmation** | Needs its own design for exclusive access, clean closure and recovery (`architecture.md` §3.11) |
| Save preview, saved list, offline reader, scoped export, delete controls in Streamlit | **7C.3** | UI work, after the store exists |
| Updating the user-facing retention text (`privacy-and-retention.md` §7) | **7C.3** | Must land with the feature, not after |
| Changing the session store's `clear()` | **out of scope — a separate review** | Pinned behaviour (`tests/test_report_store.py:192-203`); not a storage-design decision |
| Multi-report threads, conversational memory, wider candidate pool | **out of scope** | Roadmap E3 and E4B |

**The gate that matters.** If the narrative and excerpt questions are answered "no", what can
be built is `citation_provenance_only` — identifiers, citations, structure, provenance and
reviewed caveats. That does **not** satisfy the E2 goal of reading an accurate record of the
original work. In that case 7C.2 should ship the mechanics with the reduced profile, say
plainly that the full-report milestone is still open, and not report E2 as complete.
