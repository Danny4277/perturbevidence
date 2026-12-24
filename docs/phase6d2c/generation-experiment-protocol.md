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
>
> ## Dated pre-execution amendment, 2026-12-24
>
> A second review closed the remaining edge cases, again **before any execution**. The design,
> seeds, conditions and the prohibition on reference selection are **unchanged**:
>
> 6. **Undefined outcomes are named rather than imputed.** P1 with zero completed attempts, a
>    P2 direction with no entries, and a P3 quartile emptied by exclusions are each **undefined**
>    and reported as undefined — never 0, never 1, never pooled with a neighbour.
> 7. **P2's depth is the pair's, not the run's.** The denominator is `k = min(8, len_a, len_b)`
>    and the compared prefixes are each run's first `k` entries. Only `k = 8` pairs enter the
>    primary summary.
> 8. **Leave-one-seed-out has a stated failure mode.** A replicate that drops below six
>    qualifying runs is reported as not evaluable, and a sensitivity analysis with fewer than six
>    evaluable replicates is withheld rather than given partially.
> 9. **P3 is stratified by termination**, with the **naturally terminated** generations as the
>    primary population and budget-exhausted generations reported separately, never pooled.
> 10. **Unmappable gene symbols keep their sequence rank and still count toward the length
>     features.** They are dropped from P3's arithmetic only, which differs from the existing
>     parser's filtered list; both counts are recorded.
> 11. **The quartile formula is retained and its description corrected.** The four blocks are
>     contiguous but neither equal nor monotone in size; worked sizes for `n = 8, 9, 10, 11` are
>     given with the rule.
> 12. **Greedy controls and sampled generations are reported separately**, and never pooled into
>     one summary.
> 13. **Four harness requirements are added to the gap audit** — persistence before parsing,
>     refusal on an existing output directory, unique run identifiers, and immutable raw
>     artifacts — and the prompt-**input** checks are distinguished from enforcement of an
>     expected prompt hash. **Nothing is implemented, and no Python file is changed.**
>
> ## Dated pre-execution consistency clarification, 2026-12-24
>
> Three contained corrections, again **before any execution**, confined to this document. They
> change no result, no endpoint and no design parameter:
>
> 14. **The recording rules no longer claim that existing runs persist complete token ids before
>     parsing.** They do not: `scripts/phase3_generate.py:311` parses before `:316` writes
>     `token_ids.json`. Persistence before parsing is stated as a **requirement of the proposed
>     future harness**, consistent with gap 9. Periodic 64-token checkpointing cannot guarantee
>     recovery of a complete generation, and an interruption before the first checkpoint leaves
>     **no token checkpoint at all**.
> 15. **The proposed `--overwrite` exception is removed.** A unique attempt identifier, a new
>     directory per attempt, refusal on collision, preservation of incomplete and failed
>     attempts, new identifiers for repeated experiments, and immutable checksummed raw
>     artifacts are required instead. **The harness must offer no way to overwrite or delete
>     prior experimental evidence.**
> 16. **P3's sequence-processing order is fixed explicitly**, in eight numbered steps with a
>     status table for every kind of thing a generation can contain, and **verified against the
>     committed M4 Pro run record** (512 valid signed entries, 256 up, 256 down, one separately
>     recorded empty symbol) by reading it, not by regenerating it.
>
> **Everything else is retained without modification**: the exploratory design; the greedy
> baseline and repeat; ten sampled seeds 0–9; temperature 0.7; the 8,192-token maximum subject
> to the existing context-window preflight; the P1, P2 and P3 primary endpoints; leave-one-seed-out
> sensitivity; the separation of termination strata; the prohibition on reference selection and
> activation; every scientific limitation; and every previously corrected numerical result.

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
| **Zero completed attempts** | **P1 is undefined**, and is reported as undefined with the attempted and failed counts. It is **not** reported as 0, and no summary is computed for that condition. Added 2026-12-24 |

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
| **Short direction lists — the pair denominator** | **Clarified 2026-12-24.** Overlap is a property of a *pair*, so the depth is the pair's: for runs `a` and `b` in direction `d`, let `k = min(8, len_a(d), len_b(d))`. The compared prefixes are the **first `k` entries of each run's own direction list in generation order** — ranks 0 … k−1 — and the denominator is **`k`, not 8**. `k` is recorded with every such value, and any pair with `k < 8` is **reported separately**, never pooled with full-depth pairs |
| **Which pairs qualify for the primary summary** | **Added 2026-12-24.** The primary P2 summary is computed **only over pairs where both runs have at least eight entries in that direction** (`k = 8`). Pairs with `k < 8`, and pairs with an undefined value, are excluded from it and reported in their own table with their `k`. The primary summary always states how many of the 45 pairs it covers |
| **Missing direction list** | A run with no entries in a direction yields an **undefined** value for that direction, not zero |
| **Undefined outcomes** | Undefined values are **counted and reported as undefined**, never imputed, never replaced by zero, and never dropped without a count |
| **Aggregation across seed pairs** | All 45 unordered pairs of the ten sampled runs are computed. The summary is the **median and the full range**, per direction, with the number of defined pairs stated. A mean is reported only beside the median, never alone |
| **Minimum qualifying runs** | **At least six** of the ten sampled runs must be completed attempts with at least eight entries in both directions, or P2 is reported as **not evaluable** rather than computed on a reduced set. The qualifying count is always stated |
| **Eligibility of failed and malformed attempts** | **Added 2026-12-24.** A **failed attempt** contributes no direction list and is in **no** pair; it is excluded from the 45 and from the qualifying count, and named in the manifest. A **completed attempt containing malformed tokens is still eligible**: malformed tokens are excluded entry-by-entry and counted, and the run qualifies if its surviving well-formed entries meet the eight-entry requirement in both directions. Malformation never disqualifies a whole run, and the surviving-entry counts are reported beside every value the run enters |
| **Seed-level uncertainty** | Reported by **leave-one-seed-out sensitivity**: the summary is recomputed ten times, each omitting one seed, and the spread of those ten values is reported. This respects the pair structure; a confidence interval over pairs does not |
| **Leave-one-seed-out below the minimum** | **Added 2026-12-24.** Each leave-one-out replicate is recomputed over the pairs among the nine retained runs. If a replicate leaves **fewer than six qualifying runs**, that replicate is reported as **not evaluable** and is **not** replaced, imputed or dropped silently; the sensitivity result then states how many of the ten replicates were evaluable. If **fewer than six replicates** are evaluable, the sensitivity analysis as a whole is reported as not evaluable, and the primary summary is reported **without** a sensitivity range rather than with a partial one |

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
| **Quartile boundaries** | Computed **per direction**, from that direction's own list length `n`. Entry at zero-based rank `r` falls in quartile `min(3, floor(4r / n))`. Boundaries are therefore direction-specific, every entry falls in exactly one, and **each quartile's own denominator is reported**. **Description corrected 2026-12-24** — see the worked sizes below. The formula is retained unchanged |
| **Rounding** | `floor`, as above. No other rounding is applied, and quartile sizes are reported rather than assumed equal |
| **Repeated symbols** | **Every occurrence is decoded as its own row, at its own within-direction rank**, as the released example does — so a repeated gene contributes to two quartiles if its occurrences fall in two. Occurrences are not merged. The count of repeated occurrences per quartile is reported |
| **Zero residuals** | A residual that is exactly zero **does not agree** with any token sign. Counted as disagreement and **also counted separately**, so a quartile dominated by zeros is visible. (This is the rule `scripts/investigate_decoder.py` already applies: "A residual that is zero or not finite never counts as agreeing with a token") |
| **Non-finite residuals** | Likewise never agree, and are counted separately |
| **Missing decoder mapping** | A generated gene symbol absent from the decoder's 18,238-symbol gene order **cannot be decoded**. Such entries are **excluded from the numerator and the denominator**, listed by symbol, and their count reported per quartile. They are not counted as disagreement |
| **Do unmappable entries keep their rank and the length features?** | **Yes — specified 2026-12-24.** An unmappable entry is dropped only from P3's *arithmetic*, never from the *sequence*. It **keeps its position in the generation order**, so the entries after it keep the within-direction ranks they were generated with, and it **still counts toward `n_up` and `n_down`**, which are properties of what the model emitted. Only the decoded-residual comparison is skipped. **This differs from the existing parser**, whose `valid_signed_genes` set is built from mappable symbols alone, so a rank recomputed from that set would shift every later entry and change the length features the decoder is fed. P3 therefore ranks from the raw generation order, not from the parser's filtered list, and the protocol requires both numbers to be recorded so the difference is visible |
| **Malformed generations** | Entries from malformed tokens are excluded and counted; the generation is still analysed for its well-formed entries, and the exclusion count is reported |
| **Insufficient list length** | If a direction list has fewer than eight entries, quartiles are not computed for it — a quartile of fewer than two entries is not interpretable — and the direction is reported as **not evaluable at quartile resolution**, with its per-entry results given instead |
| **Undefined quartiles after exclusions** | **Added 2026-12-24.** **Malformed entries and dangling signs are excluded before directional ranks and quartiles are constructed. Unmappable but otherwise well-formed signed entries retain their original ranks and list-length contributions and are excluded from scoring after quartile assignment.** That later exclusion is what can leave a quartile with an empty denominator. A quartile with **zero remaining entries** yields an **undefined** proportion, reported as undefined with its exclusion count — **never 0, never 1, never imputed, and never pooled with a neighbouring quartile**. A quartile with one or two remaining entries is reported with its denominator and **flagged as low-denominator** rather than silently summarized |
| **Eligibility of failed and malformed attempts** | **Added 2026-12-24.** A **failed attempt** yields no P3 value and is excluded with its reason named in the manifest. A **completed attempt containing malformed tokens remains eligible**: malformed entries are excluded individually and counted, and the generation is analysed on its surviving entries, subject to the insufficient-length and undefined-quartile rules above |
| **Per-generation aggregation** | P3 is computed **within each generation separately**. Across generations, the summary is the **median and range of the per-generation quartile proportions**, with `n` generations stated |
| **Termination-stratified summaries** | **Added 2026-12-24.** Because list length drives the quartile boundaries, and a budget-exhausted generation is truncated by construction, P3 is summarized **separately for naturally terminated and for budget-exhausted generations**, each with its own `n`. **The primary population is the naturally terminated generations.** Budget-exhausted generations are reported as a **secondary, clearly labelled** stratum and are **never pooled** into the primary summary. A `stopped_early_without_eos` generation is reported in its own third stratum. If the primary stratum is empty, P3's primary summary is **undefined** and reported as such |
| **Uncertainty** | Over **generations**, never over entries. See *Uncertainty* below |

