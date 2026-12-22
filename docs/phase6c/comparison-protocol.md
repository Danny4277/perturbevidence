# Phase 6C — protocol for comparing two predictions

This document is the methodology. It was written before the implementation and the
implementation follows it; where the two disagree, the implementation is wrong.

The question Phase 6C answers is narrow: **given two independently verified predictions, what
can be said about the relationship between their outputs, and what cannot?** Nothing here
compares experiments. Two CellGemma predictions are two generated token lists. Comparing them
says something about the model's outputs. It says nothing on its own about biology, and the
protocol's main job is to keep those two apart in the output as firmly as they are apart in
reality.

## 1. Four kinds of comparison

Every comparison this module produces is classified as exactly one of the following, and the
class is part of the result. The class is decided from recorded metadata, never from the
numbers.

### 1.1 Descriptive comparison of model outputs

What the two generated lists have in common: shared symbols, unique symbols, set similarity,
top-*k* overlap, agreement and disagreement of token signs, rank movement, rank correlation.

These are properties of two lists of strings. They are always computable when both
predictions have at least one token, and they are **always** descriptive: a high overlap means
the model generated similar lists, which may reflect shared biology, shared training data,
shared prompt structure, a shared gene-frequency prior, or nothing at all. No descriptive
metric in this module is evidence about a gene, a pathway, a mechanism or a treatment.

### 1.2 Comparison under matched experimental conditions

The same comparison, for two predictions whose recorded conditions all match and none of
which is unknown: organism, cell line, dataset, control cell, perturbation kind, type and
target, dose, exposure, model name and revision, and decoding settings.

This class is the only one in which a difference between the two lists can be attributed to
the one condition that differs — and in this phase nothing differs, because the class requires
every listed field to match, so a matched comparison is a *reproducibility* comparison: two
runs of the same thing. An ablation (one field deliberately varied, everything else matched)
is Phase 6D work and is not supported here; see §7.

A comparison between the committed reference prediction and anything else **cannot** reach this
class, by construction: the reference run records no organism and no model revision, so those
fields are unknown rather than matching. This is not a defect in the comparison; it is the
state of the recorded metadata.

### 1.3 Comparison across different biological contexts

Two predictions whose recorded conditions differ in at least one field that is recorded on both
sides. The descriptive metrics are still computable and still reported. What changes is what
may be concluded: with more than one condition differing, no difference between the lists can
be attributed to any single one of them. The result names every differing field, so a reader
can see how many confounds they are looking at.

### 1.4 Comparison that cannot support quantitative conclusions

A comparison in which a metric is requested but is not defined, not computable, or not
scientifically licensed. These are never reported as zero, never as "no overlap", and never
omitted silently. Each carries the reason it is unavailable. The three sources are:

* **Mathematically undefined** — a set-similarity ratio with an empty union, a rank
  correlation over fewer than two shared genes, a mean over an empty list.
* **Insufficient data** — a top-*k* overlap where one prediction is shorter than *k* (the
  overlap is reported with an explicit smaller denominator, not padded), or a magnitude
  comparison where one side records no decoded values.
* **Not licensed** — a magnitude comparison between numbers whose comparability is not
  documented (§3), or a claim of *biological* directional agreement (§2).

## 2. Signed-token agreement is not directional agreement

A CellGemma token carries a sign. Two predictions may assign the same sign to the same gene.
That is **signed-token agreement**: a string comparison, computable, reported, descriptive.

**Biological directional agreement** — that both predictions say a gene's expression moves the
same way in the same sense, against a comparable reference — is a different claim, and this
module never reports it. It requires that each prediction's token semantics have been
independently established: that a `+` means a specific direction against a specific, stated
baseline, verified against something other than the manifest that asserts it. Phase 6B
recorded that requirement as blocking, and it still blocks:

> No additional genuine prediction may be activated before its token semantics have been
> independently established.

So the result carries `signed_token_agreement` with counts, and `biological_directional_agreement`
as permanently unavailable, with that requirement as the reason. An imported artifact's
manifest asserting a direction reference is not evidence of one. The committed reference
prediction's own sign semantics are still qualified by `docs/decoder-direction-caveat.md`,
which remains unresolved, so even the reference cannot supply the other half of such a claim.

