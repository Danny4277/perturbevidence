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
| 1 | **CellGemma perturbation predictions** | **Partial — superseded in scope** | `src/pipelines/perturbation.py` loads one precomputed prediction with per-file checksums; `src/pipelines/prediction_artifacts.py` (971 lines) can verify and load *any* conforming artifact, and `prediction_selection.py` can select between them. What does **not** exist is live inference: the model never runs in this repository. That was a deliberate, documented decision, not an omission — see "scope drift" below |
| 2 | **Scientific literature retrieval** | **Achieved** | `src/retrieval/europe_pmc.py`: four deterministic queries built from the prediction, up to 25 results each, retries, paging, deadline handling and recorded coverage. The queries never encode the predicted direction |
| 3 | **Semantic search and embeddings** | **Achieved** | `src/models/embeddings.py` (EmbeddingGemma through sentence-transformers, plus a hashing embedder for offline tests) and `src/retrieval/vector_store.py` (L2-normalised float32 rows, dot product as cosine). Ranking against the question, a context text, neutral gene texts and contrary probes is in `src/pipelines/evidence.py` |
| 4 | **Gemini-generated scientific interpretation** | **Achieved** | `src/models/llm.py` and `src/pipelines/research_pipeline.py`: one request per report, a fixed JSON schema, one retry on malformed structure, bounded timeouts, recorded token usage |
| 5 | **Evidence-grounded explanations** | **Achieved, and the strongest part of the product** | `src/pipelines/validation.py` removes citations to unretrieved papers, drops excerpts not verbatim in their abstract, and checks signed gene identity and direction. Every drop is recorded and shown. This is the capability that distinguishes the product from chat output, and it is fully built |
| 6 | **Reproducible scientific research workflows** | **Partial** | *Reproducible* is achieved: the retrieval plan is a pure function, every report carries files, checksums, commit, prompt version and hash, settings, timings, tokens, queries, coverage and the validation log, and all of it travels into both exports. *Workflow* is not: there is no saved investigation, no history, no second turn, and nothing persists past the browser session |

## Achieved, partial, deferred, superseded, missing

**Achieved and shipped.** Literature retrieval; semantic ranking; schema-constrained
generation; the four validation checks; the four-tab report; JSON and Markdown export with
full provenance; the historical example; four access modes; personal-key handling; hosted
deployment support with limits, a terms step and a report cache; offline operation and
install verification; CLI report generation.

**Achieved but not exposed in the interface.** Multi-prediction artifact import,
verification and selection (Phase 6A/6B) — visible only when `BIOCOPILOT_REGISTRY` is set
on a local install, never on a hosted deployment. Prediction comparison (Phase 6C) —
library and CLI only, by explicit instruction at the time. Both are complete, tested
(73 and 77 tests) and documented.

**Deferred, with the reason recorded.** Live CellGemma inference (notebooks only; TPU v6e
verification blocked on hardware availability). Human annotation of retrieval relevance
(`benchmarks/phase5b/`: the 144-pair pilot is prepared, "No human has annotated"). Human
evaluation of interpretation quality (`docs/phase5c/findings.md`: "No real Gemini report has
been scored against this taxonomy by a human"). Independent biological validation
(Phase 6D.1 protocol frozen, Phase 6D.2A found no qualifying dataset within its search
scope). Pathway analysis (`docs/phase3/pathway-analysis-feasibility.md`, assessed, not
implemented).

**Superseded.** The hosted public deployment — built, tested, measured, then discontinued;
the software still supports hosting. The v0.1.3 decoder explanation, superseded by the
v0.1.4 full-length evidence. The `research-report-v1` prompt, superseded by v2 while the
v1 report is kept as the historical example with dated annotations.

**Missing — never built, and not deferred with a reason.** Conversational follow-up.
Saved and reopenable investigations. Report history. Any interactive exploration of the
literature beyond a static ranked list. Any in-application comparison of two predictions.
A light theme. These are the roadmap's subject.

## Scope drift

Three movements are visible across the phases, and only one of them is drift in the
pejorative sense.

**Narrowing of the product claim — deliberate and correct.** Early framing ("BioResearch
Copilot") suggests an assistant; the current framing ("PerturbEvidence — from perturbation
predictions to scientific evidence") describes one pipeline over one prediction. The README
now states what it is not: "a virtual-cell simulator, a general chatbot, or a clinically
validated tool." Each narrowing is recorded with its evidence. This is scope discipline,
not drift.

**A pronounced shift from product to research.** Phases 1 and 2 were application work.
Phases 3 through 6D.2A are, with the exception of 6A and 6B, almost entirely scientific
investigation: decoder behaviour, retrieval measurement, interpretation taxonomy,
comparison methodology, validation feasibility, dataset discovery. The last change to
*user-facing* functionality was Phase 6B. **This is the drift**, and it is worth naming
plainly: the research is of high quality and is honestly reported, but a user of the
application has gained nothing since Phase 6B, while the repository has gained 41
research documents across eleven phase directories. The roadmap's first recommendation follows directly from this.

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
| Run CellGemma | Never runs it. One precomputed T4 run plus one experimental local full-length run kept as a research artifact the application does not use |
| Support multiple predictions | Supported in the loading, identity, selection and comparison layers; reachable only on a local install with a registry, and a synthetic fixture can be inspected but can never produce a report |
| Ground interpretation in evidence | Achieved, with four mechanical checks and a recorded log — the clearest success in the project |
| Research workflows | One question, one report, one session. No continuation, no saving, no second turn |
| Hosted for other researchers | The capability is complete and was measured in a real test deployment; that deployment is discontinued and there is no public instance |
| Validated against biology | Not established, and honestly reported as such throughout. E1 is external proxy agreement, E2 is blocked, and no qualifying independent dataset was identified within the documented search scope |

The gap worth acting on is the last row of the first table: a product whose provenance,
validation and honesty are finished, and whose *workflow* has never been started.