#### P3's sequence-processing order, fixed

**Added 2026-12-24.** The rules above specify each case but left their **order** implicit, and
order changes the answer: whether a dangling sign is removed before or after ranks are assigned
determines every later entry's rank, and whether an unmappable symbol is removed before or after
the directional lists are built determines `n_up` and `n_down`. The order is therefore fixed
here, before execution:

1. **Preserve the complete raw token sequence and its positions.** Nothing is removed from the
   raw record at any stage; every step below produces annotations on it, not a replacement for
   it. (This is what the persistence requirement in *Recording rules* exists to guarantee.)
2. **Identify the well-formed signed gene entries** — a sign token immediately followed by a
   gene symbol — keeping each one's position in the raw sequence.
3. **Record separately, and do not discard:** malformed tokens, dangling signs, empty symbols
   and stop tokens. Each is counted and listed with its position; none is silently dropped.
4. **Exclude malformed entries and dangling signs before constructing the directional lists.**
   Ranks and the `n_up` / `n_down` list-length features are built from the well-formed signed
   entries only, so a trailing sign cannot inflate a list length or shift a rank.
5. **Preserve every well-formed signed gene occurrence**, including **repetitions** and
   **symbols absent from the decoder mapping**. Repeated occurrences are not merged, and an
   unmappable symbol is still a thing the model emitted.
