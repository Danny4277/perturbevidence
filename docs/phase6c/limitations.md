# Phase 6C — what this does not establish

## Scientific

* **No prediction was made, run or validated.** No inference, no GPU or TPU execution, no new
  genuine prediction. The committed MYC/K562 run is still the only genuine prediction in the
  repository, still the default everywhere, and unchanged.
* **Every metric is descriptive.** Overlap, rank agreement and sign agreement describe two
  generated token lists. Agreement between them may reflect shared biology, shared training
  data, shared prompt structure or a shared gene-frequency prior, and nothing here
  distinguishes those. Prediction overlap is not experimental validation, not a causal
  mechanism, not statistical significance and not therapeutic effectiveness; those four
  sentences are attached verbatim to every result the engine produces.
* **Biological directional agreement is never reported.** Two predictions giving a gene the
  same sign is a string comparison. Phase 6B's blocking requirement stands: no additional
  genuine prediction may be activated before its token semantics have been independently
  established, against held-out measurements or a validated decoder. A manifest asserting a
  direction reference is not evidence of one, and the reference prediction's own sign
  semantics remain qualified by the unresolved decoder direction caveat, so even it cannot
  supply the other half of such a claim.
* **No quantitative magnitude comparison is possible today, for any pair.** The manifest
  schema records no units and no normalization for a decoded value, so two artifacts can both
  declare `log2_fold_change` while one holds log2 of a ratio of normalized counts and the
  other of raw counts. The engine evaluates the whole requirement list and refuses, naming
  what failed. This phase did not invent those fields, because filling them in for artifacts
  that never recorded any would be guessing.
* **The gene vocabulary is unknown for every prediction.** No manifest field names it, so a
  symbol absent from one list cannot be told from a symbol that prediction could not emit.
  Every set metric inherits that ambiguity, and every result says so.
* **No matched comparison involving the reference prediction is possible.** The committed run
  records no organism and no model revision, so those are unknown on one side of any
  comparison with it, and unknown is not a match. A comparison of the reference with itself is
  therefore classified `descriptive_only`, which is correct rather than a defect.
* **"Matched conditions" is reproducibility, not an ablation.** The class requires every
  recorded condition to match, so nothing was varied and no difference between two lists can
  be attributed to anything. A one-factor design is Phase 6D work.
* **No null distribution exists.** No overlap value in this phase may be called high or low;
  there is nothing to compare it against, and no p-value is computed for anything.
* **The comparison examples are synthetic.** All eleven compare labelled fixtures with invented
  numbers. They demonstrate the engine, not biology.
  *(Corrected 2026-12-23: this said "eight". There are eleven, as
  [examples/README.md](examples/README.md) states and as `scripts/phase6c_examples.py --check`
  verifies. The count was wrong; nothing about the examples changed.)*

## Operational

* **The hosted application is untouched.** No comparison control was added to the app in this
  phase, by instruction. Comparison exists as a library and a local CLI only.
* **Synthetic containment is unchanged.** A fixture still needs the explicit opt-in to be
  selected at all, is labelled wherever it appears, and still cannot reach a provider, a
  search service or a model download. The comparison path contacts nothing, and a test
  asserts the module imports no retrieval, provider or network module.
* **Non-synthetic test doubles remain test infrastructure** in `tests/imported_doubles.py`,
  outside the fixture generator, and nothing ships one.
* **Fail-closed selection is unchanged.** Both sides of a comparison are selected through the
  ordinary verification path, so a missing, modified, unregistered or invalid artifact fails
  before any metric is computed, and the CLI exits non-zero rather than comparing one side.
* **`CACHE_VERSION` stays 4** and no cached report is affected: comparison produces no report,
  touches no cache and changes no prompt.
* **Nothing is benchmarked.** Benchmark and evaluation scripts remain pinned to the reference
  run and were not modified.
* **Results are reproducible.** No clock and no randomness enters a result, so the committed
  examples are regenerable byte for byte and a test checks that they still match the code.

## Phase 6D prerequisites

In order, each blocking the ones after it for any biological or quantitative use:

1. **Independently established token semantics** for every prediction compared — against
   held-out measurements or a validated decoder, not an assertion in a manifest. Carried over
   from Phase 6B and still blocking.
