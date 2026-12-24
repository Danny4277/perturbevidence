# Training membership and biological validation

What changes, and what does not, now that a member of the CellGemma team has stated that
**MYC knockdown in K562 was excluded during effect-size filtering, belonging to neither the
K562 training partition nor the held-out perturbation split**.

Evidence classes are as defined in [source-reconciliation.md](source-reconciliation.md):
**PUB** published, **IMPL** released code, **CLAR** maintainer clarification, **OBS** this
project's observation, **HYP** hypothesis.

## The documented pipeline, and where exclusion sits in it

PP §M.2.2 and §M.2.3 describe three fates for a candidate condition, and the clarification
places MYC/K562 in the third.

1. **Retained and trained on** — in the Nadig & Replogle Perturb-seq K562 training partition.
2. **Quarantined into the test partition** — PUB: "All single-gene or combinatorial test
   targets from Virtual Cell Challenge or Norman Combinatorial CRISPRa, plus the held-out
   Nadig & Replogle Perturb-seq knockdown pool, are quarantined into the test partition
   across all four Nadig & Replogle Perturb-seq cell lines to reduce cross-dataset leakage
   into Nadig & Replogle Perturb-seq training" (PP §M.2.3).
3. **Excluded before either, by quality control** — PUB: conditions are filtered "to prevent
   inactive conditions (such as sub-therapeutic doses or non-functional guide RNAs) from
   producing identity mappings"; filtered screens "require conditions to pass calibrated
   Wilcoxon effect scores (3.0 to 4.2) or absolute LFCs (LFC 2.0) to isolate genuine
   transcriptional shifts" (PP §M.2.2).

**CLAR places MYC/K562 in (3).** This is a third category that neither the Phase 6D.2A audit
nor the frozen protocol had treated as a live possibility: both framed the question as
"training partition or held-out pool", and the answer is **neither**.

## The seven questions, answered separately

