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
introduction occupies about two and a half screens before any control. The badge row
stacks into six full-height blocks, so Status, Evidence strength and four counts fill a
screen and a half on their own. The ranked-token chart survives well (screenshot 15): the
two-column layout holds and the labels stay legible.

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

Four modes in a radio, four tabs, deep links, and expanders for secondary content. Flat,
predictable and correct for the current scope. There is **no navigation between reports**,
because there is nothing to navigate between — a direct consequence of session-only
persistence.

## Visual hierarchy

Mostly clear: product identity, then introduction, then cards, then the prediction banner,
then tabs. One inversion matters: on the Report tab the four relationship counts are the
largest elements (screenshot 3) and are the **least validated** content in the report. The
caveat that they are the model's judgment sits below them in grey caption type. The same
inversion is worse on mobile, where the counts occupy a screen and a half.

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
* **Issue.** Direction is carried by colour *and* by an explicit label on every point, so
  colour is not load-bearing — good. But the legend text (`Positive residual (+)`) and the
  axis title (`Rank (1 = strongest)`) use "strongest", which the limitations explicitly say
  the order does not establish.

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

Two are good: live mode with no key (screenshot 12), and the ready-but-unasked state, which
says what a report will cost in time and requests. One is missing: there is no empty state
for "you have no saved reports", because there is no saving.

## Report readability

Strong. Summary, evidence grouped by label with verified quotations, interpretations with
their token chips, hypotheses in expanders with a proposed experiment, limitations in two
columns separating *Stated by the LLM* from *Stated by the pipeline* (screenshot 6), then
downloads. The two-column limitations split is a genuinely good piece of design: it shows
at a glance which caveats the model volunteered and which the system imposes.

## Publication exploration

The weakest interactive surface. Twelve static cards with title, authors, journal, year,
three links, a score, a cited/not-cited badge, the `Found by:` ranking texts and verified
excerpts (screenshot 7). No sort, no filter, no search, no grouping, and no access to
papers ranked below *k*. In the shipped example the top-ranked paper is **not cited**,
which is the documented failure mode and the thing a researcher most wants to pull on.

## Prediction presentation

Correct and careful: the residual caveat is stated above the chart, not below it; decoded
values are a separate section marked experimental; the raw model output is shown verbatim;
the agreement counts (25/25, 14/25) are stated as facts rather than hidden. The one gap is
interactivity — no gene on this tab links to anything on the others.

## Provenance presentation

Complete and well organised into Experimental context, Prediction, Generation and Retrieval
(screenshots 10, 11), including the full query strings and per-query result counts. One
field is absent across the whole application: **the device used for embedding**. The
application never passes `device` to `SentenceTransformerEmbedder`, so sentence-transformers
chooses, and no report records what it chose.

## Onboarding

Honest, thorough and front-loaded. It explains the product completely before showing any of
it. The single highest-value change is to put the example in front of the explanation.

## Research-workflow discoverability

Low, because there is little workflow to discover. A user can find: ask a question,
read four tabs, download two files. A user cannot discover prediction comparison (CLI
only), prediction selection (only with a registry configured), or any way to keep work —
and two of those three are finished features.

## Priorities from this audit

**P1.** Constrain prose line length (CSS only). Promote the "model-labelled" qualifier to
the evidence group headings rather than a caption below the counts. Add sort and filter to
the Publications tab. Record the embedding device in provenance.

**P2.** A mobile-first pass at the onboarding, with the example above the explanation and
the badge row kept horizontal. Rename *verified* to *quote checked*. Link genes to the
evidence that mentions them.

**P3.** A light theme — real work, because the palette must be re-stepped and re-validated
against a light surface, and worth doing only alongside a print or figure export.
