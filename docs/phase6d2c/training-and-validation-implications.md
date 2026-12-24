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
**Resolved by CLAR as to the fact; everything about the value and the reason is unresolved.**

**Correction, 2026-12-23.** An earlier draft argued from the filter's documented purpose that
exclusion "cannot be read as evidence of a strong MYC response" and that "if anything the
documented purpose points the other way — the filter removes conditions whose measured shift
was too small". **The second half of that was an inference the evidence does not support**, and
it is withdrawn. What may be said:

* **What the maintainer established:** MYC knockdown in K562 was excluded during effect-size
  filtering, and is in neither partition. That is the whole of it.
* **Exclusion is not evidence of a strong MYC response.** A condition that was filtered out was
  not retained as a qualifying differential-expression condition.
* **Exclusion is equally not evidence that MYC CRISPRi is biologically inactive in K562.** The
  published purpose describes what the filter is *for* at the level of a screen; it does not
  license reading any individual exclusion as a finding about that perturbation's biology.
  Guide efficiency, cell-line-specific behaviour, depth, replicate structure and
  pipeline-specific calibration all bear on whether a condition passes, and none of them is
  recoverable here.
* **No effect size, threshold or criterion may be inferred.** Not the MYC effect size, not
  which criterion it failed, not by how much. See the threshold reconciliation below for why
  even the applicable threshold is uncertain.

**This project must not state or imply a MYC effect size, a specific applied threshold, a
cause, or any claim about MYC CRISPRi's biological activity in K562.**

### Reconciling the thresholds: Table M.4, PP §M.2.2, and what each governs

**Correction, 2026-12-23.** An earlier draft of
[source-reconciliation.md](source-reconciliation.md) said Table M.4's contents "could not be
read". That is true of the **preprint's HTML**, and it overlooked that **Phase 6D.2A read
Table M.4 from the technical-report PDF** and recorded its row for this project's decoder
family. The record stands at `docs/phase6d2a/cellgemma-documentation-audit.md:92-94` and
`docs/phase6d2a/README.md:128-131`.

| Parameter | Value | Source | What it governs |
|---|---|---|---|
| Pseudobulk k | 3 | TR §M.2.2, **Table M.4**, Nadig & Replogle row | Preprocessing |
| Target library depth S | 12,142 | same | Preprocessing |
| **DEG selection threshold** | **Wilcoxon score ≥ 3.7** | same, as Phase 6D.2A labelled it | **Which genes enter a condition's differential list** |
| **Condition-level QC** | "calibrated Wilcoxon effect scores (3.0 to 4.2) or absolute LFCs (abs LFC ≥ 2.0)" | **PP §M.2.2** | **Which conditions are retained at all** |
| Per-screen QC regime assignment | filtered, versus "targeted screens and standardized benchmarks bypass filtering" | **PP Table A.2 — not readable** | Whether this screen is filtered at all |

**Three levels, and they must not be collapsed:**

1. **Gene selection** — which genes are called differentially expressed within a condition.
2. **Condition-level filtering** — which conditions survive QC. This is the level the
   clarification speaks to.
3. **An individual perturbation's measurement** — the actual MYC/K562 effect size. **Not
   published, not inferable, and not stated anywhere in this phase.**

**What can honestly be said about 3.7.** It lies inside the published 3.0–4.2 range, so it is
plausibly the Nadig & Replogle instantiation of the calibrated score PP §M.2.2 describes.
**But Phase 6D.2A labelled the Table M.4 row a *DEG selection* threshold, and whether that row
is a gene-level or a condition-level criterion is not established.** The two readings are not
reconciled by any source available here, and nothing in this phase depends on which is right.
A threshold row existing for this family at all is *consistent with* its being a filtered
rather than a bypassed screen, but the regime assignment is in Table A.2, which remains unread.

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
**Still unresolved, and the clarification does not speak to it.**

**Correction, 2026-12-23.** The clarification establishes exclusion from two partitions of one
fine-tuning screen. It establishes **nothing** about whether MYC was encountered elsewhere, and
the framing here is tightened so that no claim of absence is implied in either direction.
Unresolved, as before:

* **MYC as a gene token.** It is one of the 19,881 canonical HGNC symbols in the gene
  vocabulary, and in the completed M4 Pro generation it is emitted as `−MYC` at overall
  position 338, zero-based negative rank 168. **Qualified 2026-12-24:** an earlier draft stated
  that MYC "appears in cell sentences throughout pretraining". **No source examined here states
  that.** What the sources state is the corpus's scale — PUB: "more than 564 million single-cell
  profiles represented as 500 billion tokens", with continued pre-training "on 445 million cell
  sentences spanning CZ CELLxGENE and the Human Cell Atlas" (PP abstract, §M.1.2). Whether, how
  often and in what contexts the MYC token occurs in that corpus is **not published and was not
  examined**; the point here is only that nothing establishes its absence.
* **MYC perturbations in other fine-tuning datasets.** Not addressed by the clarification, and
  the generative vocabulary's membership remains unknown.
