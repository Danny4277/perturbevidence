# Phase 7C.1 — privacy and retention for a saved investigation

**Nothing here is implemented.** This decides, field by field **and action by action**, what
an opt-in local investigation record may hold, what each export may carry, and on whose
authority. Written against `4dc9db1c56a74eca2a8001513477cf5d9d22e737`. Companion documents:
`architecture.md` (mechanics) and `acceptance-tests.md` (proof).

Throughout, **project choice** means a decision this project is making for itself and could
revisit; **legal requirement** means an obligation imposed by someone else's terms. Where
the answer is not established, it says so rather than resolving it. **No rights clearance is
granted by this document.**

Revised 2026-12-29 after independent review of the first draft. Corrections to the first
draft are marked **[corrected]**.

---

## 1. Who may open an archive, and what is actually established

The supported installation is defined in `architecture.md` §3.2 by four operator-controlled
inputs, all of which must hold: a **positive single-user declaration**, **explicit
enablement**, a **private destination**, and a **supported loopback-only launch**. Repeated
here is the part that matters for disclosure — **which of them the application can check**:

| Input | Checked by the app? |
|---|---|
| single-user declaration | **No.** It reads the declaration; it cannot verify the claim. |
| explicit enablement | Yes, the value only. |
| private destination | **Partly.** It can create `0700`/`0600` and verify the mode it set on POSIX. It cannot verify ACL equivalence on Windows, and cannot tell whether the path is synced or backed up. |
| loopback-only launch | **No.** It cannot see its own bind address reliably, a reverse proxy in front of it, or other local users and processes. |

**[corrected]** The first draft treated the enablement flag as the gate and mentioned
loopback only as a caveat. That understated the problem. Streamlit runs the application on
the server and serves every connected browser from one process
(<https://docs.streamlit.io/develop/concepts/architecture/architecture>; the project
supports Streamlit 1.50 and later, `pyproject.toml:14`), so **a flag and a directory cannot
tell whether other people can reach the server**. A personal API key changes who pays for
generation and provides **no isolation whatever** between two readers of the same database.

The archive is a convenience for a single trusted researcher. **It is not a security
boundary**, and the disclosure must say so in those words.

### Threat assumptions

| Assumed | Not assumed |
|---|---|
| A single researcher's own computer, which they control | That the machine has no other users or processes |
| The operator's single-user declaration is truthful | That the app verified it |
| The filesystem honours owner-only permissions | That permissions survive copying, syncing or backup |
| The researcher chose to save, having read the preview | That they will remember what was saved later |

Not in scope, and not claimed: encryption at rest, secure erasure, tamper evidence, and any
protection against malware, another user on a shared machine, or anyone with the owner's
account or physical access. `record_digest` detects accidental corruption; it is **not** a
signature, establishes no authenticity, and can be recomputed by anyone who edits the file.

**The absence of the hosted flag is not evidence of privacy.** `hosting_mode.is_hosted` is
true only for `("1", "true", "on", "yes")` (`app/hosting_mode.py:56, 86-87`), so both a
missing flag and a malformed one mean "not known to be hosted". The archive requires its own
positive enablement, fails **closed** on a malformed value, denies in hosted, shared, proxied
and undetermined modes alike, and applies the same gate to opening, listing, reading,
exporting, deleting and migrating.

**[corrected] And the existing reader cannot carry that gate.** The first draft said the
environment wins over a Streamlit secret and that precedence "never resolves in the permissive
direction". Exercising the real helpers shows otherwise: with `BIOCOPILOT_HOSTED` set to `0`
or `maybe` in the environment and `1` in secrets, `is_hosted` returns **false** — a positive
hosted indication is silently lost. An explicitly empty environment value falls through to the
secrets value, and an unreadable secrets store is indistinguishable from a missing one. The
archive therefore resolves its own configuration, keeping each source's state distinct and
denying unresolved conflicts before any filesystem access; `architecture.md` §3.2 sets out the
seven rules, and no existing hosting behaviour changes.

