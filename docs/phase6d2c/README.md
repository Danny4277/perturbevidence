# Phase 6D.2C — CellGemma scientific reconciliation

**2026-12-23. Documentation, scientific audit and experimental design only.** No inference, no
model-weight or dataset download, no new prediction, no artifact activation, no Gemini or
Europe PMC request, no accelerator execution, no production change. **Total external
expenditure: $0.**

## What prompted this phase

A member of the CellGemma team provided technical clarifications by direct correspondence, and
permission was given to summarize them publicly. This phase reconciles those clarifications
with the primary published sources, audits the repository's scientific claims against the
result, and designs — without authorizing — a controlled generation experiment.

**Attribution.** The clarifications are attributed generically to *a member of the CellGemma
team, through direct correspondence, summarized with permission*. No quotation, correspondence
content, name, address or private draft appears anywhere in this phase. **Nothing here implies
collaboration, affiliation, endorsement, peer review or approval of PerturbEvidence by Google
or the CellGemma team.** No one was contacted.

**Primary scholarly citation.** Wang, E. *et al.*, *Predicting Transcriptional Responses to
Diverse Perturbations with CellGemma*, bioRxiv, posted 2026-12-07,
[doi:10.64898/2026.12.02.770332](https://doi.org/10.64898/2026.12.02.770332). **The preprint
was read in full for the first time in this phase** — during Phase 6D.2A the host returned
HTTP 429 and nothing could rest on it.

## The six authorized clarifications

| | Summary | Public record |
|---|---|---|
| **A** | MYC knockdown in K562 was excluded during effect-size filtering. It belongs to neither the K562 training partition nor the held-out perturbation split | The filtering mechanism and thresholds are published; **the membership is not**, and **no reading of MYC's biology follows** |
| **B** | The released expression decoders were trained with binary directional features using 1/0 encoding and zero-based ranks, matching the model card implementation | The published prose says ±1 and one-based; **the released code says 1/0 and zero-based**. The clarification resolves this in favour of the code |
| **C** | The expression decoder is intended for completed generations; the team used a maximum of 8,192 output tokens | **8,192 is the released example's default**, and is a **maximum, not a required length**. The intent, and the team's own use of it, are the clarification |
| **D** | The decoder was trained exclusively on full-length outputs, typically hundreds to more than 1,000 genes per direction | Consistent with the published training description; **the magnitude is not published** |
| **E** | The decoder has no hard sign constraint; decoding a short truncated prefix can place the list-length features far outside their training distribution, a likely explanation for the observed sign inversions | The **unconstrained output is published**. The **list-length sensitivity was measured in this project in v0.1.3**; the training-distribution explanation for it is the clarification |
| **F** | Sampling at temperature 0.7 is recommended over greedy decoding, because greedy decoding has exhibited repeated genes | **The released example recommends it and defaults to it; the preprint reports T = 0.7 for evaluation.** The repetition rationale is the clarification |

Four are substantially supported by the public record; B is contradicted by the published
prose and confirmed by the released code; A rests on correspondence for the fact that matters.

## Documents

| File | What it covers |
|---|---|
| [source-reconciliation.md](source-reconciliation.md) | Every source, with version and access date; the evidence classes; claim-by-claim reconciliation of all six clarifications; what could not be accessed; whether the public documentation changed since Phase 6D.2A |
| [scientific-claims-audit.md](scientific-claims-audit.md) | Thirty repository statements, each classified across the six categories, with file, statement, source and recommended action |
| [training-and-validation-implications.md](training-and-validation-implications.md) | Training membership, held-out membership, perturbation-level exclusion, dataset-family overlap, exposure through other sources, independent measurements, and selection bias; and the effect on the Phase 4 analysis |
| [decoder-and-reference-assessment.md](decoder-and-reference-assessment.md) | The encoding conflict and its resolution; this project's implementation checked line by line; the five generation artifacts kept distinct; verdicts A–F on the current reference |
| [generation-experiment-protocol.md](generation-experiment-protocol.md) | The proposed Phase 6D.3 design, exploratory: conditions, seeds, controls, parameters, recording rules, operational definitions for each primary endpoint, uncertainty — and a dated pre-execution amendment removing reference selection entirely, plus an implementation-gap audit of the existing generation script |
| [compute-feasibility.md](compute-feasibility.md) | M4 Pro, Colab GPU, higher-memory GPU and Cloud TPU, with measured figures separated from estimates and from what is unavailable |
| [recommendations.md](recommendations.md) | What this phase changed, what is proposed for separate approval, what is refused, whether research-only inference is justified, and the blockers |

## What was resolved

1. **MYC/K562's membership** — neither the training partition nor the held-out split (CLAR).
2. **The ±1-versus-1/0 encoding conflict** — the released weights match the model card's
   code, which is what this project has always used (CLAR + IMPL).
3. **The decoder's intended input** — completed generations, not truncated prefixes (CLAR).
4. **Why the 25-entry prefix inverts every sign** — the list-length sensitivity was already
   measured and committed here (0/25 agreement → 25/25 as `n_up`/`n_down` rise from (16, 9) to
   (124, 76)); the clarification supplies the training-distribution explanation for it, and the
   published unconstrained reconstruction head is consistent with both.
5. **Released generation practice** — sampling at T = 0.7, recommended and default, with an
   example budget of 8,192 as a **maximum**. The production *reference* is greedy and 50 tokens;
   a committed **sampled** run at T = 0.7 also exists, likewise at 50 tokens. **No committed run
   is both sampled and completed.**
6. **The filtering methodology** — Wilcoxon effect scores 3.0 to 4.2 or |LFC| ≥ 2.0 for
   filtered screens, with the documented purpose of removing *inactive* conditions (PUB).
7. **A plain count error** — the Phase 6C comparison examples are eleven, not eight.

## What remains unresolved

1. **Why decoder signs collapse at deep ranks** — 273/512 overall, 0/64 in each direction
   list's bottom quarter, independently recomputed this phase, and reproducible on synthetic
   lists. **Unexplained by every source read**, and not covered by the list-length explanation,
   since the committed sweep reaches 25/25 at comparable list lengths.
2. **Why MYC/K562 was excluded, and at what effect size.** Table M.4 and Table A.2 do not
   render in the preprint's HTML, so the per-screen QC regime is unknown.
3. **Possible exposure to MYC through pretraining, other screens or PPI priors.**
4. **The generative vocabulary's membership**, and its relationship to the committed
   18,238-symbol decoder order.
5. **Whether any qualifying independent dataset exists.** Phase 6D.2B remains blocked.
6. **Neither T4 run's termination reason**, never recorded — along with their seeds, prompt
   hash, dtype, raw token ids, timing and memory. **Not inferred here.**
7. **The T4-versus-M4 Pro divergence** — hardware, kernels and precision confounded.

## What did not change

* **The frozen Phase 6D.1 protocol is byte-identical**, and no eligibility criterion is
  relaxed.
* **Phase 4 is still a training-family consistency check, not independent biological
  validation.** The new information narrows *why*, not *whether*.
* **No zero-shot generalization claim is made.**
* **No prediction** was replaced, removed, regenerated or activated, and Phase 6B's activation
  requirement stands.
* **No application, schema, prompt, script or test** was modified. `research-report-v2` and its
  hash, the retrieval defaults, `CACHE_VERSION` and every benchmark artifact are unchanged.
* **Phase 6D.2B, Phase 6D.3 and Phase 7B are not begun.**

## Review corrections, 2026-12-23

This phase's first draft (`62932e42`) was independently reviewed and corrected in one further
commit. The substantive corrections, each verified against the committed artifacts before being
accepted:

| | Was | Is |
|---|---|---|
| Generation inventory | "every prediction this project holds was generated greedily" | **A committed sampled run exists**, `do_sample=true, temperature: 0.7`, 50-token budget. The *reference* is greedy; **no committed run is both sampled and completed** |
| Prior experiments | "no experiment has varied `N_up`/`N_down` … under controlled conditions" | **That experiment is committed since v0.1.3.** `scripts/investigate_decoder.py` experiment 4: 0/25 → 1/25 → 9/25 → 25/25 from (16, 9) to (124, 76) |
| Training distribution | the completed generation's lengths are "exactly what the decoder was trained on" and "in distribution" | **Unsupported.** (256, 256) sits at z ≈ −1.29 / −0.85 against the stored BatchNorm means, and no validated range is published. **Natural termination proves nothing about distribution membership** |
| Retrieval genes | the 16 retrieval genes "fall in the top quarter" | **15 of 16.** `−RRP1B` is at position **164**, zero-based negative rank **81** — second quartile. And the inference is removed: quartile agreement is a property of a *different run on a different device* |
| Reproducibility | the reference "reproduced byte-for-byte" | **No T4 generation has ever been reproduced.** Five distinct reproducibility categories are now separated |
| T4 termination | an inferred reason repeated in places | **Unrecorded, and not inferred.** A 25-entry prediction generated under a 50-token budget |
| The 4.9% figure | "the 25 entries here are its first 4.9%" | **A length ratio only.** The T4 prediction is not that generation's prefix |
| `−MYC` position | "rank ~431 of 512" | **Position 338**, zero-based negative rank 168 |
| Table M.4 | "could not be read" | True of the **preprint's HTML**; **TR Table M.4 was read in Phase 6D.2A** (k = 3, S = 12,142, Wilcoxon ≥ 3.7). Only **Table A.2's regime assignment** is unreadable |
| MYC exclusion | argued the filter's purpose "points the other way" | **Withdrawn.** Exclusion supports no reading of MYC's biology, in either direction |
| Phase 4 | "arguably strengthened" | **Withdrawn.** No causal re-attribution of the Phase 4 agreement is supported |
| Selection bias | asserted as a second reason for magnitude caution | **Restated as a possibility** |
| The protocol | contained a reference-selection policy | **Removed entirely**, by dated pre-execution amendment. Operational definitions added for P1, P2 and P3; the 45 seed pairs are stated to be **dependent** |
| Compute | "45–50 minutes"; GPUs "10–40×"; a TPU of "no research value" | **Length-dependent scenarios** from an explicit formula — ≈ 25–28 min / 43–48 min / 80–88 min / 4.9–5.5 h — stated as **projections, not bounds**; **no speedup claimed**; TPU: no contribution to *these endpoints* identified |

Two things came out of the corrections that the first draft had missed. The decoder's own
`is_up` BatchNorm running statistics — **mean 0.6205, sd 0.4853**, committed here since v0.1.3 —
are **numerical corroboration from the released weights for the 1/0 encoding**: a binary 0/1
feature at that mean implies sd 0.48526 and a signed ±1 feature implies 0.78421, and the stored
value matches the former. It is corroboration, **not proof**, and it says nothing about rank
indexing. The project had never recognised it as evidence at all. And `scripts/phase3_generate.py` **cannot sample or seed**, so the proposed
sampled conditions are blocked on tooling, not only on authorization.

## Review corrections, 2026-12-24

A second review of `bba1b7d7` accepted the principal corrections and closed the remaining
scientific and protocol gaps. Each figure below was verified independently before the wording
changed.

| | Was | Is |
|---|---|---|
| Phase 4 / partition membership | the clarification "removes one candidate objection" | **Retained, and narrowed.** It resolves one previously outstanding **partition-membership** question — exclusion from the K562 training partition **and** the held-out perturbation split, during effect-size filtering. Exposure through other training sources **remains unresolved**; the dataset-family overlap and the Phase 4 measurements are unchanged; **still a training-family consistency check** |
| Pretraining | MYC "appears in cell sentences throughout pretraining" | **Qualified.** No source examined states that. Only its absence is unestablished |
| "Not fitted on the condition's measured response" | stated flatly | **Qualified** to the two partitions of the one screen the clarification names |
| BatchNorm evidence | the mean 0.6205 alone, and "matches to four decimals" | **The variance is the discriminating test.** Binary 0/1 at `μ` has variance `μ(1 − μ)` → sd **0.48526**; signed ±1 has `1 − μ²` → sd **0.78421**; the decoder stores **0.4853**. Corroboration, **not proof** — assumptions recorded; rank indexing untouched. And 0.6205 vs 0.6206 are **close but distinct** |
| Positional agreement | "13 of 25 positional signs" differ; "12 of 25 positional signs" agree | **22/25** gene membership; **12/25** identical signed tokens at corresponding positions; **25/25** signs when gene identity is ignored — the last an artefact of strict alternation, carrying no information. Example: position 6, `−RRP1B` vs `−TSR1` |
| Endpoint edge cases | partially specified | **Closed.** Undefined P1/P2/P3 outcomes named rather than imputed; P2's denominator is the **pair's** `k = min(8, lenₐ, len_b)`; leave-one-seed-out has a stated failure mode; P3 is **stratified by termination** with naturally terminated generations as the primary population; unmappable symbols keep their rank and length features; the quartile formula retained with its description corrected and sizes worked for `n = 8, 9, 10, 11`; greedy controls and sampled generations never pooled |
| Gap audit | "raw token ids written before parsing: **Present**" | **The reverse.** Parsing precedes the final write; four harness requirements added (persist-before-parse, output-directory refusal, unique run ids, immutable raw artifacts), and prompt-**input** checks distinguished from expected-hash enforcement |
| Compute | "bounded at ≈ 6 hours"; "≈ 83–92 min" doubled | **An explicit formula** and four **projections, not bounds**: 25–28 min / 43–48 min / **80–88 min** / **4.9–5.5 h**. Loading and analysis separated |

**Unchanged by this round:** the exploratory design, the seeds, the three conditions, the
prohibition on reference selection, the frozen Phase 6D.1 protocol, the Phase 4 results and
classification, and the recommendation to use the existing M4 Pro first.

## Historical record

Prior findings are preserved as written. Where a statement about *what is currently known* has
been overtaken, this phase adds a dated note pointing forward rather than rewriting the
statement — including in `docs/phase6d2a/`, whose conclusion that the encoding was "not
stated" and the membership "unknown" was **accurate on its date and remains the correct record
of what the public sources said.**
