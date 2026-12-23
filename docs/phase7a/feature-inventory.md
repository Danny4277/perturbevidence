# Feature inventory

Every accessible feature of the application at the baseline commit, inspected in the
implementation and, where it has a surface, in the running application.

**Accessibility is judged from what a user can reach**, not from what exists. A backend
helper, a library function or an experimental implementation does **not** make a feature
user-accessible, and several entries below are marked "library only" for exactly that
reason. The four columns are:

* **Hosted UI** — reachable in a deployment with `BIOCOPILOT_HOSTED` set.
* **Local UI** — reachable with `streamlit run app/streamlit_app.py` on a local install.
* **CLI** — reachable from a script in `scripts/`.
* **Library only** — importable and tested, with no user surface at all.

Priorities are **P1** (needed for a credible v1.0), **P2** (clear value, not blocking),
**P3** (optional).

---

### 1. Homepage and onboarding
**Status:** complete. **Files:** `app/streamlit_app.py:50-80`, `app/content.py`, `app/views.py:51-103`, `app/styles.py`.
**Hosted UI** yes · **Local UI** yes · **CLI** no · **Library only** no.
**Tests:** `tests/test_app.py`, `tests/test_hosting_app.py`, `tests/test_branding.py`.
**Limitations:** about 560 words of product copy across the introduction and the eight cards, plus two further explanatory paragraphs, before the first action; on a 375 px viewport the introduction alone is about two and a half screens (screenshot 13). The four value cards and the four mode cards repeat each other's content.
**Missing:** no progressive disclosure, no "show me an example now" shortcut above the fold.
**Priority:** P2.

### 2. Historical example report
**Status:** complete. **Files:** `app/examples/myc_k562_step3_report.json`, `src/pipelines/examples.py`, `app/views.py:282-294`, `app/resources.py:129`.
**Hosted UI** yes · **Local UI** yes · **CLI** no (the exporter `scripts/export_example_report.py` writes it) · **Library only** no.
**Tests:** `tests/test_app.py`, `tests/test_phase5c_interpretation.py`.
**Limitations:** it is a `research-report-v1` report carrying four dated annotations that correct it (screenshot 3); a new reader meets the product's corrections before its results. Abstracts are stripped, so the Publications tab shows metadata and verified excerpts only.
**Missing:** no second example on a different question, so the example cannot show how reports differ by question.
**Priority:** P2 (a v2-prompt example would retire three of the four annotations).

### 3. Live research reports
**Status:** complete. **Files:** `src/pipelines/research_pipeline.py:356` (`run_research`), `app/streamlit_app.py:432-666`.
**Hosted UI** yes · **Local UI** yes · **CLI** yes (`scripts/research_report.py`) · **Library only** no.
**Tests:** `tests/test_research_pipeline.py`, `tests/test_phase6b_integration.py`, `tests/test_hosting_app.py`.
**Limitations:** one Gemini request per report, 110–198 s end to end as measured in the discontinued test deployment, one report at a time, not reproducible word for word.
**Missing:** no streaming of the report as it is written; the user watches a status box for two to three minutes.
**Priority:** P1 for the follow-up turn (feature 24), not for the single-shot path, which works.

### 4. Prediction selection
**Status:** complete, **conditionally exposed**. **Files:** `src/pipelines/prediction_selection.py`, `app/resources.py:82-128`, `app/views.py:202-281`, `app/streamlit_app.py:229-325`.
**Hosted UI** **no** — `REGISTRY_ROOT` is forced to `None` when hosted · **Local UI** only when `BIOCOPILOT_REGISTRY` is set · **CLI** yes · **Library only** no.
**Tests:** `tests/test_phase6b_app.py`, `tests/test_phase6a_artifacts.py` (73), `tests/test_prediction_provenance.py`.
**Limitations:** the registry ships empty; the only genuine prediction is the reference; a synthetic fixture needs a second opt-in flag, is labelled everywhere and can never produce a report. Re-verified on every script run, which is correct and makes a deleted artifact fail closed.
**Missing:** no way to register an artifact except by having shell access; no upload path, by design.
**Priority:** P3 — correct as built; it needs a second genuine prediction before it means anything, and that is blocked (see [scientific-risks.md](scientific-risks.md)).

