# Researcher workflows

**These are expert walkthroughs and heuristic assessments.** The application was run
locally in its approved offline configuration and read alongside its source; each profile
below is a reasoned reading of what that user would meet, not an observation of a person.
**No human usability testing was performed, no participant was recruited, observed or
surveyed, and nothing here is a user-research finding.**

Twelve capabilities are assessed for five profiles. The verdicts are **yes**, **partly**
and **no**, and each one cites what it rests on.

## The matrix

| Capability | Computational biologist | Molecular / cancer biologist | Graduate student | ML researcher evaluating CellGemma | First-time visitor |
|---|---|---|---|---|---|
| Understand the purpose | yes | yes | partly | yes | partly |
| Understand what was predicted, and under which conditions | yes | partly | partly | yes | no |
| Ask an original biological question | partly | partly | partly | partly | partly |
| Investigate an individual prediction | partly | no | no | yes | no |
| Inspect supporting and contradictory publications | partly | partly | partly | partly | no |
| Tell direct evidence from contextual | partly | partly | no | partly | no |
| Ask a question that refers back to an earlier answer | **no** | **no** | **no** | **no** | **no** |
| Continue a previous investigation | **no** | **no** | **no** | **no** | **no** |
| Compare predictions | no (CLI only) | no | no | partly (CLI) | no |
| Save and reopen research | **no** | **no** | **no** | **no** | **no** |
| Export findings with provenance | yes | yes | yes | yes | yes |
| Tell measured biology from generated interpretation | yes | partly | partly | yes | partly |

Three rows are **no** for everyone. Saving and continuing an investigation require
history. Interpreting a contextual follow-up requires additional capabilities.

## 1. The computational biologist

Reads perturbation screens, knows what a residual is, and will check the provenance before
the prose.

**What works.** The Provenance tab is useful for inspecting checksums, the
source commit, a modified flag, prompt version and hash, settings, latency, token usage,
every query with its result count and the validation log (screenshots 10 and 11). The
distinction between a residual and a change versus control is stated at the top of the
Prediction tab rather than buried. The JSON export carries all of it.

**Friction.** The ranked-token chart carries no magnitudes, which is correct and still
reads as a chart with an axis missing. The Publications tab cannot be sorted or filtered,
so the user reads the example's twelve cards in sequence. Screenshot 7 shows an
uncited top-ranked paper. Its links are available for review. Similarity alone cannot
establish whether the paper should have been cited. The report omits unselected candidates.

**Missing.** A new report receives no previous turn, even when earlier results remain in
the session. Downloads survive but cannot be reopened in the app.
`scripts/compare_predictions.py` is available through the CLI.

**Incorrect assumption the product makes about them.** That they want one polished report.
This user wants to interrogate one report, and the interface offers no interrogation
beyond reading.

## 2. The molecular or cancer biology researcher

Wet-lab; cares whether the prediction is consistent with known MYC biology and what
experiment would settle it.

**What works.** The hypotheses carry a rationale and a **proposed experiment** with a time
course and an assay (screenshot 5) — the most directly actionable output in the product.
Evidence is grouped by label with verified quotations in context.

**Friction.** The vocabulary assumes the reader already has it: *residual*, *mean-shift
baseline*, *CRISPRi*, *token*, *decoded LFC*, *contrary probe*, *coverage*. Glossary
tooltips exist (`app/content.py:250`) but are attached to some terms and not others. The
caveat above the decoded values is a 150-word paragraph (screenshot 9) that this reader
will skip, and the figure most likely to be misread — a bar chart of decoded expression
values — sits immediately beneath it.

**Missing.** A reader can ask a standalone question about HBZ. There is no way
to attach it to an earlier hypothesis or filter the evidence by gene from the chart.

**Incorrect assumption.** That `supports` is a reliable label. It is the model's judgment,
it skews generous, and `docs/limitations.md` records named cases of indirect and
other-tissue evidence labelled `supports`. The application does say so — three times, in
small grey text, under expanders.

## 3. The graduate student

New to perturbation prediction; will take the output more literally than anyone else.

