# Phase 6D.2A — independent data discovery and documentation research

Status: **metadata research and feasibility assessment, 2026-12-22.** No dataset download, no
expression matrix access, no model or decoder download, no inference, no accelerator use, no
external communication, and no change to production code, prompts, schemas, prediction artifacts,
benchmarks or the frozen Phase 6D.1 protocol. **Total external expenditure: $0.**

## The two headline results

**1. No qualifying independent dataset was identified within the documented search scope. The
qualifying set is empty.** Within the catalogues, queries and dates recorded in
[source-discovery.md](source-discovery.md), no independently generated K562 CRISPRi screen with a
MYC arm and the required replicate structure was found. The large-perturbation K562 screens the
public catalogues index *are* CellGemma's training families; the recent K562 CRISPRi work is either
small, enhancer-directed, knockout rather than interference, or read out by a growth or sorted
phenotype instead of a transcriptome. **This states what these searches found on 2026-12-22 within
their scope. It is not a claim that no such dataset exists**; the scope's six limitations are
recorded in the discovery report.

**2. The authoritative documentation resolves more of the model's semantics than Phase 6D.1 could
establish — and not the one thing that matters most.** The technical report defines the residual,
the signed tokens, the global mean shift and the whole normalization pipeline explicitly. It does
**not** say whether MYC was held out, and no source enumerates any held-out pool.

### Final counts

| Class | Count | |
|---|---|---|
| **A** — satisfies all assessable screening requirements, with sufficient evidence of independence | **0** | |
| **B** — plausible, needs more information before eligibility can be established | **0** | the one former Class B was resolved to D from primary sources |
| **C** — training-family consistency evidence only | **4** | |
| **D** — ineligible or incompatible | **12** | one of these rows records a catalogue searched with a nil return rather than a dataset |

**Records reviewed and distinct experiments are different numbers, and are reported separately.**
Across seven GEO queries (2,340 hits in total), **183 record summaries were read**; the queries
overlap, so the distinct-record count is lower. Four Europe PMC queries contributed 75 further
titles with abstracts read where relevant, and six first-party documents plus three repository APIs
were read in full. The candidate matrix's **16 rows cover 15 dataset-level identifiers plus one
catalogue nil-return**, and those 15 identifiers correspond to **about 11 distinct underlying
experimental datasets or programmes**, because three rows (the Replogle pseudobulk release, the
Nadig & Replogle family entry and the 2026 Zenodo reanalysis) all stand over **one** underlying
screen family, two series belong to one study, and the ENCODE row stands for a block of dozens of
series from one consortium programme.

### GSE339461 is now Class D, on primary-source evidence

The one candidate Phase 6D.2A first classified B has been screened to completion from the primary
publication (Grabski et al., *Cell* 2026, `10.1016/j.cell.2026.09.017`; preprint
`10.1101/2025.09.19.676866`) and the GEO metadata records, with no file downloaded.

* **The newly generated K562 CRISPRi experiment is the HDAC perturbation screen.** Two independent
  primary sources say so: the sample's supplementary file is named
  `GSM9896011_hdac_perturbation_screen.rds`, and the paper's own methods section is headed "HDAC
  perturbation screen experimental details" and describes exactly this experiment.
* **It is distinct from the reference dictionaries the paper maps onto.** The paper combines
  fingerprints from three dictionaries — sci-Plex, Genome-Wide Perturb-seq and the HDAC
  perturbation screen — of which the first two are pre-existing. GWPS is obtained "from Figshare
  with accession number 20029387", which is the Replogle 2022 release: CellGemma's *Nadig &
  Replogle* training family, and the same release this project used in Phases 3 and 4.
* **Criterion 3 is unresolved, not satisfied.** Frozen protocol line 88 requires CRISPRi knockdown
  *of the predicted target* by the same mechanism, and only one half is established. The mechanism is
  compatible — a dCas9-based CRISPRi pool read out by direct-capture Perturb-seq — but the predicted
  target MYC is not documented in this screen, so the target half is unresolved and criterion 3 is
  recorded as unresolved rather than as satisfied.
* **Criterion 5 fails.** No independent biological replicate of this screen is documented anywhere.
  The paper's own words place its replication at guide level — "our dictionary included Perturb-seq
  data from 4 different independent gRNA" — and the methods describe one guide pool, one
  transduction at MOI 0.05–0.1, eight days of selection and one direct-capture run. The same paper
  uses explicit "Replicate 1 / Replicate 2" language for *other, pre-existing* datasets and uses
  none for this screen. Guides, libraries, cells and technical replicates are not biological
  replicates.
* **Criterion 5b fails as documented.** No source states fifty or more targeting perturbations in
  the deposited experiment. The only perturbation count the paper gives is "10 individual HDAC
  perturbations", and that figure mixes GWPS fingerprints with this study's new profiles.
