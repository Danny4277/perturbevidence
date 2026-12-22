# Phase 6D.1 — frozen biological evaluation protocol

Status: **frozen 2026-12-22, before any qualifying dataset has been identified**, and
**amended 2026-12-22 as a pre-data amendment** (§11) — before any candidate dataset, file or
outcome was inspected. That is the point: the criteria are fixed while nobody knows what the
numbers will be, so they cannot be adjusted to the result afterwards. Any change to this
document after a dataset is in hand must be a dated amendment that states what was known at the
time of the change, and a protocol amended after seeing an outcome invalidates that outcome.

This protocol is **not authorized to run.** It defines what Phase 6D.2 would do if, and only
if, a qualifying dataset is established under
[independence-assessment.md](independence-assessment.md) §3.

## 0. Two experiments, never merged

| | **E1 — signed-token directional agreement with an external proxy comparator** | **E2 — quantitative decoder validation** |
|---|---|---|
| Claim under test | The sign of a predicted token agrees with the sign of a measured comparator more often than the stated baselines | The decoder's residuals predict measured magnitudes |
| Unit of prediction | The signed token, which carries no magnitude | The decoded residual |
| Survives an unknown scale? | **Only conditionally** — see §0.1. Direction *against a single fixed reference* is order-based and survives a strictly increasing transform; direction *against an averaged or clipped baseline*, which is what a token's sign is defined against, does **not** | **No** |
| Runnable today? | Yes as proxy agreement, given a qualifying dataset; **not** as validation of the model-defined direction, which needs §0.2 | **No.** The model's units and normalization are unknown (evidence audit §2.6), so there is no defined quantity to compare. E2 stays blocked until they are recorded |

E1's outcome says nothing about E2, and a success in E1 must never be reported as decoder
validation. If E2 ever becomes definable, it runs as a separate experiment with its own
pre-registered criteria.

### 0.1 Residual direction is not invariant under an increasing transform

An earlier version of this protocol asserted that E1's direction is invariant under any
increasing transform of expression. **That is false**, and the error matters because the
token's sign is defined against a *baseline built by averaging*, not against a single reference
value.

Counterexample. Take one measured reference built as the average of two reference conditions
whose expression values are **1 and 8** — baseline 4.5 — and a perturbed value of **5**:

| | Perturbed | References | Averaged baseline | Residual | Direction |
|---|---|---|---|---|---|
| As measured | 5 | 1, 8 | 4.5 | **+0.5** | up |
| After squaring, a strictly increasing transform on non-negative values | 25 | 1, 64 | 32.5 | **−7.5** | down |

The pairwise order is untouched (5 is above 1 and below 8 before and after). The sign of the
deviation from the *average* flips. Averaging does not commute with a monotone transform, so a
residual direction is scale-dependent in exactly the way a pairwise comparison is not. The
model's baseline is worse than averaged: it is `max(0, control + mean_delta_global)`, and the
clip is applied on the model's own unrecorded scale, where it is not recoverable from the
measurements at all.

Consequence, fixed here: **direction against a single fixed control is order-based and
transform-safe; direction against the mean-shift residual is not.** Both are reported, and
neither is called scale-free.

### 0.2 What E1 is, until an explicitly compatible residual definition is recorded

E1 as specified below is **external proxy agreement**: agreement between the token signs and a
measured comparator constructed from the candidate dataset's own published normalization. It is
**not** validation of the model-defined direction, because the model's residual and the
measured residual are not shown to be the same quantity (§3.7).

E1 may be called validation of the model-defined direction only when all of the following are
recorded in writing first:

1. The units and normalization of the model's baseline, residual and predicted expression
   (evidence audit §2.6, currently **unknown**).
2. A stated mapping from the measured dataset's normalization onto that scale, reproducible
   from raw counts.
3. The averaging universe of the model's `mean_delta_global` — which perturbations, which cell
   lines, which dataset — so a measured mean shift can be built over a comparable universe.
4. The effect of the `max(0, ·)` clip on that scale, and whether the measured comparator must
   reproduce it.

Until then, every reported E1 number is proxy agreement, and the word "validation" does not
appear beside it.

## 1. Dataset eligibility and exclusion

**Eligibility — all must hold, each recorded before any file is read as evidence:**