2. **Recorded units and normalization** for decoded values, as manifest fields, so the
   magnitude requirement list can be satisfied by something other than a string match on a
   representation name.
3. **A recorded gene vocabulary** per prediction, so that an absent symbol can be told from an
   unemittable one.
4. **A matched-pair design**: two predictions differing in exactly one recorded condition,
   everything else recorded and equal, before any difference between lists may be attributed
   to that condition.
5. **A null distribution** for overlap between predictions of unrelated perturbations, before
   any overlap value may be described as high or low.
6. **Resolution of the decoder direction caveat** for the reference prediction, since it is one
   half of every comparison involving the only genuine prediction there is.

Until 1–3 exist, the honest output of this module is what it currently produces: a descriptive
comparison of two token lists, with the magnitude and directional conclusions unavailable and
the reasons named.

---

## Corrections, 2026-12-21

Review of the first implementation found six overstatements. They are recorded as dated
corrections in `docs/phase6c/comparison-protocol.md` (C1–C6) rather than by rewriting the
protocol, and the limitations above are amended as follows.

* **Top-*k* has no single depth when the lists are unequal.** The overlap is taken between
  each list's own first *k*, so the prefixes may differ in length; both lengths are now
  reported and no "effective *k*" is. An asymmetric overlap can count a symbol deep in the
  longer prefix that an equal-depth comparison would miss, and a comparison with any such
  cut-off now carries a limitation saying so.
* **Amounts are compared as recorded numbers.** Comparing them after display formatting made
  0.5 uM and 0.5000001 uM the same concentration. An amount with no recorded unit is
  `partial` and cannot establish a match.
* **An unrecorded genetic duration is unknown, not inapplicable.** Only a drug concentration
  is inapplicable to a genetic perturbation. Two genetic predictions therefore cannot reach
  the matched class, because neither records how long after transduction it applies. This is
  a real gap in the metadata, not a defect in the comparison.
* **"Matched conditions" asserts only that the listed fields match.** It is not independently
  established experimental reproducibility, and it says nothing about conditions nobody
  recorded.
* **Three of the reference run's fields were understated and are now read from its provenance
  sidecar**: the control cell's barcode is recorded; the model revision is documented in the
  source notebook and not verifiable from the run files; the generation settings are partial.
  A documented or partial value can show that two predictions differ but never that they
  match, so no comparison involving the reference run reaches the matched class. The
  reference run's organism is still unrecorded, the sidecar is read and never written, and no
  manifest was manufactured for that run.
* **Decoded values in an artifact are not a quantity the schema represents.** Absolute
  expression with no baseline never reaches this comparison at all; the requirement now says
  which side's values were lost. Decoder name and revision are now checked as the protocol
  always required. Every quantitative magnitude comparison remains unavailable in this phase,
  and biological directional agreement remains unavailable in every case.
* **Invalid input is refused rather than absorbed.** The configuration is validated in the
  library; an invalid or repeated cut-off raises; a token list with a repeated symbol, a
  repeated rank, a rank below 1 or a non-token entry raises. An undefined metric still
  returns with its kind and reason, and the two remain distinct.

### Second pass, 2026-12-21

Recorded as protocol corrections C7–C10.

* **An absent dataset is unknown even though a reader is shown "not recorded".** The comparison
  reads the manifest's own value; the filled-in display string no longer makes two silences a
  match. Two imported predictions that record no dataset therefore cannot reach the matched
  class.
* **A generation setting recorded with no value makes the whole configuration partial**, so two
  partially unknown configurations cannot establish matched conditions.
* **"Not applicable" requires a recorded kind that establishes it.** Under perturbation kind
  `other` the drug concentration stays unknown rather than inapplicable. Only `genetic` rules a
  concentration out.
* **A token's direction and its symbol's type are validated**, so an unrecognised sign cannot
  be silently misclassified as opposite, and a symbol that is not text cannot silently fail to
  match. Both raise `ComparisonError` like every other invalid input. *(Corrected 2026-12-22:
  this entry first said such a sign was counted as neither identical nor opposite. Opposite
  signs are the remainder of the shared genes after the identical ones, so it was counted as
  opposite — a disagreement the data never recorded. The behaviour is unchanged.)*
