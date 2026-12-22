# Phase 6D.1 — frozen biological evaluation protocol

Status: **frozen 2026-12-22, before any qualifying dataset has been identified**, and
**amended twice on 2026-12-22 as pre-data amendments** (§11, §12) — before any candidate
dataset, file or outcome was inspected. That is the point: the criteria are fixed while nobody knows what the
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
5. At least two independent biological replicates of both the perturbation and the controls,
   **as the dataset's own documentation states them**, and — fixed now as criterion **5b** —
   **the leave-one-out comparator is constructible in each of them**: at least **50 other
   targeting perturbations measured in that replicate**, as the documentation states it. Below
   that, a leave-one-out mean shift computed from a handful of other perturbations is not a
   dataset-wide mean shift, and the §3.5 residual is not the quantity this protocol names.
6. Published normalization, reproducible from raw counts.
7. Ensembl gene identifiers present.
8. An open licence permitting this use, recorded.

**Exclusion — any one disqualifies:**

* Membership in, or derivation from, a listed training family.
* Unresolved provenance (for example a recorded cell type contradicting the publication, as in
  the local Norman copy).
* A highly-variable-gene panel so narrow that non-measurement cannot be distinguished from
  non-prediction. **Threshold, fixed now and not relaxed: fewer than 10,000 measured genes
  mapping into the verified 18,238-symbol `k562` decoder gene order
  (`benchmarks/gpu_reference/genes.npy`, sha256 `c88e6495…`) excludes the dataset for E1 as a
  primary analysis.** The reference gene set of this criterion has been **clarified**, not
  changed: the number 10,000 is untouched, and the denominator is now named for the enumerated
  list this repository actually holds. **Whether that list is equivalent to the generative
  model's gene vocabulary remains unestablished** (§1.1), so every count under this criterion is
  reported as *mapping into the decoder gene order* and never as *mapping into the model
  vocabulary*.
* No recorded knockdown efficiency.
* Fewer than 30 cells behind the perturbation's aggregate, **as documented**.

**These are screening criteria, established from the candidate's own documentation before any
file is opened as evidence.** They are not re-decided from the data: a shortfall that only the
data reveals — fewer cells surviving the published quality filters, a replicate whose targeting
conditions turn out too few for §5b, a mapping rate below §4's floor — is an *analysis-time*
finding and is handled by §10's inconclusive branch, not by retroactively declaring the dataset
ineligible. The two paths are kept apart so that "we screened it out" and "we opened it and it
did not support the analysis" are never reported as the same event.

**Panel size is a dataset-level necessary condition, never a coverage measurement.** A panel of
any size says nothing about whether *this prediction's* genes were measured: coverage specific
to the evaluated prediction is the mapping rate of §4, computed gene by gene against the
prediction's own list and reported separately. A dataset can clear the 10,000-gene floor and
still measure few of the predicted genes, and the floor does not excuse the §4 report.

**Datasets are chosen on these criteria alone.** Trying several and keeping the one that agrees
best with the prediction is forbidden; if more than one qualifies, all are reported.

### 1.1 The vocabulary denominator: what the committed evidence settles, and what it does not

The 10,000-gene threshold counts measured genes **mapping into the verified 18,238-symbol
`k562` decoder gene order** — the operative definition, per §1. (Earlier text in this document's
first amendment, preserved in §11, phrases it as "the model vocabulary"; that phrasing is
historical and is superseded by this section and by §1.) A re-examination of this repository's own committed files establishes more than the first
amendment credited, and less than the threshold needs. **Three things are not the same**, and
conflating any two of them is the error this section exists to stop:

| | What it is | Status in this repository |
|---|---|---|
| **A. Decoder output gene order** | The ordered symbol list indexing the `k562` decoder's output and the baseline vector | **enumerated and committed** — `benchmarks/gpu_reference/genes.npy` |
| **B. Generative model gene vocabulary** | The set of gene tokens the language model is able to emit | **unknown** — no committed artifact enumerates it |
| **C. Observed prediction gene list** | The genes a particular run actually emitted | **recorded per run** — 25 for the committed reference, 507 distinct for the full-length run |