### 5. Prediction visualization
**Status:** complete. **Files:** `app/views.py:463-675` (`_ranked_chart`, `_signed_bars`, `_reference_prediction_tab`, `_artifact_prediction_tab`), `app/view_models.py:87-235`.
**Hosted UI** yes · **Local UI** yes · **CLI** no · **Library only** no.
**Tests:** `tests/test_app.py`, `tests/test_phase6b_app.py`.
**Limitations:** the ranked-token chart is a two-column dot plot (screenshot 8) that shows order and sign only — correct, because the prediction carries no magnitudes, but it looks like a chart with a missing axis. Decoded values are in a separate experimental section behind a long caveat (screenshot 9).
**Missing:** no interaction at all — no hover detail, no link from a gene to the evidence that mentions it, no way to filter the report by gene.
**Priority:** P2 (gene-to-evidence linking is the highest-value small interaction in the application).

### 6. Research question submission
**Status:** complete. **Files:** `app/streamlit_app.py:775-800`, `app/content.py:285` (four suggested questions).
**Hosted UI** yes · **Local UI** yes · **CLI** yes (positional argument) · **Library only** no.
**Tests:** `tests/test_app.py`, `tests/test_limits.py` (length cap).
**Limitations:** a free-text box with a character cap and four suggestions; nothing tells the user which questions this prediction can actually answer, and a question about a different gene or cell line is accepted and answered against the MYC/K562 prediction anyway.
**Missing:** no validation or warning that the question has drifted off the prediction's subject.
**Priority:** P2 — this is the most likely way a non-expert visitor misreads the product.

