# Decoder implementation and reference-prediction assessment

Two things, kept apart: whether this project's decoder *arithmetic* matches the released
implementation, and whether the prediction the application ships remains fit for each use it
is put to. **No implementation was changed and no prediction was regenerated, replaced,
removed or activated.**

Evidence classes per [source-reconciliation.md](source-reconciliation.md).

## Part 1 — Decoder implementation reconciliation

### The conflict, and how it resolves

Phase 6D.2A recorded a conflict between two first-party descriptions of the decoder's
direction feature. This phase confirms the conflict in the preprint and resolves it.

| Source | Directional feature | Rank indexing | Class |
|---|---|---|---|
| **PP §M.1.3** *Feature Representation and Reconstruction Architecture* | "directional sign **+1 or −1**" | "predicted rank position **rg ∈ {1, 2, ...}**" | PUB |
| **TR §M.1.3** (as Phase 6D.2A recorded it) | "directional sign +1 or −1" | "predicted rank position 𝑟𝑔 ∈ {1, 2, . . . }" | PUB |
| **MC**, released example code | `for is_up, g_list in ((1.0, up), (0.0, down))` → **1.0 / 0.0** | `for rank, g in enumerate(g_list)` → **zero-based** | IMPL |
| **CORR** | binary **1/0** | **zero-based** | CLAR |

**The clarification states that the released decoder weights were fitted against the model
card's encoding.** The published prose describes a different encoding from the one the
shipped code uses, and the weights follow the code.

**The discrepancy existed in the public documentation examined at the time, and that remains
true.** Phase 6D.2A read TR and MC and correctly reported that they "are not the same
encoding" and that "which one the released decoder weights were fitted against is **not
stated**". That record is accurate and is preserved. What has changed is that the question is
now answered — by correspondence, not by publication. The preprint, read for the first time
this phase, carries the **same** ±1 / one-based prose as the technical report, so the
published record is internally consistent and consistently at odds with the released code.

### What this project's implementation actually does

Verified by reading committed code; nothing was executed for this check beyond the existing
test suite.

| Element | This project | Released example (MC) | PP prose | Agrees with CLAR? |
|---|---|---|---|---|
| **Binary directional feature** | `1.0 if r["direction"] == "up" else 0.0` — `scripts/phase3_lib.py:351` | `((1.0, up), (0.0, down))` | ±1 | **Yes** |
| **Zero-based directional rank** | `direction_rank` = `counts[sign]` read **before** `counts[sign] += 1`, from `{"+": 0, "-": 0}` — `scripts/phase3_lib.py:325,337,343` | `enumerate(g_list)` | 1-based | **Yes** |
| **Positive / negative list-length features** | `n_up`, `n_down` assigned **after** the loop from the final counts, so every row carries the whole list's lengths — `scripts/phase3_lib.py:344` | `float(len(up)), float(len(down))` | `Nup, Ndown` | **Yes** |
| **Feature ordering** | `[is_up, direction_rank, n_up, n_down] + TASK_ONE_HOT` — `scripts/phase3_lib.py:348-358` | `[is_up, float(rank), float(len(up)), float(len(down))] + task_oh` | 4 DEG features + 8-dim task one-hot = 12 | **Yes** |
| **Task one-hot** | `TASK_ONE_HOT = [0.0] * 7 + [1.0]` — `scripts/phase3_lib.py:41` | `task_oh = [0.0] * 7 + [1.0]  # mean_global residual task` | 8-dim one-hot of conditioning task type | **Yes** |
| **Baseline construction** | baseline passed as the 13th input beside the 12 features; `predicted = b + v` — `scripts/phase3_lib.py:368,373` | `decoder(torch.tensor(feats), torch.tensor(ctrl_vals))`; `predicted_expr = baseline + residual_vec` | "concatenates the scalar reference baseline expression xbase,g with fg to form a 13-dimensional input vector" | **Yes** |
| **Gene-index alignment** | `idx = [gene_index[r["gene"]] for r in rows]` against the committed gene order — `scripts/phase3_lib.py:367` | `idx = gene_to_idx[g]` | — | **Yes** |
| **Repeated genes** | every occurrence decoded as its own row, each at its own within-direction rank; the "notebook vector" policy records that a per-gene vector keeps the last write | `residual_vec[idxs] = deltas...` — last write wins for a repeated index | not discussed | **Yes** |
| **Decoder mode** | eval mode, so "BatchNorm uses stored statistics, each row is decoded independently and row order cannot change a value" — `scripts/phase3_lib.py:364-365` | `with torch.no_grad()` | "applies 1D Batch Normalization" | consistent |
| **Arithmetic reproduction** | both committed T4 runs' `predicted_expr.npy` reproduced on CPU **within `np.allclose` tolerance (rtol 1e-5, atol 1e-4)**, by `scripts/investigate_decoder.py`; recorded in `provenance.json` and `benchmarks/decoder_investigation/k562_myc_cell0.json`. **Numerical reproduction within tolerance, not bit-exact equality** | — | — | unchanged |

