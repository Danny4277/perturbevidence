# Phase 6D.1 — frozen biological evaluation protocol

Status: **frozen 2026-12-22, before any qualifying dataset exists.** That is the point: the
criteria are fixed while nobody knows what the numbers will be, so they cannot be adjusted to
the result afterwards. Any change to this document after a dataset is in hand must be a dated
amendment that states what was known at the time of the change, and a protocol amended after
seeing an outcome invalidates that outcome.

This protocol is **not authorized to run.** It defines what Phase 6D.2 would do if, and only
if, a qualifying dataset is established under
[independence-assessment.md](independence-assessment.md) §3.

## 0. Two experiments, never merged

| | **E1 — signed-token directional validation** | **E2 — quantitative decoder validation** |
|---|---|---|
| Claim under test | The sign of a predicted token matches the measured direction of change more often than the stated baselines | The decoder's residuals predict measured magnitudes |
| Unit of prediction | The signed token, which carries no magnitude | The decoded residual |
| Survives an unknown scale? | **Yes** — direction is invariant under any increasing transform of expression | **No** |
| Runnable today? | Yes, given a qualifying dataset | **No.** The model's units and normalization are unknown (evidence audit §2.6), so there is no defined quantity to compare. E2 stays blocked until they are recorded |

E1's outcome says nothing about E2, and a success in E1 must never be reported as decoder
validation. If E2 ever becomes definable, it runs as a separate experiment with its own
pre-registered criteria.

## 1. Dataset eligibility and exclusion

**Eligibility — all must hold, each recorded before any file is read as evidence:**

