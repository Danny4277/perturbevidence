# Phase 7C.1 — architecture for opt-in local investigation storage

**Nothing here is implemented.** This is a design review for roadmap item E2
(`docs/phase7a/development-roadmap.md`), written against
`4dc9db1c56a74eca2a8001513477cf5d9d22e737`. It adds no product behaviour, no database, no
migration and no executable test. Phase 7C.2 and 7C.3 are not authorized by it.

It answers one question: **can a researcher deliberately save one report on a trusted
personal computer, restart the app with no network, and read an accurate record of the
original work?** The sections below separate *what the repository does today* — verified by
reading it, with the lines cited — from *what is proposed*.

Companion documents: `privacy-and-retention.md` (what may be kept, and on what authority)
and `acceptance-tests.md` (what would have to be proved).

---

## 1. What the repository does today

Verified against this baseline. Each claim was checked by reading the code, not inferred
from a previous document.

### 1.1 The session store is written automatically, on two paths

`app/controller.py` writes to `ReportStore` without being asked:

- **On a shared-cache hit**, `_serve_identity` saves the cached report and points the
  display at it (`app/controller.py:469-476`).
- **After a pipeline run**, `run` saves the report, its digest and any failure record, then
  sets the display pointer (`app/controller.py:800-807`).

One precision the brief overstates. `run` returns early when `outcome.kind == FAILED`
(`app/controller.py:792`), and a `FAILED` outcome carries **no report** — it is a resource
failure, a refused request or an unexpected pipeline exception
(`app/controller.py:916, 932, 964`). What *is* saved automatically is a report whose
`generation.error` is set, i.e. status `llm_error`: a report object exists, so it is stored.
So the accurate statement is **"including reports that carry a generation error"**, not
"including failed generations". The distinction matters because 7C's eligibility rule has to
be written against report status, which exists, rather than against outcome kind, which the
store never sees.

### 1.2 The `save` setting is about the literature index, not about reports

`request.settings["save"]` controls whether newly retrieved papers are written into the
on-disk literature index, and without it the pipeline works on a deep copy so the cached
index is untouched (`app/controller.py:1013-1018`). It has nothing to do with keeping a
report. `docs/phase7b/phase7c-readiness.md` already warns against conflating the two; this
design keeps them in separate operations, with separate permission checks and separate
export paths, and proposes no change to the five request fields
(`controller.REQUEST_SETTINGS`), the CLI, or browser downloads.

### 1.3 A request key is not a generation identity

`view_models.request_key(question, settings, prediction)` hashes the normalized question,
the settings and the prediction's `cache_digest()` (`app/view_models.py:375-387`). It
identifies *a request*, deliberately, so the same request is not sent twice. Two
consequences for storage:

- Regenerating the same question under the same settings and prediction **replaces** the
  session slot. The key cannot distinguish two runs.
- `report.created_at` is written with `timespec="seconds"`
  (`src/pipelines/research_pipeline.py:388`), so two runs inside the same second share a
  timestamp as well.

A store keyed on the request key therefore cannot tell one generation from the next. This
is the single most important structural finding of this review.

### 1.4 The report does not record every effective request setting

`GenerationRecord.settings` (`src/pipelines/schemas.py:231`) is populated at
`src/pipelines/research_pipeline.py:415-424` with `temperature`, `max_output_tokens`,
`response_mime_type`, `k`, `max_abstract_chars` and, when set, `key_source`. Confirmed
against the committed example, whose settings keys are exactly
`k, max_abstract_chars, max_output_tokens, response_mime_type, temperature`.

So of the five request fields, `k` and `key_source` are recorded, `model` appears only as
`generation.requested_model`, and **`fetch` and `save` are not recorded at all**. A reader
cannot reconstruct them from the report.

### 1.5 Two prompt digests already exist, and neither is the other

The brief recommends separating template and rendered-prompt digests. **The repository
already does.** `generation.prompt_sha256` is the digest of the rendered system-plus-prompt
text for this specific report (`src/pipelines/research_pipeline.py:443`), while
`prompt_template_sha256()` digests the template itself
(`src/pipelines/research_pipeline.py:129`). They answer different questions and both are
needed.

The gap is narrower than stated: **the template digest is not recorded in the report.** A
grep for `prompt_template_sha256` finds it only in the pipeline's variant registry
(`src/pipelines/research_pipeline.py:151, 165, 182`) and never in a report field; the
committed example contains no template digest. A snapshot must capture it at save time from
the variant named by `generation.prompt_version`, not recompute it later from whatever the
code then contains.

