# Proposed Phase 6D.3 controlled generation experiment

**Status: a proposal. No experiment is authorized by this phase, and none was run.** Nothing
below may be executed without a separate written authorization. This document is the design;
executing it is a different decision.

## Purpose and what it is not

**Purpose.** Measure how CellGemma's generation for this one fixed prompt behaves when run to
completion, across decoding settings and seeds, so that the reliability of a generated
prediction can be stated from evidence rather than from one run.

**It is not** a biological evaluation, a validation of the decoder, or a step toward
activating a prediction. It answers computational questions only.

## The four stages, kept separate

Each requires its own authorization. **Passing one does not authorize the next**, and the
stage boundaries are the point of this design.

| Stage | What it is | Authorized by this phase? |
|---|---|---|
| **1. Research-only generation** | Running CellGemma to completion for the fixed prompt, under recorded settings, writing raw artifacts to `benchmarks/` | **No.** Needs separate authorization |
| **2. Computational evaluation** | Analysing those artifacts: termination, counts, cross-seed agreement, decoder sign behaviour | **No.** Follows stage 1 |
| **3. Biological validation** | Comparing any prediction with independently measured expression | **No.** Governed by the frozen Phase 6D.1 protocol, and still blocked — no qualifying dataset |
| **4. Production activation** | Making any generated prediction the application's reference | **No.** Governed by Phase 6B's standing requirement |

**No computational consistency result automatically authorizes production activation.** Stage
2 can show that generations agree with each other; agreement between runs of one model is not
evidence that any of them is right. Stage 4 additionally requires that the token semantics be
independently established, which stage 2 cannot do.

## Endpoints, defined before execution

**Primary endpoints** — fixed now, and the only ones that may be reported as the experiment's
result:

| # | Primary endpoint | Why it is primary |
|---|---|---|
| **P1** | **Natural termination rate**: the proportion of runs ending on `eos`/end-of-turn rather than on the token budget, per decoding condition | Whether a completed generation is reliably obtainable is the precondition for everything else. CLAR C makes it the decoder's precondition too |
| **P2** | **Cross-seed top-k agreement at k = 8 per direction**, under sampling at T = 0.7 | k = 8 per direction is exactly what this application's retrieval uses. If the top 8 are unstable across seeds, the retrieval demonstration rests on one draw |
| **P3** | **Decoder residual sign agreement within each completed generation, by rank quartile** | The one measurement that would speak to the unexplained deep-rank collapse (0/64 in each bottom quarter) |

**Secondary endpoints** — reported, never used to decide anything:

valid signed-entry count; unique-gene count and repetition rate; positive and negative list
lengths; cross-seed agreement at other depths (k = 25, 50, 128, 256, full); signed-token
agreement (gene **and** sign) across seeds; within-generation prefix-versus-completed decoder
comparison at several truncation points; runtime, peak memory and cost per run; malformed and
incomplete generation counts; the frequency and position of dangling signs before EOS.

## Conditions

| Condition | Decoding | Runs | Seeds | Rationale |
|---|---|---|---|---|
| **G** | Greedy, `do_sample=False` | **1** | n/a — greedy is deterministic for a fixed prompt, checkpoint and environment | **A completed greedy baseline, as required.** One run suffices *for determinism within an environment*; this project has already observed that it does **not** hold across devices (T4 vs M4 Pro), so G is run in the same environment as S |
| **S** | Sampling, `do_sample=True`, `temperature=0.7` | **10** | **explicit, pre-registered: 0, 1, 2, 3, 4, 5, 6, 7, 8, 9** | The published evaluation setting (PP §M.1.2) and the released default (MC) |
| **G′** | Greedy, repeated once | 1 | n/a | A within-environment determinism check, as `long_repeat_mps` already is for the existing artifact |

**Why ten sampled runs.** The experiment's primary inferential question (P2) is a proportion
of agreement across seeds. Ten seeds give 45 distinct pairs, which is enough to report a
cross-seed agreement distribution with a usable interval while keeping measured cost under
an hour (see [compute-feasibility.md](compute-feasibility.md)). It is **not** powered to detect
a small difference between decoding settings, and no such comparison is a primary endpoint.
The number is justified by cost and by the endpoint's form, and is fixed in advance.

