# Proposed Phase 6D.3 controlled generation experiment

**Status: a proposal, and exploratory. No experiment is authorized by this phase, and none was
run.** Nothing below may be executed without a separate written authorization. This document is
the design; executing it is a different decision.

> ## Dated pre-execution amendment, 2026-12-23
>
> Following independent review, this protocol is amended **before any execution**:
>
> 1. **Reference selection is removed entirely.** The earlier draft contained a
>    reference-selection policy with an eligibility gate and a lowest-seed rule. It is deleted,
>    not weakened. **The output of this protocol is a characterization of generation behaviour.
>    No run may be selected, promoted, designated or activated through it.** Any future
>    reference is a separate decision under Phase 6B's standing requirement, reached outside
>    this protocol.
> 2. **The design is exploratory.** Ten sampled seeds characterise behaviour; they do not test a
>    hypothesis, and the endpoints below carry no decision thresholds.
> 3. **Operational definitions are specified for every primary endpoint**, below, before
>    execution rather than after.
> 4. **The 45 pairwise seed comparisons are dependent**, and no interval may treat them as 45
>    independent observations. See *Uncertainty*.
> 5. **An implementation-gap audit** of the existing generation script is added. The gaps are
>    documented, not implemented.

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

**Primary endpoints** — fixed now, with operational definitions, and the only ones reportable as
this experiment's result. **None carries a decision threshold**: this is a characterization.

### P1 — Natural termination rate

**Definition.** The proportion of *completed attempts* whose termination reason is a
model-emitted stop token rather than budget exhaustion.

Operational rules, all fixed in advance:

| Case | Rule |
|---|---|
| **Natural termination** | The final generated token id is in `eos_token_id` — that is, the tokenizer's `eos_token_id` or the end-of-turn id. Recorded as `eos` or `end_of_turn` by which one it was, and **both count as natural** |
| **Budget exhaustion** | The final token is not a stop token **and** `generated_tokens >= max_new_tokens`. Recorded as `token_budget` |
| **Overlapping EOS and budget** | A stop token emitted at exactly the budget. **The stop token wins**: `reason` is `eos`/`end_of_turn` and the run counts as naturally terminated, while `hit_budget: true` is recorded alongside so the coincidence is visible. This is the precedence rule `scripts/phase3_generate.py:218-225` already implements, adopted unchanged |
| **Neither** | Generation stopped short of the budget without a stop token — recorded as `stopped_early_without_eos`. **Counts as neither natural nor budget**, and is reported in its own category |
| **Malformed output** | A generated token that is not a recognised sign-plus-gene pair, or a sign token with no gene following, or a gene token with no preceding sign. Each is listed individually in `malformed_tokens`. **Malformation does not change the termination classification** — the two are recorded independently |
| **Dangling sign** | A trailing sign token with no gene before the stop token. **Counted and reported, never silently dropped.** It is excluded from the signed-entry count and does not affect the termination classification. (The released parser drops it; this protocol records it) |
| **Failed attempt** | A run that crashed, ran out of memory, was interrupted, or wrote no token-id file. **Recorded in the run manifest with its reason, and excluded from the P1 denominator** |
| **Denominator** | **Completed attempts only** — attempts that ran to a termination of any kind. Reported per condition, as `natural / completed`, with `failed` and `total attempted` stated beside it so the exclusion is auditable |

P1 is reported separately for condition G (one run) and condition S (ten runs). **A single
greedy run yields a proportion of 0 or 1 and no uncertainty; it is reported as the observation
it is, not as a rate.**

### P2 — Cross-seed top-eight overlap per direction, under sampling

**Definition.** For a pair of sampled runs, the size of the intersection of their top-eight
gene sets within a direction, divided by eight, computed separately for the `+` and `−`
directions.

Operational rules:

