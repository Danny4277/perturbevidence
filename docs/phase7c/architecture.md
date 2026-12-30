# Phase 7C.1 — architecture for opt-in local investigation storage

**Nothing here is implemented.** This is a design review for roadmap item E2
(`docs/phase7a/development-roadmap.md`), written against
`4dc9db1c56a74eca2a8001513477cf5d9d22e737`. It adds no product behaviour, no database, no
migration and no executable test. Phase 7C.2 and 7C.3 are not authorized by it, and it
grants no rights clearance.

It answers one question: **can a researcher deliberately save one report on a trusted
personal computer, restart the app with no network, and read an accurate record of the
original work?** The sections below separate *what the repository does today* — verified by
reading it, with the lines cited — from *what is proposed*.

Companion documents: `privacy-and-retention.md` (what may be kept, and on what authority)
and `acceptance-tests.md` (what would have to be proved).

Revised 2026-12-29 after independent review of the first draft. The review's findings were
re-verified against the repository before being accepted; where the first draft was wrong,
the correction is marked **[corrected]** and says what was wrong.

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

**[corrected]** The first draft said a report is saved "including reports that carry a
generation error" and cited only `FAILED` as the kind that returns first. The outcome
vocabulary has **four** kinds, not three (`app/controller.py:44-52`):

| Kind | Report? | Meaning, from its own comment |
|---|---|---|
| `GENERATED` | yes | A fresh report; "its own `status` may still be an error: `llm_error` and `invalid_output` are reports the pipeline produced and the session keeps" |
| `CACHED` | yes | Served from the process-wide shared cache; nothing was sent |
| `REFUSED` | **no** | "This app refused before sending anything: a policy gate, not a failure" |
| `FAILED` | **no** | "Generation could not run or could not finish, and there is no report at all" |

`REFUSED` and `FAILED` both carry no report and both return before the save; `REFUSED` is
used at ten `kind=REFUSED` call sites (`app/controller.py:549-761`). So the accurate statement is that
the two kinds carrying a report are `GENERATED` — error statuses included — and `CACHED`.

The consequence for 7C is sharper than the first draft allowed. **A `complete` status alone
cannot establish eligibility**, because `CACHED` reports and the built-in examples can also
be `complete`. Eligibility is a conjunction of three things, checked separately:

1. **trusted origin** — a locally generated result, not a shared-cache hit and not a
   bundled example;
2. **successful generation** — `GENERATED` with status `complete`, excluding `llm_error`
   and `invalid_output`;
3. **a verified selection** — the prediction verified at generation time, with its digest.

### 1.2 The `save` setting is about the literature index, not about reports

`request.settings["save"]` controls whether newly retrieved papers are written into the
on-disk literature index, and without it the pipeline works on a deep copy so the cached
index is untouched (`app/controller.py:1013-1018`). It has nothing to do with keeping a
report. `docs/phase7b/phase7c-readiness.md` already warns against conflating the two; this
design keeps them in separate operations, with separate permission checks and separate
export paths, and proposes no change to the five request fields
(`REQUEST_SETTINGS`, `app/controller.py:100`), the CLI, or browser downloads.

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

### 1.4 Of the five request fields, two are absent from the generated record

`REQUEST_SETTINGS` is `("k", "fetch", "save", "model", "key_source")`
(`app/controller.py:100`). `GenerationRecord.settings`
(`src/pipelines/schemas.py:231`) is populated at
`src/pipelines/research_pipeline.py:412-425` with `temperature`, `max_output_tokens`,
`response_mime_type`, `k`, `max_abstract_chars`, **`decoded_lfc_in_prompt`** and, when set,
`key_source`.

**[corrected]** The first draft listed five settings keys, taken from the committed example,
and implied `model` could not be reconstructed. Both were wrong. The current code writes
**six** keys plus the conditional `key_source` — the example predates
`decoded_lfc_in_prompt` — and `model` **is** recorded, as
`generation.requested_model` (`src/pipelines/schemas.py:227`). Reconciling against
`REQUEST_SETTINGS`:

| Request field | Where it is recorded |
|---|---|
| `k` | `generation.settings["k"]` |
| `model` | `generation.requested_model` |
| `key_source` | `generation.settings["key_source"]`, when set |
| **`fetch`** | **nowhere** |
| **`save`** | **nowhere** |

So exactly **two** of the five are missing, and only those two must be carried separately.
§3.4 is corrected to match.

### 1.5 Two prompt digests already exist, and the recorded one predates any repair retry

The repository already separates them. `generation.prompt_sha256` is the digest of the
rendered system-plus-prompt text (`src/pipelines/research_pipeline.py:443`), while
`prompt_template_sha256()` digests the template itself
(`src/pipelines/research_pipeline.py:129`). The gap is narrower than the handoff brief
stated: **the template digest is not recorded in any report field.** A grep finds it only
in the pipeline's variant registry (`:151, :165, :182`), and the committed example contains
no template digest.

One further fact, which the first draft missed. `prompt_sha256` is assigned **once**, from
the initial rendered prompt, at line 443 — before the attempt loop. Inside that loop
`attempt_prompt` is reassigned for a schema-repair retry (`:483`), and the digest is **not**
updated. So the recorded digest describes the *first* prompt sent, not necessarily the one
that produced the accepted output. A snapshot must record it as such rather than as "the
prompt that produced this report", and must **never reconstruct a historical template at
save time** — the template, the variant table or the selected artifact variant may all have
changed since (§3.4).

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
  finished report cannot recover it.** With no licence lookup, record `unreviewed`. Reserve
  `unknown` for a lookup that returned no rights information.

Open access is **not** a licence. A free-to-read flag establishes no redistribution
permission, and `privacy-and-retention.md` §2.4 forbids inferring one from it.

### 1.8 The report's structure is relational, and aggregates do not preserve it

`PublishedEvidence` (`src/pipelines/schemas.py:32-46`) carries a `statement`, a
`relationship` from `("supports", "contradicts", "contextual", "inconclusive")`, a list of
`related_predictions`, and `excerpts`, each naming an `evidence_id`. `Interpretation` and
`Hypothesis` (`:50-65`) each carry `related_predictions` and `evidence_ids` too. The
item-to-source link is therefore carried **through the excerpts**, and the first draft's
design — an ordered bibliography plus aggregate validation counts — would have lost it
whenever the quotation was withheld.