**What `genes.npy` is, verified here without any download:**

| Property | Value |
|---|---|
| sha256 | `c88e64954b4c7a82a9beeee6576b67faea20527f51928c10b73e11af7667bebc` — **matches** `provenance.json`'s `shared_files` entry |
| Shape and dtype | `(18238,)`, `<U14` — a one-dimensional array of fixed-width unicode symbols |
| Entries / distinct symbols | 18,238 / **18,238** — no duplicates, no blanks |
| Alignment | Index-aligned with `k562_baseline.npy`, shape `(18238,)` `float32`, the committed `max(0, control + mean_delta_global)` vector |
| Relation to the committed prediction artifacts | **All 25** reference entries and **all 507** distinct full-length genes are present in it; 0 absent |
| What provenance calls it | "k562 decoder gene order (18,238 genes)" |

So the 18,238 figure is not an anecdote from an assessment session: it is a committed,
checksum-verified, enumerated symbol list, and it is the index space in which the decoder's
output and the mean-shift baseline are expressed.

**What it does not establish.** It is **A, not B.** Nothing committed states that the decoder's
output order is the generative model's emittable gene vocabulary, and the two need not coincide:
a decoder can be fitted on one gene panel while the language model tokenizes another, and no
committed artifact maps decoder index space to token space. That both observed predictions fall
entirely inside it is **consistent with** equality and is **not evidence of** it — a subset
relation holds equally if the emittable vocabulary is smaller, larger or merely overlapping.
The decoder gene order is therefore not assumed to be the generative vocabulary anywhere in this
protocol.

**Consequence for eligibility, decided here and not revisited after seeing a dataset:**

| Part of the requirement | Status |
|---|---|
| **The count** — how many of a candidate's measured genes map into an enumerated model-side symbol list | **evaluable now**, against A. The denominator is `genes.npy` at the verified checksum, and the threshold is applied to it unchanged: **fewer than 10,000 measured genes mapping into the 18,238-entry decoder gene order excludes the dataset for E1 as a primary analysis** |
| **The meaning of absence** — whether a gene missing from a prediction is one the model could not emit or one it did not emit | **blocked**, and blocked by B, not by A. Resolving it needs the generative vocabulary, which is not recorded |
| **The denominator's identity** — whether the 18,238 symbols are the model's vocabulary | **blocked**, same reason. Every count computed against A is reported as *"mapping into the decoder gene order"*, never as *"mapping into the model vocabulary"* |