| Question | Rule |
|---|---|
| **The top eight** | The first eight entries of a direction list **in generation order** — equivalently, zero-based within-direction ranks 0–7. Direction is the entry's sign |
| **Repeated symbols** | The set is over **distinct gene symbols**. If a gene occurs twice within a direction's first eight entries, its **first occurrence** defines membership and the set has fewer than eight members. **The denominator stays eight**, and the deficit is recorded, so repetition lowers measured overlap rather than being hidden |
| **Short direction lists** | If a run's direction list has fewer than eight entries, overlap for that direction is computed over `min(8, len)` and **reported separately**, never pooled with full-length comparisons. The actual length is recorded |
| **Missing direction list** | A run with no entries in a direction yields an **undefined** value for that direction, not zero |
| **Undefined outcomes** | Undefined values are **counted and reported as undefined**, never imputed, never replaced by zero, and never dropped without a count |
| **Aggregation across seed pairs** | All 45 unordered pairs of the ten sampled runs are computed. The summary is the **median and the full range**, per direction, with the number of defined pairs stated. A mean is reported only beside the median, never alone |
| **Minimum qualifying runs** | **At least six** of the ten sampled runs must be completed attempts with at least eight entries in both directions, or P2 is reported as **not evaluable** rather than computed on a reduced set. The qualifying count is always stated |
| **Seed-level uncertainty** | Reported by **leave-one-seed-out sensitivity**: the summary is recomputed ten times, each omitting one seed, and the spread of those ten values is reported. This respects the pair structure; a confidence interval over pairs does not |

**The 45 pairwise comparisons are not independent.** Each run appears in nine of them, so the
45 values share runs and are correlated by construction. **No interval may be constructed that
treats them as 45 independent observations**, and none is. There are ten independent
generations; the pairs are a derived summary of those ten. Leave-one-seed-out sensitivity is
used for exactly this reason.

### P3 — Decoder residual sign agreement by rank depth

**Definition.** Within one generation, the proportion of entries whose decoded residual has the
same sign as its token, computed within each quartile of each direction list.

Operational rules:

| Question | Rule |
|---|---|
| **Quartile boundaries** | Computed **per direction**, from that direction's own list length `n`. Entry at zero-based rank `r` falls in quartile `min(3, floor(4r / n))`. Boundaries are therefore direction-specific and the last quartile absorbs any remainder, so every entry falls in exactly one. For `n = 256` this gives 64 entries per quartile; for an `n` not divisible by four the quartiles differ in size, and **each quartile's own denominator is reported** |
| **Rounding** | `floor`, as above. No other rounding is applied, and quartile sizes are reported rather than assumed equal |
| **Repeated symbols** | **Every occurrence is decoded as its own row, at its own within-direction rank**, as the released example does — so a repeated gene contributes to two quartiles if its occurrences fall in two. Occurrences are not merged. The count of repeated occurrences per quartile is reported |
| **Zero residuals** | A residual that is exactly zero **does not agree** with any token sign. Counted as disagreement and **also counted separately**, so a quartile dominated by zeros is visible. (This is the rule `scripts/investigate_decoder.py` already applies: "A residual that is zero or not finite never counts as agreeing with a token") |
| **Non-finite residuals** | Likewise never agree, and are counted separately |
| **Missing decoder mapping** | A generated gene symbol absent from the decoder's 18,238-symbol gene order **cannot be decoded**. Such entries are **excluded from the numerator and the denominator**, listed by symbol, and their count reported per quartile. They are not counted as disagreement |
| **Malformed generations** | Entries from malformed tokens are excluded and counted; the generation is still analysed for its well-formed entries, and the exclusion count is reported |
| **Insufficient list length** | If a direction list has fewer than eight entries, quartiles are not computed for it — a quartile of fewer than two entries is not interpretable — and the direction is reported as **not evaluable at quartile resolution**, with its per-entry results given instead |
| **Per-generation aggregation** | P3 is computed **within each generation separately**. Across generations, the summary is the **median and range of the per-generation quartile proportions**, with `n` generations stated |
| **Uncertainty** | Over **generations**, never over entries. See *Uncertainty* below |

**Secondary endpoints** — reported, never used to decide anything:

valid signed-entry count; unique-gene count and repetition rate; positive and negative list
lengths; cross-seed overlap at other depths (25, 50, 128, 256, full); signed-token agreement
(gene **and** sign) across seeds; within-generation prefix-versus-completed decoder comparisons
at several truncation points; runtime, peak memory and cost per run; malformed, incomplete and
failed counts; the frequency and position of dangling signs.

## Conditions

| Condition | Decoding | Runs | Seeds | Rationale |
|---|---|---|---|---|
| **G** | Greedy, `do_sample=False` | **1** | n/a — greedy is deterministic for a fixed prompt, checkpoint and environment | **A completed greedy baseline, as required.** One run suffices *for determinism within an environment*; this project has already observed that it does **not** hold across devices (T4 vs M4 Pro), so G is run in the same environment as S |
| **S** | Sampling, `do_sample=True`, `temperature=0.7` | **10** | **explicit, pre-registered: 0, 1, 2, 3, 4, 5, 6, 7, 8, 9** | The published evaluation setting (PP §M.1.2) and the released default (MC) |
| **G′** | Greedy, repeated once | 1 | n/a | A within-environment determinism check, as `long_repeat_mps` already is for the existing artifact |

**Why ten sampled runs.** Ten is chosen to characterise cross-seed behaviour at a measured
cost of well under an hour (see [compute-feasibility.md](compute-feasibility.md)), and is fixed
in advance. **It is not a power calculation.** This design is exploratory: it is not powered to
detect a difference between decoding settings, no such comparison is an endpoint, and ten
generations support a description of spread rather than an inference about a population. Ten
runs give 45 pairs, but **only ten independent observations** — see *Uncertainty*.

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

* **The unit of replication is the generation, and the randomness is the seed.** There are
  **ten** independent sampled generations. Every summary of spread is computed over those ten,
  or by leave-one-seed-out sensitivity, never over derived quantities.
* **The 45 pairwise comparisons are dependent.** Each of the ten runs appears in nine pairs, so
  the 45 values are correlated by construction and are a derived summary, not 45 observations.
  **No interval is constructed over them**, and reporting a standard error or a confidence
  interval across the 45 pairs is explicitly forbidden by this protocol. P2's uncertainty is
  reported as the median, the full range, the number of defined pairs, and the leave-one-seed-out
  spread.
* **Genes within a generation are not independent experimental replicates.** They come from one
  autoregressive sequence in which each token conditions the next, they are rank-ordered, and
  the decoder's `n_up`/`n_down` features are shared by every entry in the generation. **No
  interval is computed over genes**, and this project's existing counts (273/512, 0/64) are
  **descriptive statistics of single generations**, not estimates with sampling error.
* **Quartile proportions within one generation are not independent either** — they partition one
  sequence. P3 reports them per generation and summarises across generations, not across
  quartiles.
* Greedy conditions have **no** sampling uncertainty within an environment; G′ tests that
  assumption rather than estimating a variance. A proportion from a single run (P1 under G) is
  reported as an observation, with no interval.

## Reference selection — removed from this protocol

**Removed by the dated pre-execution amendment of 2026-12-23, before any execution.**

The earlier draft of this protocol contained a reference-selection policy: an eligibility gate,
a lowest-seed tie-break, refusal thresholds, and a statement that selection was not activation.
**That policy is deleted in full.** The reason is that a protocol which both characterises
generation behaviour and nominates a reference puts the two at cross purposes: every endpoint
acquires a second reading as a selection criterion, and a pre-registered gate is no safeguard
against that.

**The output of this protocol is a characterization of generation behaviour, and nothing else.**

* **No run produced under this protocol may be selected, promoted, designated as a candidate,
  or activated through it.** Every generation is a research artifact in `benchmarks/`.
* Whether any prediction should ever become a reference is a **separate decision**, reached
  outside this protocol, governed by Phase 6B's standing requirement that token semantics be
  independently established first. **No computational consistency result satisfies that
  requirement**, so no result here can authorize activation even in principle.
* Nothing in the endpoints is to be read as an eligibility criterion. P1, P2 and P3 carry **no
  thresholds**.

