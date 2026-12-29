# Phase 7C.1 — privacy and retention for a saved investigation

**Nothing here is implemented.** This decides, field by field, what an opt-in local
investigation record may hold, what each export may carry, and on whose authority. Written
against `4dc9db1c56a74eca2a8001513477cf5d9d22e737`. Companion documents:
`architecture.md` (mechanics) and `acceptance-tests.md` (proof).

Throughout, **project choice** means a decision this project is making for itself and could
revisit; **legal requirement** means an obligation imposed by someone else's terms. Where
the answer is not established, it says so rather than resolving it.

---

## 1. Threat assumptions

What this design assumes, stated so the disclosure does not overclaim:

| Assumed | Not assumed |
|---|---|
| A single researcher's own computer, which they control | That the machine has no other users or processes |
| The filesystem honours owner-only permissions | That permissions survive copying, syncing or backup |
| The researcher chose to save, having read the preview | That they will remember what was saved later |
| The database is readable only by its owner's account | Any protection against an attacker with that account, root, or physical access |

Not in scope, and not claimed: encryption at rest, secure erasure, tamper evidence, and any
protection against malware or another user on a shared machine. `payload_sha256` detects
corruption; it is not a signature and cannot establish authorship or prevent a deliberate
edit.

A **loopback-only launch** (`server.address=127.0.0.1`) limits which hosts can reach the
Streamlit server. It says nothing about other users or processes on the same machine, and
nothing about a reverse proxy in front of it. The application cannot verify it. It is
therefore documentation, not a control, and the archive's own enablement flag is what gates
access.

**The absence of the hosted flag is not evidence of privacy.** `hosting_mode.is_hosted` is
opt-in (`app/hosting_mode.py:86-87`), so an unset `BIOCOPILOT_HOSTED` means only "not known
to be hosted". Neither a `localhost` address nor a locally entered personal key establishes
a private single-user installation either. The archive requires its own positive
enablement, and denies every operation — opening, listing, creating — in hosted, shared or
undetermined modes.

---

## 2. The field-by-field matrix

Columns: **Session** (in memory today), **Archive** (may the snapshot hold it),
**Reopen** (may the offline reader display it), **JSON** / **MD** (may the scoped exports
carry it), **Share** (may the researcher pass the export on).

`saved_report` and `citation_provenance_only` are the two content profiles from
`architecture.md` §3.6. Where they differ the cell says which.

### 2.1 Identity and envelope

| Field | Session | Archive | Reopen | JSON | MD | Share |
|---|---|---|---|---|---|---|
| `generation_id` (opaque, random) | yes | yes | yes | yes | yes | yes |
| `snapshot_id` (opaque, random) | — | yes | yes | yes | yes | yes |
| `envelope_version`, `schema_version`, `report_schema_version` | partly | yes | yes | yes | yes | yes |
| `display_name` (user-chosen) | — | yes | yes | yes | yes | yes |
| `generated_at_utc`, `saved_at_utc` | generated only | yes | yes | yes | yes | yes |
| `app_version` | — | yes | yes | yes | yes | yes |

The identifiers are random, not derived. A derived id would leak the question or the
settings into a field that is printed, copied and shared freely.

### 2.2 Question, settings and provenance

| Field | Session | Archive | Reopen | JSON | MD | Share |
|---|---|---|---|---|---|---|
| Original question text | yes | yes | yes | yes | yes | researcher's own |
| Effective `k`, `fetch`, `save`, `model`, `key_source` | request only | yes | yes | yes | yes | yes |
| `prediction_id`, origin, synthetic flag | yes | yes | yes | yes | yes | yes |
| `prediction_digest` (`cache_digest()`) | yes | yes | yes | yes | yes | yes |
| Artifact checksums from `provenance.file_sha256` | yes | yes | yes | yes | yes | yes |
| `provenance.model_id`, `accelerator`, `framework`, `decoding`, `max_new_tokens` | yes | yes | yes | yes | yes | yes |
| `provenance.source_commit`, `modified_since_commit` | yes | yes | yes | yes | yes | yes |
| `provenance.run_dir` | yes | **no** | — | no | no | no |
| `generation.requested_model`, `returned_model_version` | yes | yes | yes | yes | yes | yes |
| `generation.prompt_version` | yes | yes | yes | yes | yes | yes |
| Prompt **template** digest | not recorded | yes, captured at generation | yes | yes | yes | yes |
| Rendered-prompt digest (`generation.prompt_sha256`) | yes | yes | yes | yes | yes | yes |
| **Raw prompt text** | transient | **no** | — | no | no | no |
| `ranking_strategy` | yes | yes | yes | yes | yes | yes |
| `literature_coverage`, `incomplete_queries` | yes | yes | yes | yes | yes | yes |
| `europe_pmc_queries` (generated, not the question) | yes | yes | yes | yes | yes | yes |
| `index_size`, `index_model_id` | yes | yes | yes | yes | yes | yes |
| **Local filesystem paths** (index path, output directory, archive path) | yes | **no** | — | no | no | no |

