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
| Ask a follow-up question | **no** | **no** | **no** | **no** | **no** |
| Continue a previous investigation | **no** | **no** | **no** | **no** | **no** |
| Compare predictions | no (CLI only) | no | no | partly (CLI) | no |
| Save and reopen research | **no** | **no** | **no** | **no** | **no** |
| Export findings with provenance | yes | yes | yes | yes | yes |
| Tell measured biology from generated interpretation | yes | partly | partly | yes | partly |

Four rows are **no** for everyone. Three of them — follow-up, continuation, saving — are
the same missing capability seen from three angles, and they are the roadmap's first item.

## 1. The computational biologist

Reads perturbation screens, knows what a residual is, and will check the provenance before
the prose.

**What works.** The Provenance tab is what this user wants and is complete: checksums, the
source commit, a modified flag, prompt version and hash, settings, latency, token usage,
every query with its result count and the validation log (screenshots 10 and 11). The
distinction between a residual and a change versus control is stated at the top of the
Prediction tab rather than buried. The JSON export carries all of it.

**Friction.** The ranked-token chart carries no magnitudes, which is correct and still
reads as a chart with an axis missing. The Publications tab cannot be sorted or filtered,
so checking "which retrieved papers were ignored" means reading twelve cards in sequence —
and in the shipped example the top-ranked paper is marked **not cited** (screenshot 7),
which is exactly the case this user came to inspect. Papers ranked below *k* exist in the
index and are not shown at all.

**Missing.** A second question costs another full pipeline run and discards the first
report's context. Nothing can be saved. `scripts/compare_predictions.py` exists but is not
reachable from the interface.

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

**Missing.** No way to keep a single hypothesis. No way to ask "what about HBZ
specifically?" — the question that follows naturally from reading one. Nothing links a gene
in the token list to the evidence items that mention it, although both are on the page.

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

**Missing.** Any sense of progression: no second example, no guided path, no way to keep
what they read. The Tutorial is good and lives in `docs/`, not in the application.

**Incorrect assumption.** That a reader who sees "Supports (2) · Contradicts (0)" will not
read it as a score. Those four numbers are the largest type on the Report tab (screenshot
3), and on mobile they stack into six full-height blocks (screenshot 14) — the most
prominent thing in the report is the least validated thing in it.

## 4. The ML researcher evaluating CellGemma

Here for the model, not the biology.

**What works.** Best served of the five. The raw generated text is shown verbatim beside
the parsed table; the decoder investigation is documented to a level most repositories
never reach (`docs/decoder-direction-caveat.md`, `docs/phase3/findings.md`); the sign
disagreement is quantified (25/25 alone, 25/25 in context, 273/512 overall, 0/64 in the
bottom quarter) rather than hidden; the full-length generation, the reproduction comparison
and the factorial decoder probe are committed with checksums.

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
on mobile the introduction alone runs about two and a half screens before any control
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

1. **A second turn.** Every profile has an obvious follow-up question, and for every one of
   them the only route is to retype into the same box and spend another full pipeline run
   that knows nothing about the first.
2. **Somewhere for the work to live.** Reload the page and it is gone. The CLI can keep a
   report; the application cannot.
3. **A way into the literature.** Twelve static cards is a list, not an exploration, and
   the one case that most needs exploring — a top-ranked paper the model did not cite — is
   visible in the shipped example and cannot be acted on.