The review demonstrated this, and **the demonstration reproduces exactly** against a copy of
`app/examples/myc_k562_step3_report.json`. The fixture's four published-evidence items are:

| Item | Relationship | Sources, in order | Related predictions |
|---|---|---|---|
| 1 | supports | E7 | −DCTPP1 |
| 2 | supports | E4, E10 | −WDR43, −RRP1B, −TSR1 |
| 3 | contextual | E3 | +ALAS2, +GYPB, +HBZ |
| 4 | contextual | E12 | +ALAS2 |

Swapping the E7 and E3 associations between items 1 and 3 leaves the ordered 12
publications, the five cited evidence ids and the relationship totals
(`supports` 2, `contradicts` 0, `contextual` 2, `inconclusive` 0) **byte-identical**, while
the meaning changes: a supporting finding and a contextual one exchange their sources. §3.5
adds a `snapshot_item` table so the link survives independently of the quotation.

### 1.9 Both export paths carry more than a snapshot should

- `views.export_json` dumps the whole report verbatim (`app/views.py:322-329`).
- `render_markdown` emits each verified excerpt as a block quote
  (`src/pipelines/render.py:101`), every validation issue's **`detail`** (`:129`), the
  generation **error** (`:142`) and retrieval errors (`:148`).

And `ValidationIssue.detail` is free text that can hold rejected model output.
**[corrected]** The first draft said it is bounded at 160 characters. It is not: the
`excerpt_too_short` branch passes `ex.quote` **entire and unsliced**
(`src/pipelines/validation.py:161`), while only `excerpt_not_in_source` (`:164-168`) and
`no_verified_excerpt` (`:174-176`) slice to 160. The detail is therefore of **unbounded**
length, which strengthens rather than weakens the case for excluding it.

A second overclaim is corrected with it. The first draft said text rejected because it was
found in no source is "by construction text the model produced without a source". It is
not: the check is against `self.sources`, the **retrieved** material for this run. A missing
match shows the quotation could not be verified *here*, not that no source exists anywhere.

A saved export must render from the permitted snapshot only — never by calling these two
functions on a reconstructed report.

### 1.10 The store boundary is already sufficient

`ReportStore` is a Protocol of eleven operations with `SessionReportStore` as its only
implementation (`app/report_store.py:82-116`). `tests/test_report_store.py` drives the real
controller through `DictReportStore`, which implements the Protocol and obtains nothing by
delegation, and asserts the controller reaches only declared methods. **A second
implementation needs no controller change and no interface change.** That is the one piece
of good news in this review, and it is load-bearing for everything below.

The same file pins a behaviour this design must not disturb:
`test_clearing_keeps_failure_records_as_the_application_always_has`
(`tests/test_report_store.py:192-203`) is explicitly "pinned rather than endorsed". §3.11
corrects the first draft on this point.

### 1.11 The absence of the hosted flag proves nothing, and a malformed value reads as absent

`hosting_mode.is_hosted` is opt-in: it is true only when `BIOCOPILOT_HOSTED` holds one of
`("1", "true", "on", "yes")` (`app/hosting_mode.py:56, 86-87`). A missing flag therefore
means "not known to be hosted", not "a private single-user machine" — and so does a
malformed value such as `maybe`.

`setting()` reads the **environment first and a top-level Streamlit secret second**, taking
the first non-empty value, and treats any exception from `st.secrets` as "not set"
(`app/hosting_mode.py:59-75`). The archive must require its own positive enablement, must
never infer permission from `not is_hosted(...)`, a `localhost` address, or the key source
— and must fail **closed** on a malformed value, which is the opposite direction from
`is_hosted`.

---

## 2. Scope, and what was considered instead

**In scope for the E2 design.** One report, chosen by the reader after they have read it,
saved to a private per-user SQLite database, reopenable offline after a restart, exportable
within the permitted contents, and deletable.

**Explicitly out.** Multi-report threads, conversational memory, search expansion over a
wider candidate pool (roadmap E4B), any change to the literature index, the CLI, browser
downloads, the shared cache, prediction verification, the session store's own behaviour, or
the scientific safeguards.

Alternatives considered and rejected:

| Alternative | Why not |
|---|---|
| Make `SessionReportStore` write through to SQLite | Every automatic `save` in §1.1 becomes a disk write, including cache hits. Saving stops being a decision. |
| Reuse the `save` request setting | It means "write papers to the literature index" (§1.2). Overloading it would silently change an existing control and conflate two retentions with different rights questions. |
| Write a JSON file per report instead of SQLite | Simpler, but the roadmap contract asks for transactional writes, versioning and migration with rollback. A directory of files makes "delete all" and "no partial record" harder to prove, not easier. |
| Key the archive on the request key | Cannot distinguish two generations (§1.3). |
| Store the report object and project on read | A wrong projection then leaks on every read. Project once, on write, and store only what is permitted. |
| Store a bibliography plus aggregate counts | Loses the item-to-source link whenever the quotation is withheld (§1.8). |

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

### 3.2 Who may open an archive