The threshold is **preserved unchanged**. The first amendment's conclusion that it cannot be
evaluated at all is corrected: it can be evaluated against the decoder gene order, with the
denominator named for what it is. What remains blocked is the interpretation of absence, so §5's
exclusion of measured-but-unpredicted genes stands exactly as written, and no coverage claim is
made about the generative vocabulary. The evidence that would resolve B is unchanged: an
enumerated vocabulary list read from the model's own files at the pinned revision, committed
with the checksums of the files it came from, or a statement from the maintainers. **No download
or new model-file acquisition is authorized to obtain it.**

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
   which perturbations entered the mean — is recorded with its count.
   **An undefined comparator prevents the analysis that depends on it.** If a replicate's
   leave-one-out universe holds fewer than the 50 targeting perturbations of §1-5b once the data
   is read, that replicate contributes **no** measured residual: it is dropped from the primary
   endpoint and from the robustness analysis of §8.2, counted and reported. If no replicate
   qualifies, the measured residual does not exist for this dataset, the **primary endpoint is
   not computed at all**, and the run is inconclusive for the primary endpoint under §10. The
   control-relative secondary endpoint of §6, which needs no mean shift, may still be reported
   and is labelled as the only quantity available. (Phase 4 measured the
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

The exclusions below define the scored set of the **consensus-filtered primary analysis**
(§8.1) and of nothing else. The replicate-level robustness analysis of §8.2 uses a different,
explicitly non-consensus inclusion rule, because applying these exclusions to a per-replicate
comparison makes that comparison circular (§8.3).

The exclusions are defined **on the primary endpoint's own comparator — the measured
residual of §3.5–§3.6** — not on the control-relative change. The secondary control-relative
endpoint repeats the same rules on its own quantity, and the two scored sets are reported
separately with their own counts; a gene excluded from one may be scored in the other, and the
two endpoints are never reported over a merged set.

* **A predicted gene not measured is excluded and counted.** It is never scored as a miss:
  absence from a panel is not a wrong prediction.
* **A measured gene not predicted is excluded from E1**, and reported in the coverage table.
  Without a recorded **generative** vocabulary, silence cannot be distinguished from inability to
  emit; the decoder gene order does not settle it (§1.1).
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
   * **If the jointly scored, non-abstaining set is empty, the improvement figure does not
     exist.** It is not substituted with the overall net, not computed on the abstentions, and
     not treated as a tie or as a pass. The abstention count, the scored-set size and the reason
     are reported, the comparison is recorded as **undefined**, and the outcome cannot be a
     success: an undefined §7.3 comparison sends the run to §10's inconclusive branch. The same
     applies per replicate in §8.2, where a replicate with an empty comparison set is dropped,
     counted, and cannot contribute evidence of consistency in either direction.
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

## 8. Uncertainty and replication: two analyses, kept apart

### 8.1 The consensus-filtered primary analysis

Gene set: the §5 scored set — genes measured, mappable, with a sign-consistent and non-noise
measured residual. Comparator: the across-replicate aggregated residual of §3.6. Reported as one
pooled figure with its gene count and its replicate count.

**No per-replicate agreement figure is reported from this set, and none may be read as evidence
of consistency.** By construction every retained gene has the same measured sign in every
replicate, and the predicted signs are fixed, so the per-replicate directional agreement on this
set is **identical in every replicate as a matter of arithmetic** — it would be identical for a
prediction that was consistently wrong, and for one that agreed by accident. §8.3 works the
arithmetic through.

### 8.2 The replicate-level robustness analysis

A separate analysis whose **gene inclusion does not depend on agreement with other replicates.**
Everything below is fixed in advance:

| | Rule |
|---|---|
| **Eligible genes, per replicate** | Every gene that is (a) in the prediction, (b) mapped under §4, and (c) measured in *that* replicate with a defined, non-zero measured residual in *that* replicate. **No cross-replicate sign-consistency condition and no cross-replicate noise band.** The scored sets therefore differ between replicates, legitimately |
| **Uncertain values** | The §5 "direction uncertain" rule is a cross-replicate rule and is **not applied here** — applying it is what creates the circularity. Within a replicate there is no second measurement to compare against, so no uncertainty rule substitutes for it: a gene with a defined non-zero residual is scored in that replicate, and the fact that it may disagree with another replicate is the signal this analysis exists to see |
| **Missing values** | A gene not measured in a replicate is excluded **from that replicate only**, counted, and never imputed or carried over from another replicate |
| **Zero residuals** | A gene whose residual in that replicate is exactly zero has no direction and is excluded from that replicate, counted |
| **Baseline abstentions** | The comparison set of each replicate is that replicate's eligible genes **where the shipped vector is non-zero**. Abstentions are reported per replicate with their count and never counted as improvement (§7.3) |
| **Denominators** | Each replicate reports its own: eligible genes, scored genes, comparison-set size, abstentions, excluded-unmeasured and excluded-zero counts. Figures from different replicates are never pooled into one denominator |
| **Statistic** | Per replicate: the prediction's directional agreement and the shipped vector's directional agreement on that replicate's comparison set, and their **paired difference** |
| **Consistency** | *Consistent improvement* means the paired difference is **strictly positive in every replicate that has a defined comparison set**, with no exception, no average across replicates, no majority rule and no pooled figure. One replicate at or below zero means **not consistent**, and that is what is reported |
| **Interpretation** | Whether the proxy-agreement advantage holds within each replicate separately, given each replicate's own measurements. **Not reproducibility** |

**Neither §8.1 nor §8.2 establishes biological reproducibility.** Both are computed inside one
dataset, against one measured comparator, from cells prepared in one laboratory under one
protocol. Replicates within an experiment share the reagents, the guide library, the cell stock
and usually the batch; agreement across them bounds measurement noise, not whether the result
would recur elsewhere. Reproducibility is an across-experiment property, and this protocol does
not measure it.

### 8.3 Worked counterexample: why the consensus-filtered analysis cannot test consistency

Two replicates, four predicted genes, hand-calculated. Predicted signs are fixed: **A +, B +,
C −, D −**. The shipped baseline vector states **A +, B −, C +**, and **abstains on D** (exactly
zero). Measured residual signs:

| Gene | Predicted | Baseline | R1 measured | R2 measured | Sign-consistent? |
|---|---|---|---|---|---|
| A | + | + | + | + | yes |
| B | + | − | + | − | **no** |
| C | − | + | − | − | yes |
| D | − | abstains | + | − | **no** |

**Consensus-filtered analysis (§8.1).** §5 removes B and D. The retained set is {A, C}, and in
both replicates its measured signs are identical by construction — A +, C −. Per replicate:
prediction 2/2, baseline 1/2 (right on A, wrong on C), paired difference **+1 in R1 and +1 in
R2**. The two figures agree, and they would agree whatever the prediction said: the filter
guaranteed the inputs were the same in both replicates. **This is the circularity.** A
"consistent in every replicate" claim drawn from this set is arithmetic, not evidence.

**Robustness analysis (§8.2).** Eligible genes are all four in both replicates (each has a
defined non-zero residual); D leaves the comparison set in both because the baseline abstains
there, and is reported separately. Comparison set {A, B, C} per replicate:

| | R1 | R2 |
|---|---|---|
| Prediction correct | A ✓, B ✓, C ✓ → **3/3** | A ✓, B ✗, C ✓ → **2/3** |
| Baseline correct | A ✓, B ✗, C ✗ → **1/3** | A ✓, B ✓, C ✗ → **2/3** |
| Paired difference | **+2** | **0** |
| Abstentions reported separately | D: prediction wrong (predicted −, measured +) | D: prediction right (predicted −, measured −) |

The difference is strictly positive in R1 and **zero in R2**, so the improvement is **not
consistent across replicates**: §8.2's robustness condition fails. The consensus-filtered
analysis reported +1 in both replicates and saw none of it. That is the whole point of running
the two separately, and it is why §8.1's per-replicate figures are not reported at all.

**The overall outcome of this example is nevertheless *inconclusive*, not failure.** Two of its
four genes — B and D — have measured residual signs that disagree between replicates, so the
direction-uncertain fraction is **2/4 = 50%**, above the **25% ceiling** of §10.2. Under §10's
precedence, an analysis-time uncertainty condition outranks the metrics of §10.3, so a real run
with these numbers would be reported as **inconclusive with its reason**, and the computed
figures would be shown as exploratory and labelled as such.

The example is constructed to demonstrate **the robustness statistic**: how §8.2 detects an
inconsistency that §8.1 cannot, and why the two analyses are separate. The proportions were
chosen to make the arithmetic checkable by hand, not to describe an admissible dataset. **It
does not override, relax or substitute for any eligibility or uncertainty requirement**, and
nothing in it licenses reporting a failure — or a success — where §10.1 or §10.2 has already
decided the outcome. A demonstration of a statistic is never a route around the precedence
rules.

### 8.4 Common rules

* **Genes from one experiment are not biological replicates.** Expression across genes within
  one sample is correlated through shared library size, cell state and batch, so a bootstrap
  over genes measures the stability of a ranking, not biological reproducibility. It may be
  reported, labelled as such, and never as a confidence interval for a biological claim.
* **The replicate is the biological replicate.** With fewer than two replicates carrying a
  defined comparator, §8.2 cannot run at all and the run is **inconclusive for the primary
  endpoint**; descriptive numbers may be reported and labelled.
* The randomization tests of §7.4 are reported for the §8.1 pooled scored set only, with the
  §8.2 per-replicate differences beside them, and they are not re-run per replicate to find a
  replicate that clears them.
* Every reported number carries its denominator and its replicate count.

## 9. Leakage prevention

Fixed now, and each item is a thing that would invalidate the run:

* **Baselines are built from the measurements only.** The measured mean shift is leave-one-out
  and never uses the prediction, its gene set or its ranks.
* **The scored gene set is defined by the mapping and exclusion rules of §4 and §5 for the
  consensus-filtered analysis, and by §8.2's own rule for the robustness analysis, before any
  metric is computed**, and never by which genes score well. The two inclusion rules are fixed
  here and are not exchanged for each other after the numbers are seen.
* **No threshold is chosen after seeing the data.** The k values, the 60% mapping floor, the
  10,000-gene panel floor, the 30-cell floor, the 50-perturbation leave-one-out floor, the 25%
  direction-uncertain ceiling and the uncertainty rule are fixed in this document. The
  10,000-gene floor is applied **unchanged** to the decoder gene order as its denominator
  (§1.1) and is not replaced by a different number, nor applied to the panel size instead.
* **No model configuration, decoding setting, prompt or revision is chosen using the evaluation
  data.** The prediction is generated and recorded before the dataset is opened, and its hash
  is written down first.
* **No decoder calibration, scaling or fitting against the measurements**, in this phase or any
  later one that cites this protocol. Fitting the decoder to the evaluation data would make E2
  circular in exactly the way training-family comparison already is.
* **The dataset is opened once.** If a protocol defect is found after opening it, the fix is a
  dated amendment and the run is re-reported as exploratory.

## 10. Outcomes, declared in advance

Two stages, kept apart on purpose: **screening** decides from the candidate's own documentation
whether the dataset may be opened, and **analysis** reports what the opened data supports. A
condition belongs to exactly one of them.

### 10.1 Screening — decided before the file is opened as evidence

Any of these makes the outcome **not run**, from the documentation alone:

* An eligibility criterion of §1 fails: training-family membership, the wrong organism, cell
  line, perturbation or mechanism, no non-targeting controls, fewer than two documented
  replicates, fewer than 50 documented targeting perturbations per replicate (§1-5b), no
  published normalization, no Ensembl identifiers, no open licence, no recorded knockdown
  efficiency, unresolved provenance, fewer than 30 documented cells, or fewer than 10,000
  measured genes mapping into the decoder gene order (§1.1).
* A §1 criterion **cannot be evaluated** from the documentation at all.

### 10.2 Analysis — discovered only after the data is read

Any of these makes the outcome **inconclusive**, and none of them is restated as a screening
failure:

* Fewer than two replicates carry a defined leave-one-out comparator once the data is read
  (§3.4), so §8.2 cannot run.
* The measured residual does not exist for any replicate (§3.4), so the primary endpoint is not
  computed.
* Gene mapping below 60% of the prediction's own genes (§4).
* Fewer than 30 cells behind the aggregate after the published quality filters.
* A direction-uncertain fraction above 25% (§5).
* The jointly scored, non-abstaining comparison set is empty, so §7.3's improvement figure is
  **undefined** (§7.3).

### 10.3 Result, decided on the metrics only once 10.1 and 10.2 are both passed

| Outcome | Condition |
|---|---|
| **Success** | On an independent, eligible dataset: directional agreement on the §8.1 primary endpoint above CellGemma's shipped baseline vector on the jointly scored, non-abstaining genes of §7.3, with 0 of 1,000 draws at or above the observed value in **both** nulls of §7.4, and **consistent improvement in the §8.2 robustness analysis** — a strictly positive paired difference in every replicate with a defined comparison set — on at least 60% gene mapping. Licenses exactly one claim: *the token signs agree with this dataset's measured comparator for this perturbation, in this cell line, beyond the model's own shipped baseline.* **Proxy agreement, not validation of the model-defined direction** (§0.2), not reproducibility (§8.2), not generalization, not magnitudes, not mechanism |
| **Failure** | The prediction does not beat the shipped baseline vector on the jointly scored, non-abstaining genes, or either null is not cleared, or the §8.2 paired difference is not strictly positive in every qualifying replicate. **Recorded and published as the result.** No metric is swapped, no gene set is re-cut, no secondary endpoint is promoted, and the §8.1 per-replicate figures are not offered as consistency (§8.3) |
| **Inconclusive** | Any condition of §10.2 |
| **Not run** | Any condition of §10.1. The honest outcome of the present state, and the expected one |

**Precedence, fixed now.** Screening (§10.1) outranks analysis (§10.2), which outranks the
metrics (§10.3). The first stage that fails is the reported outcome, regardless of any metric
already computed; a metric that would have met the success condition is reported as not run or
inconclusive with the computed numbers shown as exploratory and labelled as such. Computing a
metric never promotes an outcome up this list, and a §10.2 finding is never reported as though
the dataset had been screened out.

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

**A9 is superseded in part by §12 (B4).** A9 concluded that the 10,000-gene threshold could not
be evaluated at all for want of a vocabulary denominator. Re-examining this repository's own
committed files showed that an enumerated, checksum-verified 18,238-symbol **decoder gene
order** is committed, so the count can be evaluated against it; what remains blocked is whether
that list is the generative vocabulary, and therefore what a gene's absence means. The
threshold itself is unchanged in both amendments. The rest of §11 stands as written.

The E1 / E2 separation is unchanged and **E2 remains blocked**, for the reason it was blocked
before: the model's units and normalization are unknown.

## 12. Second amendment, 2026-12-22 (pre-data)

**Still no candidate dataset, no data file opened as evidence, and no outcome computed or
seen.** Source discovery remains unauthorized and unperformed; the only files inspected for this
amendment are this repository's own committed artifacts. These corrections are **methodological,
not outcome-driven**, and §11's amendment history stands unaltered above.

| # | Correction | Where |
|---|---|---|
| B1 | The replicate-consistency check was **circular**: §5 retained only genes whose measured signs agree in every replicate, so the per-replicate agreement of the pooled analysis is identical by arithmetic. Split into a consensus-filtered primary analysis and a replicate-level robustness analysis whose inclusion does not depend on cross-replicate agreement, each with predefined eligible genes, uncertain and missing handling, abstentions, denominators and interpretation | §5, §8.1, §8.2 |
| B2 | A hand-calculated counterexample now demonstrates the circularity and shows the corrected robustness analysis detecting an inconsistent improvement (+2 in one replicate, 0 in the other) that the consensus analysis reports as +1 in both | §8.3 |
| B3 | Neither analysis is claimed to establish biological reproducibility, stated for both | §8.2 |
| B4 | The vocabulary evidence is reconciled against the committed `genes.npy` (checksum verified, 18,238 unique symbols, index-aligned with the baseline vector, containing all 25 reference and all 507 full-length prediction genes). Decoder output gene order, generative vocabulary and observed prediction list are distinguished; the **count** part of the threshold is evaluable against the decoder gene order and the **meaning of absence** remains blocked. The threshold is preserved unchanged, and the first amendment's claim that it cannot be evaluated at all is corrected | §1.1, §9 |
| B5 | Eligibility and outcome conditions no longer overlap: screening conditions are established from documentation (§10.1) and analysis conditions are discovered from the data (§10.2), with precedence over the metrics (§10.3) | §1, §10 |
| B6 | The leave-one-out comparator must be constructible in every replicate — at least 50 other targeting perturbations — and **an undefined comparator prevents the analysis that depends on it** rather than being computed from a handful of perturbations | §1-5b, §3.4 |
| B7 | An **empty** jointly scored, non-abstaining comparison set makes the improvement figure undefined: not substituted, not treated as a tie, and not a success | §7.3, §10.2 |

The E1 / E2 separation is unchanged and **E2 remains blocked**: the model's units and
normalization are still unknown.