### 7. Literature acquisition
**Status:** complete. **Files:** `src/retrieval/europe_pmc.py`, `src/pipelines/evidence.py:249` (`fetch_into_index`), `app/hosting_mode.py:171` (`bounded_search`).
**Hosted UI** yes (always on) · **Local UI** yes (toggleable unless runtime retrieval) · **CLI** yes · **Library only** no.
**Tests:** `tests/test_retrieval.py`, `tests/test_hosting_mode.py` (38), `tests/test_local_runtime.py`.
**Limitations:** four queries, 25 results each, **run sequentially**; titles and abstracts only; no sort parameter, which `docs/phase4/phase5_recommendations.md` links to a measured recency skew (318 of 424 pooled papers from 2026, 6 before 2023); partial failures are recorded as incomplete coverage rather than raised.
**Missing:** concurrency, an explicit relevance or date sort, any source other than Europe PMC.
**Priority:** P2 (the recency skew is a measured defect with an untested cause; the experiment is named in Phase 4's recommendations).

### 8. Retrieval and ranking
**Status:** complete, **measured, and known to underperform a trivial baseline**. **Files:** `src/pipelines/evidence.py:132-378`, `src/retrieval/vector_store.py`.
**Hosted UI** yes · **Local UI** yes · **CLI** yes · **Library only** no.
**Tests:** `tests/test_retrieval.py`, `tests/test_phase4_artifacts.py` (46), `tests/test_phase5b_annotation.py`.
**Limitations:** Phase 4 measured the full strategy **last of three rankers** (P@5 0.343 against 0.514 for plain question similarity and 0.457 for BM25) on both splits; the cause was never isolated, and the Phase 4, 5A and 5B reserved question sets are all spent, so no held-out evaluation of a change is currently possible. Two strategies ship (`released_v0_1_4`, `question_context`).
**Missing:** a new reserved question set; the ablation named as R1 in Phase 4's recommendations.
**Priority:** P1 **for the question set**, P2 for the ablation. Everything else in retrieval is blocked behind having a held-out set again.

### 9. Publication exploration
**Status:** minimal. **Files:** `app/views.py:427-462`, `app/view_models.py:251-318`.
**Hosted UI** yes · **Local UI** yes · **CLI** no · **Library only** no.
**Tests:** `tests/test_app.py`.
**Limitations:** a static list of twelve cards with score, links, "cited"/"not cited" and verified excerpts (screenshot 7). No sorting, no filtering, no search, no grouping, no expansion of the ranked pool beyond *k*. The running application shows the documented failure directly: **[E1], the highest-ranked paper — a K562 CRISPRi single-cell screen — is marked "not cited"**.
**Missing:** sort and filter; "why was this retrieved" beyond the `Found by:` line; the ability to see papers ranked 13 and below, which exist in the index and are discarded from the view.
**Priority:** **P1** — this is the cheapest large improvement available, and the "not cited" case is precisely what a researcher most needs to inspect.

### 10. Citation verification
**Status:** complete. **Files:** `src/pipelines/validation.py` (`_Validator`, `validate_report`).
**Hosted UI** yes (results shown) · **Local UI** yes · **CLI** yes · **Library only** no.
**Tests:** `tests/test_research_pipeline.py`, `tests/test_phase5c_interpretation.py` (27).
**Limitations:** checks form, not meaning — a citation must be to a retrieved paper and an excerpt must occur verbatim (≥ 20 characters) in that abstract; whether the paper bears on the claim is not checked, and the application says so in three places.
**Missing:** nothing, at this scope. The honest statement of what it does not check is itself a feature.
**Priority:** P3 (do not extend without an evaluation; an unvalidated semantic check would be worse than none).

### 11. Evidence classification
**Status:** complete, **unvalidated by design**. **Files:** the schema in `src/pipelines/schemas.py:32`, rendering in `app/views.py:337-426`, counts in `app/view_models.py:367`.
**Hosted UI** yes · **Local UI** yes · **CLI** yes · **Library only** no.
**Tests:** `tests/test_phase5c_interpretation.py`.
**Limitations:** `supports` / `contradicts` / `contextual` / `inconclusive` are the model's judgment and **skew generous** — `docs/limitations.md` lists named failure modes from the recorded reports, including indirect and other-tissue evidence labelled `supports`. No report so far has produced a `contradicts` item.
**Missing:** human-scored labels (`docs/phase5c/findings.md`: none scored). Until that exists, no accuracy figure can be quoted.
**Priority:** P1 **for the human evaluation**, which is the only way this feature's quality becomes a number rather than an impression.

### 12. Scientific interpretations
**Status:** complete. **Files:** `src/pipelines/schemas.py:50`, `src/pipelines/research_pipeline.py:52` (system prompt), `app/views.py:337-426`.
**Hosted UI** yes · **Local UI** yes · **CLI** yes · **Library only** no.
**Tests:** `tests/test_research_pipeline.py`, `tests/test_phase5c_interpretation.py`.
**Limitations:** generated prose constrained by a schema and four checks; magnitude words such as "strong" appear although no magnitudes are given to the model; `research-report-v3-experimental` and `research-report-v2-context` exist as unvalidated candidates.
**Missing:** the general-versus-specific instruction (I1 in Phase 4's recommendations), which cannot be evaluated without a reserved question set.
**Priority:** P2, dependent on the question set.

### 13. Hypothesis presentation
**Status:** complete. **Files:** `src/pipelines/schemas.py:58`, `app/views.py:337-426`.
**Hosted UI** yes · **Local UI** yes · **CLI** yes · **Library only** no.
**Tests:** `tests/test_research_pipeline.py`.
**Limitations:** each hypothesis carries a rationale, a proposed experiment, its evidence ids and its tokens, in a collapsed expander (screenshot 5). Hypotheses are untested by construction and labelled as such.
**Missing:** no way to keep, annotate or export a single hypothesis apart from the report.
**Priority:** P2 — the most directly useful output for a wet-lab reader is the hardest thing to take away.

### 14. Report provenance
**Status:** complete, and the strongest engineering in the repository. **Files:** `app/views.py:680-758`, `src/pipelines/schemas.py:100-260`, `src/pipelines/perturbation.py:233`.
**Hosted UI** yes · **Local UI** yes · **CLI** yes (written into both exports) · **Library only** no.
**Tests:** `tests/test_prediction_provenance.py` (20), `tests/test_research_pipeline.py`.
**Limitations:** one real gap — **the embedding device is never recorded.** `SentenceTransformerEmbedder` accepts `device` and the application never passes it, so sentence-transformers chooses, and no report records whether ranking ran on CPU, MPS or CUDA. Everything else is recorded: files, checksums, commit, modified flag, model and prompt versions, prompt hash, settings, attempts, latency, tokens, every query with its result count, coverage and the validation log (screenshots 10 and 11).
**Missing:** the device field, and an embedding-model revision.
**Priority:** **P1** — one small field, and it is the only provenance hole in an otherwise complete record.

### 15. Report downloads and exports
**Status:** complete. **Files:** `app/views.py:322-336` (`export_json`, `export_markdown`), `src/pipelines/render.py`.
**Hosted UI** yes · **Local UI** yes · **CLI** yes (`data/reports/`) · **Library only** no.
**Tests:** `tests/test_app.py`, `tests/test_site.py`.
**Limitations:** two buttons at the bottom of the Report tab (screenshot 6); both carry the full provenance. Exports of live reports contain full abstracts, which the README flags as a republication concern.
**Missing:** no PDF, no citation-manager format (BibTeX/RIS), no export of the publication list on its own.
**Priority:** P2 — BibTeX for the cited papers is a small, high-value addition for the intended audience.

### 16. Prediction comparison
**Status:** complete, **library and CLI only, by instruction**. **Files:** `src/pipelines/prediction_comparison.py` (1,307 lines), `scripts/compare_predictions.py`, `scripts/phase6c_examples.py`.
**Hosted UI** **no** · **Local UI** **no** · **CLI** yes · **Library only** partly.
**Tests:** `tests/test_phase6c_comparison.py` (77) plus eleven committed examples reproduced byte for byte by `scripts/phase6c_examples.py --check`.
**Limitations:** every metric is descriptive; biological directional agreement is never reported; no magnitude comparison is possible for any pair; no null distribution exists; all eight committed examples compare synthetic fixtures.
**Missing:** a user surface — but see the priority.
**Priority:** **P3 until a second genuine prediction exists.** Exposing a comparison whose only inputs are the reference prediction and labelled fixtures would invite exactly the misreading the Phase 6C limitations guard against.

### 17. Session management
**Status:** minimal, and the root of the next three entries. **Files:** `app/streamlit_app.py:54-80` (eleven `st.session_state` keys).
**Hosted UI** yes · **Local UI** yes · **CLI** not applicable · **Library only** no.
**Tests:** `tests/test_app.py`, `tests/test_personal_key.py` (30), `tests/test_limits.py`.
**Limitations:** a session is a browser tab. There are no accounts and no identity; the personal key is held in memory for the session and deliberately never stored; reload loses everything.
**Missing:** any notion of a user, a workspace or a resumable session.
**Priority:** P1 as the dependency of feature 18.

### 18. Report history and persistence
**Status:** **missing in the application**. **Files:** `app/streamlit_app.py:55-57` (`state.reports`, `state.current`), the hosted cache in `app/limits.py:417` (`ReportCache`).
**Hosted UI** within one session only · **Local UI** within one session only · **CLI** yes — `scripts/research_report.py` writes to `data/reports/` · **Library only** no.
**Tests:** `tests/test_limits.py` (cache TTL, LRU, identity), `tests/test_app.py`.
**Limitations:** reports are a dictionary keyed by question + settings + prediction digest, discarded on reload, with a "Clear generated reports" button. The hosted cache is an in-memory LRU with a 24 h TTL covering the suggested questions only, and it resets on every restart — and the test deployment restarted twice in about ten hours.
**Missing:** saving a report, reopening it, listing past reports, naming an investigation. **The command line can keep a report and the application cannot**, which is the inversion a researcher will notice first.
**Priority:** **P1 — the single highest-value missing feature.**

### 19. Error handling
**Status:** complete, and unusually thorough. **Files:** `app/access.py` (769 lines), `src/models/api_errors.py` (489 lines), `app/views.py:785-796`, `app/hosting_mode.py:232`.
**Hosted UI** yes · **Local UI** yes · **CLI** yes (messages, no panels) · **Library only** no.
**Tests:** `tests/test_api_errors.py` (37), `tests/test_access.py` (40), `tests/test_error_leaks.py`, `tests/test_hosting_app.py`, plus committed Gemini error fixtures and `scripts/preview_failure_states.py`.
**Limitations:** every failure says whether anything was sent, distinguishes this application's limits from Google's quotas, scrubs secrets from messages, and never silently falls back from a personal key to the shared one. Simulated panels are captured in `docs/screenshots/09`–`12` and are labelled *Simulated error state* on the page that produces them.
**Missing:** nothing material.
**Priority:** P3.

### 20. User-provided API key handling
**Status:** complete. **Files:** `app/access.py:114-249` (`PersonalKey`, `check_key`), `app/views.py:797-857`, `app/resources.py:164`.
**Hosted UI** yes · **Local UI** yes · **CLI** no (environment only) · **Library only** no.
**Tests:** `tests/test_personal_key.py` (30), `tests/test_error_leaks.py`.
**Limitations:** held in session memory only; never logged, written, cached across sessions, placed in a report, its provenance or an export; the raw text is dropped immediately after validation; a new key clears the inherited pause. The disclosure before the field is explicit about transmission to the server hosting the app (screenshot 17).
**Missing:** nothing.
**Priority:** P3.

### 21. Offline operation
**Status:** complete. **Files:** `scripts/verify_offline.py`, `tests/netguard.py`, the hashing embedder, `MockLLMProvider`, `research_pipeline.py:328` (`_refuse_external_work`).
**Hosted UI** not applicable · **Local UI** yes (example mode) · **CLI** yes (`--provider mock`) · **Library only** no.
**Tests:** the whole suite runs offline behind a network guard; 986 tests pass with no key, index, model download or network.
**Limitations:** the historical example is the only offline *report*; a synthetic prediction is refused against any non-mock provider or real embedder.
**Missing:** nothing.
**Priority:** P3.

### 22. Local installation
**Status:** complete. **Files:** `pyproject.toml`, `requirements*.txt`, `scripts/doctor.py`, `docs/install.md`, `app/views.py:858` (`local_install_panel`).
**Hosted UI** yes (as instructions) · **Local UI** yes · **CLI** yes (`scripts/doctor.py`) · **Library only** no.
**Tests:** `tests/test_doctor.py` (19), `tests/test_deployment.py`, CI `local-install` jobs on Ubuntu and Windows.
**Limitations:** measured sizes (0.44 GB example-only, 1.45–1.85 GB plus a 1.26 GB model for live) and per-platform steps are documented; the in-app panel gives both command blocks (screenshot 16).
**Missing:** nothing.
**Priority:** P3.

### 23. Hosted application
**Status:** complete as software; **no instance is running**. **Files:** `app/hosting_mode.py`, `app/limits.py` (633 lines), `app/terms.py`, `docs/hosting.md`, `scripts/check_hosting_bundle.sh`.
**Hosted UI** yes · **Local UI** not applicable · **CLI** no · **Library only** no.
**Tests:** `tests/test_hosting_app.py` (33), `tests/test_hosting_mode.py` (38), `tests/test_limits.py` (41), `tests/test_terms.py`, and the CI `hosting-bundle` job.
**Limitations:** budgets, pauses, session allowances and the cache are in memory and reset on restart; the test deployment restarted twice in about ten hours, cause not established; container memory reached its 3 GB limit while the application peaked at about 1.8 GB.
**Missing:** durable budget and cache state, which is what the restarts actually expose.
**Priority:** P2, and only if a public instance is wanted again.

### 24. Conversational and follow-up questions
**Status:** **absent.** No file implements it; `state.reports` is a flat dictionary with no ordering, no parent link and no conversation.
**Hosted UI** no · **Local UI** no · **CLI** no · **Library only** no.
**Tests:** none, because there is nothing to test.
**Limitations:** a second question re-runs the entire pipeline — four Europe PMC queries, ~98 embeddings, one Gemini request — and the new report knows nothing of the first. Evidence is reused only in index retrieval, and then only as a side effect of a shared index.
**Missing:** everything. [conversational-research-design.md](conversational-research-design.md) is this entry's design.
**Priority:** **P1 — the priority area.**

### 25. Interpretation-quality and retrieval evaluation harnesses
**Status:** complete as research tooling. **Files:** `scripts/phase4_*.py`, `scripts/phase5a_*.py`, `scripts/phase5b_*.py`, `scripts/phase5c_*.py`, `benchmarks/phase4`–`phase5c`.
**Hosted UI** no · **Local UI** no · **CLI** yes · **Library only** partly.
**Tests:** `tests/test_phase4_artifacts.py` (46), `tests/test_phase4_campaign.py`, `tests/test_phase4_live_pilot.py`, `tests/test_phase4_pilot_integration.py`, `tests/test_phase5b_annotation.py`, `tests/test_phase5c_interpretation.py`.
**Limitations:** the pilots are prepared and **no human has annotated**; all reserved question sets are spent.
**Missing:** the annotations themselves.
**Priority:** P1 (see the roadmap: this is cheap, unblocks three other items and is the only route to a quality number).

### 26. Diagnostics and resource metrics
**Status:** complete. **Files:** `app/diagnostics.py`, `scripts/measure_hosting.py`.
**Hosted UI** behind `BIOCOPILOT_DIAGNOSTICS` · **Local UI** same · **CLI** yes · **Library only** no.
**Tests:** `tests/test_deployment.py`, `tests/test_error_leaks.py`.
**Limitations:** process figures only — wall time, CPU utilisation, RSS and peak, requests sent, cgroup limits. No question, report text, key, token, IP or session identifier is logged, and a test asserts it with a marker question and fabricated keys.
**Missing:** nothing.
**Priority:** P3.

---

## Summary

| | Count |
|---|---|
| Complete and reachable in the hosted or local UI | 17 |
| Complete but **not** reachable in any UI (CLI or library only) | 3 — prediction comparison, the evaluation harnesses, CLI report persistence |
| Complete but **conditionally** reachable | 2 — prediction selection, diagnostics |
| Minimal | 2 — publication exploration, session management |
| Absent | 2 — conversational follow-up, report history and persistence |
| P1 items | 7 — report persistence, conversational follow-up, publication exploration, human interpretation evaluation, human retrieval annotation, a new reserved question set, the embedding-device provenance field |
