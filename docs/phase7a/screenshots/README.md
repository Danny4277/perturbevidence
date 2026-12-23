# Phase 7A screenshots

Captured on 2026-12-22 from the application at baseline commit
`111da7a28c8e76b3136dc267391f70a13732e15f`, run locally in its approved offline
configuration: `BIOCOPILOT_RETRIEVAL=runtime`, with `GEMINI_API_KEY`, `GOOGLE_API_KEY` and
`BIOCOPILOT_HOSTED` unset.

**No production file was changed for these captures, and no control was added.** No Gemini
request, Europe PMC request or model download took place. **None of these images is a
simulated state** — the live-mode capture shows the real no-key state. The four simulated
failure panels in the repository are the existing `docs/screenshots/09`–`12`, produced by
`scripts/preview_failure_states.py`, which prints *Simulated error state* on every page it
renders.

No credential, personal information, restricted abstract or private correspondence appears
in any image. The historical example's abstracts were removed when it was recorded; the
Publications tab therefore shows metadata, links and short verified excerpts only.

Desktop captures are at a 1440 × 1100 viewport; mobile captures at 375 × 812.

| File | What it shows |
|---|---|
| `01-overview-onboarding.jpg` | The first screen: sidebar, identity, introduction, four value cards (desktop) |
| `02-mode-cards-and-prediction-banner.jpg` | The four mode cards, the "what a live report sends" notice and the precomputed-prediction banner |
| `03-example-banner-annotations-report-tab.jpg` | The historical example banner, its four dated annotations, the recorded question and the Report tab's status and relationship counts |
| `04-report-tab-evidence.jpg` | Summary and published evidence grouped by label, with verified excerpts |
| `05-report-tab-hypotheses.jpg` | Interpretations with token chips, and the research hypotheses with their proposed experiments |
| `06-report-tab-limitations-downloads.jpg` | Limitations split into *Stated by the LLM* and *Stated by the pipeline*, and the two download buttons |
| `07-publications-tab.jpg` | The twelve ranked publications — note `[E1]`, the top-ranked K562 CRISPRi screen, marked **not cited** |
| `08-prediction-tab-tokens.jpg` | The ranked-token dot plot beside the raw CellGemma output and the parsed table |
| `09-prediction-tab-decoded-experimental.jpg` | The experimental decoded-value section: the caveat, the 25/25 and 14/25 disagreement counts and the two signed bar charts |
| `10-provenance-tab-context-and-prediction.jpg` | Experimental context and prediction provenance with per-file checksums |
| `11-provenance-tab-generation-and-retrieval.jpg` | Generation record (prompt version and hash, settings, latency, tokens) and the retrieval record with the four Europe PMC queries |
| `12-live-mode-no-key-ask-state.jpg` | Live-report mode with no API key: the real failure notice, disabled controls and the question form |
| `13-mobile-onboarding.jpg` | Mobile: the collapsed sidebar and the introduction before any control |
| `14-mobile-report-badges-stacked.jpg` | Mobile: status, evidence strength and four relationship counts stacked vertically |
| `15-mobile-prediction-chart.jpg` | Mobile: the ranked-token chart, which holds its two-column layout |
| `16-install-locally-panel.jpg` | The in-app install panel with both command blocks |
| `17-personal-api-key-panel.jpg` | The personal-key panel and its disclosure, with an empty key field |