* **MYC is not documented as present.** It occurs **zero times** in the full text of the primary
  publication, and the pool targets HDAC-family genes. That is not proof of absence, and the
  classification does not rest on it.
* **The "20 gene targets" lead is not confirmed by any primary source.** The paper states "four
  guides per gene" and gives no gene count for the deposited pool; the exact list is in its
  Supplementary Table 2, which is supplementary scientific data and **was not downloaded**. A
  catalogue count of 20 could be 20 guides over five genes or 20 genes over eighty guides, and no
  primary text distinguishes them. It is recorded as an unconfirmed lead.
* **Provenance.** The measurements were newly generated for this study, so the deposited cells are
  not derived from a training family. Two indirect links are documented and recorded: the guide pool
  reuses two guides per gene from the GWPS CRISPRi guide library, and the paper's genome-wide
  reference dictionary is the training-family release named above. Dates: preprint 2025-09-20, GEO
  submission 2026-07-22, public 2026-07-27, last updated 2026-10-26, journal article 2026-10-09 —
  so the cells were generated on or before September 2025, which is the deposition-versus-underlying-cells
  caution of criterion 1 in concrete form.

**Missing screening metadata is not deferred to analysis time.** Frozen §10.1 decides screening
*before a file is opened as evidence*: every mandatory §1 criterion must be established from the
documentation first, and a mandatory criterion that **cannot be evaluated** from it gives the
screening outcome **`not run`**, exactly as a documented failure does. The analysis-time
**`inconclusive`** branch of §10.2 is reserved for a shortfall revealed while analysing a dataset
that was already eligible on every mandatory criterion. The two are not interchangeable in either
direction, and treating an absent replicate statement as something to check once the file is open
would invert the protocol.

## Documents

| Document | What it contains |
|---|---|
| [cellgemma-documentation-audit.md](cellgemma-documentation-audit.md) | The eleven documentation questions, each classified as explicitly documented / supported / inferred but unverified / unknown / conflicting, with first-party citations by section number, and a table of what this resolves against Phase 6D.1's blocking conditions |
| [source-discovery.md](source-discovery.md) | The auditable search record: every catalogue, every query verbatim, hit counts, the search date, the near misses, and six stated limitations |
| [candidate-matrix.tsv](candidate-matrix.tsv) | Sixteen rows × twenty-three fields, including which frozen eligibility criteria each satisfies, fails or leaves unknown |
| [training-independence-audit.md](training-independence-audit.md) | Each candidate placed in one of the six provenance states, with the two asymmetries that govern every row |
| [evaluation-feasibility.md](evaluation-feasibility.md) | Whether each frozen criterion is assessable from public metadata, the justification for the fifty-perturbation cutoff, why no acquisition plan is proposed, costs, and the recommended next decision |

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
   *(Forward reference, 2026-12-23: answered in [Phase 6D.2C](../phase6d2c/README.md) by an
   authorized clarification from a member of the CellGemma team — MYC knockdown in K562 was
   excluded during effect-size filtering and is in neither partition. The statement above
   remains the correct record of what the public sources said, and still do: the membership is
   not published. The encoding conflict recorded in
   [cellgemma-documentation-audit.md](cellgemma-documentation-audit.md) is resolved there too,
   in favour of the model card's implementation. Neither resolution relaxes any Phase 6D.1
   criterion, and Phase 6D.2B remains blocked.)*
2. **No independent dataset.** See result 1 above.
3. **The generative vocabulary's membership is unknown**, so a gene's absence from a prediction
   still cannot be read as inability to emit. Knowing the count is 19,881 does not say which genes.
4. **The relationship between the 19,881 generative gene tokens and the committed 18,238-symbol
   `k562` decoder gene order is unresolved.** Both numbers are established — 19,881 from the report,
   18,238 checksum-verified here — and **no primary documentation states that the same gene space is
   required for both**. There is documentary reason to think it need not be: decoders are trained
   per dataset and per cell line, and the model card tells callers to discard tokens outside their
   own dataset's gene list. **No decoder defect is inferred, and no missing-gene count follows from
   the difference in cardinality**: without the vocabulary's membership, a set difference cannot be
   computed, and two sets of different size need not nest.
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

The §0.2 compatibility conditions are now assessed **one at a time** rather than counted
([cellgemma-documentation-audit.md](cellgemma-documentation-audit.md)): the documented training
preprocessing and the definition of the training mean shift are explicit; the released decoder's
input and output units and the provenance of the shipped mean-delta vector are supported or inferred
but unverified; **a mapping from a candidate dataset's normalization onto that scale has no subject
at all**, since there is no candidate; and the clip's *behaviour* is documented while its
*compatibility* with a measured leave-one-out comparator is **not established**. The two conditions
that would bear on E1's classification are the two that remain open, so **E1 stays external proxy
agreement** and nothing here is offered as grounds for reclassifying it. Any such change would be a
dated amendment to a frozen protocol, which this phase is not authorized to make.