## Controls

* **Same checkpoint.** `google/cellgemma-e4b` at revision
  `6212145e0131d3744171739ea5232afc6aaa7c76`, the revision every existing Phase 3 artifact
  pins. Recorded per run.
* **Same environment.** All runs for a given comparison on one device, one OS, one torch
  build, one transformers build, one dtype. **Cross-device comparison is not part of this
  experiment** — the existing T4-versus-M4 Pro divergence shows it confounds hardware,
  kernels and precision, and separating those is a different experiment.
* **Fixed prompt.** The committed prompt, sha256
  `f8285f27be81ce75379e6b1747b8e861861ff15feb24eabfee9ffd30da47c512`, 14,374 characters,
  4,484 prompt tokens. Its hash is asserted per run; a mismatch aborts the run.
* **Fixed biological context and input tensors.** Dataset `k562`, cell index 0, cell id
  `GGGACCTGTCATGGCC-1`, perturbation type `CRISPRi knockdown`, the same top-1,000 expressed
  gene list and the same PPI conditioning, byte-identical to the existing artifacts.
* **Fixed decoder.** The same `k562` decoder weights, the same 18,238-symbol gene order, the
  same committed `k562_baseline.npy` (sha256 `09eb4776…`). The decoder is **not** retrained,
  modified or re-fitted.

## Generation parameters, all explicitly recorded

| Parameter | Value | Note |
|---|---|---|
| `max_new_tokens` | **8,192** | The released default (MC). **Subject to a verified context-window check before execution:** prompt 4,484 + 8,192 = 12,676, which is within the 16,384-token window PP §M.1.2 documents for training. That figure is a *training* context window; the serving window must be read from the released config before any run, and the budget reduced if it is smaller |
| `do_sample` | per condition | |
| `temperature` | 0.7 under S; unset/`None` under G | |
| `top_p`, `top_k`, `typical_p` | **library defaults, recorded as resolved values** | Not tuned. Whatever the released example leaves unset is left unset, and the effective value is read back from the generation config and written to the run record |
| `repetition_penalty`, `no_repeat_ngram_size` | **unset** | Suppressing repeats would destroy a secondary endpoint. CLAR F's repetition observation is something to measure, not to patch |
| `eos_token_id` | `[eos_token_id, eot_id]`, as MC does | |
| `pad_token_id` | tokenizer's pad token | |
| Seed | per table; set for torch, numpy and python `random`, and recorded | |
| dtype | bfloat16 | As the existing artifacts |
| Quantization | none | |
| Attention implementation | recorded as resolved | |

## Versioning

Recorded per run, in the run record: model id and revision; decoder file and its sha256;
tokenizer and its revision; python version; torch version; transformers version; accelerate
and numpy versions; OS and build; device name; dtype; and the sha256 of every input and
output file. This matches the schema the existing `benchmarks/phase3/*/run.json` already uses
(`perturbevidence.phase3-run/1`), so the new records are comparable with the old ones.

## Recording rules

* **Termination.** Every run records `reason` (`eos`, `end_of_turn`, `token_budget`),
  `last_token_id`, `last_token`, `hit_budget`, and `generated_tokens`. The existing records
  already carry exactly these fields, and the existing pair (`token_budget` at a budget of 50,
  `eos` at a budget of 8,192) is why this is non-negotiable: **a generation budget is not
  proof of the termination reason.**
* **Raw token sequences.** The full `token_ids` array is written for every run, before any
  parsing, as the existing runs do.
* **Repeated occurrences.** Every occurrence of every gene is recorded with its position,
  within-direction rank and occurrence index. **No silent deduplication.**
* **Incomplete and malformed generations.** A run that ends on `token_budget`, emits a
  malformed token, or produces a dangling sign is **kept, recorded and reported in P1**, under
  its own category. It is not re-run in its place and not removed.
* **No failed run is removed.** The run manifest lists every attempt, including crashes and
  out-of-memory failures, with its reason. The analysis reads the manifest, not a directory
  listing.