1. Independence from model training established per §3.1 of the independence assessment
   (absent from every listed training family *and* published after the checkpoint's data), with
   the evidence recorded in writing.
2. Human, same cell line as the prediction (K562 for the committed reference), from the
   dataset's own metadata.
3. CRISPRi knockdown of the predicted target by the same mechanism.
4. Non-targeting guide controls from the same experiment, count recorded.
5. At least two independent biological replicates of both the perturbation and the controls.
6. Published normalization, reproducible from raw counts.
7. Ensembl gene identifiers present.
8. An open licence permitting this use, recorded.

**Exclusion — any one disqualifies:**

* Membership in, or derivation from, a listed training family.
* Unresolved provenance (for example a recorded cell type contradicting the publication, as in
  the local Norman copy).
* A highly-variable-gene panel so narrow that non-measurement cannot be distinguished from
  non-prediction. **Threshold, fixed now: fewer than 10,000 measured genes mapping to the model
  vocabulary excludes the dataset for E1 as a primary analysis.**
* No recorded knockdown efficiency.
* Fewer than 30 cells behind the perturbation's aggregate.

**Datasets are chosen on these criteria alone.** Trying several and keeping the one that agrees
best with the prediction is forbidden; if more than one qualifies, all are reported.

## 2. Prediction and measurement alignment

* **Prediction side.** One prediction, fixed before the dataset is opened: the full-length
  naturally terminated greedy run for the matched perturbation, at the pinned revision, with
  its generation configuration recorded. The committed 25-entry reference is reported as a
  secondary, underpowered analysis only (Phase 4 found 25 genes indistinguishable from chance),
  never as the headline.
* **Repeats.** A gene repeated in the token list is reduced to its **first occurrence**, fixed
  in advance. This matters: `−WDR43` appears at ranks 1 and 152 and the decoder disagrees with
  its own token at the second. Any other policy must be declared before the data is opened.
* **Dangling sign.** A trailing sign with no gene is dropped, as the notebook's parser does.
* **Direction convention.** The prediction's comparable quantity is the **token sign**, defined
  against the mean-shift baseline. The measured comparator is constructed to match it (§3), and
  the control-relative variant is reported as a clearly separate secondary endpoint. The two
  are never averaged or reported as one number.

## 3. Constructing the measured residual reference

Built from the measurements alone, with no input from the prediction:

1. Aggregate the perturbation's cells to a per-replicate profile using the dataset's published
   normalization.
2. Aggregate the non-targeting controls the same way, per replicate.
3. **Control-relative change** = perturbation − control, per gene, per replicate.
4. **Measured mean shift** = the mean control-relative change across *all targeting
   perturbations* in the dataset, computed **leaving the evaluated perturbation out** so it does
   not contribute to its own baseline. (Phase 4 measured this effect on Replogle: excluding MYC
   moved the mean shift by at most 0.000677 and flipped no sign. Small there; computed properly
   here regardless.)
5. **Measured residual** = control-relative change − leave-one-out measured mean shift. This is
   the primary comparator for E1, because it matches what a token's sign is defined against.
6. Every one of these is recorded with the number of cells and replicates behind it.

## 4. Gene mapping and duplicates

* Map by **Ensembl ID first**, symbol second, and record both counts; the Phase 3 assessment
  found 995 symbol mismatches from version drift alone.
* A symbol mapping to several Ensembl IDs, or the reverse, is **excluded** and counted, not
  resolved by guesswork.
* Duplicate measured rows for one gene are aggregated by the dataset's own documented rule, or
  excluded if it has none.
* The mapping rate is reported as a headline number. A rate below 60% of the prediction's genes
  makes the run **inconclusive** regardless of the metrics.

## 5. Missing genes and uncertain directions

* **A predicted gene not measured is excluded and counted.** It is never scored as a miss:
  absence from a panel is not a wrong prediction.
* **A measured gene not predicted is excluded from E1**, and reported in the coverage table.
  Without a recorded model vocabulary, silence cannot be distinguished from inability to emit.
* **An uncertain measured direction is excluded before scoring**, by a rule fixed now: a gene
  whose control-relative change does not have the same sign in every replicate, or whose
  replicate mean is within the per-gene noise band (defined as one standard error across
  replicates of zero), is **"direction uncertain"** and leaves the scored set. The count is
  reported. It is not scored as a miss and not imputed.
* A gene whose measured residual is exactly zero is likewise excluded and counted.

## 6. Metrics

**E1 primary endpoint.** Directional accuracy: the fraction of scored genes where the token
sign equals the sign of the measured residual, reported with the number of genes and the number
of replicates.

**E1 secondary endpoints**, each reported with its own denominator and none promoted to primary
afterwards:

* Directional accuracy against the control-relative change.
* Precision at k for k ∈ {10, 25, 50, 100}, separately for the `+` and `−` lists, against the
  measured top movers. (Phase 4's values on training-family data were poor — P@10 0.20 and 0.00
  — and that is the result to beat or confirm.)
* Spearman correlation between predicted rank and the rank of the measured absolute change,
  over the scored set, with the gene count.

**E2** is not defined here beyond its precondition, because defining magnitude metrics against
an unknown scale would be the error this protocol exists to prevent.

## 7. Baselines and null comparisons

A metric without these says nothing, and all are computed on **exactly the scored gene set**:

1. **No-change**: predict zero change. Reported, though it has no direction.
2. **Constant sign**: predict all-down and all-up. Phase 4 measured all-down at 0.5675 on its
   data, so **chance is not 0.5** and must never be assumed to be.
3. **CellGemma's own shipped baseline vector**, `max(0, control + mean_delta_global) − control`.
   **This is the baseline that matters.** Phase 4 showed the token sign repeats this vector on
   412 of 437 genes, so the reportable quantity is the paired decomposition: genes where the two
   agree, genes where they differ with the prediction right, genes where they differ with the
   vector right, and genes where the vector abstains at exactly zero. **A result that does not
   beat this vector is a negative result**, whatever the headline accuracy is.
4. **Permutation null**: 1,000 sign permutations over the same scored genes, and 1,000
   size- and composition-matched random gene draws, reported as the fraction at or above the
   observed value.

## 8. Uncertainty and replication

* **Genes from one experiment are not biological replicates.** Expression across genes within
  one sample is correlated through shared library size, cell state and batch, so a bootstrap
  over genes measures the stability of a ranking, not biological reproducibility. It may be
  reported, labelled as such, and never as a confidence interval for a biological claim.
* **The replicate is the biological replicate.** The primary uncertainty is the spread of the
  directional accuracy across the dataset's independent replicates; with fewer than two, the
  run is **inconclusive for the primary endpoint** and may report descriptive numbers only.
* The permutation nulls of §7.4 are the significance statement for the primary endpoint. No
  p-value is computed for anything else.
* Every reported number carries its denominator and its replicate count.

## 9. Leakage prevention

Fixed now, and each item is a thing that would invalidate the run:

* **Baselines are built from the measurements only.** The measured mean shift is leave-one-out
  and never uses the prediction, its gene set or its ranks.
* **The scored gene set is defined by the mapping and exclusion rules of §4 and §5, before any
  metric is computed**, and never by which genes score well.
* **No threshold is chosen after seeing the data.** The k values, the 60% mapping floor, the
  10,000-gene panel floor, the 30-cell floor and the uncertainty rule are fixed in this
  document.
* **No model configuration, decoding setting, prompt or revision is chosen using the evaluation
  data.** The prediction is generated and recorded before the dataset is opened, and its hash
  is written down first.
* **No decoder calibration, scaling or fitting against the measurements**, in this phase or any
  later one that cites this protocol. Fitting the decoder to the evaluation data would make E2
  circular in exactly the way training-family comparison already is.
* **The dataset is opened once.** If a protocol defect is found after opening it, the fix is a
  dated amendment and the run is re-reported as exploratory.

## 10. Outcomes, declared in advance

| Outcome | Condition |
|---|---|
| **Success** | On an independent, eligible dataset: directional accuracy on the primary endpoint above CellGemma's shipped baseline vector in the paired decomposition of §7.3, with 0 of 1,000 permutation draws at or above the observed value, consistent in sign across all replicates, on at least 60% gene mapping. Licenses exactly one claim: *the token signs carry information about measured direction for this perturbation, in this cell line, beyond the model's own shipped baseline.* Not generalization, not magnitudes, not mechanism |
| **Failure** | The prediction does not beat the shipped baseline vector in the paired decomposition, or the permutation null is not cleared. **Recorded and published as the result.** No metric is swapped, no gene set is re-cut, no secondary endpoint is promoted |
| **Inconclusive** | Fewer than two biological replicates, gene mapping below 60%, fewer than 30 cells behind the aggregate, or a direction-uncertain fraction above 25%. Reported as inconclusive with its reason; **not** retried on a different dataset in search of a conclusive one |
| **Not run** | No dataset satisfies §1. The honest outcome of the present state, and the expected one |

A negative result is a complete deliverable. Nothing in this protocol may be changed after the
scored numbers are seen.