**Verdict: the two clarified encoding choices are confirmed in this project's
implementation.** The binary 1/0 feature and the zero-based rank are exactly what the code
does, and were so before the clarification — Phase 6D.2A already recorded that "this
project's decoded values were produced with the model card's encoding."

### Independent evidence from the released weights themselves

**This project had already read evidence for the 1/0 encoding out of the shipped decoder, and
did not recognise it as such.** `benchmarks/decoder_investigation/k562_myc_cell0.json` records
the first BatchNorm layer's running statistics, which are the decoder's own stored summary of
the features it was fitted on:

| Feature | Running mean | Running sd |
|---|---|---|
| `is_up` | **0.6205** | 0.4853 |
| `rank_within_direction` | 489.3171 | 440.7719 |
| `n_up` | **1021.941** | 594.3119 |
| `n_down` | **624.7439** | 433.5405 |
| `baseline_expression` | 0.7734 | 0.9064 |

Two things follow, from the released weights and nothing else:

* **The `is_up` running mean is 0.6205, which lies inside [0, 1].** A ±1 encoding at the same
  up-share would give a running mean near +0.241. **The mean alone, however, does not settle
  it** — the encoding could in principle be rescaled, and a mean inside [0, 1] is evidence of
  range, not of the feature's definition. **The standard deviation is what discriminates**, and
  it is stored alongside the mean.

  **The variance test, 2026-12-24.** A BatchNorm running variance is an estimate of the
  feature's variance over the training stream. For a two-valued feature at mean `μ`:

  | Encoding | Variance at mean `μ` | Implied sd at `μ = 0.6205` |
  |---|---|---|
  | **Binary 0/1** | `μ(1 − μ)` | **0.48526** |
  | **Signed ±1** | `1 − μ²` | **0.78421** |

  **The decoder stores `sd = 0.4853`**, which matches the binary prediction to four decimal
  places and is **nowhere near** the signed one. Mean and variance together are consistent with a
  **1/0** feature and inconsistent with ±1 — **first-party numerical evidence, independent of the
  clarification and of the model card's prose**, for exactly the point clarification B makes.

  **Assumptions and limitations of reading BatchNorm running statistics, stated.** The argument
  assumes the running statistics were accumulated over the training stream with the default
  momentum and were not reset, overwritten or recomputed after training; that the feature in
  this channel is the directional flag and the channel ordering is the one the released example
  implies; and that the feature is two-valued, which is what both candidate encodings assert.
  Running statistics are an **exponentially weighted** estimate, not an exact population moment,
  so neither `μ` nor the sd is a population frequency: the up share is inferred from `μ` under
  the binary reading, not measured. **This is numerical corroboration, not proof.** It does not
  independently establish what the decoder was *trained* on — only what statistics the released
  weights carry — and it says **nothing** about rank indexing, which the variance test cannot
  reach. The encoding question is settled here by three agreeing sources (the released example,
  the maintainer clarification, and these statistics), not by this one.
* **Correction, 2026-12-24.** An earlier draft said the up share implied by the stored
  list-length means matches the `is_up` mean "to four decimals". It does **not**: the file
  records `batchnorm_is_up_mean` **0.6205** and `from_mean_list_lengths` **0.6206**. These are
  **close but distinct**, agreeing to three decimal places, and the near-agreement is a
  consistency check on the two statistics rather than an identity.
* **The stored list-length means are 1,022 up and 625 down**, which is the same order of
  magnitude as the "hundreds to more than 1,000 genes per direction" of clarification D. The
  clarification and the shipped BatchNorm statistics agree.