1. Independence from model training established per §3.1 of the independence assessment, with
   the evidence recorded in writing. **A publication date after the checkpoint is necessary and
   is not sufficient**: deposition and the underlying cells can both predate publication, an
   aggregator in the training list (Tahoe-100M, TISCH2, LINCS) can carry a re-release of the
   same experiment, and the model card's list is not exhaustive. Independence requires the date
   *and* positive evidence that the accession, its underlying cells and any re-release of them
   are absent from every listed family.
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
  non-prediction. **Threshold, fixed now and not relaxed: fewer than 10,000 measured genes
  mapping to the model vocabulary excludes the dataset for E1 as a primary analysis.**
* No recorded knockdown efficiency.
* Fewer than 30 cells behind the perturbation's aggregate.

**Panel size is a dataset-level necessary condition, never a coverage measurement.** A panel of
any size says nothing about whether *this prediction's* genes were measured: coverage specific
to the evaluated prediction is the mapping rate of §4, computed gene by gene against the
prediction's own list and reported separately. A dataset can clear the 10,000-gene floor and
still measure few of the predicted genes, and the floor does not excuse the §4 report.

**Datasets are chosen on these criteria alone.** Trying several and keeping the one that agrees
best with the prediction is forbidden; if more than one qualifies, all are reported.

### 1.1 Unresolved execution prerequisite: the vocabulary denominator

The 10,000-gene threshold counts measured genes **mapping to the model vocabulary**, and that
vocabulary is not recorded in this repository: Phase 3 observed a size of 18,238 genes from the
model's own files at assessment time, but the list itself is not committed and the artifact
manifest schema has no vocabulary field (evidence audit §2.5). The denominator of the threshold
therefore cannot be computed today.

**The threshold is not removed, lowered or silently evaluated against the panel size instead.**
It is recorded as an unresolved execution prerequisite, and the evidence required to resolve it
is fixed here:

| Required evidence | Form |
|---|---|
| The model's gene vocabulary as an enumerated list | Read from the model's own files at the pinned revision, committed as a record with the file checksums it came from, or supplied by the maintainers |
| The identifier namespace of that list | Symbols, Ensembl IDs, or both, stated — the prediction's tokens are symbols and no Ensembl mapping is recorded |
| The mapping rule from the dataset's identifiers onto it | §4, applied to the vocabulary list rather than to the prediction's genes alone |

Until all three exist, the panel criterion **cannot be evaluated**, and a candidate that cannot
be evaluated against it is **not run** under §10 — not admitted on the panel size alone.

## 2. Prediction and measurement alignment

* **Prediction side.** One prediction, fixed before the dataset is opened: the full-length
  naturally terminated greedy run for the matched perturbation, at the pinned revision, with
  its generation configuration recorded. The committed 25-entry reference is reported as a
  secondary, underpowered analysis only (Phase 4 found 25 genes indistinguishable from chance),
  never as the headline.
* **The committed reference is not a prefix of the full-length run.** It is a separate 25-entry
  run from different hardware: positional signed agreement with the full run's first 25 entries
  is 12 of 25 and gene overlap is 22 of 25. Its 25 genes are located *within* the full list
  wherever they occur; they are not its opening entries. Any statement that treats one as a
  truncation of the other is wrong.
* **Repeats.** A gene repeated in the token list is reduced to its **first occurrence**, fixed
  in advance. This matters: `−WDR43` appears at ranks 1 and 152 and the decoder disagrees with
  its own token at the second. Any other policy must be declared before the data is opened.
* **Dangling sign.** A trailing sign with no gene is dropped, as the notebook's parser does.
* **Direction convention.** The prediction's comparable quantity is the **token sign**, defined
  against the mean-shift baseline. The measured comparator is constructed to resemble it (§3),
  with the non-equivalence of §3.7 stated beside every number, and the control-relative variant
  is reported as a clearly separate secondary endpoint. The two are never averaged or reported
  as one number.

## 3. Constructing the measured comparator

Built from the measurements alone, with no input from the prediction, and **per replicate**
throughout: aggregation across replicates happens only at §3.6, after the per-replicate
quantity exists.

1. Aggregate the perturbation's cells to a per-replicate profile using the dataset's published
   normalization.
2. Aggregate the non-targeting controls the same way, per replicate, from the same batch where
   the dataset records batches.
3. **Control-relative change**, per gene, per replicate = that replicate's perturbation profile
   − that replicate's control profile. This is the order-based, transform-safe comparator of
   §0.1.
4. **Measured mean shift**, per replicate = the mean control-relative change across *all
   targeting perturbations measured in that replicate*, computed **leaving the evaluated
   perturbation out** so it does not contribute to its own baseline. The averaging universe —
   which perturbations entered the mean — is recorded with its count. (Phase 4 measured the
   leave-one-out effect on Replogle: excluding MYC moved the mean shift by at most 0.000677 and
   flipped no sign. Small there; computed properly here regardless.)