A related trap the protocol closes explicitly: **token semantics are not inferred from the
decoded-value representation.** An artifact declaring `decoded_values_representation:
log2_fold_change` has said what is in a file. It has not said that a `+` token means a positive
log2 fold change, and the two are not the same statement. Only a recorded decoder with a
recorded baseline description says anything about a token's sign, and even then only as an
assertion.

## 3. When magnitudes may be compared at all

Equal array lengths and equal representation strings do **not** make two decoded arrays
comparable. Before any quantitative magnitude comparison, every one of these must be
documented on both sides and must agree:

| Requirement | Where it would be recorded | Status today |
|---|---|---|
| Quantity | `decoded_values_representation` | recorded |
| Baseline semantics | `decoder.baseline_description` | recorded, as free text |
| Decoder identity | `decoder.name`, `decoder.revision` | recorded |
| Biological context | `context`, `perturbation` | recorded |
| **Units** | — | **no field exists** |
| **Normalization** | — | **no field exists** |

The manifest schema has no field for the units of a decoded value and none for its
normalization. Two artifacts can therefore both declare `log2_fold_change` while one holds
log2 of a ratio of normalized counts and the other log2 of a ratio of raw counts, and nothing
recorded distinguishes them. Because those two requirements can never currently be satisfied,
**quantitative magnitude comparison is unavailable for every pair of predictions in this
phase**, and the result says so with the missing requirements named rather than quietly
comparing numbers. Adding those fields is a Phase 6D prerequisite (§7), not something this
phase invents, because inventing a units field would mean guessing values for artifacts that
never recorded any.

The same logic applies to the **gene vocabulary**. Two predictions drawn from different gene
vocabularies can share no symbol for reasons that have nothing to do with biology — one model
simply could not emit it. The manifest schema has no field naming the vocabulary a prediction
was generated against, so it is unknown on both sides of every comparison, and every result
carries that as a limitation on the set metrics.

## 4. Missing is unknown, never matching

For each comparability field the result records one of three statuses:

* `match` — both sides recorded a value and the values are equal.
* `differ` — both sides recorded a value and the values are unequal.
* `unknown` — at least one side did not record a value.

`unknown` is never collapsed into either of the others. A field that neither side records is
still `unknown`, not `match`: two silences are not an agreement. One consequence is stated
plainly rather than hidden: most comparisons available today contain several `unknown` fields,
so most comparisons are cross-context comparisons with confounds that cannot even be counted.

## 5. Metric definitions

Let *L* and *R* be the two ranked token lists, *S(L)* and *S(R)* their gene-symbol sets, and
*shared* = *S(L)* ∩ *S(R)*.

* **Shared / unique symbols** — `shared`, `S(L) \ S(R)`, `S(R) \ S(L)`, each sorted.
* **Jaccard similarity** — |shared| / |*S(L)* ∪ *S(R)*|. Undefined, not zero, when the union
  is empty (both predictions empty).
* **Top-*k* overlap** — for each requested *k*: take the first *k* tokens of each list by
  rank, intersect their symbols, and report the count with an **explicit denominator**
  `min(k, |L|, |R|)`. Where a list is shorter than *k* the denominator shrinks and the
  effective *k* is reported beside it; the shorter list is never padded, and the overlap is
  never divided by a *k* that one side could not reach. A *k* larger than both lists is
  reported with the denominator it actually had.
* **Signed-token agreement** — among shared symbols: `identical` where both signs are equal,
  `opposite` where they differ, denominator |shared|. Descriptive only (§2).
* **Rank differences** — for each shared symbol, its rank in each list and the signed
  difference, plus the mean absolute difference over shared symbols. Undefined when
  |shared| = 0.
* **Spearman rank correlation** — over shared symbols only, using each symbol's rank within
  its own full list. Defined for |shared| ≥ 2; the number of shared genes is reported with
  every value. At |shared| = 2 the coefficient can only be +1 or −1 and carries no
  information, and at small |shared| it is dominated by sampling, so a limitation is attached
  for |shared| < 5 rather than leaving the number to speak for itself. No p-value is
  computed: this module makes no claim of statistical significance.

Every metric is computed from the ranked token lists alone, with integer and exact rational
arithmetic where possible, so the same two predictions always give the same result.

## 6. What a comparison result is not

