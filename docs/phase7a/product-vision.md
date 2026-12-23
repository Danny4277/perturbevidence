# The original product vision, against what exists

Sources: `README.md`, `docs/architecture.md`, `docs/limitations.md`, `CHANGELOG.md`, the
release records in `docs/release/`, the phase records `docs/phase3/` to `docs/phase6d2a/`,
and the implementation at the baseline commit.

## The intended product

The stated product is "an AI-assisted biological research application" combining six
capabilities. Each is assessed below against the implementation, not against the
documentation describing it.

| # | Intended capability | Status | Where it is, and what is actually true |
|---|---|---|---|
| 1 | **CellGemma prediction access** | **Partial** | The app loads the committed prediction and can select verified artifacts locally. Live inference is outside the app. Separate research scripts exist. |
| 2 | **Scientific literature retrieval** | **Achieved** | `src/retrieval/europe_pmc.py`: four deterministic queries built from the prediction, up to 25 results each, retries, paging, deadline handling and recorded coverage. The queries never encode the predicted direction |
| 3 | **Semantic search and embeddings** | **Achieved** | `src/models/embeddings.py` (EmbeddingGemma through sentence-transformers, plus a hashing embedder for offline tests) and `src/retrieval/vector_store.py` (L2-normalised float32 rows, dot product as cosine). Ranking against the question, a context text, neutral gene texts and contrary probes is in `src/pipelines/evidence.py` |
| 4 | **Gemini interpretation** | **Implemented** | Structured output and bounded attempts in `src/models/llm.py` and `src/pipelines/research_pipeline.py`. A fresh report can involve a retry. Quality remains unmeasured by reviewers. |
| 5 | **Evidence-grounded explanations** | **Partial** | Citation, excerpt and token checks enforce traceability. Whether a source supports a particular interpretation remains a human judgment. |
| 6 | **Reproducible research workflows** | **Partial** | Reports record context and provenance, and users can export them. Session reuse, the optional local index and CLI files have distinct lifetimes. No durable investigation can be reopened in the UI. |

## Achieved, partial, deferred, superseded, missing

**Achieved and shipped.** Literature retrieval; semantic ranking; schema-constrained
generation; the four validation checks; the four-tab report; JSON and Markdown export with
full provenance; the historical example; four access modes; personal-key handling; hosted
deployment support with limits, a terms step and a report cache; offline operation and
install verification; CLI report generation.

**Conditional or outside the UI.** A local registry enables selection of verified
artifacts. Registration requires tools outside the UI. Prediction comparison is
available through the library and CLI. The hosted app exposes neither control.

**Deferred.** Live CellGemma inference in the application, independent biological
validation, pathway analysis and human assessment of retrieval and interpretation.
A 144-pair feasibility pilot exists for retrieval. Interpretation evaluation remains
a design. See [evaluation requirements](development-roadmap.md#independent-evaluation-work).

**Superseded.** The test deployment — built, tested, measured, then discontinued;
the software still supports hosting. The v0.1.3 decoder explanation, superseded by the
v0.1.4 full-length evidence. The `research-report-v1` prompt, superseded by v2 while the
v1 report is kept as the historical example with dated annotations.

**Workflow gaps.** Named investigations, reopening, context-aware follow-up and
interactive publication filters. The CLI comparison is deliberately outside the UI.
A light theme is optional.

## Scope drift

Three shifts help explain the current priorities.

**Narrowing of the product claim — deliberate and correct.** Early framing ("BioResearch
Copilot") suggests an assistant; the current framing ("PerturbEvidence — from perturbation
predictions to scientific evidence") describes one pipeline over one prediction. The README
now states what it is not: "a virtual-cell simulator, a general chatbot, or a clinically
validated tool." Each narrowing is recorded with its evidence. This is scope discipline,
not drift.

**A pronounced shift from product to research.** Phases 1 and 2 were application work.
Phases 3 through 6D.2A are, with the exception of 6A and 6B, almost entirely scientific
investigation: decoder behaviour, retrieval measurement, interpretation taxonomy,
comparison methodology, validation feasibility, dataset discovery. The Phase 6C comparison tool added a CLI workflow. The later feasibility and
discovery audits clarified what could be claimed. A researcher using the Streamlit
app still cannot reopen an investigation after a restart.

**Growth of the artifact and comparison layer beyond its current use.** `prediction_artifacts.py`
and `prediction_comparison.py` together are 2,278 lines — more than the Streamlit
application (886) and the views (868) combined — and serve a registry that ships empty, a
selector most users never see, and a comparison nobody can reach from the interface. The
work is sound and was explicitly authorized; the observation is only that the built surface
and the shipped surface have diverged.

## Historical ambition against current capability

| Stated or implied ambition | What is true today |
|---|---|
| Interpret perturbation predictions | Interprets **one** prediction: MYC CRISPRi knockdown, K562 control cell 0, 25 genes |
| Run CellGemma | The app uses precomputed predictions. Research runs and their artifacts are separate. |
| Support multiple predictions | Supported in the loading, identity, selection and comparison layers; reachable only on a local install with a registry, and synthetic fixtures are restricted to inspection in the UI |
| Ground interpretation in evidence | Citation and excerpt checks establish traceability. Semantic support still requires review. |
| Research workflows | Several independent reports can coexist in one session. Exports survive, but there is no in-app investigation history. |
| Hosted for other researchers | The capability is complete and was measured in a real test deployment; that deployment is discontinued and there is no public instance |
| Validated against biology | Not established, and honestly reported as such throughout. E1 is external proxy agreement, E2 is blocked, and no qualifying independent dataset was identified within the documented search scope |

The next useful milestone is reopening a saved investigation with its original context,
evidence and limitations intact. See [state lifetimes](architecture-audit.md#state-lifetimes).