### 1.6 The live page halts before anything below it runs

When `select_prediction` raises, `app/streamlit_app.py:233-275` records the error, clears
the display pointer, shows a recovery selector and calls `st.stop()`. Its own comment is
explicit: "Nothing below this point may run: no report, no tabs, no downloads, no
generation."

A saved-investigation reader placed below that point would be unreachable in exactly the
situation it is most needed — the prediction that a saved report was made for has been
deleted or re-registered. The reader must therefore be reachable **before** live selection
can halt the page.

### 1.7 Rights metadata is not merely unrecorded; it is never read

`europe_pmc.parse_result` reads `isOpenAccess` into `Paper.is_open_access`
(`src/retrieval/europe_pmc.py:85`). Evidence selection builds `RetrievedEvidence` from a
`Paper` and **drops that flag**: the record keeps identifiers, citation metadata, scores and
the abstract, and nothing about rights or access (`src/pipelines/evidence.py:357-371`).
Confirmed on the committed example: of the 12 publication records, none carries a licence,
rights or open-access field of any kind.

Two further facts bear on the design:

- No per-article **licence** is parsed anywhere in the repository. A grep for `licen` across
  `src/` and `app/` finds nothing. `docs/licensing.md:179-182` notes that "Europe PMC
  reports a licence per article" as an *unimplemented* option for the owner.
- `RetrievalResult.papers` keeps whole `Paper` objects keyed by evidence id
  (`src/pipelines/evidence.py:375-377`), so `is_open_access` does exist in process during a
  run — but it is not carried into `ResearchReport`. **A save path that starts from a
  finished report cannot recover it.** Either 7C.2 captures it where it still exists, or
  every saved record states rights as unknown.

### 1.8 Both export paths carry more than a snapshot should

- `views.export_json` dumps the whole report verbatim (`app/views.py:322-329`).
- `render_markdown` emits each verified excerpt as a block quote
  (`src/pipelines/render.py:101`), every validation issue's **`detail`**
  (`src/pipelines/render.py:129`), the generation **error**
  (`src/pipelines/render.py:142`) and retrieval errors (`src/pipelines/render.py:148`).

And `ValidationIssue.detail` is free text that can hold rejected model output verbatim, up
to 160 characters: `ex.quote[:160]` for `excerpt_too_short`, `f"{ex.evidence_id}:
{ex.quote[:160]}"` for `excerpt_not_in_source`, and the de-referenced statement for
`no_verified_excerpt` (`src/pipelines/validation.py:156-177`). Text rejected *because it
was not found in any source* is, by construction, text the model produced without a source.
A saved export must render from the permitted snapshot only — never by calling these two
functions on a reconstructed report.

### 1.9 The store boundary is already sufficient

`ReportStore` is a Protocol of eleven operations with `SessionReportStore` as its only
implementation (`app/report_store.py:82-116`). `tests/test_report_store.py` drives the real
controller through `DictReportStore`, which implements the Protocol and obtains nothing by
delegation, and asserts the controller reaches only declared methods. **A second
implementation needs no controller change and no interface change** beyond the opt-in
control. That is the one piece of good news in this review, and it is load-bearing for
everything below.

### 1.10 The absence of the hosted flag proves nothing

`hosting_mode.is_hosted` is opt-in: `BIOCOPILOT_HOSTED=1` turns hosting on
(`app/hosting_mode.py:86-87`). A missing flag therefore means "not known to be hosted", not
"a private single-user machine". The archive must require its own positive enablement and
must never infer permission from `not is_hosted(...)`, a `localhost` address, or the key
source.

---

## 2. Scope, and what was considered instead

**In scope for the E2 design.** One report, chosen by the reader after they have read it,
saved to a private per-user SQLite database, reopenable offline after a restart, exportable
within the permitted contents, and deletable.

**Explicitly out.** Multi-report threads, conversational memory, search expansion over a
wider candidate pool (roadmap E4B), any change to the literature index, the CLI, browser
downloads, the shared cache, prediction verification or the scientific safeguards.

Alternatives considered and rejected:

| Alternative | Why not |
|---|---|
| Make `SessionReportStore` write through to SQLite | Every automatic `save` in §1.1 becomes a disk write, including cache hits and reports carrying a generation error. Saving stops being a decision. |
| Reuse the `save` request setting | It means "write papers to the literature index" (§1.2). Overloading it would silently change an existing control and conflate two retentions with different rights questions. |
| Write a JSON file per report instead of SQLite | Simpler, but the roadmap contract asks for transactional writes, versioning and migration with rollback. A directory of files makes "delete all" and "no partial record" harder to prove, not easier. |
| Key the archive on the request key | Cannot distinguish two generations (§1.3). |
| Store the report object and project on read | A wrong projection then leaks on every read. Project once, on write, and store only what is permitted. |

---

## 3. Proposed design

### 3.1 Two stores, one interface, no shared state

```
app/controller.py ── ReportStore (Protocol, 11 ops) ── SessionReportStore   (memory, automatic)
                                                    └─ (unchanged)
app/streamlit_app.py ─ explicit save ─ InvestigationArchive (SQLite, deliberate, opt-in)
```

`SessionReportStore` stays exactly as it is and remains the only store the controller
touches. The archive is **not** a `ReportStore` implementation and is never handed to the
controller: it has a different lifetime, a different permission model and a different unit
(a snapshot, not a session slot). Nothing automatic writes to it, because nothing automatic
can reach it.

The archive never feeds, and is never fed by, `limits.ReportCache`. A saved record must not
enter the shared cache, and a shared-cache record must not be written to disk as if it were
someone's saved investigation (`docs/phase7b/phase7c-readiness.md`, "Privacy").

### 3.2 Enablement, and what it is not

Proposed: `BIOCOPILOT_ARCHIVE=1` plus an explicit directory, following the existing
`BIOCOPILOT_*` convention (`app/hosting_mode.py:38-48`) and keeping the legacy prefix.

Denied, before any file or directory is opened, listed or created:

- hosted mode (`is_hosted(...)` true);
- the flag absent (the default; §1.10);
- any mode the policy cannot positively establish as single-user and local.

An enabled installation with no archive yet shows an empty list and **creates no database**.
Enablement alone is not a save. The documentation must state plainly that a loopback-only
launch (`server.address=127.0.0.1`) limits network reach but says nothing about other users
or processes on a shared or proxied machine, and that this control cannot be verified by the
application.

### 3.3 Generation identity, separate from snapshot identity

Two opaque identifiers, which is the heart of the design:

| Identifier | Where it lives | Assigned | Purpose |
|---|---|---|---|
| `generation_id` | memory, beside the session report | once, when a pipeline run produces a report | distinguishes one run from the next |
| `snapshot_id` | the database row | once, when a save commits | names the saved record |

`generation_id` is drawn from a cryptographically random source, never derived from the
question, settings, digest or timestamp. Two runs with byte-identical output in the same
second get different ids (§1.3). It is bound to the displayed result before the save
control is offered.

- **Idempotent confirmation.** Confirming the same `generation_id` twice is one row.
  Duplicates resolve against a `UNIQUE` constraint on `generation_id` *inside* the
  transaction, not by a prior `SELECT`.
- **Stale confirmation refused.** If the displayed result changed between preview and
  confirm — a regeneration, a prediction switch, a cleared session — the pending
  `generation_id` no longer matches and the save is refused with an explanation. It is not
  silently redirected to the new result.
- **No update path.** A newer generation never overwrites an older row. Snapshots are
  immutable once committed.

### 3.4 Capture at generation time, not at save time

Anything that the widgets can change, or that the code can change under the record, must be
captured when the report is produced and carried with the in-memory generation record:

- the four effective request settings the report does not hold (§1.4), especially `fetch`
  and `save`;
- the prompt **template** digest for the variant actually used (§1.5);
- the prediction's id, origin, synthetic status and `cache_digest()`;
- whatever rights metadata is available where it still exists (§1.7), or an explicit
  `unknown`.

Provenance is never reconstructed from the current controls. Where a value is genuinely
unavailable it is recorded as unavailable, with a reason, rather than omitted or guessed.

One caution the brief does not raise: `report.provenance` already contains
`run_dir` (`"benchmarks/gpu_reference/greedy"` in the committed example) and
`source_commit`. These are repository-relative, not user paths, but the projection must
decide about them field by field rather than copy `provenance` wholesale.

### 3.5 Logical tables