A result carries, verbatim, the statement that prediction overlap is not experimental
validation, not a causal mechanism, not statistical significance and not therapeutic
effectiveness. Two predictions agreeing is two outputs of one model family agreeing. It is not
a replication, because nothing was measured; not a mechanism, because nothing was perturbed in
anything but a prompt; not significant, because no null distribution was constructed; and not
a therapeutic finding, because none of this touched a patient, a cell or an assay.

## 7. Phase 6D prerequisites

What would have to exist before any of this could support a quantitative or biological claim:

1. **Independently established token semantics** for each prediction compared, against
   held-out measurements or a validated decoder. Still blocking, from Phase 6B.
2. **Recorded units and normalization** for decoded values, as manifest fields, so §3's
   requirement list can be satisfied by something other than an assertion.
3. **A recorded gene vocabulary** per prediction, so that a missing symbol can be told from an
   unemittable one.
4. **A matched-pair design** — two predictions differing in exactly one recorded condition,
   with everything else recorded and equal — before any difference between lists may be
   attributed to that condition.
5. **A null distribution** for overlap between predictions of unrelated perturbations, before
   any overlap value may be called high or low.
6. **Resolution of the decoder direction caveat** for the reference prediction, since it is one
   half of every comparison involving the only genuine prediction in the repository.

Until 1–3 exist, this module's honest output is: descriptive list comparison, with unavailable
magnitude and directional conclusions, and the reasons named.

---

## Correction, 2026-12-21

This section records changes to the protocol above rather than rewriting it silently. Review
of the first implementation found six places where the protocol or its implementation claimed
more than the recorded metadata supports. The text above has been left as it was written;
where it conflicts with what follows, this section governs.

### C1. Top-*k* has no single effective *k*

§5 said the overlap is reported "with the denominator it actually had" and the implementation
also reported that denominator as an "effective *k*". The overlap is taken between each list's
*own* first *k*, so when one list is shorter the two prefixes are **different lengths**, and
there is no depth at which the comparison was made. A worked case: left `A B C D E`, right
`X E Y`, *k* = 5. The prefixes are 5 and 3 long and share `E`, so the overlap is 1 over a
denominator of 3; an equal-depth comparison at that same denominator — `A B C` against
`X E Y` — shares nothing. One number cannot describe both.

The calculation and the denominator are unchanged. The result now reports
`left_prefix_length` and `right_prefix_length` separately, flags `asymmetric_prefixes`, and
carries no `effective_k`. A comparison with any asymmetric cut-off gains a limitation saying
so.

### C2. Amounts are compared as recorded numbers, and a concentration is not a duration

§1 listed "dose" and "exposure" among the fields to compare. Two corrections:

* The implementation compared them after display formatting, which printed 0.5 uM and
  0.5000001 uM identically, so two different concentrations matched. Amounts now compare as
  the recorded number (`repr` of the float) with its unit, and an amount with no recorded unit
  is `partial` and cannot establish a match at all.
* The fields are now named `drug_concentration` and `exposure_duration`, because they are two
  different quantities. A **concentration** is `not applicable` to a genetic perturbation —
  the recorded kind says none exists. A **duration** is not: a knockdown is read out some time
  after transduction, so an unrecorded duration is unknown, not inapplicable, and treating it
  as inapplicable was the protocol asserting metadata nobody recorded. One consequence is
  deliberate: two genetic predictions can no longer reach the matched class, because neither
  records a duration.

### C3. "Matched conditions" is a statement about a list of fields

§1.2 was read as a finding about two predictions. It is not. The class asserts that the fields
named in the recorded-condition list are recorded on both sides, established well enough to
compare, and equal. It says nothing about any condition nobody recorded, and it is not
independently established experimental reproducibility. The result's reason now says this.

A related fix: where exactly one recorded condition is unmatched, the result no longer claims
several are. It still says the pair is not a one-factor design, because the unrecorded
conditions remain unchecked.

### C4. The reference run's provenance sidecar is read

§4's "two silences are not an agreement" was applied to the committed reference run without
first reading `benchmarks/gpu_reference/provenance.json`, which exists to record what
`run_info.json` does not. Reading it (never writing it, and without manufacturing a manifest
for the reference run) gives three corrections:

* The **control cell** is recorded: barcode `GGGACCTGTCATGGCC-1`, cell index 0. Reporting it as
  unrecorded was wrong.