**What works.** The historical example opens with no key, no network and no install, and
the mode cards state what each mode needs and costs. "How it works" names each component
and links to it.

**Friction.** The example report is a `research-report-v1` report with **four dated
annotations correcting it** (screenshot 3) — this reader meets the product's corrections
before its results, and must understand prompt versioning to know which parts still stand.
The distinction between "verified" (the words are in that abstract) and "supports" (the
paper backs the claim) is the single most important thing for them to grasp and is carried
by a grey caption and an expander.

**Missing.** Any sense of progression: no second example, no guided path, no way to resume
in the app. The Tutorial is good and lives in `docs/`, not in the application.

**Incorrect assumption.** That a reader who sees "Supports (2) · Contradicts (0)" will not
read it as a score. Those four numbers are the largest type on the Report tab (screenshot
3), and they stack below status and evidence strength on mobile. In screenshot 14
the caveat falls outside the visible area.

## 4. The ML researcher evaluating CellGemma

Here for the model, not the biology.

**What works.** Best served of the five. The raw generated text is shown verbatim beside
the parsed table; the decoder investigation is documented to a level most repositories
never reach. In [Phase 3](../phase3/findings.md), the first 25 entries of one
512-entry generation show **0/25 sign agreement**
when decoded alone and **25/25** within that generation. Overall agreement is
273/512, with 0/64 in each direction list's bottom quarter. The separate T4
reference is a different generation.

**Friction.** The most valuable artifacts are in `benchmarks/` and `docs/`, not in the
application; the experimental 512-entry prediction cannot be viewed in the interface at
all. Comparison is CLI-only. Nothing in the application states which device produced the
embeddings.

**Missing.** Live inference — correctly, and clearly disclosed. A view of the full-length
prediction. Any in-app comparison.

**Incorrect assumption.** None material. This user is well served, and the product does not
oversell to them.

## 5. The first-time visitor

No background in perturbation prediction.

**What works.** The banner states "Precomputed predictions · no live CellGemma inference"
before anything else, and the prediction banner repeats that the question does not run
CellGemma (screenshot 2). That is the key misconception and it is pre-empted twice.

**Friction.** The first screen is about 560 words of product copy across eight cards and two intro paragraphs, plus two further explanatory paragraphs below them (screenshots 1 and 2);
the introduction extends beyond the first mobile viewport
(screenshot 13). The first interactive element below the fold is a mode radio in a sidebar
that is **collapsed by default on mobile**, so the primary navigation is behind a `»`.

**Missing.** A one-sentence "what am I looking at" with an immediate example. The product
explains itself thoroughly before showing anything.

**Incorrect assumption.** That a first-time visitor will read the limitations. They are
present, honest and extensive, and they are below the content they qualify.

## Confusing terminology, collected

| Term | Where | Why it confuses | Cheapest fix |
|---|---|---|---|
| **Residual** | Prediction tab, every report | Means "against a dataset-wide mean shift", not "against control" — the distinction the whole product turns on | Already explained in an expander; promote it to the chart's own subtitle |
| **Verified** | Publications tab, evidence excerpts | Reads as "this supports the claim"; means "these words are in this abstract" | Rename the badge *quote checked*; it is one string |
| **Supports / contextual** | Evidence groups | Reads as a verdict; is the model's judgment, and skews generous | Prefix the group heading with *model-labelled* |
| **Coverage** | Provenance tab | Means Europe PMC answered every query, not that the literature was covered | Rename *query completeness* |
| **Contrary probe** | Provenance, ranking texts | No external meaning | One-line gloss where it appears |
| **Token** | Prediction tab | Carries the ML sense, read by biologists as a gene entry | Acceptable; the table's `gene` column disambiguates |

## What all five need and none has

1. **Follow-up.** Each question must be self-contained. A new subject affects ranking
   without changing the reference acquisition queries.
2. **Continuity.** Users can export reports. They lack a named investigation they can
   reopen with the original prediction and evidence intact.
3. **Exploration.** Readers can open links from the example's twelve cards. Search and
   citation filters would help them choose what to inspect.