## Implementation-gap audit of the existing generation script

`scripts/phase3_generate.py` produced every Phase 3 artifact. Audited this phase against what
the protocol above would require. **Gaps are documented; nothing is implemented, and no script
is modified.**

### What it already provides

| Requirement | Status in the script |
|---|---|
| Pinned revision and prompt verification | **Present** — assets pinned to `CELLGEMMA_REVISION`; the prompt is rebuilt and verified against the committed reference arrays before the model loads |
| Raw token ids written before parsing | **Present** — `token_ids.json`, plus `partial_token_ids.json` checkpointed during generation, so an interrupted run still leaves a record |
| Termination reason with precedence | **Present** — `end_of_turn` / `eos` / `token_budget` / `stopped_early_without_eos`, with stop tokens taking precedence over the budget and `hit_budget` recorded independently. **This is exactly P1's rule** |
| Malformed-token recording | **Present** — `parsed.malformed_tokens`, listed individually |
| Versions, device, dtype, offload, quantization | **Present** in `environment` and `configuration` |
| Timing and memory | **Present** — `load_seconds`, `generation.seconds`, `tokens_per_second`, and memory before load, after load and after generation |
| Per-file checksums | **Present** — `files_sha256` |
| Non-destructive | **Present** — "Nothing here overwrites `benchmarks/gpu_reference`" |

### Gaps

| # | Gap | Evidence | What a future implementation would need |
|---|---|---|---|
| 1 | **Sampling is not reachable.** `do_sample=False` is hard-coded in the `generate` call | `scripts/phase3_generate.py:211`; the CLI offers `--name`, `--max-new-tokens`, `--device`, `--load-in-4bit`, `--out` and no decoding flags | `--do-sample` and `--temperature`, with both written into `requested` |
| 2 | **No seeding, anywhere.** No seed argument, and no `manual_seed` call in the script | the only `torch.manual_seed` in `scripts/` is in `scripts/tpu/smoke_test.py:28` | A `--seed` that seeds torch, numpy and `random`, is recorded in the run file, and is required whenever `--do-sample` is set |
| 3 | **Resolved generation parameters are not read back.** `top_p`, `top_k` and `typical_p` take library defaults that are never recorded | `requested` carries only `max_new_tokens` and a `decoding` string | Read the effective `GenerationConfig` after the call and record every resolved value |
| 4 | **Dangling signs are not counted as such.** The parser records `malformed_tokens`; a trailing sign with no gene is not a named category | `parsed` fields | A `dangling_sign` count and position, distinct from other malformations |
| 5 | **No multi-run manifest.** Each run writes its own directory; there is no record of attempts that failed, crashed or were interrupted | `benchmarks/phase3/` layout | A manifest listing every attempt with its outcome, which the analysis reads **instead of** a directory listing, so no failed run can vanish |
| 6 | **No serving-context-window check.** The script does not verify that prompt + budget fits the released config | — | Read the serving window from the released configuration and abort, or reduce the budget and record it, if `prompt_tokens + max_new_tokens` exceeds it |
| 7 | **No tokenizer revision recorded** separately from the model revision | `record` fields | Record the tokenizer revision alongside the model's |

Gaps 1 and 2 are blocking: **the proposed sampled conditions cannot be run, or recorded
reproducibly, with the script as it stands.** Gaps 3–7 affect the completeness of the record
rather than the ability to generate. **Closing any of them is implementation work and is not
authorized by this phase.**

## What this experiment cannot settle

* Whether any prediction is **biologically correct**. No measurement here touches measured
  expression.
* Whether the **decoded magnitudes** are accurate. P3 measures sign agreement between a token
  and its own decoded residual — an internal consistency check, not accuracy.
* **Why** signs collapse at deep ranks. The experiment measures the collapse across runs; it
  does not identify its cause, and nothing read in this phase does either.
* Whether MYC/K562 behaves as the model's training family suggests. That is barred by the
  training-family overlap, which no amount of generation changes.
* **Whether any run should become a reference.** Reference selection is not part of this
  protocol; see above.