Two notes. `fetch` and `save` are **not** in the report today
(`architecture.md` §1.4), so they must be captured in memory when the report is produced;
reconstructing them from the widgets at save time would record whatever the researcher last
clicked, not what produced the report. And `provenance.run_dir` is excluded as a project
choice even though it is repository-relative rather than a user path — the snapshot should
not grow a habit of carrying paths, and the artifact checksums identify the run precisely
without one.

### 2.3 Publication records

| Field | Session | Archive | Reopen | JSON | MD | Share |
|---|---|---|---|---|---|---|
| `evidence_id`, original ordinal | yes | yes | yes | yes | yes | yes |
| `source_key` (e.g. `MED:42691027`) | yes | yes | yes | yes | yes | yes |
| `pmid`, `pmcid`, `doi`, `url` | yes | yes | yes | yes | yes | yes |
| Title | yes | yes | yes | yes | yes | likely — see §4 |
| Authors, journal, year | yes | yes | yes | yes | yes | yes |
| `best_score`, `scores` | yes | yes | yes | yes | yes | yes |
| **Full abstract** | yes | **no by default** | — | no | no | no |
| **Verified excerpt** (one or two sentences, with citation) | yes | `saved_report` only, rights permitting | same | same | same | see §4 |
| `rights_status`, `rights_basis`, `attribution` | not recorded | yes | yes | yes | yes | yes |
| `permitted_fields`, `omissions` | — | yes | yes | yes | yes | yes |

**Every one of the 12 publication records in the committed example carries no licence,
rights or open-access field** — verified by reading
`app/examples/myc_k562_step3_report.json`. That is not an oversight in the example: the
field does not exist. `europe_pmc.parse_result` reads `isOpenAccess`
(`src/retrieval/europe_pmc.py:85`), and `evidence.select_evidence` drops it when it builds
`RetrievedEvidence` (`src/pipelines/evidence.py:357-371`). No per-article **licence** is
parsed anywhere in the repository.

So a save path starting from a finished report has **no rights information at all**. The
consequences are decided here:

- The default `rights_status` is **`unknown`**, with `rights_basis` recording *why* — "no
  licence recorded upstream; open-access flag not retained" — rather than leaving it blank.
- `unknown` withholds abstract and excerpt text and keeps the citation. The record stays in
  its original position with its identifiers and an explicit omission note, so the
  bibliography is complete even where the text is not.
- `conflicting` — sources disagreeing about a record's rights — is treated as `unknown`, not
  resolved by preferring the more permissive. It is recorded as `conflicting` so a reader
  can see that it was not simply missing.
- **No live lookup on save or on reopen.** Reopening must work with no network
  (`architecture.md` §3.8), and a save must not make a request the researcher did not ask
  for. Rights are whatever was recorded when the literature was retrieved, or `unknown`.

**Do not infer permission** from the open-access flag, the presence of a DOI, or a
free-to-read URL. `docs/licensing.md:148-153` states the position this follows: EMBL-EBI's
terms leave third-party rights in place, Europe PMC's content is distributed under licences
that "differ article by article", and **API access is not treated as a grant to
redistribute abstracts**.

### 2.4 Generated text

| Field | Session | Archive | Reopen | JSON | MD | Share |
|---|---|---|---|---|---|---|
| `summary` | yes | `saved_report` only | same | same | same | **unresolved, §4** |
| `interpretations[]`, `hypotheses[]` (statement, rationale, proposed experiment) | yes | `saved_report` only | same | same | same | **unresolved, §4** |
| `limitations[]`, `automatic_limitations[]` | yes | `saved_report` only | same | same | same | unresolved |
| `published_evidence[].statement` | yes | `saved_report` only | same | same | same | unresolved |
| `evidence_sufficiency` | yes | both profiles | yes | yes | yes | yes |