---

## 2. The field-by-field matrix

**[corrected]** The first draft gave one permission per field. That cannot express "may keep
locally, may not redistribute", so each field now carries a decision **per action**:
`retain` (hold it at all), `display` (the offline reader), `export_json`, `export_md`, and
`share` (passing it to another person). Stored with each decision: the basis, required
attribution, any restriction, the policy version, and the reason for omission.

Columns below: **Session** (in memory today), **Retain**, **Display**, **JSON** / **MD** (the
researcher's own scoped exports), **Share**.

`saved_report` and `citation_provenance_only` are the two content profiles from
`architecture.md` §3.6 (see there). Where they differ the cell says which.

### 2.1 Identity and envelope

| Field | Session | Retain | Display | JSON | MD | Share |
|---|---|---|---|---|---|---|
| `generation_id`, `snapshot_id` (opaque, random) | partly | yes | yes | yes | yes | yes |
| `envelope_version`, `schema_version`, `policy_version`, `report_schema_version` | partly | yes | yes | yes | yes | yes |
| `display_name` (user-chosen free text) | — | yes | yes | yes | yes | yes |
| `generated_at_utc`, `saved_at_utc` | generated only | yes | yes | yes | yes | yes |
| `created_by_app_version`, `written_by_app_version` | — | yes | yes | yes | yes | yes |

The identifiers are random, not derived. A derived id would leak the question or the
settings into a field that is printed, copied and shared freely. `display_name` is
user-authored free text and is therefore scanned like any other free text (§2.7).

### 2.2 Question, settings and provenance

| Field | Session | Retain | Display | JSON | MD | Share |
|---|---|---|---|---|---|---|
| Original question text | yes | yes | yes | yes | yes | researcher's own |
| Effective `k`, `model`, `key_source` | report | yes | yes | yes | yes | yes |
| Effective `fetch`, `save` | request only | yes, captured at generation | yes | yes | yes | yes |
| `prediction_id`, `origin` (`reference`/`artifact`), synthetic flag | yes | yes | yes | yes | yes | yes |
| `prediction_digest` (`cache_digest()`) | yes | yes | yes | yes | yes | yes |
| `provenance.file_sha256` checksums | yes | yes | yes | yes | yes | yes |
| `provenance.model_id`, `accelerator`, `framework`, `decoding`, `max_new_tokens` | yes | yes | yes | yes | yes | yes |
| `provenance.source_commit`, `modified_since_commit` | yes | yes | yes | yes | yes | yes |
| `provenance.run_dir` | yes | **no** | — | no | no | no |
| `generation.requested_model`, `returned_model_version` | yes | yes | yes | yes | yes | yes |
| `generation.prompt_version` | yes | yes | yes | yes | yes | yes |
| Prompt **template** digest | not recorded | yes, captured at generation | yes | yes | yes | yes |
| Rendered-prompt digest (`generation.prompt_sha256`) | yes | yes, **labelled** | yes | yes | yes | yes |
| **Raw prompt text** | transient | **no** | — | no | no | no |
| `ranking_strategy`, `index_size`, `index_model_id` | yes | yes | yes | yes | yes | yes |
| `literature_coverage`, `incomplete_queries` | yes | yes | yes | yes | yes | yes |
| `europe_pmc_queries` (generated, not the question) | yes | yes | yes | yes | yes | yes |
| **Local filesystem paths** (index path, output directory, archive path) | yes | **no** | — | no | no | no |

**[corrected]** Only `fetch` and `save` are absent from the generated record: `k` and
`key_source` are in `generation.settings` and `model` is `generation.requested_model`
(`architecture.md` §1.4). The first draft listed four missing fields.

The rendered digest is retained **with a label**, because it is assigned once from the first
prompt sent and is not updated by a schema-repair retry (`architecture.md` §1.5). It is
recorded as "the first prompt sent", not as "the prompt that produced this report".

`provenance.run_dir` is excluded as a project choice even though it is repository-relative
rather than a user path — the snapshot should not grow a habit of carrying paths, and the
artifact checksums identify the run precisely without one.

### 2.3 Structure: items, relationships and links

**[corrected]** The first draft kept an ordered bibliography and aggregate counts, and would
have lost the item-to-source link whenever the quotation was withheld. Verified against a
copy of the committed fixture: swapping the E7 and E3 associations between items 1 and 3
leaves the ordered 12 publications, the five cited ids and the relationship totals identical
while the meaning changes (`architecture.md` §1.8).

| Field | Session | Retain | Display | JSON | MD | Share |
|---|---|---|---|---|---|---|
| Item `kind` and one-based `position` within that kind | implicit | yes, **both profiles** | yes | yes | yes | yes |
| Published finding `relationship` | yes | yes, **both profiles** | yes | yes | yes | yes |
| Item `related_predictions` | yes | yes, **both profiles** | yes | yes | yes | yes |
| Item `evidence_refs`, in original order | via excerpts | yes, **both profiles**, **whether or not the quotation is retained** | yes | yes | yes | yes |
| Item `statement` | yes | `saved_report` only, rights permitting | same | same | same | **unresolved, §4** |
| `omission_reason` per item | — | yes, both profiles | yes | yes | yes | yes |
| Interpretation / hypothesis `related_predictions`, `evidence_ids` | yes | yes, **both profiles** | yes | yes | yes | yes |
| Interpretation / hypothesis text, rationale, proposed experiment | yes | `saved_report` only | same | same | same | **unresolved, §4** |
| `cited_by_items` as `(kind, position)` pairs | implicit | yes, both profiles | yes | yes | yes | yes |

The structure is the part the reduced profile keeps. A `citation_provenance_only` record
still shows that item 3 was `contextual`, concerned `+ALAS2`, `+GYPB`, `+HBZ`, and rested on
`E3` — with the statement itself withheld and the reason given. Repeated sources, uncited
records, incomplete coverage and weak evidence are all representable, and `cited_by_items`
makes an uncited record visibly uncited rather than merely absent from a list.

### 2.4 Publication records

| Field | Session | Retain | Display | JSON | MD | Share |
|---|---|---|---|---|---|---|
| `evidence_id`, original ordinal | yes | yes | yes | yes | yes | yes |
| `source_key` (e.g. `MED:42691027`) | yes | yes | yes | yes | yes | yes |
| `pmid`, `pmcid`, `doi`, `url` | yes | yes | yes | yes | yes | yes |
| **Title** | yes | yes | yes | yes | yes | **see below** |
| Authors, journal, year | yes | yes | yes | yes | yes | yes |
| `best_score`, `scores` | yes | yes | yes | yes | yes | yes |
| **Full abstract** | yes | **no by default** | — | no | no | no |
| **Verified excerpt** | yes | `saved_report` only, `permitted` rights only | same | same | same | **no — §4** |
| `rights_status`, `rights_basis`, `rights_source`, `rights_identifier`, `rights_version`, `attribution` | not recorded | yes | yes | yes | yes | yes |
| `field_actions`, `omissions` | — | yes | yes | yes | yes | yes |

**Titles, treated explicitly.** A title is a short factual identifier, it is part of every
normal bibliographic citation, and the project already publishes titles in committed
examples under the retrieval terms (`docs/licensing.md:129-134`). Titles are therefore
retained, displayed and exported as citation metadata. Sharing a **bibliography** of titles
with their identifiers is treated as ordinary citation practice; this is a **project
choice**, resting on the same basis as the existing examples, not a claim that any title may
be reproduced for any purpose.

**Every one of the 12 publication records in the committed example carries no licence,
rights or open-access field** — verified by reading
`app/examples/myc_k562_step3_report.json`. The field does not exist.
`europe_pmc.parse_result` reads `isOpenAccess` (`src/retrieval/europe_pmc.py:85`), and
`evidence.select_evidence` drops it when it builds `RetrievedEvidence`
(`src/pipelines/evidence.py:357-371`). No per-article **licence** is parsed anywhere.

So a save path starting from a finished report has **no rights information at all**:

- The default is **`unreviewed`** — nobody has looked — distinguished from `unknown`, where
  a lookup happened and returned nothing. Both withhold.
- `unknown`, `conflicting`, `restricted` and `unreviewed` **all withhold the dependent
  text** and keep the citation, the ordinal and an explicit omission note.
- `conflicting` — sources disagreeing — is **never** resolved by preferring the more
  permissive, and is recorded as `conflicting` so a reader can see it was not merely missing.
- **No live lookup on save or on reopen.** Reopening must work with no network
  (`architecture.md` §3.9), and a save must not make a request the researcher did not ask
  for.
- **Open access is not a licence.** Permission is never inferred from the open-access flag,
  the presence of a DOI, or a free-to-read URL.

`docs/licensing.md:148-153` states the position this follows: EMBL-EBI's terms leave
third-party rights in place, Europe PMC's content is distributed under licences that
"differ article by article", and **API access is not treated as a grant to redistribute
abstracts**.

### 2.5 Generated text

| Field | Session | Retain | Display | JSON | MD | Share |
|---|---|---|---|---|---|---|
| `summary` | yes | `saved_report` only | same | same | same | **unresolved, §4** |
| Interpretations, hypotheses (statement, rationale, experiment) | yes | `saved_report` only | same | same | same | **unresolved, §4** |
| `limitations[]` — **model-authored** | yes | `saved_report` only | same | same | same | unresolved |
| `automatic_limitations[]`, the **code-authored** part | yes | **both profiles**, as reviewed codes with fixed descriptions | yes | yes | yes | yes |
| `automatic_limitations[]`, the **manifest-supplied** part — an artifact's own `scientific_limitations` (`src/pipelines/prediction_artifacts.py:256-259`) | yes | `saved_report` only as text; the reduced profile keeps a **fixed disclosure of the omission**, or declines the save when the caveat is essential | same | same | same | unresolved |
| `evidence_sufficiency` (`sufficient`/`limited`/`insufficient`) | yes | both profiles | yes | yes | yes | yes |

**[corrected], twice.** The first draft put all limitations in `saved_report` only, leaving
the reduced record with no caveats while `acceptance-tests.md` B-9 required them. The second
draft fixed that by treating everything "automatic" as code-authored — which is also wrong.
`automatic_limitations` takes a `prediction_limitations` argument
(`src/pipelines/research_pipeline.py:241-258`), and for an imported artifact those are the
manifest's `scientific_limitations`: **free text written by whoever produced the artifact**,
documented as "Rendered, never summarized". So the list has two authorities in it, and only
the code-authored part is safe for the reduced profile. Raw manifest text never enters it;
`architecture.md` §3.5 sets out the four warning sources and when a save is declined instead.
Model-authored limitations stay with the rest of the narrative.

One risk the matrix cannot settle: generated narrative may itself **reproduce source text**.
The excerpts are quoted deliberately and verified against the retrieved material
(`src/pipelines/validation.py:151-177`), but a summary or interpretation can paraphrase
closely or quote without marking it. Before `saved_report` ships, the narrative fields need
a review for reproduced third-party text, separate from the ownership question
(`acceptance-tests.md` D-7).

### 2.6 Validation warnings

| Field | Session | Retain | Display | JSON | MD | Share |
|---|---|---|---|---|---|---|
| `items_checked`, `items_dropped`, `excerpts_checked`, `excerpts_verified` | yes | yes | yes | yes | yes | yes |
| `relationship_counts` | yes | yes | yes | yes | yes | yes |
| Validation issue with `source` set to `validation`, `code`, `validation_location` and `action` | partly | yes | yes | yes | yes | yes |
| Fixed, reviewed per-code explanation | — | yes | yes | yes | yes | yes |
| **Issue `detail`** | yes | **no** | — | no | no | no |

**[corrected]** The first draft said `ValidationIssue.detail` is bounded at 160 characters.
It is not. The `excerpt_too_short` branch passes `ex.quote` **entire and unsliced**
(`src/pipelines/validation.py:161`); only `excerpt_not_in_source` (`:164-168`) and
`no_verified_excerpt` (`:174-176`) slice to 160. The detail is of **unbounded length**, which
strengthens the case for excluding it entirely.

**[corrected]** The first draft also said text rejected because it was found in no source is
"by construction text the model produced without a source". The check is against the
**retrieved material for this run** (`self.sources`). A missing match shows the quotation
could not be verified *here* — not that no source exists anywhere. The fixed explanation
stored with the code says exactly that.

The counts are described in the reader as **checks made at generation time**: a record whose
source text was withheld **cannot be rechecked offline**, and the reader says so rather than
implying the verification is live.

**A dropped item leaves a count and a caveat, not a record.** Verified with the real
validator: a rejected item between two retained ones, run twice with different relationships
and different cited sources, yields identical cleaned reports and identical summaries once
`detail` is excluded. Its relationship and cited source are **unrecoverable**, so nothing
retains them. Preserve the original `location` in `validation_location`. For indexed paths,
the index is zero-based and precedes filtering (`src/pipelines/validation.py:152`). Label
that coordinate separately from the one-based position in the cleaned list.

### 2.7 Never stored, anywhere

Session dumps. Provider objects. Any credential, from any source, including values read from
the environment or a Streamlit secret. Raw exception objects and exception chains. Raw
provider error text. Retrieval error strings. Unreviewed dictionaries carried through
wholesale. Shared-cache serving objects. The shared cache itself. Patient data and other
confidential material, which the preview must also exclude and which the project's
restriction to public, non-clinical research already forbids upstream.

`docs/phase7b/phase7c-readiness.md` ("Credential exclusion") sets the rule this follows: a
stored record is **rejected before any database operation** if it carries anything other
than permitted fields, rather than being cleaned up on the way in, and the refusal does not
echo the offending value.

Validation is an allowlist applied to **every nested field, including dictionary keys**,
because `generation.settings` and `provenance.file_sha256` are open mappings. It also covers
the places free text can hide (this section, §2.7, is the reference for that scanning): the
user-chosen `display_name`, warning coordinate strings,
`omission_reason` text, link and identifier fields, and any `rights_basis` note.

**The limit of detection, stated honestly.** Scanning finds values it has patterns for —
known key shapes, the synthetic markers the tests plant, the process's own configured
secrets. It cannot detect an arbitrary secret a researcher typed into a question or a display
name. The allowlist is the real control; scanning is a check on the allowlist, not a
substitute for it, and the documentation does not promise that arbitrary secrets are caught.

Phase 7B.1 is the precedent for refusing rather than repairing: a diagnostic that was
shortened upstream is withheld, because a fragment of a credential is still a fragment
(`docs/phase7b/provider-diagnostic-retention.md`).

---

## 3. Indirect copies

Saving one report is not the only way text reaches disk. The disclosure must name all of
them, because deletion reaches only the archive's own rows:

| Copy | Created by | Reached by archive deletion |
|---|---|---|
| Saved rows in the archive database | an explicit save | **yes** |
| The database file itself | the first save | **no** — "delete all" empties it and leaves it in place (`architecture.md` §3.11) |
| SQLite journal / WAL / temporary files | the database engine | not separately; they are database state, not a cache, and are never removed by hand |
| Browser downloads (JSON, Markdown) | the existing download buttons | **no** |
| `data/reports/` | `scripts/research_report.py` | **no** |
| `data/index` | the `save` request setting | **no** — and it is a different retention |
| Backups, file sync, Time Machine | the operating system | **no** |
| Screenshots, copy-paste | the researcher | **no** |

The literature index deserves a sentence of its own. It retains **abstracts**, not reports,
it is controlled by a different setting (`app/controller.py:1013-1018`), and it is
git-ignored. Deleting every saved investigation does not touch it, and clearing it does not
touch them.

---

## 4. Rights, and what is not established

Primary sources, with the dates this project read them. Where a date is this project's
earlier review, it is marked as such rather than re-asserted as current.

| Source | What it says that bears on retention | Read |
|---|---|---|
| [Europe PMC copyright](https://europepmc.org/Copyright) | Material is "provided by the respective publishers or authors"; almost all is under copyright; copyright holders retain rights for reproduction, redistribution and reuse; content served through its services is under licences that **differ article by article**. | 2026-12-11, in `docs/licensing.md:144-152` |
| [EMBL-EBI terms of use](https://www.ebi.ac.uk/about/terms-of-use/) | Adds no restrictions of its own but **preserves third-party rights** and expects attribution. | revised 14 October 2026; read 2026-12-11; **re-checked by the independent reviewer 2026-12-29** |
| [NLM data download guidance](https://www.nlm.nih.gov/databases/download.html) | **Flags possible copyright in publication abstracts.** | **re-checked by the independent reviewer 2026-12-29** |
| [Gemini API additional terms](https://aistudio.google.com/docs/terms) | Address **ownership of original output**. | last read 2026-12-11 (`docs/licensing.md:86`); **re-checked by the reviewer 2026-12-29** |
| [Google APIs terms §5(e)](https://developers.google.com/terms) | **Restrict database creation, permanent copying and redistribution of returned content**, subject to permission or applicable law. | **re-checked by the independent reviewer 2026-12-29** |
| [`docs/licensing.md`](../licensing.md) | This project's own review, including the abstracts assessment at lines 142-182. | 2026-12-11 |

**Three honest limits on the above.**

1. **No external page was read in this phase.** Phase 7C.1 made no network request, as its
   scope requires. The 2026-12-29 re-checks in the table are the **independent reviewer's**
   and are attributed to them; they are not this phase's own verification and are not
   attributed to any network activity of Claude's.
2. **The main Europe PMC copyright page remained unavailable to the reviewer**, as it was to
   the earlier review. That verification stays **open**. A development mirror is not an
   acceptable basis for a clearance decision.
3. The reviewer's own conclusion is recorded as given: **these provisions alone do not settle
   the particular uses proposed here.** Nothing in this document is legal clearance.

Google APIs terms §5(e) deserves one line of its own, because it is the most directly
on-point provision found so far: it speaks to exactly the act proposed — creating a permanent
local database of content returned by an API. That it is subject to permission or applicable
law is why the question is open rather than closed in either direction.

### What follows for retention

**Settled, as project choices:**

- Abstracts are **omitted by default** from any saved record. This is stricter than what
  `docs/licensing.md:169-173` concludes for a researcher's own local reports, and
  deliberately so: a database is a different artifact from a transient session, and the
  default should be the one that needs no clearance.
- Source text is omitted wherever there is no documented basis to keep it (§2.4).
- Titles and identifiers are retained and exported as citation metadata (§2.4).
- Structure — positions, relationships, prediction links and evidence references — is
  retained in **both** profiles (§2.3), because it is this project's own derived record of
  which source supported which claim, not third-party text.

**Not established. Recommended dispositions, proposed, authorizing nothing:**

| Owner question | Recommended disposition |
|---|---|
| May generated narrative be retained and shared? | **Hold both** pending a documented basis for each use. Review embedded third-party text separately from the ownership question. If private retention is later approved while excerpts remain withheld, **assess whether the permitted answer plus citation links actually meets E2** — it may not. |
| May verified quotations travel in shared exports? | **Default to omission.** Require a documented basis for the specific text and the specific action, including attribution where applicable. Preserving a citation, or having verified text against a source, **establishes no permission**. |
| Capture licence evidence at retrieval? | **A separate scoped review later.** Record source, applicable text, licence identifier or terms, version and provenance when available. Keep existing unknowns unknown. **Never infer permission from open access.** No retrieval or schema change in 7C. |
| Where do `fetch`, `save` and the template digest belong? | Bind them to the **in-memory generation** when it is produced. Preserve the five request fields and the existing report schema. |
| Change the session store's `clear()`? | **No.** Keep the pinned behaviour (`tests/test_report_store.py:192-203`). Any session-cleanup change is a separate review. Archive deletion has its own complete semantics (`architecture.md` §3.11). |

**The gate.** If narrative and excerpt retention are both held, what can be built is
`citation_provenance_only` — identifiers, citations, structure, provenance and reviewed
caveats, with no substantive answer. That does **not** satisfy E2, the label stays visible
everywhere, and the milestone stays open.

Nothing in this document claims a permission that has not been verified. Where the answer is
"we do not know", the retention default is to withhold.

---

## 5. Personal-key mode

A report generated with a locally entered personal key is **eligible**, provided the
archive's own enablement holds. What the record keeps is `key_source` —
`"local_environment"` or the personal equivalent — never the value, never a prefix, never a
fingerprint.

**[corrected]** The first draft said the key "is passed to the provider's own client and
nowhere else". That is wrong twice over:

- The key **reaches the Streamlit server**. The app's own mode card says so: it is "held for
  this browser session only. It is sent to the server hosting the app and from there to
  Google" (`app/content.py:120-126`). "Browser session only" describes its lifetime, not its
  location.
- The controller also hands it to the **request-scoped failure recorder**, deliberately, so
  that a provider error quoting it is sanitized at that boundary
  (`app/controller.py:888-906`) — alongside every other credential the process holds.

Both facts are reasons the exclusion rule matters more, not less. Phase 7B.1 removed the
last place a classified failure could retain provider-side state across requests
(`docs/phase7b/provider-diagnostic-retention.md`), and the archive adds a second boundary:
no key material, from any source, is retained in any profile.

A saved record is never attributed to a key. Two researchers using the same installation
with different keys produce records that differ by `key_source` at most — and, as §1 says, a
personal key gives them **no isolation from each other's saved records**.

---

## 6. Location, permissions and deletion

**Destinations**, proposed, outside the repository and outside any synced folder by default:

| Platform | Directory |
|---|---|
| macOS | `~/Library/Application Support/PerturbEvidence/` |
| Linux | `$XDG_DATA_HOME/perturbevidence/`, else `~/.local/share/perturbevidence/` |
| Windows | `%LOCALAPPDATA%\PerturbEvidence\` |

Created with owner-only permissions (`0700` directory, `0600` file on POSIX). Windows ACL
behaviour differs and the documentation must say so plainly rather than imply parity. An
existing path is checked for type and permissions before anything is written; a path that
exists but is not an owner-only directory is a **denial, not a repair**, and there is no
fallback to a weaker location.

**Sidecars.** SQLite writes journal or WAL files beside the database. **The WAL is database
state, not a cache** (<https://www.sqlite.org/wal.html>), and may hold recently written data
(<https://sqlite.org/tempfiles.html>). The disclosure names them. They are **never removed by
hand**: the engine owns them.

**What deletion is.** **[corrected]** The first draft said deleting everything removes the
database and its sidecars. The revised design deletes **rows**:

| Action | Effect |
|---|---|
| delete one record | its snapshot row and every child row, in one transaction |
| delete all records | **all** saved rows and their dependencies, in one transaction, leaving an **empty private database** in place |
| physical removal of the file | a **separate proposed operation**, not specified here. It would first need exclusive access, clean closure of every connection, defined recovery on partial failure, and a clear account to the user. |

Neither row deletion reaches the copies in §3, and neither is secure erasure: the bytes may
persist in free space, in the WAL, in a backup, or on the underlying device. **No
secure-erasure, encryption or tamper-evidence claim is made**, here or in the interface.

**Separate actions.** Clearing the session, deleting a saved investigation, deleting all
saved investigations, clearing the literature index and deleting downloaded files are five
different things with five different confirmations. None implies another, and the session
store's own behaviour is unchanged (`architecture.md` §3.11).

---

## 7. User-facing text that will need updating

Identified now, changed in 7C.3, not here:

| Location | Current claim | Why it will need changing |
|---|---|---|
| `docs/data-privacy.md:113-114` | reports "live in your **browser session** only. Closing the tab discards them; nothing is written to disk unless you press a download button" | would be false on an enabled installation |
| `docs/data-privacy.md:118-120` | "**Local installs cache nothing** … each report lives in your browser session (or in `data/reports/` …) and nowhere else" | needs the archive as a third, opt-in place |
| `docs/data-privacy.md:111` ("What this project stores") | the section as a whole | needs an archive entry: location, fields, retention, deletion limits |
| `docs/install.md:154` | the retention table | needs an archive row |
| `docs/licensing.md` asset inventory | "what is committed, and under what" | a local archive is not committed, but the abstract and excerpt retention assessment needs an archive row |
| `README.md` | the privacy summary | one sentence, default-off, not a security boundary |
| `app/content.py:120-126`, `app/views.py:852` | "this browser session only" | still true of the key; must not be read as covering a saved record |

The **save preview** is the most important of these. It must show the destination, the
display name, the fields to be included, what is being **omitted and why**, the policy
version, and what deletion cannot reach — and it must be cancellable without creating any
file. It must also exclude patient data, credentials and confidential information from what
it displays, not merely from what it writes.

---

## 8. Summary of decisions

| # | Decision | Kind |
|---|---|---|
| 1 | Four operator-controlled inputs define a supported installation; the app can check two of them, one only partly | project choice, forced by Streamlit's server architecture |
| 2 | Default off; hosted, shared, proxied and undetermined modes deny every operation; malformed values fail closed | project choice, from the roadmap contract |
| 3 | The archive is **not** a security boundary, and says so | project choice, stated as a limit |
| 4 | Abstracts omitted by default | project choice, stricter than §4 requires |
| 5 | Rights default to `unreviewed`; `unreviewed`, `unknown`, `conflicting` and `restricted` all withhold text and keep the citation | project choice, forced by no rights data existing |
| 6 | Open access is never read as a licence | project choice |
| 7 | Titles and identifiers retained and exported as citation metadata | project choice, on the existing examples' basis |
| 8 | Structure — positions, relationships, prediction links, evidence references — retained in **both** profiles | project choice; it is this project's own derived record |
| 9 | Decisions are per field **and per action**; a notice on a downloaded file is not a control | project choice |
| 10 | Only the **code-authored** part of `automatic_limitations` is kept in the reduced profile, as reviewed codes; manifest-supplied text and model-authored limitations are not | project choice |
| 10a | Items are keyed by kind **and** position; a dropped item leaves a count, a code, a validation coordinate, an action and a fixed explanation, never a reconstructed row | project choice, forced by what validation discards |
| 10b | The archive resolves its own configuration; `hosting_mode.setting` cannot express a conflict | project choice, forced by the reproduced helper behaviour |
| 11 | `ValidationIssue.detail` never stored — it is unbounded, not 160-capped | project choice, on the evidence in §2.6 |
| 12 | No credential, path, raw error or session dump; allowlist validated over nested keys; detection limits stated | requirement |
| 13 | No network request on save or reopen | requirement, from the roadmap contract |
| 14 | Row-based deletion; an empty database remains; physical file removal is a separate proposal | project choice, on SQLite's WAL semantics |
| 15 | The session store's `clear()` behaviour is unchanged and pinned | project choice, correcting the first draft |
| 16 | Narrative retention and sharing held pending a documented basis | **unresolved** |
| 17 | Excerpt sharing defaults to omission | **unresolved** |
| 18 | Licence capture deferred to a separate scoped review | **unresolved**, and decisive for `saved_report` |
| 19 | No encryption, secure-erasure or tamper-evidence claim | project choice, stated as a limit |