6. **Assign within-direction ranks and quartiles** from exactly that set of well-formed signed
   entries, by the formula below.
7. **Exclude unmappable genes from P3 *scoring only*.** They keep the directional ranks assigned
   at step 6 and keep contributing to `n_up` and `n_down`; only the residual-sign comparison is
   skipped, and the exclusion is counted per quartile.
8. **Apply the existing rules** for zero and non-finite residuals, undefined quartiles after
   exclusions, and low-denominator quartiles.

**Status of each thing a generation can contain:**

| Kind | Counted in `n_up` / `n_down` | Gets a within-direction rank | Scored in P3 | Recorded separately |
|---|---|---|---|---|
| **Valid, mapped entry** | yes | yes | **yes** | — |
| **Valid, unmapped entry** (symbol absent from the decoder's gene order) | **yes** | **yes** | **no** | yes, listed by symbol and counted per quartile |
| **Repeated occurrence** of a valid entry | yes, each occurrence | yes, each at its own rank | yes, each independently | yes, occurrence index and positions |
| **Malformed token** | no | no | no | yes, listed individually with position |
| **Dangling sign** (trailing sign with no gene) | **no** | no | no | yes, counted and positioned |
| **Empty symbol** (a sign paired with no resolvable symbol) | **no** | no | no | yes, counted |
| **Stop token** (`<eos>`, end-of-turn) | no | no | no | yes, as the termination record |

**Verified against the committed M4 Pro run record.** `benchmarks/phase3/long8192_mps/run.json`
records, for the completed generation: `valid_signed_genes` **512**, `n_up` **256**, `n_down`
**256**, `empty_symbols` **1**, `malformed_tokens` **[]**, `out_of_vocabulary_genes` **[]**,
`duplicate_genes` five (`+GYPB`, `−NOLC1`, `−NOP16`, `−POLR3G`, `−WDR43`),
`strictly_alternating_signs` **true**, and `termination.reason` **`eos`** with
`hit_budget: false`. The order above **reproduces exactly that partition**: the trailing sign
before `<eos>` is excluded at step 4 and survives as the separately recorded empty symbol rather
than becoming a 513th entry or a 257th positive one; the five repeated genes are preserved at
step 5 as distinct occurrences, which is why 512 entries name 507 distinct symbols; and no
symbol needed step 7, since `out_of_vocabulary_genes` is empty. **This record was read, not
regenerated** — no generation, decoding or retrieval was run, and step 7's unmapped branch is
therefore **specified but unexercised** by any existing artifact.

#### The quartile formula, described correctly

**Correction, 2026-12-24.** The formula `min(3, floor(4r / n))` is **retained**, but an earlier
description of it as dividing a direction list into quarters was wrong in two ways: the four
blocks are **not equal in size** unless `n` is divisible by four, and their sizes are **not
monotone** in the quartile index. The blocks are contiguous and every rank falls in exactly one,
which is all the formula guarantees. Worked out exactly, for the small `n` where this matters
most:

| `n` | Quartile of each rank `r = 0 … n−1` | Sizes Q1, Q2, Q3, Q4 |
|---|---|---|
| **8** | 0 0 1 1 2 2 3 3 | **2, 2, 2, 2** |
| **9** | 0 0 0 1 1 2 2 3 3 | **3, 2, 2, 2** |
| **10** | 0 0 0 1 1 2 2 2 3 3 | **3, 2, 3, 2** |
| **11** | 0 0 0 1 1 1 2 2 2 3 3 | **3, 3, 3, 2** |

`n = 10` is the instructive case: Q3 is larger than Q2. A reader comparing Q2 with Q3 at that
length is comparing a denominator of 2 with a denominator of 3, which is why **every quartile is
reported with its own denominator** and why no quartile proportion is interpreted without it.
These are arithmetic examples computed from the formula; **no generation, decoder or retrieval
experiment was run to produce them.**

**Secondary endpoints** — reported, never used to decide anything:

valid signed-entry count; unique-gene count and repetition rate; positive and negative list
lengths; cross-seed overlap at other depths (25, 50, 128, 256, full); signed-token agreement
(gene **and** sign) across seeds; within-generation prefix-versus-completed decoder comparisons
at several truncation points; runtime, peak memory and cost per run; malformed, incomplete and
failed counts; the frequency and position of dangling signs.

**Prefix comparisons shorter than the requested depth.** *Added 2026-12-24.* A prefix comparison
at depth `d` requires a generation with at least `d` entries. If a generation has fewer, the
comparison at that depth is **reported as not evaluable for that generation**, with the actual
entry count stated — it is **not** silently computed at the shorter length, and the generation is
**not** dropped from the other depths it does support. Each depth therefore carries its own `n`
of contributing generations.

**Greedy controls and sampled generations are reported separately.** *Added 2026-12-24.*
Conditions G and G′ are a **determinism check**, not samples from a distribution: their result is
reported as a pair of observations — identical token ids or not, with the difference located if
not — and never as a rate, a median or a range. Condition S's ten generations are the only
population over which any distributional summary is reported. **No G, G′ and S value is pooled
into one summary anywhere in the report**, and no greedy run contributes to P2.

## Conditions

| Condition | Decoding | Runs | Seeds | Rationale |
|---|---|---|---|---|
| **G** | Greedy, `do_sample=False` | **1** | n/a — greedy is deterministic for a fixed prompt, checkpoint and environment | **A completed greedy baseline, as required.** One run suffices *for determinism within an environment*; this project has already observed that it does **not** hold across devices (T4 vs M4 Pro), so G is run in the same environment as S |
| **S** | Sampling, `do_sample=True`, `temperature=0.7` | **10** | **explicit, pre-registered: 0, 1, 2, 3, 4, 5, 6, 7, 8, 9** | The published evaluation setting (PP §M.1.2) and the released default (MC) |
| **G′** | Greedy, repeated once | 1 | n/a | A within-environment determinism check, as `long_repeat_mps` already is for the existing artifact |

**Why ten sampled runs.** Ten is chosen to characterise cross-seed behaviour at a cost that
is **length-dependent, not a fixed figure** — the measured-length scenario is about three
quarters of an hour and the budget-exhausted scenario about five hours
(see [compute-feasibility.md](compute-feasibility.md)) — and is fixed in advance. **It is not a power calculation.** This design is exploratory: it is not powered to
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
* **Raw token sequences — persistence before parsing is a *requirement of the future harness*,
  not an existing property.** *Corrected 2026-12-24.* An earlier version of this bullet said the
  full `token_ids` array is written "before any parsing, as the existing runs do". **The existing
  script does the opposite**: `scripts/phase3_generate.py:311` parses the decoded text, and only
  then does `:316` write `token_ids.json`. A parser exception therefore discards the completed
  generation. **Periodic checkpointing does not close this.** `partial_token_ids.json` is written
  every `CHECKPOINT_EVERY = 64` generated tokens (`:45`, `:192`), so at best it holds a prefix
  truncated to a 64-token boundary, never the complete sequence; **an interruption before the
  first checkpoint leaves no token checkpoint at all**; and the success path deletes the file at
  `:325`. The requirement for this experiment is therefore: **write the raw token ids and the
  decoded text first, checksum them, and parse afterwards**, with any parsing failure recorded in
  the run file rather than able to destroy the generation. See **gap 9** in the
  implementation-gap audit, with which this bullet is now consistent.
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
| Pinned revision and **prompt-input** verification | **Present, and narrower than it looks — corrected 2026-12-24.** Assets are pinned to `CELLGEMMA_REVISION`, and `build_prompt_assets` compares the prompt's **input arrays** against the committed reference, raising `SystemExit` on mismatch when `strict` is set, which is its default and the value `phase3_generate.py` uses (`scripts/phase3_lib.py:97`, `:112-124`). The assembled prompt's own sha256 is **computed and recorded, not checked**: no expected hash is compared, so a change in prompt assembly that left the inputs intact would be recorded rather than refused. See gap 8 |
| Partial token-id checkpointing | **Present, and not the same as persistence — corrected 2026-12-24.** `partial_token_ids.json` is written every `CHECKPOINT_EVERY` steps, so an interrupted run leaves *a* record. It does **not** guarantee a record of the **complete** sequence: the final write happens only after generation returns. See gap 9 |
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
| 8 | **The expected prompt hash is not enforced.** *Added 2026-12-24.* The script verifies prompt **inputs** and then records the assembled prompt's sha256; it never compares that sha256 with an expected value | `scripts/phase3_generate.py:275-280` records `prompt.sha256` and `input_checks_vs_committed_reference`; the abort at `scripts/phase3_lib.py:122-124` is on the input checks, not the hash | Accept an expected prompt sha256 and **abort on mismatch**, keeping the existing input checks as a separate, earlier gate. The two are different guarantees and should be reported as two fields |
| 9 | **The complete raw sequence is persisted only after parsing.** *Added 2026-12-24.* `parse_signed_genes(result["text"], …)` runs at `scripts/phase3_generate.py:311`, **before** `token_ids.json` is written at `:316`. A parser exception therefore loses the completed generation: the only surviving artifact is the last periodic `partial_token_ids.json`, which by construction holds a prefix at a 64-token checkpoint boundary (`CHECKPOINT_EVERY = 64`, `:45`), and which the success path deletes at `:325` | `scripts/phase3_generate.py:309-325` read directly this phase | **Persist first, parse second.** Write the raw token ids and the decoded text, checksum them, and only then parse — with parsing failures recorded in the run file rather than able to discard the generation |
| 10 | **No refusal on an existing output directory.** *Added 2026-12-24.* `out_dir.mkdir(parents=True, exist_ok=True)` (`scripts/phase3_generate.py:260`) proceeds into a populated directory, and each artifact is written with `write_text`, so a re-run under the same `--name` **overwrites the previous run's files in place** | read directly this phase | **Refuse on collision, with no override.** *Revised 2026-12-24 — the `--overwrite` option an earlier version proposed is **removed**, not merely discouraged.* See the attempt-directory requirements below |
| 11 | **No unique run identifier.** *Added 2026-12-24.* A run is identified only by the `--name` the operator types; nothing distinguishes two attempts with the same name, and nothing ties a directory to a specific attempt | `record` has `name` and `created`, neither unique | Generate a unique **attempt identifier** per attempt, record it in the run file, and make it part of the output path, so twelve runs plus any failed attempts cannot collide |
| 12 | **Raw artifacts are not immutable.** *Added 2026-12-24.* Nothing marks `token_ids.json`, `generated_text.txt` or `prompt.txt` read-only after writing, and gap 10 means a later run can replace them | read directly this phase | Write raw artifacts once, set them read-only, and record their checksums in the multi-run manifest of gap 5 so later tampering or overwriting is detectable |

#### Attempt directories: the requirements, with no overwrite path

**Revised 2026-12-24.** The earlier draft of gap 10 proposed refusing an existing output
directory "unless an explicit `--overwrite` is passed and recorded". **That exception is
removed.** An experiment whose purpose is to characterize generation behaviour — including its
failures — cannot have a supported path that destroys evidence, and a flag that is recorded in
the file it overwrites records nothing. The requirements a future harness must meet:

| # | Requirement |
|---|---|
| 1 | **A unique attempt identifier** for every attempt, generated by the harness rather than typed, recorded in the run file and in the multi-run manifest |
| 2 | **A new output directory for every attempt**, named by that identifier, created fresh |
| 3 | **Refusal on an attempt-directory collision.** If the directory exists, the harness **stops**. There is no `--overwrite`, no `--force` and no interactive confirmation that proceeds |
| 4 | **Incomplete and failed attempts are preserved** exactly as they ended — crashes, out-of-memory, interruptions, malformed output and budget exhaustion all keep their directory and their manifest entry |
| 5 | **A repeated experiment receives new identifiers.** Re-running the batch creates a new set of attempt directories beside the old ones; it never reuses, reopens or replaces them |
| 6 | **Raw artifacts are immutable, with recorded checksums** — written once, set read-only, and checksummed into the manifest so later alteration is detectable |
| 7 | **No overwrite or deletion of prior experimental evidence through the harness.** The harness provides no operation that removes or replaces a previous attempt's artifacts. Housekeeping of old results, if ever needed, is a deliberate act outside it |

**These are documentation requirements only.** Nothing here is implemented, no Python file is
changed by this phase, and the harness itself is not authorized.

Gaps 1 and 2 are blocking: **the proposed sampled conditions cannot be run, or recorded
reproducibly, with the script as it stands.** **Gaps 9–12 are a harness requirement** rather
than a defect in the completed Phase 3 work — every committed Phase 3 run parsed successfully,
so none of their records was lost — but a twelve-run batch with failures expected is exactly the
setting in which persistence-before-parsing, collision-proof identifiers and immutable raw
artifacts stop being optional. Gaps 3–8 affect the completeness of the record rather than the
ability to generate. **Closing any of them is implementation work and is not authorized by this
phase; no Python file is changed by this phase.**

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