The generated narrative is the substantive answer. Without it a record cannot reproduce the
work, which is why `citation_provenance_only` is named a fallback and not a success.

One risk the matrix cannot settle: generated narrative may itself **reproduce source text**.
The excerpts are quoted deliberately and are verified against their sources
(`src/pipelines/validation.py:156-177`), but a summary or interpretation can paraphrase
closely or quote without marking it. Before `saved_report` ships, the narrative fields need
a review for reproduced source text, and the acceptance tests include a check for it
(`acceptance-tests.md`, R-4 group).

### 2.5 Validation

| Field | Session | Archive | Reopen | JSON | MD | Share |
|---|---|---|---|---|---|---|
| `items_checked`, `items_dropped`, `excerpts_checked`, `excerpts_verified` | yes | yes | yes | yes | yes | yes |
| `relationship_counts` | yes | yes | yes | yes | yes | yes |
| Issue `kind` (code), `location`, `action` | yes | yes | yes | yes | yes | yes |
| Fixed per-code explanation | — | yes | yes | yes | yes | yes |
| **Issue `detail`** | yes | **no** | — | no | no | no |

`ValidationIssue.detail` holds rejected model output verbatim, up to 160 characters:
`ex.quote[:160]` for a too-short excerpt, `f"{ex.evidence_id}: {ex.quote[:160]}"` for one
not found in its source, and a de-referenced statement for a dropped item
(`src/pipelines/validation.py:156-177`). Text rejected *because it was found in no source*
is by construction text the model produced without one. Keeping it on disk would retain
unverified assertions about biology alongside a record that otherwise consists of checked
material.

The code, location and action are structured and carry the meaning. The explanation comes
from a fixed table keyed by code, so the reader learns why the warning matters without the
raw text. The counts are described in the reader as **checks made at generation time**: a
record whose source text was withheld **cannot be rechecked offline**, and the reader says
so rather than implying the verification is live.

### 2.6 Never stored, anywhere

Session dumps. Provider objects. Any credential, from any source, including values read
from the environment or a Streamlit secret. Raw exception objects and exception chains. Raw
provider error text. Retrieval error strings. Unreviewed dictionaries carried through
wholesale. Shared-cache serving objects. The shared cache itself.

`docs/phase7b/phase7c-readiness.md` ("Credential exclusion") sets the rule this follows: a
stored record is **rejected** if it carries anything other than permitted fields, rather
than being cleaned up on the way in. Validation is an allowlist applied to **every nested
field, including dictionary keys**, because `generation.settings` and
`provenance.file_sha256` are open mappings. Unsafe content is refused before any database
operation, and the refusal message does not echo the offending value.

Phase 7B.1 is the precedent for the last point: a diagnostic that was shortened upstream is
withheld rather than repaired, because a fragment of a credential is still a fragment
(`docs/phase7b/provider-diagnostic-retention.md`).

---

## 3. Indirect copies

Saving one report is not the only way text reaches disk. The disclosure must name all of
them, because deletion reaches only the first:

| Copy | Created by | Reached by archive deletion |
|---|---|---|
| The archive database | an explicit save | **yes** |
| SQLite journal / WAL / temporary files | the database engine | only while the database exists; see §6 |
| Browser downloads (JSON, Markdown) | the existing download buttons | **no** |
| `data/reports/` | `scripts/research_report.py` | **no** |
| `data/index` | the `save` request setting | **no** — and it is a different retention |
| Backups, file sync, Time Machine | the operating system | **no** |
| Screenshots, copy-paste | the researcher | **no** |

The literature index deserves a sentence of its own. It retains **abstracts**, not reports,
it is controlled by a different setting (`app/controller.py:1013-1018`), and it is
git-ignored (`docs/data-privacy.md:115-117`). Deleting every saved investigation does not
touch it, and clearing it does not touch them.

---

## 4. Rights, and what is not established

Primary sources, with the dates this project read them. Where a date is this project's
earlier review, it is marked as such rather than re-asserted as current.