* The **model revision** is recorded in the sidecar as *documented in the source notebook and
  not verifiable from the run files*, and the sidecar's own `not_recorded` list names the
  missing revision inside `run_info.json`. It is therefore reported with the value and an
  establishment of `documented`.
* The **generation settings** recorded in `run_info.json` are reported, with an establishment
  of `partial`, because the sidecar lists what was not recorded alongside them.

The **organism** is still unrecorded; nothing fills it in.

This introduces a per-value **establishment**: `recorded` (in a checksummed manifest, or a
committed run's files and its sidecar), `documented`, `partial`, `not_recorded`,
`not_applicable`. Only `recorded` and `not_applicable` can establish that two fields *match*;
any value can establish that they *differ*, because a documented difference is still a
difference. Two equal but documented values are therefore `unknown`, not `match` — so no
comparison involving the reference run reaches the matched class, and a self-comparison of the
reference stays `descriptive_only`.

### C5. The magnitude requirement list was incomplete

§3's table named decoder identity as a requirement and the implementation did not check it. It
now does: name and revision must both match, because a decoder trained on one dataset's
screens says nothing about another's. A second requirement was added for a distinction §3
missed entirely: **decoded values recorded in an artifact are not the same thing as a quantity
the prediction schema represents.** Expression values with no baseline are neither a fold
change nor a residual, so they never reach the comparison at all; the requirement now says
which side's values were lost and why. Units and normalization remain unsatisfiable, so every
quantitative magnitude comparison remains unavailable in this phase, and biological
directional agreement remains unavailable in every case.

### C6. Invalid input is not an undefined metric

§1.4's three sources of unavailability cover well-formed comparisons. A malformed input is a
different thing and is now refused rather than absorbed: the configuration is validated in the
library and not only in the CLI, an invalid or repeated cut-off raises instead of being
dropped, and a token list with a repeated symbol, a repeated rank, a rank below 1 or a
non-token entry raises instead of being silently collapsed in a dictionary. An unavailable
metric still returns, with its kind and reason; the two are never conflated.

## Correction, 2026-12-21 (second pass)

A regression pass over the corrections above found three places where metadata nobody recorded
could still establish a match, and two gaps in input validation. The protocol text above is
unchanged; these govern where they conflict with it.

### C7. An absent dataset is unknown, whatever a reader is shown

§4 required missing metadata to stay unknown, and the implementation read the dataset from the
*selection's* experimental context rather than from the manifest. A selection fills an absent
dataset in with the words "not recorded" so a reader sees something in the interface; comparing
those two filled-in strings made two silences a match. The comparison now reads the manifest's
own value, which is absent when nothing was recorded. A dataset that *is* recorded is
unaffected.

### C8. A setting recorded with no value makes the set partial

A manifest may record a generation setting whose value is null — `temperature: null` beside
`do_sample: false`. The key is present and the value is not, so the configuration is partially
unknown. Serialising the whole set into one string and calling it `recorded` let two such
configurations establish matched conditions. Generation settings now report `partial` when any
recorded value is missing, naming which, and a partial value cannot establish a match. A fully
recorded set still matches.

### C9. "Not applicable" needs a recorded kind that establishes it

C2 made an absent drug concentration inapplicable whenever the perturbation was not chemical.
That is right for `genetic`, where the recorded kind rules a concentration out, and wrong for
`other`, which names no mechanism: it establishes neither that a concentration exists nor that
none does. A concentration is now inapplicable only where the recorded kind settles it; under
`other` the field stays unknown, so two such predictions cannot reach the matched class on it.

### C10. Signed-token validation covers the sign and the symbol's type

C6 refused malformed ranks and duplicate symbols but accepted any `direction` and any `symbol`.
A direction outside `up`/`down` was **misclassified as opposite**, not left out of both counts:
identical signs are counted where the two directions are equal and opposite signs are the
remainder of the shared genes, so the counts always summed to the shared total and an
unrecognised direction was reported as a disagreement the data never recorded. A symbol that is
not text would be compared against gene symbols and silently never match. Both are now refused
through `ComparisonError`, like every other invalid input, at the metric function itself and not
only through a selection.

*Corrected 2026-12-22: this entry first described the defect as the two counts failing to sum.
They did sum; the error was a misclassification. The rejection itself is unchanged and was
already tested.*