The first draft named a flag and a directory. That is not enough: **a flag and a directory
cannot tell whether other people can reach the server.** Streamlit runs the application on
the server and serves every connected browser from that one process
(<https://docs.streamlit.io/develop/concepts/architecture/architecture>), and the project
supports Streamlit 1.50 and later (`pyproject.toml:14`). A personal API key changes who pays
for generation; it provides **no isolation at all** between two readers of the same
database.

So the supported installation is defined by four operator-controlled inputs, **all** of
which must hold:

| # | Input | Established by | Can the app check it? |
|---|---|---|---|
| 1 | **A positive single-user declaration** — the operator asserts this installation serves one person | an explicit configuration value, e.g. `BIOCOPILOT_ARCHIVE_SINGLE_USER` | **No.** The app can only read the declaration, not verify the claim. |
| 2 | **Explicit enablement** — the archive feature is on | `BIOCOPILOT_ARCHIVE=1` | Yes, the value. |
| 3 | **A private destination** — a per-user directory outside the repository, owner-only | an explicit path, or a platform default | Partly: it can create with `0700`/`0600` and verify the mode it set on POSIX. It cannot verify ACL equivalence on Windows, nor that the path is not synced. |
| 4 | **A supported loopback-only launch** — `server.address=127.0.0.1` | the operator's launch command | **No.** The app cannot see its own bind address reliably, cannot see a reverse proxy in front of it, and cannot see other local users or processes. |

**What this means plainly.** Items 1 and 4 are the operator's responsibility and the
application takes them on trust; items 2 and 3 it can check mechanically, and item 3 only
partly. The disclosure must say so in those terms rather than implying the app has
established privacy. The archive is a convenience for a single trusted researcher, not a
security boundary.

**Failing closed.** Every one of these denies every operation — opening, listing, creating,
reading, exporting, deleting and migrating alike:

| Configuration | Result |
|---|---|
| any of inputs 1–3 missing | denied (the default) |
| `BIOCOPILOT_ARCHIVE` present but malformed (`maybe`, `0`, empty) | denied — **not** read as enabled (contrast `is_hosted`, §1.11) |
| the single-user declaration malformed or contradicting enablement | denied, naming the conflict |
| hosted mode (`is_hosted(...)` true), even with enablement set | denied, naming hosted mode |
| hosted and archive flags **both** set | denied; the conflict is reported, never resolved in favour of the archive |
| the destination unreadable, or not creatable owner-only | denied, naming the path problem; **no fallback to a weaker location** |
| anything the policy cannot positively establish | denied |

**[corrected] Configuration resolution, and why the existing reader cannot do it.**
The first draft said the policy reads each value through `hosting_mode.setting`, so "the
environment wins over a Streamlit secret" and "precedence never resolves in the permissive
direction". Exercising the real helpers with two dictionaries shows the second half is
wrong, and the first half hides the problem:

| Setting | Environment | Secrets | `setting()` | `is_hosted()` |
|---|---|---|---|---|
| `BIOCOPILOT_HOSTED` | `0` | `1` | `'0'` | **false** |
| `BIOCOPILOT_HOSTED` | `maybe` | `1` | `'maybe'` | **false** |
| `BIOCOPILOT_ARCHIVE` | `''` | `1` | `'1'` | — |
| `BIOCOPILOT_ARCHIVE` | `1` | `0` | `'1'` | — |

Three things follow. A **positive hosted indication in secrets is silently lost** when the
environment holds `0` or a malformed value — which is the permissive direction, exactly what
the first draft claimed could not happen. An **explicitly empty** environment value is
indistinguishable from an absent one, because the first non-empty value wins
(`app/hosting_mode.py:64-66`). And an **unreadable** secrets store and a **missing** one both
return `None` (`:69-72`), verified identical, so a configured file that cannot be read looks
like no file at all.

A fourth problem is structural rather than observable here: Streamlit also exposes
root-level secrets as environment variables
(<https://docs.streamlit.io/develop/concepts/connections/secrets-management>), so the two
"sources" are not independent, and a conflict between them may not be observable from inside
the process at all.

These are helper results on synthetic dictionaries. The archive has no deployed behaviour,
and **no existing hosting behaviour changes**: `is_hosted` and `setting` stay exactly as they
are, for exactly the deployments that rely on them.

The archive therefore needs **its own resolution**, not a reuse of `setting`:

1. **Read each source separately** and keep its state distinct — *absent*, *explicitly
   empty*, *malformed*, *unreadable*, *positive*, *negative* — rather than collapsing them to
   one value. Capture them **once**, at the start of the operation, so a mid-operation change
   cannot be read inconsistently.
2. **Any positive hosted indication, from any source, wins** and denies. Hosted is never
   decided by first-non-empty.
3. **Require unambiguous positive opt-ins.** Enablement and the single-user declaration must
   each be positively asserted; absent, empty, malformed and negative all deny.
4. **Deny unresolved conflicts before any archive filesystem access** — before the path is
   opened, listed, created or even stat-ed.
5. **Distinguish a missing optional secrets file from a configured file that cannot be
   read.** The first is "not configured"; the second is a configuration error and denies.
6. **Prefer an explicit independent configuration source.** Because root-level secrets may
   reappear as environment variables, the dependable form is a configuration input the
   archive reads directly and that is not mirrored into the environment. Where that cannot be
   guaranteed, **narrow the supported setup** to one source and document that only that form
   is supported, rather than claiming a precedence the runtime does not provide.
7. **Check observable launch configuration where it can be read** — the server address, when
   the runtime exposes it — and **document the rest as operator attestation** (§3.2's table),
   rather than implying the app verified it.

**Every entry point.** The gate is evaluated at each operation, not once at startup, and a
policy change between a preview and its confirmation invalidates the pending save (§3.3).
Migration, export and deletion are gated exactly as opening is: a database that became
unreachable under a mode change may not be migrated or exported either.

**Directory defaults versus explicit selection.** A platform default (§3.10) is offered
only when the operator has not named a path; a named path is used as given and is never
"corrected". In both cases an **existing** path is checked for type and permissions before
anything is written, and a path that exists but is not an owner-only directory is a denial,
not a repair.

**Enablement is not a save.** An enabled installation with no archive yet shows an empty
list and **creates no database**; the first save creates it.

### 3.3 Generation identity, snapshot identity, and the lifetime of the pending save

Two opaque identifiers, which is the heart of the design:

| Identifier | Where it lives | Assigned | Purpose |
|---|---|---|---|
| `generation_id` | memory, beside the session report | once, when a pipeline run produces a report | distinguishes one run from the next |
| `snapshot_id` | the database row | once, when a save commits | names the saved record |

`generation_id` is drawn from a cryptographically random source, never derived from the
question, settings, digest or timestamp. Two runs with byte-identical output in the same
second get different ids (§1.3).

**Where the generation metadata lives.** Beside the session report, in `st.session_state`,
for the lifetime of that result and no longer. Streamlit reruns the script on every
interaction, so the metadata must survive a rerun — it is keyed by the request key and the
result's identity, not rebuilt from the widgets. It is **invalidated** when the displayed
result is replaced (a regeneration, a different prediction, a cache hit replacing a local
run) or the session is cleared. An invalidated `generation_id` is never reused.

**Confirmation is bound to the exact previewed contents and policy.** The preview computes
the projection that would be written and shows it; the confirmation carries the
`generation_id`, a digest of that exact projection, and the retention-policy version in
force when it was computed. All three must still match at commit time.

| Situation | Outcome |
|---|---|
| the same confirmation submitted twice | One row. The session rejects a spent confirmation. Concurrent attempts that reach the database resolve on the `UNIQUE` constraint on `generation_id` inside the transaction (B-3, B-4, B-11). |
| the display name changed since the preview | the preview is recomputed and re-shown; the name is not silently substituted |
| the projected contents changed since the preview | refused and explained; **never** silently redirected to the new contents |
| the retention policy changed since the preview | refused; the preview is recomputed under the new policy, which may omit more |
| the displayed result changed (regeneration, prediction switch, session clear) | refused; the pending `generation_id` no longer matches |
| an old confirmation replayed after the record was deleted | refused: the `generation_id` is spent, and deletion does not release it for re-saving |
| a deliberate new save of a newly generated result | a new `generation_id`, a new row; the earlier row is untouched |

**No update path.** A newer generation never overwrites an older row. Snapshots are
immutable once committed.

### 3.4 Capture at generation time, not at save time

Bound to the in-memory generation record when the report is produced:

- the **two** request settings the report does not hold, `fetch` and `save` (§1.4);
- the **actual** prompt template digest for the variant used, read when the report is
  produced (§1.5) — never reconstructed at save time, because the template, the variant
  table and the selected artifact variant may all have changed since;
- the prediction's id, `origin` (`"reference"` or `"artifact"`,
  `src/pipelines/prediction_selection.py:71`), synthetic status and `cache_digest()`;
- available rights evidence, using `unreviewed` when no lookup took place (§1.7).

The five request fields and the existing report schema are preserved unchanged; this is
in-memory metadata beside the result, not a schema extension.

Provenance is never reconstructed from the current controls. Where a value is genuinely
unavailable it is recorded as unavailable, with a reason, rather than omitted or guessed.

One caution: `report.provenance` already contains `run_dir`
(`"benchmarks/gpu_reference/greedy"` in the committed example) and `source_commit`. These
are repository-relative, not user paths, but the projection must decide about them field by
field rather than copy `provenance` wholesale.

### 3.5 Logical tables

Field-level, no executable SQL (7C.2's job). **Five** tables.

#### Four independent versions

The first draft carried three. The retention policy is the fourth, and it must be versioned
with the others because a record's permitted contents depend on the policy that was in force
when it was written:

| Version | Scope | Where |
|---|---|---|
| `schema_version` | the SQLite layout | `archive_meta`, one per database |
| `envelope_version` | the snapshot envelope's shape | per snapshot |
| **`policy_version`** | **the retention policy that produced the payload** | **per snapshot** |
| `report_schema_version` | the source report's own schema, a **string** (`src/pipelines/schemas.py`) | per snapshot |

A retention-policy change must require **no SQLite layout change**: `policy_version` is a
column value, and tightening the policy changes what a *future* projection contains, not the
table definitions.

Reading and exporting under a policy that differs from the one a record was written under:

| Relationship | Behaviour |
|---|---|
| the record's policy is **the current one** | read and export normally |
| the record's policy is **older and more permissive** | read and export under the **current, stricter** policy: the stored payload may contain fields the current policy would not keep, and those are withheld from display and from both exports, with the omission shown |
| the record's policy is **newer** than the reader knows | **refused**, like an unknown envelope version — the reader cannot establish what the payload is allowed to contain |
| the current policy is **more permissive** than the record's | the record is shown as written. **An upgrade never infers new permission**: a field omitted at write time was never stored and cannot be recovered, and a field stored under an older basis is not re-licensed by a newer policy |

#### `archive_meta` — one row per database

| Column | Type | Notes |
|---|---|---|
| `schema_version` | integer | the SQLite layout |
| `created_at_utc` | text | when **this database** was created |
| `created_by_app_version` | text | the app version that created it |

`created_by_app_version` is creation metadata and is **not** the writer of any given
snapshot; each snapshot records its own writer (below). The first draft conflated them.

#### `snapshot` — one immutable row per saved generation

| Column | Type | Notes |
|---|---|---|
| `snapshot_id` | text, PK | opaque, random |
| `generation_id` | text, **UNIQUE** | the idempotency key (§3.3) |
| `envelope_version` | integer | the envelope shape |
| `policy_version` | integer | the retention policy in force at write |
| `report_schema_version` | text | copied from the source report, **as a string** |
| `written_by_app_version` | text | the app version that wrote **this** row |
| `display_name` | text | user-visible, user-editable at save time |
| `generated_at_utc` | text | from the report |
| `saved_at_utc` | text | when the row committed |
| `question` | text | the original question |
| `prediction_id` | text | as selected |
| `prediction_origin` | text | `reference` or `artifact` |
| `prediction_synthetic` | integer | 0/1; synthetic is ineligible |
| `prediction_digest` | text | `cache_digest()`, verified on the generating run |
| `content_profile` | text | which projection produced the payload (§3.6) |
| `payload` | text | the validated, allowlisted JSON projection |
| `record_digest` | text | over the canonical representation (below) |

#### `snapshot_item` — one row per surviving report item, child of `snapshot`

New, in answer to §1.8 above. Without it the item-to-source link dies with the quotation.

**[corrected] The key needs the kind.** The first draft keyed on `(snapshot_id, position)`
and mentioned a kind discriminator in prose without defining a column for it. A report has
**three independently ordered lists** (`src/pipelines/schemas.py:66-72`), and the committed
example has four published findings, three interpretations and two hypotheses. Preserving
each list's own positions gives **nine rows and only four distinct keys** under the first
draft's key — verified: positions collide 3, 3, 2 and 1 times. Adding the kind gives nine
distinct keys. And `E4` appears in **published finding 2, interpretation 1 and hypothesis 2**,
so the two links at position 2 need their kinds to distinguish them.

| Column | Type | Notes |
|---|---|---|
| `snapshot_id` | text, FK | cascade on delete |
| **`kind`** | text, **required** | `published_evidence` / `interpretation` / `hypothesis` |
| `position` | integer | the item's position **within its own kind**, one-based, in the cleaned report's order (§3.5's "validation coordinates" note) |
| `relationship` | text | **published evidence only**; `supports` / `contradicts` / `contextual` / `inconclusive`. Absent for the other kinds, which carry no relationship (`src/pipelines/schemas.py:50-65`) |
| `related_predictions` | text | the signed gene list, in order; all three kinds carry one |
| `evidence_refs` | text | the referenced `evidence_id`s, **in their original order**, retained **whether or not the quotation is**. For published evidence these come from its excerpts; for the other two kinds from `evidence_ids` |
| `statement` | text | `saved_report` only, rights permitting; otherwise absent. For a hypothesis this covers its rationale and proposed experiment too |
| `omission_reason` | text | why the statement or a quotation is absent |

Primary key **`(snapshot_id, kind, position)`**.

**One position convention within each kind**: one-based, in the order the cleaned report
presents that list. Positions are not shared across kinds and are never compared across them.

**Reverse links carry the kind too.** `snapshot_evidence.cited_by_items` names
`(kind, position)` pairs, not bare numbers. They are **derived from `evidence_refs`** on
write; if an implementation stores them instead of deriving them, validation checks the two
for **exact agreement** in both directions and refuses on any disagreement rather than
preferring one. The kind is part of the canonical representation (§3.5), part of validation,
and appears in both exports.

**[corrected] A dropped item is a count and a caveat, never a reconstructed row.** The first
draft's worked example showed a dropped item *with* its relationship, signed predictions and
cited source. The application has already discarded all three: `validate_report` keeps only
items that survived (`src/pipelines/validation.py:201-215`), and the returned report contains
the cleaned lists alone (`src/pipelines/research_pipeline.py:508-532`).

Reproduced here with the real validator. A rejected item placed **between** two retained ones,
run twice with different relationships and different cited sources, produced **identical
cleaned reports and identical validation summaries** once issue `detail` was excluded — both
keeping `E1` and `E2`, both reporting one drop at `published_evidence[1]`. An archive reading
a finished report cannot reconstruct the discarded links, and must not pretend to.

So `snapshot_item` holds **only surviving items**. The archive preserves the `items_dropped`
**count**, the issue **code**, its **original validation location**, its **action** and the
fixed **explanation**. It never reconstructs a dropped item from rejected text
and excludes that text from storage
(`privacy-and-retention.md` §2.6).

**Validation coordinates are not displayed positions.** Issue locations are written as
`published_evidence[n]` with `n` a **zero-based index into the list before filtering**
(`src/pipelines/validation.py:152`, `:201-215`). A stored item's `position` is **one-based
within its kind in the cleaned report**. In the reproduction the two read confusingly alike:
the issue says `published_evidence[1]` while the survivors display at positions 1 and 2. The
envelope therefore labels the warning's coordinate as a validation coordinate, and the reader
never presents it as a position in the list it shows.

**A withheld quotation is a different thing from a dropped item.** An item that survived
validation keeps its approved structural links — kind, position, relationship, related
predictions and ordered evidence references — even when rights withhold its statement or its
quotation. Only an item the pipeline dropped is absent, and it is absent entirely.

#### `snapshot_evidence` — one row per publication record, child of `snapshot`

| Column | Type | Notes |
|---|---|---|
| `snapshot_id` | text, FK | cascade on delete |
| `ordinal` | integer | the **original** rank, preserved |
| `evidence_id` | text | `E1`…`En`, as generated |
| `source_key` | text | e.g. `MED:42691027` (`europe_pmc.Paper.key`) |
| `citation` | text | allowlisted bibliographic fields |
| `identifiers` | text | pmid, pmcid, doi, url |
| `best_score`, `scores` | real, text | retrieval scores |
| `cited_by_items` | text | which item positions cite it, so a record is visibly cited or uncited |
| `rights_status` | text | `permitted` / `unknown` / `conflicting` / `restricted` / `unreviewed` |
| `rights_basis` | text | what the status rests on, including "not recorded upstream" |
| `rights_source`, `rights_identifier`, `rights_version` | text | where the evidence came from, the licence identifier or terms, and its version, when available |
| `attribution` | text | required attribution, where known |
| `field_actions` | text | the per-field, per-action decision (§3.6) |
| `omissions` | text | what was withheld, and why |

Primary key `(snapshot_id, evidence_id)`. Citation relationships are preserved **even when
text is omitted**: a record whose abstract and excerpts are withheld still appears, in its
original position, with its identifiers and an explicit omission note.

#### `snapshot_warning` — structured caveats

| Column | Type | Notes |
|---|---|---|
| `snapshot_id` | text, FK | cascade |
| `source` | text | `model` (the report's own `limitations`), `automatic_fixed` (code-authored), `manifest_text` (an artifact's own words) or `validation` (from a `ValidationIssue`) |
| `code` | text | from `ValidationIssue.kind`, or a reviewed code for a recognized caveat |
| `validation_location` | text | Original `ValidationIssue.location` for validation warnings only. Preserve a field name such as `summary` or a path whose index is zero-based and precedes filtering. |
| `action` | text | from `ValidationIssue.action` |
| `explanation` | text | a **fixed, reviewed** description per code |

`ValidationIssue.detail` is **not** stored (§1.9). The code, location and action are
structured and safe; the detail is unverified model text of unbounded length.

**[corrected] Four sources, because "automatic" was not one thing.** The first draft split
caveats into `model` and `automatic` and treated everything automatic as code-authored and
therefore safe for the reduced profile. It is not. `automatic_limitations` takes a
`prediction_limitations` argument (`src/pipelines/research_pipeline.py:241-258`), and for an
imported artifact those are the manifest's `scientific_limitations` — free text written by
whoever produced the artifact, documented as "Rendered, never summarized"
(`src/pipelines/prediction_artifacts.py:256-259`). So part of the "automatic" list is
arbitrary operator-supplied text.

| `source` | Authority | In `citation_provenance_only`? |
|---|---|---|
| `automatic_fixed` | written by this project's code | **yes**, as a reviewed code plus a fixed description |
| `validation` | a structured `ValidationIssue`, detail excluded | **yes**, as code, coordinate, action and fixed explanation |
| `manifest_text` | an artifact manifest's own words | **no raw text.** A recognized caveat maps to a reviewed code; otherwise a **fixed disclosure of the omission** is recorded, naming that the artifact stated a limitation and where to read it |
| `model` | generated text, subject to §4's narrative question | no |

Where an unrecognized manifest caveat is **essential** to reading the record honestly — it is
the only thing qualifying the result — the reduced profile **declines the save** and says so,
rather than storing a record whose central caveat has been reduced to a pointer. Raw manifest
text never enters the reduced profile, and `acceptance-tests.md` D-15 plants a synthetic
marker there to prove it.

That is how `citation_provenance_only` keeps the caveats B-9 requires while excluding free
text.

#### The canonical representation

**[corrected]** The first draft's `payload_sha256` covered the payload text only, so a
changed question, a changed prediction binding, a changed rights decision or a missing
warning row could all pass it. `record_digest` is instead computed over **one canonical
representation of the whole record**: every immutable snapshot field, the ordered items with
their relationships and evidence references, the ordered evidence rows with their rights
decisions and omissions, and the warning rows — with the digest field itself excluded.
Ordering, key order and text normalization are fixed by the envelope version so the same
record always serializes identically.

The digest **detects accidental corruption and nothing more.** It is not a signature: it
establishes no authenticity, and anyone with write access to the file can recompute it after
an edit. Validation therefore does not stop at the digest — structure, values, required
children and cross-references are checked on **every** read, including the list preview,
before anything is displayed or exported. A record that rehashes correctly but references an
`evidence_id` that no child row defines is invalid.

### 3.6 Content profiles, and decisions by field **and action**

Two profiles, named so a reader cannot mistake one for the other:

- **`saved_report`** — contains the substantive answer: summary, interpretations,
  hypotheses, limitations, the verified excerpts and the evidence records.
- **`citation_provenance_only`** — a **reduced fallback** that cannot reproduce the answer:
  identifiers, citations, settings, provenance, item positions with their relationships and
  evidence references, reviewed caveat codes, and validation counts, with the generated
  narrative and all quoted text withheld.

**[corrected]** A single `permitted_fields` list cannot express "may keep locally, may not
redistribute". `field_actions` records a decision **per field and per action**:

| Action | Question it answers |
|---|---|
| `retain` | may the archive hold this field at all? |
| `display` | may the offline reader show it? |
| `export_json` | may the researcher's own JSON export carry it? |
| `export_md` | may the researcher's own Markdown export carry it? |
| `share` | may it travel in something passed to another person? |

Stored beside each decision: the **basis**, the **attribution** required, any
**restriction**, the **policy version**, and the **reason for omission** where it is
withheld. A field may be `retain: yes, display: yes, export: yes, share: no` — which is
exactly the disposition `privacy-and-retention.md` recommends for verified excerpts.

**The limit of a notice.** Marking an export "not cleared for redistribution" constrains
nothing once the file is on the researcher's disk. The notice informs the person who
downloaded it; it is not a control, and the documentation says so rather than treating
`share: no` as enforced.

**Withhold on anything but a documented permission.** `unknown`, `conflicting`,
`restricted` and `unreviewed` all withhold the dependent text. Only `permitted`, with a
recorded basis, retains it.

**The naming rule, kept.** If only the fallback can be produced for a given report, the
application **says so before saving**, the record is labelled `citation_provenance_only`
everywhere it appears, and the full-report milestone stays open. The fallback does not
satisfy the E2 goal and this design does not let it be mistaken for success.

### 3.7 Eligibility

Eligible: a result meeting all three conditions of §1.1 — trusted local origin, a successful
`GENERATED` run with status `complete`, and a verified selection — including one made with a
locally entered personal key when the archive's own enablement holds.

Ineligible: `REFUSED` and `FAILED` outcomes (no report at all), `llm_error` and
`invalid_output` reports, anything served from the shared cache, the built-in demonstration
examples, and synthetic fixtures outside tests. The built-in example stays ineligible for
actual saving even though it is used as a structural reference throughout these documents.

Preserve `literature_coverage`, `incomplete_queries` and `evidence_sufficiency` in both
profiles. The latter can be `sufficient`, `limited` or `insufficient`
(`src/pipelines/schemas.py:16`). Apply the caveat rules in §3.5 for each source and
profile. A `complete` report can still have limited evidence.

### 3.8 The archive interface

A separate interface, not a `ReportStore`. The session Protocol is unchanged.

| Operation | Inputs | Outputs | Failure conditions |
|---|---|---|---|
| `preview` | the in-memory generation record | the projection that would be written, its digest, the policy version, the per-field omissions | policy denial; ineligible result; projection rejects a field; **creates nothing** |
| `confirm` | `generation_id`, projection digest, policy version, display name | `snapshot_id` | any mismatch in §3.3's table; constraint violation; lock; disk full; permission; rollback leaves the session report intact |
| `list` | — | snapshot summaries, each validated before it is shown | policy denial; unreadable database; an invalid row is isolated and reported, the rest still listed |
| `open` | `snapshot_id` | the validated record and its prediction state (§3.9) | unknown envelope or newer policy version → refused; failed validation → isolated; **no network, ever** |
| `export` | `snapshot_id`, format | a scoped JSON or Markdown rendering | policy denial; a field whose `export_*` action is no is omitted, with the omission shown |
| `delete` | `snapshot_id`, or all | confirmation of what was removed | lock; permission; rollback leaves the archive as it was |
| `migrate` | target `schema_version` | the new version, or an untouched database | policy denial; unknown source version; any failure rolls back entirely |

Offline reading logic belongs to 7C.2; the Streamlit controls that call these operations
belong to 7C.3.

### 3.9 Offline historical reading

A separate reader, reachable **before** live prediction selection can halt the page (§1.6).
Opening a saved investigation:

1. reads the row and refuses an `envelope_version` or `policy_version` it does not
   understand, rather than interpreting it partially;
2. verifies the record against `record_digest` **and** revalidates structure, values,
   required children and cross-references (§3.5);
3. re-verifies the prediction **locally**, by the original `prediction_id`, `origin` and
   digest — no registry fetch, no provider, no network;
4. renders from the snapshot only.

All five outcomes keep the validated record readable as history.

| Outcome | Shown |
|---|---|
| artifact present, origin and digest match | the saved investigation, with its original provenance |
| artifact missing | readable as history, labelled "the prediction this was made for is no longer present" |
| artifact unreadable or identity unverifiable | readable as history, labelled “the original prediction could not be verified” (C-4a) |
| artifact present, digest differs | readable as history, labelled "the prediction under this id has changed since this was saved" |
| artifact present under a **different origin** than recorded | readable as history, labelled as a different artifact bearing the same id |

In no case is another prediction substituted, a default selected, a report regenerated, a
provider constructed, a download started, the current-report pointer moved, or anything
inserted into the shared cache. This mirrors the live page's existing refusal to substitute
(`app/streamlit_app.py:236-241`) and the digest rule in
`docs/phase7b/phase7c-readiness.md`, "Prediction identity".

### 3.10 Durability

A private per-user directory outside the repository, created with owner-only permissions,
with per-platform destinations stated in `privacy-and-retention.md` §6. One transaction per
save covering the snapshot row, its item rows, its evidence rows and its warning rows
together — a reader must never find a snapshot whose children are missing.

Two failure classes, which the first draft ran together:

- **A recoverable save failure** — interruption, lock contention, a permission error, a full
  disk. The transaction rolls back, earlier saves survive, **the visible session report is
  not lost**, and the failure is reported plainly. The researcher can retry.
- **Process termination** — the app dies. Only committed records survive; the session report
  is gone with the process, because the session store is memory.

A corrupt or unreadable row is isolated and reported; the rest of the archive stays usable.
An unsupported version is refused, never guessed at. Migration is an explicit, reviewable
step with rollback, never something that happens on first launch.

If cascades are relied on, **foreign-key enforcement must be switched on per connection**:
SQLite defaults `PRAGMA foreign_keys` to off (<https://www.sqlite.org/foreignkeys.html>),
confirmed as `0` in this environment on SQLite 3.51.3. A design that assumes cascades and
never sets the pragma deletes parents and leaves orphans.

### 3.11 Deletion

**Row deletion is the primary operation.** Deleting one record removes its snapshot row and
every child row in one transaction. Deleting everything removes **all** saved rows and their
dependencies in one transaction and **leaves an empty private database in place**. That is
the design's committed behaviour, and `acceptance-tests.md` G-2 and
`privacy-and-retention.md` §6 are revised to match.

**[corrected]** The first draft said "delete all" removes the database and its sidecars.
Removing a live SQLite database by unlinking files is a worse operation than it looks: the
WAL is part of the database's state, not a cache
(<https://www.sqlite.org/wal.html>), and deleting files under a live or crashed connection
can destroy committed data or leave an inconsistent set behind. If physical removal of the
file is wanted, it is a **separate proposed operation**, and its design must first define
exclusive access, clean closure of every connection, what recovery looks like if it fails
partway, and what the user is told — none of which this phase specifies. Manual removal of
live sidecars is not proposed.

Clearing the session and deleting saved work are **separate actions with separate
confirmations**; neither implies the other. The literature index, files the researcher
downloaded, and any backup of the database are outside what deletion can reach, and the
disclosure says so.

**[corrected] On the session store's `clear()`.** The first draft said Phase 7C should
resolve the asymmetry by which `SessionReportStore.clear()` leaves failure records behind.
That instruction is withdrawn, for two reasons the first draft did not weigh. The behaviour
is **pinned by an existing test**, deliberately —
`test_clearing_keeps_failure_records_as_the_application_always_has`
(`tests/test_report_store.py:192-203`) — and this design's own scope (§2) excludes changing
the session store. `docs/phase7b/phase7c-readiness.md` suggests resolving it; that
suggestion is noted and **left to a separate review**, because changing pinned session
behaviour is not a storage-design decision. Archive deletion has its own complete semantics
and does not depend on it either way.

### 3.12 Where future changes would land

| Module | Change | Risk |
|---|---|---|
| `app/report_store.py` | none — the Protocol stays as it is (§1.10) | none |
| `app/controller.py` | none for saving. Possibly one line to attach a `generation_id` to a result | low; covered by the existing contract tests |
| new `app/investigation_archive.py` | the store, policy gate, projection and verification | the bulk of 7C.2 |
| new `app/investigation_export.py` | projection-aware JSON and Markdown writers | medium: must not reuse `render_markdown` |
| `app/streamlit_app.py` | save preview, saved list, offline reader, export and delete controls, placed above live selection | medium; 7C.3 |
| `app/views.py` | new presentation only; existing exporters unchanged | low |
| `src/retrieval/europe_pmc.py`, `src/pipelines/evidence.py` | **no change in 7C.** Licence capture is a separate scoped review later (§1.7) | would touch the pipeline and the report schema |

---

## 4. One synthetic field-level example

Fabricated. Not a real report, not a clearance decision, and the rights values are
illustrative only. **[corrected]** The first draft's example was inconsistent with the live
types in four ways, all fixed here and each checked against the source at this baseline:

- it showed a **dropped item with its relationship, predictions and cited source**, which the
  application has already discarded (above);
- it declared `prediction_origin: artifact` while using the **reference** prompt variant and
  its hash. An imported artifact gets `ARTIFACT_PROMPT_VARIANT`
  (`src/pipelines/prediction_selection.py:56`, used at `:298`) through the controller
  (`app/controller.py:366-369`), so the variant is **`research-report-v2-context`** and the
  template digest is **`bd787b67…`** (`src/pipelines/prompt_context.py:164-174`), not
  `7eb77e88…`;
- it reused the **reference prediction's real digest** for an imported artifact; the digest
  below is explicitly illustrative;
- its validation counts did not add up: it reported a dropped item while `items_dropped` was
  0, and counted only one of the three lists.

Counts here are consistent across all three lists: 4 published findings (one dropped, so 3
stored) + 3 interpretations + 2 hypotheses = **9 checked, 1 dropped**; 6 excerpts checked, 5
verified. `literature_coverage` is `incomplete`, matching the coverage warning below.

```
archive_meta
  schema_version 1 | created_at_utc 2027-01-05T09:02:11Z | created_by_app_version 0.1.4

snapshot
  snapshot_id            01J9ZQ4K7M3N8P2R5T6V7W8X9Y
  generation_id          01J9ZQ3H5F2D8S4A6K9M1N3P5Q
  envelope_version       1
  policy_version         1
  report_schema_version  "1"
  written_by_app_version 0.1.4
  display_name           "MYC knockdown — erythroid markers"
  generated_at_utc       2027-01-05T09:12:44Z
  saved_at_utc           2027-01-05T09:14:02Z
  question               "Does MYC knockdown in K562 shift erythroid differentiation?"
  prediction_id          imported-myc-k562-run3
  prediction_origin      artifact
  prediction_synthetic   0
  prediction_digest      ILLUSTRATIVE-0000000000000000     (not a real artifact digest)
  content_profile        saved_report
  record_digest          3f1c…  (over the canonical representation, digest field excluded)
  payload                { settings_effective: {k: 12, fetch: true, save: false,
                             model: "gemini-3.8-flash", key_source: "local_environment"},
                           prompt: {version: "research-report-v2-context",
                                    template_sha256: "bd787b67…",
                                    rendered_sha256: "c9dfb213…",
                                    rendered_digest_note: "the first prompt sent; a
                                      schema-repair retry, if any, is not re-digested"},
                           model: {requested: "gemini-3.8-flash",
                                   returned: "gemini-3.8-flash-002"},
                           ranking_strategy: "released_v0_1_4",
                           literature_coverage: "incomplete",
                           evidence_sufficiency: "limited",
                           summary: "…",
                           validation_counts: {items_checked: 9, items_dropped: 1,
                                               excerpts_checked: 6, excerpts_verified: 5},
                           unavailable: {"provenance.run_dir": "excluded by policy"} }

snapshot_item   keyed (snapshot_id, kind, position) — 8 surviving rows; 4 shown.
                The dropped 4th published finding has NO row: see the warning below.
  kind published_evidence | position 1 | relationship supports
       | related_predictions ["-DCTPP1"] | evidence_refs ["E7"]
       | statement "…" | omission_reason —
  kind published_evidence | position 3 | relationship contextual
       | related_predictions ["+ALAS2","+GYPB","+HBZ"] | evidence_refs ["E3"]
       | statement — | omission_reason "statement withheld: cited source rights unreviewed"
  kind interpretation     | position 1 | relationship —   (not carried by this kind)
       | related_predictions ["-WDR43"] | evidence_refs ["E4","E5","E10"]
       | statement "…" | omission_reason —
  kind hypothesis         | position 2 | relationship —   (not carried by this kind)
       | related_predictions ["-RRP1B"] | evidence_refs ["E4","E10"]
       | statement — | omission_reason "statement, rationale and experiment withheld:
                                        cited source rights unreviewed"

snapshot_evidence  (2 of 12 shown; all 12 rows present, in original order)
  ordinal 1 | evidence_id E1 | source_key MED:42691027
            | citation {title, authors, journal, year} | identifiers {pmid, doi, url}
            | best_score 0.8412 | cited_by_items []          (uncited, visibly so)
            | rights_status unreviewed
            | rights_basis "no licence recorded upstream; open-access flag not retained"
            | field_actions {title: retain/display/export/share,
                             abstract: omit, excerpt: omit}
            | omissions "abstract and excerpt withheld: rights unreviewed"
  ordinal 4 | evidence_id E4 | source_key MED:41550318
            | citation {…} | identifiers {…} | best_score 0.7730
            | cited_by_items [(published_evidence,2), (interpretation,1), (hypothesis,2)]
            | rights_status permitted
            | rights_basis "article licence recorded at retrieval: CC BY 4.0"
            | rights_source "retrieval record" | rights_identifier "CC-BY-4.0"
            | rights_version "4.0" | attribution "…"
            | field_actions {title: retain/display/export/share,
                             excerpt: retain/display/export, share: no,
                             abstract: omit}
            | omissions "abstract withheld by default"

snapshot_warning
  source automatic_fixed | code literature_coverage_incomplete
    | action flagged
    | explanation "Some planned Europe PMC queries failed, were cut short or were not run,
       so relevant papers may be missing."
  source validation | code no_verified_excerpt
    | validation_location "published_evidence[3]"   (zero-based, before filtering —
                                                     NOT a displayed position)
    | action dropped_item
    | explanation "A statement was removed because none of its quotations could be verified
       in the retrieved material. The original wording, its relationship and its cited
       source are not retained. This does not show that no source exists elsewhere."
```

For comparison, the following warning belongs **only** to a reduced version of the
same example, assuming the unrecognized caveat is nonessential (§3.5).

```
snapshot_warning  (citation_provenance_only)
  source manifest_text | code artifact_limitation_not_recognized
    | action flagged
    | explanation "This imported artifact records a scientific limitation in its own words.
       The text is withheld from this reduced record. Open the artifact's manifest to read it."
```

Three items cite `E4`. Each reverse link identifies a kind and a position. The third
published finding keeps its link to `E3` even though the statement is withheld. The second
hypothesis omits its statement, rationale and proposed experiment. No item cites `E1`.
The fourth published finding failed validation. Its warning retains the original
validation coordinate and the snapshot has no item row for it. The separate reduced
example discloses the manifest caveat without copying its text.

## 5. Open questions for the project owner

Recorded as proposals. Rights approval and implementation approval are separate, and neither
is granted here.

1. **Generated narrative** (§3.6) — recommended disposition: hold both retention and sharing
   pending a documented basis for each use, and review embedded third-party text separately.
   If private retention is later approved while excerpts remain withheld, assess whether the
   permitted answer plus citation links actually meets E2.
2. **Verified quotations in shared exports** — recommended: default to omission; require a
   documented basis for the specific text and action, with attribution where applicable.
   Preserving a citation, or having verified text against a source, establishes no
   permission.
3. **Licence evidence at retrieval** (§1.7) — recommended: a separate scoped review later,
   recording source, applicable text, licence identifier or terms, version and provenance
   when available; keep existing unknowns unknown; never infer permission from open access.
   **No retrieval or schema change in 7C.**
4. **`fetch`, `save` and the template digest** (§3.4) — recommended: bind them to the
   in-memory generation when it is produced, preserving the five request fields and the
   existing report schema.
5. **Physical removal of the database file** (§3.11) — confirm whether it is wanted at all;
   if so, it needs its own design for exclusive access, clean closure and recovery.
6. **Platform destinations** (§3.10) — confirm the directories and the stance on sidecars and
   backups in `privacy-and-retention.md` §6.

The session store's `clear()` behaviour is **no longer** an open question for this phase
(§3.11): it is pinned, and any change to it is a separate review.

---

## 6. What this document does not establish

It does not establish that the full `saved_report` profile may lawfully retain publication
abstracts, verbatim excerpts or generated narrative; that is `privacy-and-retention.md`'s
subject and it remains partly unresolved. It does not authorize SQLite, any file format, any
migration or any user-facing control. And it proves nothing by itself: the properties above
become real only when the tests in `acceptance-tests.md` exist and pass.