5. **Measured residual**, per gene, per replicate = that replicate's control-relative change −
   that replicate's leave-one-out measured mean shift. No clip is applied, and no clip is
   simulated: the model's `max(0, ·)` acts on the model's own unrecorded scale (§3.7).
6. **Aggregation across replicates.** For each gene, the reported measured residual is the mean
   of its per-replicate residuals, carried with the per-replicate signs, the count of
   replicates and the standard error across them. A gene is scored only if it survives §5.
7. **Non-equivalence, stated with every number.** The measured residual of §3.5 and CellGemma's
   clipped baseline residual are **not shown to be the same quantity**, and this protocol does
   not claim they are. They differ in at least four recorded ways:

   | | Model | Measured comparator |
   |---|---|---|
   | Scale | unrecorded units and normalization (evidence audit §2.6) | the candidate dataset's published normalization |
   | Averaging universe | `mean_delta_global`, a shipped vector whose constituent perturbations and cell lines are not stated | the targeting perturbations of this dataset, leave-one-out, count recorded |
   | Clipping | `max(0, control + mean_delta_global)` on the model's scale | none |
   | Provenance of the mean | fitted during training, correlated with its training family's measured mean shift at Spearman 0.9752 (Phase 4) | computed from the candidate dataset's own cells |

   Because of this, E1 is **external proxy agreement** (§0.2) and not direct validation of the
   model-defined direction. Every count in §6 is reported under that heading, in this document
   and in any later report that cites it.
8. Every one of these is recorded with the number of cells and replicates behind it.

## 4. Gene mapping and duplicates

* Map by **Ensembl ID first**, symbol second, and record both counts; the Phase 3 assessment
  found 995 symbol mismatches from version drift alone.
* A symbol mapping to several Ensembl IDs, or the reverse, is **excluded** and counted, not
  resolved by guesswork.
* Duplicate measured rows for one gene are aggregated by the dataset's own documented rule, or
  excluded if it has none.
* The mapping rate — the fraction of the *prediction's own genes* that are measured and
  mappable — is reported as a headline number, and it is the only prediction-specific coverage
  statement. A rate below 60% makes the run **inconclusive** regardless of the metrics.
* The vocabulary-side mapping rate of §1.1 is reported separately when the vocabulary list
  exists, and is not substituted for this one.

## 5. Missing genes and uncertain directions

The exclusions below are defined **on the primary endpoint's own comparator — the measured
residual of §3.5–§3.6** — not on the control-relative change. The secondary control-relative
endpoint repeats the same rules on its own quantity, and the two scored sets are reported
separately with their own counts; a gene excluded from one may be scored in the other, and the
two endpoints are never reported over a merged set.

* **A predicted gene not measured is excluded and counted.** It is never scored as a miss:
  absence from a panel is not a wrong prediction.
* **A measured gene not predicted is excluded from E1**, and reported in the coverage table.
  Without a recorded model vocabulary, silence cannot be distinguished from inability to emit.
* **An uncertain measured direction is excluded before scoring**, by a rule fixed now and
  applied to the per-replicate measured residuals of §3.5: a gene whose measured residual does
  not have the same sign in every replicate, or whose across-replicate mean residual lies
  within one standard error of zero, is **"direction uncertain"** and leaves the scored set for
  the primary endpoint. The count is reported. It is not scored as a miss and not imputed.
* A gene whose aggregated measured residual is exactly zero is likewise excluded and counted.
* With fewer than two replicates the sign-consistency half of the rule cannot be evaluated at
  all; the run is then **inconclusive** under §10 and the uncertainty rule is not weakened to
  fit.

## 6. Metrics

Every number below is **proxy agreement** (§0.2) until the compatibility conditions are
recorded. The word "validation" is not attached to any of them.

**E1 primary endpoint.** Directional agreement: the fraction of scored genes where the token
sign equals the sign of the aggregated measured residual, reported with the number of genes and
the number of replicates.

**E1 secondary endpoints**, each reported with its own denominator and its own scored set, and
none promoted to primary afterwards:

* Directional agreement against the control-relative change — the order-based comparator, which
  is the transform-safe one of §0.1 and is therefore reported even though it is not what a
  token's sign is defined against.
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
   **This is the baseline that matters**, and the comparison is defined as follows, fixed now:

   * **The comparison set is the jointly scored, non-abstaining genes**: genes in the §5 scored
     set where the shipped vector is non-zero, so both the prediction and the vector state a
     direction. Improvement over the shipped baseline is defined on that set and on no other.
   * **Baseline abstentions are reported separately and never counted as improvement.** A gene
     where the vector is exactly zero is tabulated in its own row with its count and its
     outcome for the prediction. It contributes to the overall net difference and not to the
     improvement figure.
   * **The reportable quantity is the paired decomposition**: genes where the two agree, genes
     where they differ with the prediction right, genes where they differ with the vector
     right, and genes where the vector abstains. Phase 4's figures are the worked example — the
     token sign repeats the vector on 412 of 437 genes, the two genuinely differ on 18, and the
     overall net of **+11** is **+6 on those 18 directional disagreements plus +5 on 7
     abstentions**. The +6 is the improvement figure; the +11 is the overall net and is never
     quoted as the improvement.
   * **A result that does not beat this vector on the jointly scored, non-abstaining genes is a
     negative result**, whatever the headline agreement is.
4. **Randomization tests — two separate nulls, neither of them a reproducibility statement.**
   Each is reported with its own sampling universe, and they are never pooled into one
   "significance" claim:

   | | **Same-gene sign permutation** | **Random gene draws** |
   |---|---|---|
   | What is randomized | the assignment of the observed multiset of token signs to the scored genes | which genes are named, and their signs |
   | Sampling universe | permutations of the observed signs over the fixed scored gene set; the gene set, the measured values and the `+`/`−` counts are all held fixed | signed gene lists drawn from the genes that are measured in this dataset *and* mappable under §4, matched to the prediction in length and in `+`/`−` composition; the universe's size is recorded |
   | Question it answers | given *which* genes were named, does *this* assignment of signs agree better than an arbitrary one | does naming *these* genes with these signs agree better than naming arbitrary eligible genes |
   | Draws | 1,000 | 1,000 |
   | Reported as | fraction of draws at or above the observed value | fraction of draws at or above the observed value |

   **Neither null establishes biological reproducibility.** Both are computed inside one
   dataset against one measured comparator, so they describe how surprising the observed
   agreement is relative to a shuffled version of that same comparison — not whether the result
   would recur in another experiment, another laboratory or another cell preparation.
   Reproducibility is an across-experiment property and is not measured by this protocol.
   Neither null accounts for the shipped-baseline overlap of §7.3 either: a prediction that
   simply repeats the shipped vector can clear both nulls, which is precisely why §7.3 and not
   §7.4 decides the outcome.

## 8. Uncertainty and replication

* **Genes from one experiment are not biological replicates.** Expression across genes within
  one sample is correlated through shared library size, cell state and batch, so a bootstrap
  over genes measures the stability of a ranking, not biological reproducibility. It may be
  reported, labelled as such, and never as a confidence interval for a biological claim.
* **The replicate is the biological replicate.** The primary uncertainty is the spread of the
  directional agreement across the dataset's independent replicates; with fewer than two, the
  run is **inconclusive for the primary endpoint** and may report descriptive numbers only.
* **"Consistent improvement across replicates", defined.** The primary endpoint and the §7.3
  comparison are recomputed **within each replicate**, on that replicate's own measured
  residual and on the jointly scored, non-abstaining genes of that replicate. The improvement
  is *consistent* only when, in **every** replicate without exception, the prediction's
  directional agreement is strictly greater than the shipped vector's on that replicate's
  comparison set. One replicate at or below the vector breaks consistency, and the result is
  then reported as not consistent across replicates — never as a majority, an average across
  replicates, or a pooled figure.
* The randomization tests of §7.4 are reported for the pooled scored set only, with the per-
  replicate agreements beside them, and they are not re-run per replicate to find a replicate
  that clears them.
* Every reported number carries its denominator and its replicate count.

## 9. Leakage prevention

Fixed now, and each item is a thing that would invalidate the run:

* **Baselines are built from the measurements only.** The measured mean shift is leave-one-out
  and never uses the prediction, its gene set or its ranks.
* **The scored gene set is defined by the mapping and exclusion rules of §4 and §5, before any
  metric is computed**, and never by which genes score well.