Field-level, no executable SQL (7C.2's job). Four tables.

**`archive_meta`** — one row per database.

| Column | Type | Notes |
|---|---|---|
| `schema_version` | integer | the SQLite layout itself |
| `created_at_utc` | text | ISO-8601 UTC |
| `app_version` | text | the writing application |

**`snapshot`** — one immutable row per saved generation.

| Column | Type | Notes |
|---|---|---|
| `snapshot_id` | text, PK | opaque, random |
| `generation_id` | text, **UNIQUE** | the idempotency key (§3.3) |
| `envelope_version` | integer | the snapshot envelope, versioned **separately** from the SQLite layout and from `ResearchReport.schema_version` |
| `report_schema_version` | text | copied from the source report |
| `display_name` | text | user-visible, user-editable at save time |
| `generated_at_utc` | text | from the report |
| `saved_at_utc` | text | when the row committed |
| `question` | text | the original question |
| `prediction_id` | text | as selected |
| `prediction_origin` | text | `reference` or `imported` |
| `prediction_synthetic` | integer | 0/1; synthetic is ineligible in v1 |
| `prediction_digest` | text | `cache_digest()`, verified on the generating run |
| `content_profile` | text | which projection produced the payload (§3.6) |
| `payload` | text | the validated, allowlisted JSON projection |
| `payload_sha256` | text | integrity only |

Three version numbers, deliberately. The envelope can change without the report schema
changing, and the table layout can change without either — `docs/phase7b/phase7c-readiness.md`,
"Report versioning", makes this requirement; this design makes it three columns.

**`snapshot_evidence`** — one row per publication record, child of `snapshot`.

| Column | Type | Notes |
|---|---|---|
| `snapshot_id` | text, FK | cascade on delete |
| `ordinal` | integer | the **original** rank, preserved |
| `evidence_id` | text | `E1`…`En`, as generated |
| `source_key` | text | e.g. `MED:42691027` (`europe_pmc.Paper.key`) |
| `citation` | text | allowlisted bibliographic fields |
| `identifiers` | text | pmid, pmcid, doi, url |
| `best_score`, `scores` | real, text | retrieval scores |
| `rights_status` | text | `permitted` / `unknown` / `conflicting` / `restricted` |
| `rights_basis` | text | what the status rests on, including "not recorded upstream" |
| `attribution` | text | required attribution, where known |
| `permitted_fields` | text | which text fields this row may carry |
| `omissions` | text | what was withheld, and why |

Primary key `(snapshot_id, evidence_id)`. Citation relationships are preserved **even when
text is omitted**: a record whose abstract and excerpts are withheld still appears, in its
original position, with its identifiers and an explicit omission note.

**`snapshot_warning`** — structured validation outcomes.

| Column | Type | Notes |
|---|---|---|
| `snapshot_id` | text, FK | cascade |
| `code` | text | from `ValidationIssue.kind` |
| `location` | text | from `ValidationIssue.location` |
| `action` | text | from `ValidationIssue.action` |
| `explanation` | text | a **fixed** description per code |

`ValidationIssue.detail` is **not** stored (§1.8). The code, location and action are
structured and safe; the detail is unverified model text. The explanation comes from a table
of fixed strings keyed by code, so a reader learns why a warning matters without the raw
text being retained.

### 3.6 Content profiles, and the naming rule

Two profiles, named so a reader cannot mistake one for the other:

- **`saved_report`** — contains the substantive answer: summary, interpretations,
  hypotheses, limitations, the verified excerpts and the evidence records.
- **`citation_provenance_only`** — a **reduced fallback** that cannot reproduce the answer:
  identifiers, citations, settings, provenance and validation counts, with the generated
  narrative and quoted text withheld.

The rule the brief asks for, kept: if only the fallback can be produced for a given report,
the application **says so before saving**, the record is labelled `citation_provenance_only`
everywhere it appears, and the full-report milestone stays open. The fallback does not
satisfy the E2 goal and this design does not let it be mistaken for success.
`privacy-and-retention.md` decides, field by field, which profile each field may appear in.

### 3.7 Eligibility

Eligible, for the first version: a completed local result generated against a verified
selection, including one made with a locally entered personal key when the same enablement
safeguards hold.

Ineligible: results carrying a generation error, `invalid_output`, any result with no
generated answer, built-in demonstration examples, synthetic fixtures outside tests, and
anything served from the shared cache. Test data stays available for offline development,
inside tests.

Incomplete coverage and weak-evidence warnings are **preserved, not filtered**. Status
`complete` does not mean the evidence was strong: `literature_coverage`
(`src/pipelines/schemas.py:200`), `incomplete_queries`, `evidence_sufficiency` and the
automatic limitations are all carried into the snapshot. The project's restriction to
public, non-clinical research continues to apply.

### 3.8 Offline historical reading

A separate reader, reachable **before** live prediction selection can halt the page (§1.6).
Opening a saved investigation:

1. reads the row and refuses an `envelope_version` it does not understand, rather than
   interpreting it partially;
2. verifies the payload against `payload_sha256` and against the same allowlist used on
   write;
3. re-verifies the prediction **locally**, by the original `prediction_id`, origin and
   digest — no registry fetch, no provider, no network;
4. renders from the snapshot only.

Three outcomes, all of which keep the record readable as history:

| Outcome | Shown |
|---|---|
| artifact present, digest matches | the saved investigation, with its original provenance |
| artifact missing | readable as history, labelled "the prediction this was made for is no longer present" |
| artifact present, digest differs | readable as history, labelled "the prediction under this id has changed since this was saved" |

In no case is another prediction substituted, a report regenerated, a provider constructed,
a download started, the current-report pointer moved, or anything inserted into the shared
cache. This mirrors the live page's existing refusal to substitute
(`app/streamlit_app.py:236-241`) and the digest rule in
`docs/phase7b/phase7c-readiness.md`, "Prediction identity".

### 3.9 Export and deletion

Export renders **only** from the permitted snapshot, in both formats, through new
projection-aware writers — never by calling `views.export_json` or `render_markdown` on a
reconstructed report (§1.8). Omissions appear as omissions in both formats.

Deletion: one record, or all records, removing the snapshot row, its evidence rows, its
warning rows and any pointer to it. Clearing the session and deleting saved work are
**separate actions with separate confirmations**; neither implies the other. The literature
index, files the researcher downloaded, and any backup of the database are outside what
deletion can reach, and the disclosure says so.

Phase 7C should also resolve, rather than inherit, the asymmetry
`docs/phase7b/phase7c-readiness.md` records under "Deletion": `SessionReportStore.clear()`
leaves failure records behind. A file format should not carry that forward.

### 3.10 Durability

A private per-user directory outside the repository, created with owner-only permissions,
with per-platform destinations stated in the documentation
(`privacy-and-retention.md`). One transaction per save covering the snapshot row, its
evidence rows and its warning rows together — a reader must never find a snapshot whose
children are missing. On interruption, lock contention, permission failure or a full disk:
the transaction rolls back, earlier saves survive, **the visible session report is not
lost**, and the failure is reported plainly. A corrupt or unreadable row is isolated and
reported; the rest of the archive stays usable. An unsupported version is refused, never
guessed at. Migration is an explicit, reviewable step with rollback, never something that
happens on first launch.

`payload_sha256` detects corruption. It is **not** a signature: it cannot establish
authorship and cannot prevent a deliberate edit by someone with write access to the file.
The documentation must not imply otherwise.

### 3.11 Where future changes would land

| Module | Change | Risk |
|---|---|---|
| `app/report_store.py` | none — the Protocol stays as it is (§1.9) | none |
| `app/controller.py` | none for saving. Possibly one line to attach a `generation_id` to a result | low; covered by the existing contract tests |
| new `app/investigation_archive.py` | the store, policy gate, projection and verification | the bulk of 7C.2 |
| new `app/investigation_export.py` | projection-aware JSON and Markdown writers | medium: must not reuse `render_markdown` |
| `app/streamlit_app.py` | save preview, saved list, offline reader, export and delete controls, placed above live selection | medium; 7C.3 |
| `app/views.py` | new presentation only; existing exporters unchanged | low |
| `src/retrieval/europe_pmc.py` | **possibly** parse a per-article licence (§1.7) | needs its own decision; see the open questions |
| `src/pipelines/evidence.py` | **possibly** carry `is_open_access` into the evidence record | changes a frozen pipeline surface; needs explicit approval |

The last two are flagged, not recommended. They touch the scientific pipeline and the report
schema, and `privacy-and-retention.md` sets out the alternative: record rights as `unknown`
and withhold the text that depends on them.

---

## 4. One synthetic field-level example

Fabricated. Not a real report, not a clearance decision, and the rights values are
illustrative only.

```
archive_meta
  schema_version 1 | created_at_utc 2027-01-05T09:14:02Z | app_version 0.1.4

snapshot
  snapshot_id            01J9ZQ4K7M3N8P2R5T6V7W8X9Y
  generation_id          01J9ZQ3H5F2D8S4A6K9M1N3P5Q
  envelope_version       1
  report_schema_version  1
  display_name           "MYC knockdown — erythroid markers"
  generated_at_utc       2027-01-05T09:12:44Z
  saved_at_utc           2027-01-05T09:14:02Z
  question               "Does MYC knockdown in K562 shift erythroid differentiation?"
  prediction_id          reference-myc-k562-greedy
  prediction_origin      reference
  prediction_synthetic   0
  prediction_digest      086be9eadd972f8e2e77c961a92e2903
  content_profile        saved_report
  payload_sha256         3f1c…  (over the payload text only)
  payload                { settings_effective: {k: 12, fetch: true, save: false,
                             model: "gemini-3.8-flash", key_source: "local_environment"},
                           prompt: {version: "research-report-v2",
                                    template_sha256: "7eb77e88…",
                                    rendered_sha256: "c9dfb213…"},
                           model: {requested: "gemini-3.8-flash",
                                   returned: "gemini-3.8-flash-002"},
                           ranking_strategy: "released_v0_1_4",
                           literature_coverage: "complete",
                           evidence_sufficiency: "adequate",
                           summary: "…", interpretations: [...], hypotheses: [...],
                           limitations: [...], automatic_limitations: [...],
                           validation_counts: {items_checked: 9, items_dropped: 0,
                                               excerpts_checked: 5, excerpts_verified: 5},
                           unavailable: {"provenance.run_dir": "excluded by policy"} }

snapshot_evidence  (2 of 12 shown; all 12 rows present, in original order)
  ordinal 1 | evidence_id E1 | source_key MED:42691027
            | citation {title, authors, journal, year} | identifiers {pmid, doi, url}
            | best_score 0.8412 | rights_status permitted
            | rights_basis "article licence recorded at retrieval: CC BY 4.0"
            | attribution "…" | permitted_fields "title,citation,excerpt"
            | omissions "abstract withheld by default"
  ordinal 4 | evidence_id E4 | source_key MED:41550318
            | citation {…} | identifiers {…} | best_score 0.7730
            | rights_status unknown
            | rights_basis "no licence recorded upstream; open-access flag not retained"
            | permitted_fields "title,citation" | omissions "abstract and excerpt withheld"

snapshot_warning
  code no_verified_excerpt | location published_evidence[2] | action dropped_item
    | explanation "A statement was removed because none of its quotations was found in a
       retrieved source. The original wording is not retained."
```

Note what the example demonstrates: `E4` keeps its original ordinal and its citation while
its excerpt is withheld, so the record still reads as the fourth-ranked source; and the
warning keeps its code, location and action while the rejected text is gone.

---

## 5. Open questions for the project owner

1. **Per-article rights at retrieval (§1.7).** Record rights as `unknown` and withhold
   dependent text, or change `europe_pmc.parse_result` and `evidence.select_evidence` to
   carry a licence through? The second is a pipeline change and needs explicit approval. No
   live lookup is proposed on save or reopen either way.
2. **Generated narrative retention (§3.6).** Whether the generated answer may be kept and
   exported is a terms question (`privacy-and-retention.md`, §4), not a mechanics question.
   Until it is answered, `saved_report` cannot be declared ready and the fallback must not be
   presented as satisfying E2.
3. **Capturing `fetch` and `save` (§1.4, §3.4).** Carrying them in memory beside the
   generation record needs no schema change. Confirm that is preferred to extending
   `GenerationRecord`, which would touch the report schema.
4. **The `clear()` asymmetry (§3.9).** Resolve it in 7C, or document it as carried forward?
5. **Platform destinations (§3.10).** Confirm the per-platform directories and the stance on
   database sidecars and backups in `privacy-and-retention.md`, §6.

---

## 6. What this document does not establish

It does not establish that the full `saved_report` profile may lawfully retain publication
abstracts, verbatim excerpts or generated narrative; that is `privacy-and-retention.md`'s
subject and it remains partly unresolved. It does not authorize SQLite, any file format, any
migration or any user-facing control. And it proves nothing by itself: the properties above
become real only when the tests in `acceptance-tests.md` exist and pass.
