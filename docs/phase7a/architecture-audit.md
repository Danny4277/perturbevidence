# Architecture audit

Traced from the code at the baseline commit and confirmed against the application running
locally. `docs/architecture.md` describes the intended design; this document describes the
implementation, including the parts the design document does not mention.

## The execution path, end to end

A live report, from a key press to a rendered page.

1. **Script rerun.** Any interaction re-executes `app/streamlit_app.py` top to bottom.
   Eleven `st.session_state` keys carry everything that survives (lines 54–80).
2. **Prediction selection and verification** (lines 229–290). `resources.selection()` is
   called on **every rerun**, not once per session: the artifact is re-verified each time,
   and a deleted, edited or unregistered one fails closed with no substitution. The
   verified digest is then compared with `state.report_digest` for the report on show, and
   a report made for a different digest is dropped from view.
3. **Access gate** (lines 396–431). Mode, administrator switches (`BIOCOPILOT_DISABLE_SHARED`,
   `BIOCOPILOT_DISABLE_ALL`), the terms step, the generation slot, the daily budget, the
   per-session allowance and any active pause.
4. **Cache lookup** (lines 359–395). Only an approved-settings request for one of the four
   suggested questions is cacheable; `limits.cache_identity` hashes prediction version,
   question id, model, key source, settings and `CACHE_VERSION`.
5. **Retrieval plan** (`evidence.build_retrieval_plan`). A pure function of the prediction,
   the context and the question: four Europe PMC queries plus the ranking texts — question,
   context, neutral gene texts and contrary probes. Since Phase 6B the vocabulary is derived
   from the selected artifact's `perturbation.kind`, so a chemical perturbation is no longer
   described as a knockdown.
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
10. **Generation** (`llm.GeminiProvider`). One request with an inlined JSON schema, a 300 s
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
  subgraph browser["Browser session — the only state that exists"]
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
    GEM[("Gemini API<br/>1 request")]
    HF[("Hugging Face<br/>EmbeddingGemma, once")]
  end

  subgraph disk["On disk"]
    REF[["benchmarks/gpu_reference/<br/>committed, checksummed"]]
    IDX[["data/index/ — optional<br/>runtime mode keeps nothing"]]
  end

  SS <--> SA
  SA --> AC & LM & HM & RS & VW
  VW --> VM
  SA --> PS --> PA --> REF
  SA --> RP
  RP --> EV --> EP
  EV --> HF
  EV -.-> IDX
  RP --> GEM
  RP --> VA --> SC --> VW
  PC -.->|"not reachable from the app"| PS
```

Two things the diagram makes visible that the prose does not: **every arrow into
persistence points at `st.session_state`**, and `prediction_comparison.py` — the single
largest module in the repository — has no edge into the application at all.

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
4. **The cache key knows about the prompt.** `CacheIdentity` includes the prompt variant
   and `CACHE_VERSION`, which is correct and means any prompt change invalidates every
   cached report. Documented in `docs/phase6a/phase6b-plan.md`; a real cost, not a defect.

## Duplicated functionality

* **Two prompt paths.** `research_pipeline.build_prompt` (v2, frozen) and
  `prompt_context.build_prompt_context` (v2-context, for imported artifacts) duplicate
  roughly 80% of their structure with two sanitisers and two `_fmt_gene` helpers. Splitting
  was the right call while v2's hash must stay frozen; the duplication is now permanent
  unless a shared, hash-stable base is extracted.
* **Two validators.** `validation.py` and `validation_experimental.py`.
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
| One report at a time | `limits.GenerationGate` | Deliberate. A second visitor waits |
| Process-wide budget and pause in memory | `limits.DailyBudget`, `SharedPause` | Reset on every restart; the test deployment restarted twice in about ten hours |
| Report cache in memory, LRU + 24 h TTL | `limits.ReportCache` | Same: a restart empties it, and a cold suggested question costs a full run again |
| Session state in the server process | Streamlit | Horizontal scaling would need sticky sessions and would still lose reports on restart |
| ~1.8 GB resident per process | measured | One embedding model per process; two workers roughly double it |

## Performance bottlenecks (measured, from `README.md` and `docs/step6-deployment-testing.md`)

| Stage | Measured | Bound by |
|---|---|---|
| Europe PMC, 4 queries | 20.8–35.8 s | Network latency, **sequential** |
| Embedding ~98 abstracts | 26.9–42.9 s hosted shared CPU | Local compute |
| Gemini, one request | 45.1–130.8 s (45–230 s across all testing) | The provider |
| End to end | 110–198 s | The sum |
| Local mock run (M4 Pro, real retrieval + embedding, no Gemini) | 55 s, 1.07 GB peak | — |

**The dominant term is a remote model this project does not control.** The second is
embedding. The third is four sequential HTTP requests. Ranking itself — a few hundred
dot products over a ~100 × 768 matrix — is not measurable at this scale.

## Persistence limitations

There is no persistence layer. `data/index/` can hold a vector store between runs and
`data/reports/` receives CLI output; both are git-ignored, and **the application writes to
neither**. The hosted cache is memory. A researcher's work exists for as long as a browser
tab does.

## Concurrency limitations

One generation at a time by design (`GenerationGate`). Retrieval is sequential within a
report. Embedding batches are sequential. Streamlit reruns are single-threaded per session.
Nothing here is wrong for one user; nothing here would survive ten.

## Components that complicate conversational research

1. `generate()` / `_run()` in the page — the controller cannot be called from anywhere else.
2. `st.session_state` as the only store — a conversation needs ordered, addressable turns.
3. The cache identity is a hash of *(question, settings, prediction)* — it has no concept of
   a turn within a conversation, so a follow-up would either miss the cache always or
   collide wrongly.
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
| Run offline on a researcher's laptop with one command | **Excellent** — `streamlit run`, and 986 tests prove it | **Much worse** — two processes, a build step, Node |
| Multi-turn conversation with growing state | **Poor** — whole-script rerun, state in a dict | **Good** |
| Save and reopen an investigation | **Poor** — no persistence concept at all | **Good** |
| Interactive literature exploration (sort, filter, drill) | **Adequate** — reruns on every interaction; fine at 12–100 papers | Better |
| Deploy for other people | **Good** — this was built and measured | Better, at more operational cost |
| One maintainer | **Excellent** | **Poor** — roughly doubles the surface |

**Recommendation: keep Streamlit, and remove the two reasons anyone would want to leave it.**

The migration argument rests entirely on the bottom-left cells: conversation and
persistence. Both are poor *because state lives in `st.session_state` and the controller
lives in the page* — not because of rendering, which Streamlit does well for this product.
Extracting the controller and introducing a store interface fixes conversation and
persistence **inside** Streamlit, and is also exactly the work a migration would have to do
first. So it is not a choice between the two paths: it is the first step of either, and
after it the second step may well be unnecessary.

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