* **PPI conditioning.** PUB: "biological priors derived from PPI networks ... provide the model
  with known functional relationships among genes" (PP §1). MYC's functional neighbourhood is
  well represented in STRING independently of any split.

**No claim of complete absence from training or pretraining is made, and none is supportable.**
**No zero-shot generalization claim follows either.** The published zero-shot regimes ("Unseen
Perturbations", "Unseen MoAs") are defined by deliberate withholding from training; QC
exclusion is a different mechanism, and MYC/K562 is in neither regime.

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
**A possibility worth recording, not a finding.**

**Correction, 2026-12-23.** An earlier draft asserted that the training distribution "is
enriched for conditions that pass the filter" and that this gives "a second, independent reason
to treat decoded magnitudes for it with caution". The first is a reasonable reading of the
published pipeline; the second overstated what follows. Both are restated as possibilities:

* **It is possible that excluded conditions are systematically unlike retained ones.** If a
  filter retains conditions showing a qualifying transcriptional shift, the retained set may
  differ systematically from the excluded set. Whether that is so for this screen depends on
  the regime assignment in Table A.2, **which could not be read**, and on the excluded
  conditions themselves, which are not published.
* **It is possible that this matters for a prediction for an excluded condition.** **Qualified
  2026-12-24:** an earlier draft said flatly that "the model was not fitted on this condition's
  measured response", which asserts absence across **all** training sources and goes beyond what
  the clarification establishes. What is established is exclusion from **the K562 training
  partition and the held-out perturbation split of this one fine-tuning screen**. Within that
  screen, then, the prediction is not a reconstruction of a fitted condition; whether the
  condition's response was encountered through any other training source is **unresolved**, as
  §5 records. Whether extrapolation to excluded conditions is systematically worse is **not
  measured by anything available here**, and no magnitude of effect is claimed.
* **The benchmark's representativeness is not at issue.** The preprint's reported settings are
  what they are. The question here is this condition's relationship to them, which is: it is
  not one of them.
* **The decoded-magnitude caution does not depend on this.** It already follows from the
  reference's 25/25 token-versus-residual disagreement and its list-length features, which are
  measured. Selection bias is recorded as a separate open possibility, not as a second reason.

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
| "the headline figure is carried almost entirely by a vector the model already ships" | **Unaffected.** *(Corrected 2026-12-23: an earlier draft added that the finding was "arguably strengthened", because less of the agreement would be attributable to perturbation-specific skill. That is a causal re-attribution of the Phase 4 agreement, and no evidence here supports it. Phase 4's decomposition is what it measured; the clarification neither adds to it nor subtracts from it.)* |
| 17/25 against the residual, 20/25 against the control, 4.9% of random draws at or above it | **Unaffected.** These are measurements on committed artifacts |
| "not independent biological validation" | **Unchanged.** Still true, for the same reason |

**The new information does not promote this analysis to independent biological validation, and
it is not presented as doing so. The Phase 4 classification as a training-family consistency
check is preserved exactly.**

**The conclusion that is retained, stated in full.** The maintainer clarification resolves one
previously outstanding question. MYC knockdown in K562 was excluded from both the K562 training
partition and the held-out perturbation split during effect-size filtering. Possible exposure
through other training sources remains unresolved. The existing dataset-family overlap and
Phase 4 measurements are unchanged, and the analysis remains a training-family consistency
check.

**Scope of what that removes — narrowed 2026-12-24.** What the clarification removes is one
*candidate* objection at the level of **that screen's two partitions**: "the perturbation may
itself be in this screen's training partition or its held-out split." It does **not** remove the
broader form of the objection, "the condition's response may have been encountered somewhere in
training", which §5 records as unresolved. And it leaves wholly intact the objection Phase 4
actually made: the cell line, assay, preprocessing, mean-shift prior and decoder are all from
the training family, and the comparator is the model's own shipped vector. **It adds no new
explanation of the measured agreement, and this phase attributes none.**

**No claim of demonstrated zero-shot generalization is made.** CLAR establishes exclusion from
two partitions, not absence from the model's experience, and the published zero-shot regimes
are defined by deliberate withholding, which this is not.

## Status after this phase

| Question | Before | After |
|---|---|---|
| Is MYC/K562 in the K562 training partition? | unknown | **No** (CLAR) |
| Is it in the held-out perturbation split? | unknown | **No** (CLAR) |
| Why was it excluded, and at what effect size? | unknown | **Still unknown.** Condition-level mechanism published; TR Table M.4 gives this family a Wilcoxon threshold of 3.7, but whether that row is gene-level or condition-level is unestablished, PP Table A.2's regime assignment is unreadable, and no perturbation-level measurement is published |
| Is the Nadig & Replogle K562 family in training? | yes | **Yes, confirmed** (PUB) |
| Could MYC be exposed through pretraining, other screens or PPI priors? | unknown | **Still unresolved.** No claim of absence is made |
| Is there a qualifying independent dataset? | no | **Still no.** Phase 6D.2B remains blocked |
| Is Phase 4 independent validation? | no | **Still no** |
| Is zero-shot generalization demonstrated? | not claimed | **Still not claimed, and not demonstrable from this** |