**Limitation, already recorded in the script and preserved here:** "Means and variances do not
give the training range or how often short lists occurred." These statistics bound the
*centre* of the training feature distribution, not its support. **No statement in this phase
treats a list length as inside or outside a *validated* training distribution** — there is no
published or verifiable range to be inside of.

### What this verification does *not* establish

* **It is a confirmation of two encoding choices, not a verification of the decoder
  implementation.** Eight of the ten rows above are structural agreements (ordering,
  dimensionality, baseline placement, index alignment, repeat handling). The clarification
  covered two. The rest are agreements with the released example, which is a weaker
  standard than a specification.
* **Implementation agreement establishes no biological or quantitative validity.** That the
  features are assembled as the released code assembles them says nothing about whether the
  decoded numbers are correct for this condition, and nothing about whether they mean
  anything biologically. The decoded values remain experimental.
* Three further decoder questions stay open: the relationship between the 19,881-token
  generative vocabulary and the shipped 18,238-symbol decoder order (Phase 6D.2A question 8);
  the behaviour of BatchNorm statistics under inputs far from the training distribution; and
  rank-depth reliability, below.

## Part 2 — The committed generation inventory

Section 6 of this phase requires these to be separated. **Correction, 2026-12-23:** an earlier
draft of this document, and the dated notes it added to `docs/limitations.md` and
`docs/decoder-direction-caveat.md`, stated that every prediction this project holds was
generated greedily. **That was wrong.** A committed sampled run exists, at temperature 0.7,
and the statement is corrected below and in those notes.

| # | Artifact | Device / decoding | Budget | Tokens | Termination | Entries |
|---|---|---|---|---|---|---|
| 1 | **T4 greedy run** — `benchmarks/gpu_reference/greedy/` — *the production reference* | Tesla T4, `do_sample=false`, `temperature: null`, torch 2.14.1+cu130, transformers 5.24.0 | `max_new_tokens=50` | not recorded | **not recorded** | 25 signed (13 `+`, 12 `−`) |
| 2 | **T4 sampled run** — `benchmarks/gpu_reference/sampled/` — **a committed prediction artifact, not a reference** | Tesla T4, **`do_sample=true`, `temperature: 0.7`**, same library versions | `max_new_tokens=50` | not recorded | **not recorded** | 25 signed (13 `+`, 12 `−`), strictly alternating |
| 3 | **M4 Pro short greedy** — `benchmarks/phase3/baseline50_mps/` | Apple M4 Pro, MPS, bfloat16, no quantization, torch 2.15.0, revision `6212145e…` | `max_new_tokens=50` | 50 | **`token_budget`** (`hit_budget: true`) | 25 signed (13 `+`, 12 `−`), strictly alternating |
| 4 | **M4 Pro completed greedy** — `benchmarks/phase3/long8192_mps/`, repeated by `long_repeat_mps` | same | `max_new_tokens=8192` | 1,026 | **`eos`** (`hit_budget: false`) | 512 signed (256 `+`, 256 `−`), 507 distinct, strictly alternating |
| 5 | **The first 25 entries of (4)** | an extraction from (4), not a run | — | — | — | 25 signed |

### The sampled run is a real artifact, and it is not the proposed study

Artifact (2) carries its own `generated_text.txt`, `predicted_lfc.npy`, `predicted_expr.npy`,
`control_expr.npy` and `run_info.json`, all checksummed in `provenance.json`, and its decoded
expression reproduces within `np.allclose` tolerance exactly as the greedy run's does. Its
provenance entry records `status: run_to_run_comparison` and `cli_reports_allowed: false`, and
notes that `scripts/research_report.py --run-dir` refuses it. It shares 11 of 25 genes with the
greedy run, including the first three, with no sign conflicts, and **no seed was recorded**, so
it cannot be regenerated.

**So this project does hold a prediction generated at the released temperature.** What it does
not hold is anything resembling the study proposed in
[generation-experiment-protocol.md](generation-experiment-protocol.md). The differences are
not incidental:

| | The committed sampled run | The proposed study |
|---|---|---|
| Runs | **one** | one greedy, one greedy repeat, ten sampled |
| Seed | **not recorded; not regenerable** | pre-registered 0–9, set and recorded |
| Budget | 50 tokens — **truncated** | 8,192, the released maximum |
| Termination | **not recorded** | recorded per run, with a precedence rule |
| Raw token ids | **not saved** | saved before any parsing |
| Device | T4, versions differing from every other artifact | one environment throughout |
| Purpose | run-to-run comparison | characterising generation behaviour across seeds |

