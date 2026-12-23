# Architecture audit

Traced from the code at the baseline commit and confirmed against the application running
locally. `docs/architecture.md` describes the intended design; this document describes the
implementation, including the parts the design document does not mention.

## The execution path, end to end

The list follows a request with runtime retrieval. Local index mode can skip acquisition.

1. **Script rerun.** Submitting a question re-executes `app/streamlit_app.py` top to bottom.
   Session state holds request-keyed reports, display pointers and access state (lines 54–80).
2. **Prediction selection and verification** (lines 229–290). `resources.selection()` is
   called on **every rerun**, not once per session: the artifact is re-verified each time,
   and a deleted, edited or unregistered one fails closed with no substitution. The
   verified digest is then compared with `state.report_digest` for the report on show, and
   a report made for a different digest is dropped from view.
3. **Session lookup and eligibility** (`app/streamlit_app.py:805–838,432–469`). After
   settings and length checks, a matching session key can return the old report.
   Generation checks synthetic containment, hosted terms and personal-key availability.
4. **Cache and fresh-run limits** (lines 359–395, 469–499). Only eligible hosted
   shared-key suggestions with approved settings use the process cache. A hit avoids
   a new request. On a miss the applicable switches, quotas and generation slot must
   allow a run. The cache can be checked again inside the slot. Explicit regeneration
   bypasses reuse. Fresh attempts, including retries, remain subject to the applicable
   pause and budget checks.
5. **Retrieval plan** (`src/pipelines/evidence.py:168–222`). With the reference
   prediction, the target, cell, intervention terms and two predicted gene groups
   determine the four Europe PMC queries. The question changes ranking text only.
   A selected artifact can supply its own vocabulary. An empty gene group adds no query.
6. **Acquisition** (`evidence.fetch_into_index` → `europe_pmc.search`). Four queries **in
   sequence**, up to 25 results each, with retry on `{429, 500, 502, 503, 504}`, paging and
   a deadline. A failed query is recorded as incomplete coverage, never raised.
7. **Embedding** (`VectorStore.add_papers` → `SentenceTransformerEmbedder.embed_documents`).
   New papers only, batched (8 under runtime retrieval, 32 otherwise), L2-normalised into a
   float32 matrix.
8. **Ranking** (`evidence.retrieve_evidence`). Each ranking text is embedded, scored against
   the matrix by dot product, and contributes its best unclaimed paper first; the remainder
   fill by best score to *k*. Evidence ids `E1..En` follow descending best score.
9. **Prompt assembly** (`research_pipeline.build_prompt`). Tokens, ranks, context and the
   top-*k* abstracts; abstracts are sanitised (angle brackets replaced) before entering.
   The prompt template's sha256 is recorded.
10. **Generation** (`llm.GeminiProvider`). The provider uses a JSON schema and a 300 s
    request timeout inside a 420 s generation deadline, one retry on malformed structure.
11. **Validation** (`validation.validate_report`). Unknown citations become
    `[citation removed]`; excerpts not verbatim (≥ 20 characters, whitespace-normalised) in
    the cited abstract are dropped; signed genes are checked for identity and direction.
    Every action is counted into the validation summary.
12. **Assembly and render.** A `ResearchReport` pydantic model is stored under its request
    key in `state.reports`; `app/view_models.py` turns it into display structures with no
    Streamlit import; `app/views.py` renders four tabs; `render.py` produces the Markdown
    export.

## The current implementation

