# Visual and user-experience audit

The application was run locally in its approved offline configuration — `BIOCOPILOT_RETRIEVAL=runtime`,
`GEMINI_API_KEY`, `GOOGLE_API_KEY` and `BIOCOPILOT_HOSTED` unset, the historical example as
the default mode — and inspected at 1440 × 1100 and at 375 × 812. **No production file was
changed for these captures and no control was added.** No Gemini or Europe PMC request was
made; the live-mode captures show the real no-key state, not a simulation.

Screenshots are in [`screenshots/`](screenshots/) and are referenced by number. The four
simulated failure panels already committed at `docs/screenshots/09`–`12` were produced by
`scripts/preview_failure_states.py`, which prints *Simulated error state* on every page it
renders; they are cited here rather than re-captured, and nothing in this folder is
simulated.

## Desktop layout — good

A fixed sidebar carries mode, live setup, advanced settings and the clear-reports button;
the main column holds the identity block, the introduction, the cards, the prediction
banner and the four tabs. Measured widths are comfortable and no element overflows
(screenshots 1, 2, 3). The tab strip is the right control for four parallel views of one
object, and the deep links (`?mode=`, `?tab=`) work.

**Issue.** The main column is unconstrained, so on a 1440 px window the introduction runs
at roughly 150 characters per line (screenshot 1) — well past the 60–80 that long prose
wants. A `max-width` on the prose blocks alone would fix it in `app/styles.py`.

## Mobile layout — the weakest surface

At 375 px (screenshots 13, 14, 15): the sidebar collapses behind a `»` affordance at the
top left, so **mode selection — the primary navigation — is hidden by default**. The
introduction occupies substantial space before the report. In screenshot 14, status,
strength and four counts stack vertically. All six fit within the visible capture, while
the qualification below them is out of view. Screenshot 15 retains a legible two-column
ranked-token chart.

**Issue.** Nothing is broken, and nothing is adapted. This is a desktop layout reflowed.

## Light and dark modes

`.streamlit/config.toml` pins `base = "dark"` with a deep-blue surface `#0b1b33`. **There
is no light mode**, and a user whose system prefers light gets dark anyway. The comment in
`app/styles.py` records that the chart hues were picked for this surface and checked with a
palette validator against it, which is the right way to do it — and it is also what makes a
second theme real work rather than a toggle: the three data colours would have to be
re-stepped and re-validated for a light surface.

For printing and for journal figures, dark is the wrong default, and the only current route
is the Markdown export.

## Navigation

The sidebar switches modes and the tabs show four views of the current report.
Several reports may coexist in session state. A matching request can retrieve one,
but there is no navigable history or saved investigation list.

## Visual hierarchy

Mostly clear: product identity, then introduction, then cards, then the prediction banner,
then tabs. One inversion matters: on the Report tab the four relationship counts are the
largest elements (screenshot 3) and are the **least validated** content in the report. The
caveat that they are the model's judgment sits below them in grey caption type. The same
inversion is particularly visible in the mobile capture (screenshot 14).

## Typography

Streamlit defaults with a tightened wordmark. Legible, consistent, with a reasonable code
face for queries and checksums. Line length on desktop is the only typographic problem.

## Information density

Two opposite problems in one application. The onboarding is **under-dense**: four value
cards and four mode cards cover overlapping ground in about 560 words of product copy,
followed by two more explanatory paragraphs, before the first action. The Provenance tab is **appropriately dense** and the Prediction tab's decoded
section is **over-dense** — a 150-word warning paragraph immediately above the figure it
warns about (screenshot 9), which is the arrangement least likely to be read.

## Scientific charts

Three Altair charts: the ranked-token dot plot (screenshot 8) and two signed bar charts for
decoded residual and decoded LFC (screenshot 9).

* The dot plot is an honest encoding — order and sign only, because the prediction carries
  no magnitudes — and it pays for that honesty by looking like a chart missing an axis. The
  raw generated text and a `rank / token / gene / direction` table sit beside it, so the
  same information is available as text: that is the right accessibility fallback.
* The two bar charts are correct, and they are the only magnitude-bearing figures in the
  application while being the least trustworthy numbers in it. They are correctly fenced
  behind *(experimental)*, the caveat and two expanders.
* Colour semantics are consistent: `#f4696a` positive, `#4d9bf0` negative, `#8b6ef0`
  decoded, with white reserved for interface accents so no control can be read as data.
  The pair is a warm/cool polarity pair, which is the right choice for a signed quantity,
  and `app/styles.py` records that it was validated against the surface.
