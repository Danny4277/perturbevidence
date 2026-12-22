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
* **The comparison examples are synthetic.** All eight compare labelled fixtures with invented
  numbers. They demonstrate the engine, not biology.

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