A single unseeded 50-token sampled run supports the observation already in
`docs/limitations.md` — that two runs for the same cell share 11 of 25 genes — and supports
nothing about cross-seed stability, termination behaviour or completed-generation structure.

### Termination of the two T4 runs

**Not recorded, and not inferred here.** Each is a 25-entry prediction generated under a
50-token budget, with the termination reason unrecorded. `run_info.json` carries no
termination field for either; the fields `provenance.json` lists as `not_recorded` include
"finish reason (end of turn vs token budget)", along with the seed, the prompt text and its
hash, the dtype, the raw token ids, the duration and the memory use.

`provenance.json` does record a reasoned guess — "Probably the token budget; not recorded",
on the ground that all four saved outputs stop at exactly 25 signed genes, which is consistent
with a 50-token budget at two tokens per entry — and explicitly says "the tokenization was not
checked here and the finish reason was not saved, so an end-of-turn stop cannot be ruled out."
**That record is preserved as written and is not repeated here as a finding.** This phase
describes the termination as unrecorded, and nothing in it rests on which it was.

### The distinctions that must be preserved, re-verified

* **A generation budget is not proof of the termination reason.** Artifacts (3) and (4) make
  this concrete from the same model, prompt and device: at a budget of 50 the run ends on
  `token_budget`; at a budget of 8,192 it ends on `eos` at 1,026 tokens.
* **The termination reason of neither T4 run was recorded.** See above.
* **The 4.9% figure is a length ratio and nothing more.** 25 of 512 entries = 4.88%. It
  compares the *size* of a 25-entry T4 prediction with the *size* of a 512-entry M4 Pro
  generation. **It does not mean the T4 prediction is the first 4.9% of that generation**, and
  wording to that effect is corrected in `docs/limitations.md` with a dated note.
* **The T4 reference is not the prefix of the M4 Pro run.** Against artifact (5) it shows
  **22 of 25 gene overlap** and **12 of 25 positional signed agreement**, and the two direction
  lists differ in membership. Cause not established.
* **Artifact (3) *is* the literal prefix of artifact (4).** The committed comparison records
  `baseline50_mps_vs_long8192_mps_first_25` as `identical: true` **and**
  `token_ids_identical: true`, asserted by `tests/test_phase3_artifacts.py:262-263`. The prefix
  relationship holds **within one device and decoding setting** and fails **across devices** —
  which is the cleanest available statement of the T4/M4 Pro divergence.
* **The controlled prefix comparison uses identical signed entries from one generation.** The
  0/25-versus-25/25 result is artifact (5) decoded twice: once alone, once in place within (4).
  Same entries, same genes, same order.
* **Each retained gene keeps its within-direction rank in that comparison**, and **only the
  positive and negative list-length features change** — from `n_up = 13, n_down = 12` decoding
  the 25 entries alone, to `n_up = 256, n_down = 256` decoding them within the completed
  generation. That is the whole difference in the decoder's input.

### Five kinds of reproducibility, which are not the same thing

The review found these conflated in an earlier draft, which described the T4 reference as
"reproduced byte-for-byte". **It was not.** Each row below is a different claim with different
evidence.

| Kind | What is actually established | Evidence |
|---|---|---|
| **1. Committed artifact integrity** | Every committed file still hashes to its recorded sha256 | `provenance.json`, re-verified this phase |
| **2. Numerical decoder reproduction within tolerance** | Rebuilding the decoder on CPU from the pinned weights reproduces **both** T4 runs' `predicted_expr.npy` under `np.allclose`, rtol 1e-5, **atol 1e-4** — close, **not bit-exact** | `scripts/investigate_decoder.py`; `matches_committed_predicted_expr_within_tolerance: true` for both runs |
| **3. Synthetic comparison-example reproducibility** | The eleven Phase 6C examples regenerate identically from the current code | `scripts/phase6c_examples.py --check` |
| **4. Within-environment generation repeatability** | Two greedy M4 Pro runs at the same budget produced **identical token ids** | `reproduction_comparison.json`; `long8192_mps` and `long_repeat_mps` share a `token_ids.json` sha256 |
| **5. Cross-device reproducibility** | **Not established, and the evidence is against it.** The T4 reference and the M4 Pro prefix differ in **3 of 25 genes by membership and in 13 of 25 positions by gene identity**; both sequences alternate sign strictly, so positional **signs** agree 25 of 25 and carry no information. **Terminology corrected 2026-12-24** — see below | the committed comparison, re-read this phase |