### 1. Training membership
**Resolved by CLAR.** MYC knockdown in K562 is not in the K562 training partition of the
Nadig & Replogle Perturb-seq screens. Previously recorded as unknown
(`docs/phase6d2a/cellgemma-documentation-audit.md`: "**Unchanged — unknown.** The holdout
*rule* is now documented; the *membership* is not published").

**Still not published.** No first-party document lists it. This rests on correspondence.

### 2. Held-out evaluation membership
**Resolved by CLAR, and this is the half that most constrains what may be claimed.** MYC/K562
is **not** in the held-out perturbation split either. So it is not a benchmark condition,
there is no published CellGemma metric for it, and nothing about this prediction can be
compared with the preprint's reported performance. The 32 held-out settings do not include it.

### 3. Perturbation-level exclusion
**Resolved by CLAR as to the fact; unresolved as to the value.** The documented purpose of
the filter is to remove conditions that fail to show a genuine transcriptional response. Two
consequences follow, and the second is easy to get backwards:

* Exclusion by this filter **cannot be read as evidence of a strong MYC response**. If
  anything the documented purpose points the other way — the filter removes conditions whose
  measured shift was too small or too poorly calibrated to be treated as a genuine effect.
* **Which criterion it failed, and at what value, is not established.** The thresholds are
  published as a range (Wilcoxon effect scores 3.0 to 4.2, or |LFC| ≥ 2.0) and the
  dataset-by-dataset regime is in **Table A.2, which could not be read**; whether the
  Nadig & Replogle K562 screen is a "filtered screen" or one that "bypass[es] filtering" is
  therefore **unknown**. No MYC effect size, no applied threshold and no reason beyond
  "effect-size filtering" may be inferred.

**This project must not state or imply a MYC effect size, a specific threshold, or a cause.**

### 4. Dataset-family overlap
**Unchanged, and still the binding fact for Phase 4.** The Nadig & Replogle Perturb-seq K562
CRISPRi family **is** in the training mixture — PUB: "Genome-scale single-cell CRISPRi screens
of essential and non-essential gene knockdowns across HepG2 ..., Jurkat ..., K562 ... and
RPE1 ..." (PP §M.2.1). A separate reconstruction decoder is trained "for each cell line within
the genome-scale Nadig & Replogle Perturb-seq CRISPRi screens" (PP §M.1.3), so the **K562
decoder this project loads was fitted on that cell line's training partition**.

Excluding one perturbation does not remove the cell line, the assay, the platform, the
preprocessing, the mean-shift prior or the decoder from the training family. **The overlap
that made Phase 4 a training-family consistency check is untouched.**

### 5. Possible exposure through other training sources
**Still unresolved.** MYC is one of the most studied genes in human biology and the
pretraining corpora are very large — PUB: "more than 564 million single-cell profiles
represented as 500 billion tokens", with continued pre-training "on 445 million cell
sentences spanning CZ CELLxGENE and the Human Cell Atlas" (PP abstract, §M.1.2). Exclusion
from one fine-tuning screen's perturbation list says nothing about:

* MYC's behaviour as a **gene token** — it is one of the 19,881 gene tokens, appears in cell
  sentences throughout pretraining, and in this project's own full-length generation `−MYC`
  is emitted as an entry at rank ~431 of 512.
* **MYC perturbations in other fine-tuning datasets.** The generative vocabulary membership
  question from Phase 6D.2A (README condition 4) is unchanged: size documented as 19,881,
  membership unknown.
* **PPI conditioning.** PUB: "biological priors derived from PPI networks ... provide the
  model with known functional relationships among genes" (PP §1), and MC/PP show STRING
  interactome triples in the prompt. MYC's functional neighbourhood is well represented in
  STRING regardless of any perturbation split.

**No zero-shot generalization claim follows, and none is made.** Exclusion from one screen's
perturbation list is not the same as the model never having seen MYC, and the published
zero-shot regimes ("Unseen Perturbations", "Unseen MoAs") are defined by *withholding from
training*, not by QC exclusion. MYC/K562 is in neither regime.

### 6. Independence of any available experimental measurements
**Unchanged, and still negative.** Phase 6D.2A found no qualifying independent dataset within
its documented search scope (final classes A 0, B 0, C 4, D 12). The new information does not
create a dataset. It does, however, **change one argument against a future candidate**: a
dataset measuring MYC CRISPRi in K562 can no longer be dismissed on the grounds that the
perturbation might be in the model's training partition — CLAR says it is not. Every other
Phase 6D.1 eligibility criterion is unaffected, including criterion 3's requirement of
CRISPRi knockdown **of the predicted target** by the same mechanism, and the §4 gene-mapping
floor. **No eligibility criterion is relaxed, and E2 remains blocked.**

### 7. Selection bias and representativeness of effect-size filtering
**A new consideration, and it cuts against the prediction's standing rather than for it.**
The filter's documented purpose is to retain conditions with a genuine transcriptional shift.
If MYC/K562 was removed by it, then the prediction this application ships is a prediction for
a condition that the model's own training pipeline judged unsuitable for training:

* **The model was never fitted on this condition's measured response**, so the prediction is
  an extrapolation from related conditions, not a reconstruction of a condition it learned.
* **The training distribution is enriched for conditions that pass the filter.** Both the
  generative model and the K562 decoder saw sequences from responsive conditions only (in the
  filtered regime). A condition excluded for insufficient measured response is, by
  construction, atypical of what the decoder was fitted on — which is a second,
  independent reason to treat decoded magnitudes for it with caution, alongside the
  truncation effect in [decoder-and-reference-assessment.md](decoder-and-reference-assessment.md).
* **Representativeness of the benchmark is unaffected** — the preprint's 32 settings are
  what they are; this is about *this* condition's relationship to them, which is: none.

## What this does to the Phase 4 training-family consistency analysis

`docs/phase4/findings.md` states: "**This is a training-family consistency check, not
independent biological validation** — CellGemma's training data includes the Nadig & Replogle
Perturb-seq K562 CRISPRi family. A direct sanity check confirms the relationship: CellGemma's
shipped mean-delta vector and this dataset's own measured mean shift correlate at Spearman
**0.9752**."

**That statement stands exactly as written, and its reasoning is unchanged.** Specifically:

| Phase 4 element | Effect of the new information |
|---|---|
| "training data includes the Nadig & Replogle Perturb-seq K562 CRISPRi family" | **Confirmed** by PP §M.2.1 and §M.1.3. Perturbation-level exclusion does not remove the family |
| Spearman 0.9752 between the shipped mean-delta vector and the dataset's measured mean shift | **Unaffected.** The mean-shift prior is computed from training observations and is the mechanism the Phase 4 finding identified. It does not depend on MYC being in or out |
| "the headline figure is carried almost entirely by a vector the model already ships" | **Unaffected, and arguably strengthened.** If the model was not fitted on this perturbation, there is *less* reason to expect perturbation-specific skill and *more* of the agreement is attributable to the shared prior |
| 17/25 against the residual, 20/25 against the control, 4.9% of random draws at or above it | **Unaffected.** These are measurements on committed artifacts |
| "not independent biological validation" | **Unchanged.** Still true, for the same reason |

**The new information does not promote this analysis to independent biological validation,
and it is not presented as doing so.** What it does is narrow *why* the analysis is not
independent: previously the objection was "the perturbation may itself be in training"; now
the objection is "the cell line, assay, preprocessing, mean-shift prior and decoder are all
from the training family, and the comparator is the model's own shipped vector." The second
objection is the one Phase 4 actually made.

**No claim of demonstrated zero-shot generalization is made.** CLAR establishes exclusion
from two partitions, not absence from the model's experience, and the published zero-shot
regimes are defined by deliberate withholding, which this is not.

## Status after this phase

| Question | Before | After |
|---|---|---|
| Is MYC/K562 in the K562 training partition? | unknown | **No** (CLAR) |
| Is it in the held-out perturbation split? | unknown | **No** (CLAR) |
| Why was it excluded, and at what effect size? | unknown | **Still unknown.** Mechanism published, values and per-screen regime not readable |
| Is the Nadig & Replogle K562 family in training? | yes | **Yes, confirmed** (PUB) |
| Could MYC be exposed through pretraining, other screens or PPI priors? | unknown | **Still unresolved** |
| Is there a qualifying independent dataset? | no | **Still no.** Phase 6D.2B remains blocked |
| Is Phase 4 independent validation? | no | **Still no** |
| Is zero-shot generalization demonstrated? | not claimed | **Still not claimed, and not demonstrable from this** |