```mermaid
flowchart TB
  subgraph browser["Session state in the Streamlit process"]
    SS["st.session_state<br/>reports · current · report_digest · failures<br/>personal_key · pauses · served · counters"]
  end

  subgraph app["app/ — Streamlit process"]
    SA["streamlit_app.py (886)<br/>layout · session state · orchestration"]
    AC["access.py (769)<br/>modes · notices · personal key"]
    LM["limits.py (633)<br/>gate · budget · pause · ReportCache"]
    HM["hosting_mode.py (280)<br/>settings · bounds · runtime store"]
    RS["resources.py (341)<br/>@st.cache_resource singletons"]
    VM["view_models.py (392)<br/>no Streamlit import"]
    VW["views.py (868)<br/>4 tabs · charts · panels"]
  end

  subgraph pipe["src/pipelines/"]
    PS["prediction_selection.py<br/>verify · digest"]
    PA["prediction_artifacts.py (971)<br/>manifest · checksums"]
    EV["evidence.py<br/>plan · fetch · rank"]
    RP["research_pipeline.py<br/>prompt · run_research"]
    VA["validation.py<br/>4 checks"]
    SC["schemas.py · render.py"]
    PC["prediction_comparison.py (1307)<br/>CLI only — no UI path"]
  end

  subgraph ext["External"]
    EP[("Europe PMC REST<br/>4 queries, sequential")]
    GEM[("Gemini API<br/>bounded attempts")]
    HF[("Hugging Face<br/>EmbeddingGemma, once")]
  end

  subgraph disk["On disk"]
    REF[["benchmarks/gpu_reference/<br/>committed, checksummed"]]
    IDX[["data/index/ — optional local paper index"]]
  end

  SS <--> SA
  SA --> AC & LM & HM & RS & VW
  VW --> VM
  SA --> PS --> PA --> REF
  SA --> RP
  RP --> EV --> EP
  EV --> HF
  IDX -.->|"local index mode"| EV
  EV -.->|"optional local save"| IDX
  RP --> GEM
  RP --> VA --> SC --> VW
  PC -.->|"not reachable from the app"| PS
```

The app can write an index through the locked local handle. Report exports leave through
the browser. The comparison module has no UI path.

### What reaches Publications

| Stage | What survives in the report |
|---|---|
| Fetched or indexed | Query counts, losses, additions and index size. A saved index can contain older records. |
| Scored and shortlisted | Each ranking text can nominate up to `per_text` hits. Their union and the rejected records are transient. |
| Selected | The diversity pass and score fill select up to *k* papers. The evidence list carries IDs, metadata and available scores. |
| Supplied to the provider | A generation assembles its prompt from selected sources. Retrieval alone cannot prove an outbound call. |
| Cited | The returned report can refer to a subset of the selected papers. The UI shows links even for uncited papers. |
| Excerpt checked | The validator can match an excerpt in the cited abstract. Whether the excerpt supports a claim requires judgment. |