**No T4 generation has ever been reproduced at all** — not bit-exactly and not approximately.
Row 2 reproduces the *decoder arithmetic* applied to the T4 run's committed tokens; it does not
re-run CellGemma, and the T4 tokens themselves have never been regenerated on any device.

### Positional agreement, stated correctly

**Correction, 2026-12-24.** Earlier drafts of this phase described the T4-versus-M4-Pro
comparison as differing in "13 of 25 positional signs", and elsewhere as "12/25 sign-only
positional agreement". **Both phrasings are wrong**, and they are wrong in opposite directions.
Both sequences were re-read directly from
`benchmarks/gpu_reference/greedy/generated_text.txt` and from the first 25 entries of
`benchmarks/phase3/long8192_mps/decoder_occurrences.csv` (filtered to `budget_tokens == 1026`)
this phase. Three different quantities, independently verified:

| Quantity | Value | What it means |
|---|---|---|
| **Gene membership overlap** | **22 of 25** | 22 symbols appear in both 25-entry sets, ignoring position entirely. Three do not |
| **Identical signed gene tokens at corresponding positions** | **12 of 25** | Positions 1, 2, 3, 4, 5, 7, 9, 11, 15, 17, 19, 21 carry the same sign **and** the same gene in both sequences |
| **Matching signs at corresponding positions, gene identity ignored** | **25 of 25** | Every position carries the same sign in both |

**The 25-of-25 figure is an artefact of the output format, not a finding.** Both generations
alternate `+` and `−` strictly from the first token, so position parity determines the sign and
the two sequences must agree on all 25. **Sign-only positional agreement carries no information
about reproducibility** and is not evidence of anything; it is recorded here only so that no
later reader mistakes it for agreement.

What the earlier "13 of 25 positional signs" actually counted is the complement of the second
row: **13 positions where the two sequences carry the same sign but a different gene.** That is
a real quantity, and it is a *disagreement* count, not a sign disagreement.

**One explicit example.** At **position 6**, the T4 reference emits **`−RRP1B`** and the M4 Pro
generation emits **`−TSR1`**. Same position, same sign, different gene. (`−TSR1` is the T4
reference's position 8, and `−RRP1B` appears in the M4 Pro generation much later, at overall
position 164.)

**The two generations remain separate runs** on different devices, with different software
stacks, and neither is a prefix, a continuation or a reproduction of the other. The 12-of-25
figure is the one that bears on cross-device reproducibility, and it is the one row 5 above
cites.

## Part 3 — What the prior experiments already established

**Correction, 2026-12-23.** An earlier draft of this document said that "no experiment has
varied `N_up`/`N_down` while holding the released weights' training distribution fixed."
**That was wrong.** `scripts/investigate_decoder.py` performed exactly that experiment, and its
results have been committed since v0.1.3 in
`benchmarks/decoder_investigation/k562_myc_cell0.json`. The experimentally observed sensitivity
and the maintainer's explanation for it are separated below.

### Experimentally observed: the list-length features control the sign

Experiment 4 of that script takes **the greedy run's own 25 genes, at their own
within-direction ranks, with their own baselines**, and changes **only** `n_up` and `n_down`:

| `n_up` | `n_down` | Sign agreement, greedy run | Sign agreement, sampled run |
|---|---|---|---|
| 16 | 9 | 0/25 | 0/25 |
| 31 | 19 | 1/25 | 0/25 |
| 62 | 38 | 9/25 | 8/25 |
| **124** | **76** | **25/25** | **25/25** |
| 248 | 152 | 25/25 | 25/25 |
| 496 | 304 | 25/25 | 25/25 |
| 992 | 608 | 25/25 | 25/25 |
| 1,984 | 1,216 | 25/25 | 25/25 |

**This is a measurement, not a hypothesis.** Sign agreement for a fixed set of genes at fixed
ranks moves from 0/25 to 25/25 as the two list-length features are raised, with the transition
between (62, 38) and (124, 76). The same pattern holds for both T4 runs.