| Source | What it says that bears on retention | Read |
|---|---|---|
| [Europe PMC copyright](https://europepmc.org/Copyright) | Material is "provided by the respective publishers or authors"; almost all is under copyright; "the respective copyright holders retain rights for reproduction, redistribution and reuse"; reuse beyond fair use "requires the written permission of the copyright owners". Content served through its services is under licences that **differ article by article**. | 2026-12-11, in `docs/licensing.md:144-152` |
| [EMBL-EBI terms of use](https://www.ebi.ac.uk/about/terms-of-use/) | Adds no restrictions of its own but leaves third-party rights in place and expects attribution; specific resources carry their own restrictions. | revised 14 October 2026; read 2026-12-11 |
| [NLM data download guidance](https://www.nlm.nih.gov/databases/download.html) | Flags potential copyright in publication abstracts. | cited by the brief; **not independently re-read for this phase** |
| [Gemini API additional terms](https://aistudio.google.com/docs/terms) | Address ownership of generated output. | last read 2026-12-11, in `docs/licensing.md:86` |
| [Google APIs terms §5(e)](https://developers.google.com/terms) | Address permanent copies and databases, subject to permission or applicable law. | cited by the brief; **not independently re-read for this phase** |
| [`docs/licensing.md`](../licensing.md) | This project's own review, including the abstracts assessment at lines 142-182. | 2026-12-11 |

**Two honest limits on the above.** The brief reports that the main Europe PMC copyright page
was unavailable to its review and that a development mirror was used instead. This phase did
**not** re-read any external page: no network request was made, as the scope requires. Every
external claim here is therefore sourced to `docs/licensing.md`'s dated review or marked as
not re-read. **Before `saved_report` ships, the main Europe PMC copyright text and the two
Google terms pages must be re-read and the dates updated.** A development mirror is not an
acceptable basis for a clearance decision.

### What follows for retention

**Settled, as project choices:**

- Abstracts are **omitted by default** from any saved record. This is stricter than what
  `docs/licensing.md:169-173` concludes for a researcher's own local reports, and
  deliberately so: a database is a different artifact from a transient session, and the
  default should be the one that needs no clearance.
- Source text is omitted wherever there is no documented basis to keep it (§2.3).
- The short verified excerpts are the one quotation this project already treats as
  defensible — "short quotations used for citation and verification", one or two sentences
  each, always shown with their citation (`docs/licensing.md:129-134`) — and the committed
  example's five excerpts measure 190–256 characters, which this review confirmed directly.
  Retaining them in a private local record for the researcher's own verification is a
  continuation of that position, **not** a new permission, and it does not extend to
  onward sharing.

**Not established, and flagged for the owner:**

1. **Whether the generated narrative may be retained and shared.** The Gemini additional
   terms address ownership of generated output and the Google APIs terms address permanent
   copies and databases. How they apply to *this* content — generated text that
   incorporates third-party abstracts as input, stored privately, then possibly exported —
   is a question for the project owner. The recommendation is conservative: retain in a
   private local record, do not present the export as cleared for publication.
2. **Whether excerpts may travel in a shared export.** Retention for personal verification
   and redistribution are different acts. Until this is answered, the export carries a
   plain notice that onward sharing of quoted material needs per-article clearance, as the
   README and `docs/tutorial.md` already say for current exports
   (`docs/licensing.md:172-174`).
3. **Whether a per-article licence should be captured at retrieval.** Doing so would change
   `src/retrieval/europe_pmc.py` and `src/pipelines/evidence.py` — a pipeline change needing
   its own approval (`architecture.md` §3.11). Not doing so means `rights_status` is
   permanently `unknown` for every record and the text that depends on it is permanently
   withheld. **This is the decision that determines whether `saved_report` can ever carry
   excerpts.** It is the single most consequential open question in this phase.

Nothing in this document claims a permission that has not been verified. Where the answer is
"we do not know", the retention default is to withhold.

---

## 5. Personal-key mode

A report generated with a locally entered personal key is **eligible**, provided the same
archive enablement holds. The key itself never reaches the record: it is held in the browser
session only (`app/views.py:852`, `app/content.py:123`), it is passed to the provider's own
client and nowhere else, and Phase 7B.1 removed the last place a classified failure could
retain provider-side state across requests
(`docs/phase7b/provider-diagnostic-retention.md`).

What the record keeps is `key_source` — `"local_environment"` or the personal equivalent —
never the value, never a prefix, never a fingerprint. The acceptance tests look for
synthetic key markers in the stored bytes, in both exports, in logs and in error paths,
with a positive control proving the marker was present in the input
(`acceptance-tests.md`, R-5 group). A saved record must also never be attributed to a key:
two researchers using the same installation with different keys produce records that differ
by `key_source` at most.

---

## 6. Location, permissions and deletion

**Destinations**, proposed, outside the repository and outside any synced folder by default:

| Platform | Directory |
|---|---|
| macOS | `~/Library/Application Support/PerturbEvidence/` |
| Linux | `$XDG_DATA_HOME/perturbevidence/`, else `~/.local/share/perturbevidence/` |
| Windows | `%LOCALAPPDATA%\PerturbEvidence\` |

Created with owner-only permissions (`0700` directory, `0600` file on POSIX). Windows ACL
behaviour differs and the documentation must say so plainly rather than imply parity. If the
directory cannot be created with those permissions, the archive **refuses to open** and
says why; it does not fall back to a weaker location.

**Sidecars.** SQLite writes journal or WAL files beside the database, and temporary files
during some operations. They can contain recently written data
(<https://sqlite.org/tempfiles.html>, <https://sqlite.org/transactional.html>). The
disclosure names them, and deletion removes them along with the database when everything is
deleted.

**What deletion is, and is not.** Deleting a record removes its snapshot row, its evidence
rows, its warning rows and any pointer to it, within one transaction. Deleting everything
removes the database and its sidecars. Neither reaches the copies in §3, and neither is
secure erasure: the bytes may persist in free space, in a backup, or on the underlying
device. **No secure-erasure or encryption claim is made**, here or in the interface.

**Separate actions.** Clearing the session, deleting a saved investigation, deleting all
saved investigations, clearing the literature index and deleting downloaded files are five
different things with five different confirmations. None implies another.

---

## 7. User-facing text that will need updating

Identified now, changed in 7C.3, not here:

| Location | Current claim | Why it will need changing |
|---|---|---|
| `docs/data-privacy.md:113-114` | reports "live in your **browser session** only. Closing the tab discards them; nothing is written to disk unless you press a download button" | would be false on an enabled installation |
| `docs/data-privacy.md:118-120` | "**Local installs cache nothing** … each report lives in your browser session (or in `data/reports/` …) and nowhere else" | needs the archive as a third, opt-in place |
| `docs/data-privacy.md:111` ("What this project stores") | the section as a whole | needs an archive entry: location, fields, retention, deletion |
| `docs/install.md:154` | the retention table | needs an archive row |
| `docs/licensing.md` asset inventory | "what is committed, and under what" | a local archive is not committed, but the abstract/excerpt retention assessment needs an archive row |
| `README.md` | the privacy summary | one sentence, default-off |
| `app/content.py`, `app/views.py` | in-app retention wording | the save preview must state location, fields, omissions and deletion limits **before** the first save |

The save preview is the most important of these. It must show the destination, the display
name, the fields to be included, what is being **omitted and why**, and what deletion cannot
reach — and it must be cancellable without creating any file.

---

## 8. Summary of decisions

| # | Decision | Kind |
|---|---|---|
| 1 | Default off; hosted, shared and undetermined modes deny every operation | project choice, from the roadmap contract |
| 2 | Enablement is positive and explicit; the absence of the hosted flag proves nothing | project choice, forced by `is_hosted` being opt-in |
| 3 | Abstracts omitted by default | project choice, stricter than §4 requires |
| 4 | `rights_status` defaults to `unknown`; `unknown` withholds text and keeps the citation | project choice, forced by no rights data existing |
| 5 | `conflicting` is treated as `unknown`, and recorded as `conflicting` | project choice |
| 6 | No network request on save or reopen | requirement, from the roadmap contract |
| 7 | `ValidationIssue.detail` never stored | project choice, on the evidence in §2.5 |
| 8 | No credential, path, raw error or session dump, enforced by an allowlist that validates nested keys | requirement |
| 9 | Narrative retention conservative pending the owner's decision | **unresolved** |
| 10 | Excerpt sharing not cleared; retention for personal verification only | **unresolved** |
| 11 | Per-article licence capture deferred to an explicit decision | **unresolved**, and decisive for `saved_report` |
| 12 | No encryption, secure-erasure or tamper-evidence claim | project choice, stated as a limit |
