# Phase 6D.1 — can independent biological validation be established now?

Status: **assessment only, 2026-12-22.** Nothing was downloaded, nothing was fetched over the
network, and no measurement was compared with a prediction. Local files were inspected
read-only, for metadata, and nothing was copied into this repository.

## Short answer

**No.** Every measurement available on this machine or previously assessed belongs to a family
CellGemma's model card lists as perturbation fine-tuning data. **Exactly one local file records
K562** as its cell type, and it does not contain the reference prediction's perturbation at all;
a second file whose published provenance is K562 records `A549` instead, which is an unresolved
discrepancy and not a confirmed K562 file. Independent validation needs a
dataset this project does not have, and acquiring one needs separate authorization
([request](#7-request-for-separate-authorization)).

## 1. What is locally available

Three single-cell files sit outside this repository on this machine, in a preprocessed
(GEARS-style) format. They were inspected with `h5py`, reading group keys and categorical
labels only — no expression matrix was loaded, no file was modified and none was copied.

| File | Size | Cells | Perturbations | Genes | Recorded cell type | MYC perturbation |
|---|---|---|---|---|---|---|
| `replogle_k562.h5ad` | 2.90 GB | 162,751 | 1,093 (10,691 `ctrl`) | **5,000** | K562 | **none** |
| `replogle_rpe1.h5ad` | 2.85 GB | — | — | 5,000 | RPE1 | not applicable: wrong cell line |
| `norman.h5ad` | 2.23 GB | 91,205 | 284 (7,353 `ctrl`) | 5,045 | **A549 (as recorded)** | **none** |

A fourth file, `data_spatial_omics/adata.h5ad`, is a different modality and not a perturbation
screen.

Four findings follow, and each is a blocker on its own:

1. **One confirmed K562 file, and no MYC row in it.** `replogle_k562.h5ad` is the only local
   file whose recorded cell type is K562. `norman.h5ad` is published as a K562 screen but
   records `A549`, so it is a file of **unresolved** cell type, not a second confirmed K562 one;
   `replogle_rpe1.h5ad` is RPE1. Neither of the two files whose conditions were listed —
   `replogle_k562.h5ad` and `norman.h5ad` — contains a `MYC` condition. The reference prediction
   is a CRISPRi knockdown of MYC, so none of these files can evaluate it — not even as the
   training-family consistency check Phase 4 already ran.
2. **All three are training family.** Replogle K562 and RPE1 are the *Nadig & Replogle
   Perturb-seq* family the model card lists; Norman is the listed *Norman CRISPRa* dataset.
   Independence fails before any other criterion is considered.
3. **The gene panel is a 5,000-gene highly-variable subset**, against the committed
   18,238-symbol decoder gene order. Even with a matching perturbation, much of a full-length
   prediction would likely be unmeasurable, and absence in the panel could not be distinguished
   from absence in the prediction. **Panel size alone does not establish this, and is not a
   coverage figure**: a count of measured genes says nothing about whether *these* predicted
   genes are among them. Prediction-specific coverage is the per-gene mapping rate of
   [protocol §4](biological-evaluation-protocol.md), computed against the prediction's own gene
   list — and it has not been computed for any candidate, because there is no candidate. The
   panel count is a dataset-level screening criterion, nothing more.
4. **The Norman copy records `A549` as its cell type**, while the published Norman 2019 screen
   is K562. Whether this copy was relabelled, re-derived or mislabelled is **unknown**, and an
   unresolved provenance discrepancy disqualifies a file from an evaluation reference
   regardless of everything else.

## 2. Why the Replogle dataset limits the conclusions, precisely

Phase 3 assessed the published Replogle 2022 pseudobulk release (figshare+
`10.25452/figshare.plus.20029387`, CC BY 4.0) and Phase 4 ran a comparison against it. The
limitation is not a formality, and it is worth stating exactly rather than as "it is training
data":

1. **The model card lists the family under perturbation fine-tuning** — *Nadig & Replogle
   Perturb-seq*, genome-scale CRISPRi across HepG2, Jurkat, K562 and RPE1. The `k562` decoder
   is that dataset's decoder.
2. **The model card does not say which perturbations were held out.** It reports a
   *Nadig/Replogle K562, Unseen Perturbation* split (Pearson Δ 0.45 ± 0.02 against a mean-shift
   baseline of 0.34 ± 0.01) without naming its members, so **whether MYC was seen by the
   released checkpoint is unknown**. No claim of held-out generalization is defensible, in
   either direction.
3. **The comparator is inside the model.** CellGemma ships a mean-delta vector; this dataset's
   own measured mean shift correlates with it at Spearman 0.9752. Scoring the prediction
   against the dataset therefore scores it largely against a vector it already carries, which
   is why Phase 4's 74.4% reduces to a **six-gene advantage on the cases where the prediction
   and that vector genuinely disagree about direction** — within an overall net of eleven genes,
   the other five being genes the vector does not call at all
   ([protocol §7.3](biological-evaluation-protocol.md)).
4. **The decoder was fitted on this family**, so any quantitative agreement between decoded
   values and these measurements would be consistency with the fitting data, not accuracy.
5. **Consequence.** A comparison against any Replogle-family file supports *"the pipeline
   reproduces the training distribution"*. It cannot support *"the prediction is biologically
   correct"*, *"the prediction generalizes"* or any statement about an unseen perturbation,
   whatever the numbers are. This holds for a good result and a bad one alike.

## 3. Unresolved requirements for a genuinely independent dataset

None of these is satisfied today. Each must be established *before* any data is used, from the
dataset's own documentation, not from how well it agrees with a prediction.

| # | Requirement | How it would be established | Status |
|---|---|---|---|
| 1 | **Independence from model training** | The dataset is absent from every family the model card lists (Nadig & Replogle Perturb-seq, LINCS L1000, SciPlex 3, Tahoe-100M, EmeraldBay, Norman CRISPRa, VCC, Parse, Dong, TISCH2), *and* published after the checkpoint's training cut-off, or demonstrably excluded. Both, because a list is not exhaustive evidence. **A publication date after the checkpoint is necessary and is not sufficient**: the deposition and the underlying cells can both predate the paper, an aggregator in the training list (Tahoe-100M, TISCH2, LINCS) can carry a re-release of the same experiment under a different accession, and a later paper can re-analyse earlier cells. Independence requires the date *plus* positive evidence about the accession, the cells behind it and any re-release of them | **unresolved** |
| 2 | **Matching perturbation** | CRISPRi knockdown of the same target gene, by the same mechanism — not a knockout, not an shRNA, not a drug | **unresolved** |
| 3 | **Matching organism and cell line** | Human K562 for the committed reference, recorded in the dataset's own metadata | **unresolved** |
| 4 | **Matching biological context** | Comparable culture conditions and assay; recorded, not assumed from the cell line's name | **unresolved** |
| 5 | **Appropriate controls** | Non-targeting guide controls from the same experiment and batch, with their count recorded | **unresolved** |
| 6 | **Experimental replicates** | Independent biological replicates, so uncertainty is estimated across replicates rather than across genes within one experiment | **unresolved**, and the hardest: most public Perturb-seq releases provide one experiment per perturbation |
| 7 | **Compatible expression normalization** | The published normalization read from the paper and reproducible from the raw counts. Required because the model's own units are **unknown** (see the evidence audit, §2.6) |  **unresolved** |
| 8 | **Gene identifier and vocabulary coverage** | Ensembl IDs present, mappable at a recorded rate into the committed 18,238-symbol **decoder gene order** (`benchmarks/gpu_reference/genes.npy`, checksum verified), over a panel broad enough to clear the protocol's 10,000-gene floor | **unresolved for a candidate** (none exists), but the **denominator is now settled**: the decoder gene order. Whether that order is the generative vocabulary remains unknown, so non-measurement still cannot be distinguished from inability to emit |
| 9 | **Perturbation efficiency** | Recorded on-target knockdown (the Replogle MYC row measured `fold_expr` 0.779 — a partial knockdown, while the prompt says only "knockdown"). Without it, prediction and measurement are not matched on dose | **unresolved** |
| 10 | **Perturbation duration** | Time from transduction to readout, recorded on both sides. Phase 6C left this unrecorded for every prediction in the registry, which is why two genetic predictions cannot reach its matched class | **unresolved on the prediction side as well** |

Requirements 1 and 6 are the binding ones. 1 cannot be satisfied by any dataset currently
identified; 6 is scarce in the public record.

## 4. What an unverified dataset must not be called

A dataset is **not** independent because it is new to this project, because it is not the
specific file Phase 4 used, because its name does not appear in a single list, or because it
was published by a different group. Independence is a property established from the model's
training documentation and the dataset's own provenance, recorded before use. Until then the
dataset is a *candidate*, and any result from it is a consistency check.

## 5. Could the protocol run without an independent dataset?

Partly, and the distinction matters for Phase 6D.2 scoping:

* **A training-family consistency check can be re-run** on a new target, and would be worth
  something only as a pipeline test. Phase 4 already did this for MYC; repeating it is not
  authorized and would add nothing.
* **A decoder quantitative check cannot be done at all** without measurements whose units and
  normalization are known, and the model's own units are unknown. This blocks magnitude
  validation independently of dataset independence.
* **A signed-token directional check is the only part that could, in principle, run** on an
  independent dataset — but **not because direction is scale-free**. An earlier version of this
  assessment said direction survives an unknown monotone scale; that holds for a comparison
  against a *single fixed control*, and fails for a residual against an *averaged or clipped*
  baseline, which is what a token's sign is defined against
  ([protocol §0.1](biological-evaluation-protocol.md) carries the counterexample). The check is
  therefore the protocol's primary endpoint as **external proxy agreement**, not as validation
  of the model-defined direction: the model's clipped baseline residual and a measured
  leave-one-out mean-shift residual are not shown to be the same quantity
  ([protocol §3.7](biological-evaluation-protocol.md)). Calling it validation would need the
  model's units, normalization, averaging universe and clip recorded first
  ([protocol §0.2](biological-evaluation-protocol.md)).

## 6. Blocking conditions, in order

1. **No independent dataset has been identified.** Everything available is training family.
2. **No local file contains the reference perturbation.** Even a consistency check is
   impossible from local data.
3. **The model's units and normalization are unknown**, so no quantitative decoder validation
   can be defined, let alone run.
4. **The generative gene vocabulary is not recorded**, so a gene's absence from a prediction
   cannot be read as inability to emit. The 10,000-gene criterion itself is **no longer
   blocked**: the committed decoder gene order supplies its denominator
   ([protocol §1.1](biological-evaluation-protocol.md)), and the threshold stands unchanged.
5. **Biological replicates are scarce** in public perturbation screens, so even an independent
   dataset may not support replicate-level uncertainty.
6. **The decoder direction caveat is unresolved** (signs collapse in the lower half of a
   real list), which bounds what a directional result could mean for the decoded values.
7. **The model's residual direction is not scale-free** and its comparator is not shown to
   match a measured mean-shift residual, so even a clean E1 result is **external proxy
   agreement** rather than validation of the model-defined direction
   ([protocol §0.1–§0.2, §3.7](biological-evaluation-protocol.md)).

## 7. Request for separate authorization

Source discovery and data acquisition are **not** authorized in Phase 6D.1, and are not done
here. The following would be needed, and is requested as its own authorization:

**7.1 Source discovery (network, no bulk download).** Search the public record — GEO, ArrayExpress,
the Single Cell Portal, recent CRISPRi Perturb-seq papers — for a human K562 CRISPRi knockdown
screen with non-targeting controls, biological replicates, recorded knockdown efficiency, and a
publication date after the checkpoint's training data — treating that date as **necessary and
not sufficient**, per requirement 1. For each candidate, record the
accession, licence, size, gene panel, replicate structure and the evidence for and against
independence, the deposition date as distinct from the publication date, and whether any listed
aggregator re-releases the same cells; and decide requirement 1 **before** any download. Estimated cost: $0 (public
metadata); estimated effort: one working session. Deliverable: a candidate table with an
independence verdict per row and no data downloaded.

**7.2 Acquisition, only if 7.1 finds a qualifying candidate.** Download one pseudobulk or
aggregated file, checksum it, record its licence, and keep it out of the repository, as Phase 3
did. Size is unknown until 7.1 names a candidate; the Replogle comparator was 0.08 GB
pseudobulk against 10.7–65.8 GB single cell, so the pseudobulk route is the one to ask for.

**7.3 A question to the CellGemma maintainers**, which needs no data at all and could resolve
two unknowns at once: which perturbations were held out of the *Unseen Perturbation* split, and
what units and normalization the decoder's inputs and outputs are in. Carried from the decoder
caveat's own next-steps list; still not asked.

If 7.1 finds no qualifying dataset, the honest outcome is that independent validation is not
currently possible, and Phase 6D.2 should not be run. **That is a legitimate result of this
assessment and is not to be worked around by relabelling a training-family dataset.**