**The limitations the script itself records, preserved:**

* **Length and composition were varied together.** The sweep holds the up share fixed at 0.62
  — the share implied by the stored BatchNorm means — "so the effect of total length is not
  separated from that of composition."
* **The sweep never tested the share the real completed generation has.** Artifact (4) is
  (256, 256), a **0.50** up share. The sweep's nearest rows are (248, 152) and (124, 76), both
  at 0.62. **No committed experiment has decoded these genes at (256, 256).**
* Experiment 5 shows the same collapse on long *synthetic* lists: at 0.75 and 0.95 of the way
  down each direction list, the share of decoded residuals matching the flag's sign is 0.00 at
  every list length tested. **The deep-rank collapse is therefore reproducible synthetically
  and is not peculiar to the real generation.**

### Supplied by the maintainer: why

The clarification supplies the *explanation*, not the observation: the decoder has no hard
sign constraint, was trained on completed generations, and decoding a short truncated prefix
places the list-length features far outside their training distribution. The published
architecture is consistent with it — PP §M.1.3 describes an "unconstrained raw residual shift
δ̃res,g = MLP(BatchNorm([fg, xbase,g]))", with the non-negative exponential bounding applied to
**expression**, not to the residual's sign.

**The division of credit matters.** The sensitivity was measured here in v0.1.3. What the
clarification adds is that the released weights were fitted on completed, full-length
generations, which makes "out of training distribution" the explanation for the measured
sensitivity rather than one candidate among several.

### Three behaviours, kept apart

| Behaviour | Status | Detail |
|---|---|---|
| **Short-prefix behaviour** | **Measured, and explained** | 25 entries decoded alone give **0/25 agreement** — that is, **25/25 disagreement**. The committed sweep shows this is driven by the list-length features; the clarification explains why those values are unfavourable |
| **Completed-generation behaviour** | **Measured; partly unexplained** | The same 25 entries, in place within artifact (4), agree **25/25**. Across the whole 512-entry generation, agreement is **273/512** |
| **Deep-rank disagreement** | **Measured; unexplained** | By quartile of each direction list: up **59/64, 56/64, 12/64, 0/64**; down **64/64, 63/64, 19/64, 0/64**. Independently recomputed from the committed occurrence table this phase |

### Natural termination does not place a generation inside a validated training distribution

**Correction, 2026-12-23.** An earlier draft said the completed generation's "list lengths are
exactly what the decoder was trained on" and were "in distribution", and used that to argue
that truncation cannot explain the 273/512 and 0/64 results. **The premise was unsupported.**

Measured against the decoder's own stored BatchNorm running statistics:

| Quantity | Completed generation (4) | Stored running mean | z |
|---|---|---|---|
| `n_up` | 256 | 1,021.94 (sd 594.31) | **−1.29** |
| `n_down` | 256 | 624.74 (sd 433.54) | **−0.85** |
| deepest rank | 255 | 489.32 (sd 440.77) | −0.53 |

So the completed generation's list lengths are **below** both stored means, and the training
mean within-direction rank (489) **exceeds the entire length of either of its direction lists
(256)**. Its "bottom quarter" is not deep by the decoder's training standards at all.

Three consequences:

1. **Terminating on EOS says only that the model stopped on its own.** It is not evidence
   about where the resulting list lengths sit relative to the decoder's training data, and
   this phase makes no such claim anywhere.
2. **The running statistics bound a centre, not a support.** Even these z-scores do not
   establish that (256, 256) is inside or outside a *validated* range, because no range is
   published or recoverable. The script's own caveat applies: means and variances "do not give
   the training range or how often short lists occurred."
3. **The conclusion still holds, on narrower grounds.** The deep-rank collapse remains
   unexplained — not because (256, 256) is comfortably in distribution, but because the
   committed sweep shows that at list lengths of this order the same genes reach 25/25
   agreement at the top of the list, while the real generation's deepest quartiles reach
   **0/64**. Rank depth, not list length, is what varies there. **Why is not established by any
   source read in this phase.**

## Part 4 — Is the current reference still appropriate?

For each use: verdict, rationale, required safeguards. **No prediction is replaced, removed,
regenerated or activated by this phase.**