See [selection](../../src/pipelines/evidence.py#L306-L378),
[retrieval record](../../src/pipelines/schemas.py#L185-L201) and
[publication cards](../../app/views.py#L427-L462). The historical example strips
abstracts. Display filters can work on retained fields. A view of discarded
candidates needs upstream changes.

## Coupling

**Well separated.** `view_models.py` imports no Streamlit, so display logic is testable
without a browser — this is the cleanest boundary in the codebase. `src/pipelines/` imports
nothing from `app/` except `hosting_mode` in the CLI, and that import is explicitly
annotated as Streamlit-free. The provider and embedder are protocols with offline
implementations, which is why 986 tests run with no network.

**Tightly coupled, and it matters.**

1. **Orchestration lives in the page.** `streamlit_app.py` is layout, session state, the
   access gate, the cache, the generation slot, failure recording and the call into the
   pipeline, in one top-to-bottom script. `generate()` and `_run()` (lines 432–666) are the
   real controller and they are reachable only by executing the page. Nothing can drive a
   report through the same gates except Streamlit. **This is the component that most
   complicates conversational research**: a second turn needs a controller, and the
   controller is a web page.
2. **`st.session_state` is the data layer.** Reports, their digests, failures, cache
   serving markers, pauses and counters are all keys in one mutable dictionary scoped to a
   browser tab. There is no repository interface to swap, so adding persistence today means
   touching every one of those sites.
3. **`resources.py` fuses lifetime with framework.** The embedder, the provider, the index
   and the hosting object are `@st.cache_resource` singletons, so process-level resource
   management is Streamlit's cache. Outside Streamlit — in the CLI — the same objects are
   constructed by hand, which is why the two paths have drifted slightly in which settings
   they honour.
4. **Cache identity includes the prompt.** A variant or template digest change
   separates new lookups from old ones. Existing entries can remain until eviction.

## Duplicated functionality

* **Two prompt paths.** `research_pipeline.build_prompt` (v2, frozen) and
  `prompt_context.build_prompt_context` (v2-context, for imported artifacts) duplicate
  roughly 80% of their structure with two sanitisers and two `_fmt_gene` helpers. Splitting
  was the right call while v2's hash must stay frozen; the duplication is now permanent
  unless a shared, hash-stable base is extracted.
* **Separate roles.** `validation.py` enforces production checks. The experimental
  triage flags in `validation_experimental.py` remain outside production.
* **Two selection paths in the page.** `prediction_selector` and
  `prediction_recovery_selector` exist because the ordinary widget would silently reset to
  the reference prediction after a verification failure. The duplication buys fail-closed
  behaviour and is justified in a comment; it is still two selectors.
* **Three near-identical "is this allowed" surfaces.** `limits.switch_on`,
  `hosting_mode.setting` and `resources.*` each read environment-or-secret with slightly
  different precedence.

## Scalability constraints

| Constraint | Where | Effect |
|---|---|---|
| One report at a time | `limits.GenerationGate` | A competing fresh request can receive a busy notice |
| Process-wide budget and pause in memory | `limits.DailyBudget`, `SharedPause` | Reset on every restart; the test deployment restarted twice in about ten hours |
| Report cache in memory, LRU + 24 h TTL | `limits.ReportCache` | Same: a restart empties it, and a cold suggested question costs a full run again |
| Session state in the server process | Streamlit | Horizontal scaling would need sticky sessions and would still lose reports on restart |
| ~1.8 GB resident per process | measured | One embedding model per process; two workers roughly double it |

## Observed performance

The [deployment log](../step6-deployment-testing.md) records three complete-coverage
runs after fixes. The 151 s shared-key cold run included two Gemini requests. The
110 s personal-key and 198 s subsequent shared-key runs used one each. Gemini was
the largest stage in those runs. Embedding and Europe PMC traded second place.
Ranking took 0.5–0.9 s. See the [timing table](scientific-computing-opportunities.md#deployment-observations)
for conditions, including partial coverage. A separate local mock-provider run took 55 s.

## State lifetimes

A new question changes the displayed report when it completes. Submitting the same
request can select a session result unless the user asks to regenerate. Replacing a
result under its key provides no version history. A failed selection clears the pointer.
A verified digest change invalidates the displayed link to the previous prediction.

| State | Another question | Reload into a new session | Close and reopen tab | Server process restart |
|---|---|---|---|---|
| Request-keyed reports, failure records, current pointers and session counters | Same session retains them, subject to clearing and replacement | Fresh state | Fresh state | Lost |
| Personal key | Available within the session until cleared | Must re-enter | Must re-enter | Lost |
| Hosted cache of eligible, complete shared-key suggestions | Reusable for matching requests | May hit same process | May hit same process | Lost |
| Process budget and shared pause | Same process | Same process | Same process | Reset |
| Runtime index or unsaved additions to a local copy | Discarded after request | Unavailable | Unavailable | Unavailable |
| Saved local literature index | Reusable across questions | On disk | On disk | Reloadable from the same disk |
| Downloaded JSON / Markdown and CLI report files | Independent files | Retained | Retained | Retained where the filesystem persists |

The cache has a configurable 24-hour default TTL and size limit. It is shared between
eligible requests, with no private history browser. Clearing session reports does not
delete independent files or the index. Losing UI access on disconnect does not imply
immediate erasure from server memory. The option to save new papers defaults off. With fetching
and saving enabled, new papers can be written to the shared index. Hosted and runtime
modes force index saving off. Downloads do not create an in-app reopen path.

Sources at the audited commit include `app/streamlit_app.py:58–80,186–221,290–295,382–392,626–648,807–838`,
`app/limits.py:417–490,591–606`, `app/views.py:401–422` and `scripts/research_report.py`.

## Concurrency limitations

One generation at a time by design (`GenerationGate`). Retrieval is sequential within a
report. Embedding batches are sequential. Streamlit reruns are single-threaded per session.
The deployment measurements do not establish concurrent multi-user capacity.

## Components that complicate conversational research

1. The page owns access checks, generation and result handling.
2. There is no ordered investigation store for the request-keyed reports.
3. Neither the session lookup nor the restricted shared cache represents a private
   investigation's evolving evidence set. Keep such turns outside the shared cache.
4. The prompt builder takes one question and rebuilds the whole context each time — there is
   no slot for prior turns, and no accounting for what a growing context would cost.
5. `run_research` always retrieves — there is no "reuse the evidence already retrieved" path
   short of index retrieval, which is a different mode with different semantics.

## Components that complicate additional prediction support

Much less than one would expect: Phases 6A and 6B did this work. Loading, verification,
identity, selection, retrieval vocabulary and prompt variant are all parameterised. What
remains is: benchmark and evaluation scripts pinned to the reference run (deliberate); the
reference run having no manifest of its own, so the cache key keeps two shapes; the
absence of units, normalization and gene vocabulary in the manifest schema, which is what
blocks quantitative comparison; and no registration path short of shell access. The
**binding constraint is scientific, not architectural** — see [scientific-risks.md](scientific-risks.md).

## Opportunities to simplify

1. **Extract the controller.** Move `generate()` / `_run()` into
   `src/pipelines/` (or `app/controller.py`) behind a plain function taking a request and a
   store. This is the single change that most improves the architecture, and it is a
   prerequisite for conversation, persistence, testing without Streamlit, and any future
   API.
2. **Introduce a store interface.** One protocol with `save`, `load`, `list`, `delete`; a
   session-backed implementation first, a SQLite one second. Touches every
   `state.reports[...]` site once and never again.
3. **Unify environment-or-secret reading** into one helper.
4. **Extract a shared prompt base** for v2 and v2-context — only worthwhile alongside a
   prompt change, since v2's hash is frozen.
5. **Replace `np.vstack` growth** in `VectorStore.add` with a pre-allocated buffer. Trivial
   at today's ~100 rows; see [scientific-computing-opportunities.md](scientific-computing-opportunities.md).

## Is Streamlit still the right choice?

Against explicit requirements rather than taste.

| Requirement | Streamlit today | A separate frontend + API |
|---|---|---|
| Show one prediction and one report with four tabs | **Excellent** — this is what it is for | Equivalent, at much greater cost |
| Scientific charts beside tables | **Excellent** — Altair is native | Equivalent |
| Two-to-three-minute generation with live progress | **Good** — `events=` and the status box work well | Better (streaming, background jobs) |
| Run offline on a researcher's laptop with one command | The example runs locally after installation | **Much worse** — two processes, a build step, Node |
| Multi-turn conversation with growing state | **Poor** — whole-script rerun, state in a dict | **Good** |
| Save and reopen an investigation | Missing in the current app | **Good** |
| Interactive literature exploration (sort, filter, drill) | **Adequate** — reruns on every interaction; fine at 12–100 papers | Better |
| Deploy for other people | **Good** — this was built and measured | Better, at more operational cost |
| One maintainer | **Excellent** | **Poor** — roughly doubles the surface |

**Recommendation.** Keep Streamlit for the next iteration.

The first step is a controller with a session-backed store. Persisting reports and
supporting conversational references are separate changes with separate acceptance
criteria. Each can be reviewed before considering a frontend migration.

**Migration cost, if it were chosen anyway.** A FastAPI backend plus a React or Svelte
frontend: re-implementing four tabs, three charts, the failure panels, the personal-key
flow, the terms step and the export buttons; a build toolchain and a second deployment
target; two processes for a local install, which damages the project's best property —
`pip install` and one command; and roughly 300 of the 986 tests rewritten (`test_app`,
`test_hosting_app`, `test_phase6b_app`, parts of `test_limits` and `test_personal_key`).
Estimate: **six to ten weeks**, against **one to two weeks** for the extraction above.
The benefit over the extraction is real but narrow: streaming tokens, true background
jobs, and a richer literature explorer.

**No migration or framework change is proposed, and none is authorized.** The trigger that
would justify revisiting this is concrete: more than one concurrent researcher per
deployment, or a requirement for streamed generation.