## Measurements

1. **Natural termination rate** per condition — **P1**.
2. **Valid signed-entry count** per run.
3. **Unique-gene count and repetition rate** per run; per-gene occurrence counts.
4. **Positive and negative list lengths** (`N_up`, `N_down`) per run — the decoder features
   whose out-of-distribution values are the leading explanation for the prefix inversion.
5. **Cross-seed agreement** under S: gene-set overlap and signed-token agreement, over seed
   pairs.
6. **Top-k overlap at predefined depths**: k = 8 per direction (**P2**), then 25, 50, 128,
   256 and full. Depths fixed now.
7. **Signed-token agreement**: agreement requires gene **and** sign, reported separately from
   gene-set overlap.
8. **Decoder residual sign agreement by rank depth**: per generation, overall and by quartile
   of each direction list (**P3**), using the committed decoder and baseline, unchanged.
9. **Within-generation prefix-versus-completed comparison**: for each completed generation,
   decode its first 25, 50, 128, 256 and 512 entries **alone**, and the same entries **in
   place**, holding genes and within-direction ranks fixed so that only `N_up`/`N_down`
   differ — the controlled comparison this project has already run once at depth 25.
10. **Runtime, peak memory and cost** per run.

## Uncertainty

* **The unit of replication is the generation, and the randomness is the seed.** Intervals are
  computed over runs or over seed pairs, never over genes.
* **Genes within a generation are not independent experimental replicates.** They come from
  one autoregressive sequence in which each token conditions the next, they are rank-ordered,
  and the decoder's `N_up`/`N_down` features are shared by every gene in the generation. An
  interval computed over 512 genes as if they were 512 draws would be wrong by a large factor,
  and this project's existing counts (273/512, 0/64) are **descriptive statistics of single
  generations**, not estimates with sampling error.
* Greedy conditions have **no** sampling uncertainty within an environment; G′ tests that
  assumption rather than estimating a variance.
* P2's cross-seed agreement is reported as a distribution over the 45 seed pairs, with the
  pair structure stated, not as a single number.

## Reference-selection policy, fixed before any outcome is seen

Written now, and binding, precisely so that no run is chosen after its results are known.

1. **The default outcome is to select nothing.** The experiment may conclude that no run is
   suitable as a reference, and that is a valid and expected result.
2. **Pre-registered eligibility gate.** A run is eligible only if **all** hold: it terminated
   naturally (`eos`/end-of-turn, `hit_budget: false`); it is at the pinned revision with the
   verified prompt hash; it produced no malformed token; and its `N_up`/`N_down` lie within
   the range CLAR D describes for the decoder's training data.
3. **If more than one run is eligible, the reference is the run with the lowest pre-registered
   seed** (greedy G if the condition chosen is greedy). **Not the best-agreeing run, not the
   most plausible-looking gene list, not the one whose literature retrieval reads best.**
4. **Refusal conditions, any one of which blocks selection:** P1 below a pre-registered
   threshold of 0.8 natural termination under the chosen condition; P2's cross-seed top-8
   agreement so low that the retrieval demonstration would depend on the draw; or P3 showing
   deep-rank sign collapse as severe as the existing artifact's, since the cause would remain
   unexplained.
5. **Selection is not activation.** Even a selected run goes no further than
   `benchmarks/`. Stage 4 requires separate authorization and still requires that Phase 6B's
   token-semantics condition be satisfied independently.
6. The selection decision, the eligible set and the applied rule are written down **before**
   any endpoint is reported, in the same commit as the raw artifacts.

## What this experiment cannot settle

* Whether any prediction is **biologically correct**. No measurement here touches measured
  expression.
* Whether the **decoded magnitudes** are accurate. P3 measures sign agreement between a token
  and its own decoded residual — an internal consistency check, not accuracy.
* **Why** signs collapse at deep ranks. The experiment measures the collapse across runs; it
  does not identify its cause, and nothing read in this phase does either.
* Whether MYC/K562 behaves as the model's training family suggests. That is barred by the
  training-family overlap, which no amount of generation changes.