### A. Historical reproducibility — **Yes, appropriate**
Every committed file still matches its recorded sha256 (reproducibility kind 1), and the
decoder arithmetic over its tokens reproduces within `np.allclose` tolerance (kind 2). The run
records its model id, device and library versions.
**Safeguards:** state the three recorded gaps — the termination reason, the seed and the
prompt hash were never saved for either T4 run — and **do not describe the reference as
reproduced**. It has never been regenerated on any device (kind 5), and the decoder check is
numerical agreement within tolerance, not bit-exact equality.

### B. Engineering demonstration — **Yes, appropriate**
It exercises the whole path: load, verify checksums, parse signed tokens, rank, retrieve,
prompt, validate, render, export. The clarifications change none of that.
**Safeguards:** none beyond those in place.

### C. Literature retrieval demonstration — **Yes, with the existing caveats**
Retrieval uses the first 8 genes of each sign — 16 genes in all.

**Independently checked against the completed M4 Pro occurrence table this phase:** all 16
appear in artifact (4) with the same sign, and **15 of the 16 first occurrences fall inside the
first quartile of their direction list** (zero-based rank < 64, both lists being 256 long).
The exception is **`−RRP1B`, at overall position 164 and zero-based negative rank 81**, which
is in the **second** quartile. (`+GYPB` and `−WDR43` also occur a second time, at ranks 33 and
152; the second `−WDR43` occurrence is likewise outside the first quartile.)

**Correction, 2026-12-23: this says nothing about the reliability of the T4 reference, and an
earlier draft wrongly implied that it did.** The quartile agreement figures are properties of
artifact (4) — a *different run, on a different device*, which shares only 22 of 25 genes by
membership and 12 of 25 identical signed gene tokens at corresponding positions with the
reference (*terminology corrected 2026-12-24*). Where the reference's genes happen to land in
another run's ranking is a statement about that other run. The reference's own decoded
residuals disagree with its tokens **25 out of 25** times, and no quartile analysis changes
that.

**Safeguards:** keep stating that token order carries no magnitudes and that rank is not a
strength claim; do not let the queries imply the genes are validated targets; and do not cite
artifact (4)'s quartile figures in support of the reference.

### D. Biological interpretation — **No**
Already blocked by the residual-versus-control distinction and by the absence of any
independent validation. This phase adds that the model was not fitted on this condition's
measured response (see
[training-and-validation-implications.md](training-and-validation-implications.md)).
**Safeguards:** the existing prohibition stands unchanged. No biological claim, no directional
agreement claim, no validation claim.

### E. Quantitative magnitude claims — **No, and the case is now stronger**
The reference's 25 decoded residuals disagree with their tokens 25/25, its list-length features
are the least favourable row of the committed sweep, and the released decoder is intended for
completed generations. The application already presents decoded values as experimental with a
caveat above the chart.
**Safeguards:** keep decoded values experimental and keep the caveat. **As a proposal only**,
consider stating in the caveat that the released decoder is intended for completed generations;
recorded in [recommendations.md](recommendations.md). No production change is made here.

### F. A future default prediction — **No. Do not promote it, and do not replace it either**
The reference diverges from released usage on decoding mode and length; the one completed
generation is a single greedy run on a device whose output has never been reproduced
elsewhere; and Phase 6B's standing requirement — no additional genuine prediction may be
activated before its token semantics are independently established — is unaffected by anything
in this phase.
**Safeguards:** no run from the proposed protocol may be promoted either. **Reference selection
has been removed from that protocol entirely** (dated amendment, 2026-12-23): its output is a
characterisation of generation behaviour, and activation remains a separate decision under
Phase 6B.

### Summary

| Use | Verdict |
|---|---|
| A. Historical reproducibility | **Appropriate**, with "reproduced" stated precisely |
| B. Engineering demonstration | **Appropriate** |
| C. Literature retrieval demonstration | **Appropriate, with the existing caveats** — and not supported by artifact (4)'s quartile figures |
| D. Biological interpretation | **Not appropriate** |
| E. Quantitative magnitude claims | **Not appropriate** — the case is stronger than before |
| F. A future default prediction | **Not appropriate, and no replacement is eligible** |

The reference remains correct for what the application actually uses it for (A, B, C) and
remains unsuitable for what the application already refuses to do with it (D, E, F). **Nothing
in this phase requires a change to the shipped prediction, and nothing authorizes one.**