* **No threshold is chosen after seeing the data.** The k values, the 60% mapping floor, the
  10,000-gene panel floor, the 30-cell floor, the 25% direction-uncertain ceiling and the
  uncertainty rule are fixed in this document. The 10,000-gene floor is unresolved for want of
  a vocabulary denominator (§1.1) and is **not** replaced by a different number on that account.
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
| **Success** | On an independent, eligible dataset: directional agreement on the primary endpoint above CellGemma's shipped baseline vector on the jointly scored, non-abstaining genes of §7.3, with 0 of 1,000 draws at or above the observed value in **both** nulls of §7.4, consistent across every replicate as defined in §8, on at least 60% gene mapping. Licenses exactly one claim: *the token signs agree with this dataset's measured comparator for this perturbation, in this cell line, beyond the model's own shipped baseline.* **Proxy agreement, not validation of the model-defined direction** (§0.2), not generalization, not magnitudes, not mechanism |
| **Failure** | The prediction does not beat the shipped baseline vector on the jointly scored, non-abstaining genes, or either null is not cleared, or the improvement is not consistent across every replicate. **Recorded and published as the result.** No metric is swapped, no gene set is re-cut, no secondary endpoint is promoted |
| **Inconclusive** | Fewer than two biological replicates, gene mapping below 60%, fewer than 30 cells behind the aggregate, or a direction-uncertain fraction above 25%. Reported as inconclusive with its reason; **not** retried on a different dataset in search of a conclusive one |
| **Not run** | No dataset satisfies §1, **or** a §1 criterion cannot be evaluated at all — including the panel criterion while the vocabulary denominator of §1.1 is unresolved. The honest outcome of the present state, and the expected one |

**Precedence, fixed now.** The outcomes are decided in this order, and the first one that
applies is the reported outcome regardless of any metric already computed:

1. **Not run** — an eligibility criterion of §1 fails or cannot be evaluated.
2. **Inconclusive** — eligibility holds but a replication, mapping, cell-count or
   direction-uncertainty requirement fails.
3. **Failure** or **Success** — decided on the metrics only once 1 and 2 are both passed.

A metric that would have met the success condition is **not** reported as a success when an
eligibility or uncertainty requirement failed: it is reported as not run or inconclusive, with
the computed numbers shown as exploratory and labelled as such. Computing a metric never
promotes an outcome up this list.

A negative result is a complete deliverable. Nothing in this protocol may be changed after the
scored numbers are seen.

## 11. Amendment, 2026-12-22 (pre-data)

**No candidate dataset has been identified, no data file has been opened as evidence, and no
outcome of any kind has been computed or seen.** Source discovery is not authorized and was not
performed. These corrections are therefore **methodological, not outcome-driven**: they change
what the protocol would measure and how it would be labelled, at a point where there is nothing
to tune them against. The pre-registration they exist to protect is intact.

| # | Correction | Where |
|---|---|---|
| A1 | The claim that E1's direction is invariant under any increasing transform of expression was **false** for a residual against an averaged or clipped baseline, and is replaced by the worked counterexample (perturbed 5 against references 1 and 8, before and after squaring) | §0, §0.1 |
| A2 | E1 is reclassified as **external proxy agreement**, not validation of the model-defined direction, with the four conditions that would be needed to call it the latter | §0.2, §6, §10 |
| A3 | CellGemma's clipped baseline and the measured leave-one-out mean shift are stated to be **different quantities**, with the four recorded differences, rather than treated as the same comparator | §3.7 |
| A4 | The measured comparator is specified **per replicate**, with explicit construction, aggregation and recorded averaging universe | §3.1–§3.6 |
| A5 | The direction-uncertainty exclusion is aligned with the **primary residual endpoint** instead of the control-relative change, and the two endpoints keep separate scored sets | §5 |
| A6 | The two randomization tests are separated with explicit sampling universes, and stated not to establish biological reproducibility | §7.4 |
| A7 | Improvement over the shipped baseline is defined on **jointly scored, non-abstaining genes**, with abstentions reported separately; Phase 4's +6 and +11 are distinguished | §7.3 |
| A8 | "Consistent improvement across replicates" is defined explicitly, with no averaging or majority rule | §8 |
| A9 | The 10,000-gene threshold is **retained unchanged** and its unresolvable denominator is recorded as an execution prerequisite with the evidence required | §1.1, §9 |
| A10 | Panel size is stated to be a dataset-level necessary condition and **not** a prediction-specific coverage measurement | §1, §4 |
| A11 | Publication date is stated to be **necessary and not sufficient** for training-data independence | §1 |
| A12 | The committed reference is stated **not** to be a prefix of the full-length run | §2 |
| A13 | Outcome **precedence** is fixed: eligibility and uncertainty failures outrank any computed metric | §10 |

The E1 / E2 separation is unchanged and **E2 remains blocked**, for the reason it was blocked
before: the model's units and normalization are unknown.