* **Issue.** The legend names the sign. The axis title `Rank (1 = strongest)`
  suggests a strength claim. Prefer “Token order (1 = first)” and keep the sign
  visible in text.

## Accessibility

**Good:** every chart has a textual equivalent on the same page; direction is never
colour-only; the palette was validated for contrast and CVD against the surface; tabs and
radios are native Streamlit controls with keyboard support; links carry real text.

**Gaps:** no light or high-contrast theme; the mobile sidebar is behind an icon-only
control; several caveats are inside collapsed expanders, so a screen-reader user meets the
claim before the qualification exactly as a sighted user does; `aria` labelling is
whatever Streamlit emits and was not independently audited.

## Loading states

The strongest part of the experience and easy to miss. `run_research(events=...)` reports
each stage as it happens — *Searching Europe PMC: query 2 of 4…*, *Embedding 25 abstracts
from query 2 of 4 (EmbeddingGemma on CPU)…*, *Waiting for Gemini (request 2)…* — and the
callback cannot change a report (an exception in it is swallowed, and a test asserts the
report is unaffected). For a two-to-three-minute wait this is exactly right. The hosted
path additionally warns before the wait what the wait will be.

## Error states

Thorough. Each failure says whether anything was sent, separates this application's limits
from Google's quotas, scrubs secrets, and never falls back from a personal key to the
shared one; simulated examples are at `docs/screenshots/09`–`12`. The live-mode no-key
state (screenshot 12) is concrete — *No Gemini API key found. Set `GEMINI_API_KEY` in the
shell that starts Streamlit, then restart the app* — and **disables rather than hides** the
suggestion buttons and the Generate button, which keeps the page's shape stable.

## Empty states

Live mode explains the missing key (screenshot 12). The ready state gives a time
estimate and oversimplifies request counts. The app lacks a saved investigation list.

## Report readability

Strong. Summary, evidence grouped by label with verified quotations, interpretations with
their token chips, hypotheses in expanders with a proposed experiment, limitations in two
columns separating *Stated by the LLM* from *Stated by the pipeline* (screenshot 6), then
downloads. The two-column limitations split is a genuinely good piece of design: it shows
at a glance which caveats the model volunteered and which the system imposes.

## Publication exploration

The historical example has twelve static cards with source links, scores, citation
badges and ranking text labels. In screenshot 7, a reader can open the first paper's
links to consider its relevance. Its uncited status alone does not demonstrate an
omission. Search and filters could work on the cards today. Showing unselected
candidates would require additional data outside the report.

## Prediction presentation

Correct and careful: the residual caveat is stated above the chart, not below it; decoded
values are a separate section marked experimental; the raw model output is shown verbatim;
the reference shows sign **disagreements** against decoded residuals (25/25)
and final LFC (14/25). These are different comparisons from the full-length study.
A gene on this tab cannot yet filter other tabs.

## Provenance presentation

The tab groups Experimental context, Prediction, Generation and Retrieval
(screenshots 10, 11), including the full query strings and per-query result counts. One
gap is **the device used for embedding**. The embedding model revision is also missing. The
application never passes `device` to `SentenceTransformerEmbedder`, so sentence-transformers
chooses, and no report records what it chose.

## Onboarding

Honest, thorough and front-loaded. It explains the product completely before showing any of
it. The single highest-value change is to put the example in front of the explanation.

## Research-workflow discoverability

Downloads are available from the Report tab. A saved file cannot be reopened
inside the app. Selection requires a local registry. Prediction comparison remains
available only through the CLI and library.

The empty live view promises one Gemini request per report
(`app/streamlit_app.py:839–842`). Reuse may cost zero requests and a retry can
raise the count to two. Suggested copy for a future UI change is “A fresh report
can require up to two Gemini requests. Reusing a report sends none.”

## Priorities from this audit

**P1.** Constrain prose line length (CSS only). Promote the "model-labelled" qualifier to
the evidence group headings rather than a caption below the counts. Add sort and filter to
the Publications tab. Record the embedding device in provenance.

**P2.** A mobile-first pass at the onboarding, with the example above the explanation.
Keep the model-judgment qualifier adjacent to the counts even when they wrap. Rename *verified* to *quote checked*. Link genes to the
evidence that mentions them.

**P3.** A light theme — real work, because the palette must be re-stepped and re-validated
against a light surface, and worth doing only alongside a print or figure export.
