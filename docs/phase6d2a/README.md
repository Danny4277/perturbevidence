# Phase 6D.2A — independent data discovery and documentation research

Status: **metadata research and feasibility assessment, 2026-12-22.** No dataset download, no
expression matrix access, no model or decoder download, no inference, no accelerator use, no
external communication, and no change to production code, prompts, schemas, prediction artifacts,
benchmarks or the frozen Phase 6D.1 protocol. **Total external expenditure: $0.**

## The two headline results

**1. No qualifying independent dataset exists in anything searched. Class A is empty.** The
universe of K562 pooled single-cell CRISPR screens, as the public catalogues index it, contains no
independently generated genome-scale CRISPRi screen with a MYC arm: the large-perturbation K562
screens in the public record *are* CellGemma's training families, and the recent K562 CRISPRi work
is either small (seven targets), enhancer-directed, knockout rather than interference, or read out
by a growth or sorted phenotype instead of a transcriptome. One candidate is classified B pending
information that would most likely reject it. This is a statement about what these searches found on
this date, not a proof of non-existence — the limitations are listed in
[source-discovery.md](source-discovery.md).

**2. The authoritative documentation resolves more of the model's semantics than Phase 6D.1 could
establish — and not the one thing that matters most.** The technical report defines the residual,
the signed tokens, the global mean shift and the whole normalization pipeline explicitly. It does
**not** say whether MYC was held out, and no source enumerates any held-out pool.

| Class | Count |
|---|---|
| **A** — satisfies all assessable screening requirements, with sufficient evidence of independence | **0** |
| **B** — plausible, needs more information before eligibility can be established | **1** |
| **C** — training-family consistency evidence only | **4** |
| **D** — ineligible or incompatible | **11** |

## Documents

| Document | What it contains |
|---|---|
| [cellgemma-documentation-audit.md](cellgemma-documentation-audit.md) | The eleven documentation questions, each classified as explicitly documented / supported / inferred but unverified / unknown / conflicting, with first-party citations by section number, and a table of what this resolves against Phase 6D.1's blocking conditions |
| [source-discovery.md](source-discovery.md) | The auditable search record: every catalogue, every query verbatim, hit counts, the search date, the near misses, and six stated limitations |
| [candidate-matrix.tsv](candidate-matrix.tsv) | Sixteen candidates × twenty-three fields, including which frozen eligibility criteria each satisfies, fails or leaves unknown |
| [training-independence-audit.md](training-independence-audit.md) | Each candidate placed in one of the six provenance states, with the two asymmetries that govern every row |
| [evaluation-feasibility.md](evaluation-feasibility.md) | Whether each frozen criterion is assessable from public metadata, the justification for the fifty-perturbation cutoff, the contingent plan for the one Class B candidate, costs, and the recommended next decision |

A technical inquiry for the CellGemma maintainers was drafted **for Daniel to review personally**.
It is deliberately **not committed to this repository** and **has not been sent, published, posted
as an issue or submitted as a discussion**; nobody has been contacted. The local copy sits at
`docs/phase6d2a/maintainer-inquiry-draft.md`, listed in `.git/info/exclude`, following the same
pattern this project already uses for the unpublished rebrand assessment.

## What the documentation now settles

Each of these is a first-party statement, cited by section in the audit, not an inference.

* **The residual** is `δ_res = y_pert − max(0, x_ctrl + Δ̄)` — the clip belongs to the baseline
  state, not to the shift. (Report §M.1.1, Eq. M.2.)
* **A signed token's sign** is the sign of that residual, and its rank is the order of the
  residual's absolute magnitude, interleaved up/down until one direction is exhausted. (Eq. M.8.)
* **The global mean shift** is the dataset-wide average of `(ȳ_{c,p} − x̄_c)` across all observed
  condition pairs of the screen, taken over **training** cells. (Eq. M.6.) Phase 6D.1 recorded this
  averaging universe as unknown.
* **The normalization** is: pseudobulk raw counts by balanced k-means in PCA space, scale to a
  dataset-specific target library size, then natural `log(1 + x)`. For this project's decoder
  family — Nadig & Replogle Perturb-seq — the parameters are **k = 3** and **target depth
  S = 12,142**, with a Wilcoxon DEG threshold of 3.7. (§M.2.2, Table M.4.) Phase 6D.1 recorded the
  model's units as unknown.
* **The generative gene vocabulary has 19,881 tokens**, one per canonical HGNC protein-coding
  symbol, randomly initialized at the start of CellGemma training. (§M.1.1, §M.2.2, §M.2.3.)
* **The holdout rule** for genetic screens: the held-out pool is anchored on the fixed public
  Virtual Cell Challenge and Norman benchmark splits and quarantined across all four Nadig &
  Replogle cell lines, with three named exceptions. (§M.2.3.)
* **One cutoff is published** — the Gemma 4 backbone's, January 2025 — and three fine-tuning
  datasets post-date it, so **CellGemma's own fine-tuning cutoff is unstated**. (§M.2.3.)
* **The `k562` decoder was trained on the Nadig & Replogle K562 training partition only**, one
  decoder per cell line. (§M.1.3.)

## What remains blocked

1. **Whether MYC was held out — still unknown.** The rule is documented; the membership is not
   published, and the public request for split manifests is unanswered. This is unchanged from
   Phase 6D.1 and is the most consequential unknown.
2. **No independent dataset.** See result 1 above.
3. **The generative vocabulary's membership is unknown**, so a gene's absence from a prediction
   still cannot be read as inability to emit. Knowing the count is 19,881 does not say which genes.
4. **19,881 versus 18,238 — conflicting first-party evidence.** The report says profiles are
   assembled across all 19,881 genes; the shipped `k562` decoder gene order holds 18,238
   checksum-verified symbols, and 18,238 appears in no published source. Unexplained.
5. **The decoder's direction feature is described two ways by two first-party sources** — "+1 or
   −1" in the report, a 1.0/0.0 flag in the model card's own example — and which encoding the
   released weights were fitted against is not stated. This project's decoded values used the model
   card's encoding.
6. **Truncation and rank depth are undocumented.** No source says how many genes should be
   generated, what a generation that reaches the token cap means, or how far down a list
   predictions remain reliable.
7. **Duration is asymmetrically blocked** — resolvable for a future dataset, unrecorded for every
   prediction this project holds.
8. **The decoder's output scale is supported, not documented.** The training pipeline's units are
   explicit; a statement that the decoder's own input and output are on that scale is not. **E2
   therefore remains blocked**, and **E1 remains external proxy agreement.**

## The frozen protocol is unchanged

Nothing in Phase 6D.2A modifies [docs/phase6d1/](../phase6d1/). E1 stays **external proxy
agreement**; E2 stays **blocked**; the A / B / C distinction between decoder gene order, generative
vocabulary and observed prediction membership stands; the eligibility criteria, the 10,000-gene
threshold, the fifty-perturbation cutoff, the outcome precedence and the non-circular replicate
robustness analysis are all untouched; and the prohibition on activating an additional genuine
prediction before its signed-token semantics are independently established is preserved.

Three of protocol §0.2's four conditions now have explicit documentary answers and the fourth has a
supported one, which makes E1's classification a live protocol question rather than an unanswerable
one. **It is not answered here.** Changing it would be a dated amendment to a frozen protocol,
which this phase is not authorized to make.
