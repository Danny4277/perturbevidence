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
| **Arithmetic reproduction** | committed decoder output reproduced on CPU under `np.allclose` (Phase 3) | — | — | unchanged |

**Verdict: the two clarified encoding choices are confirmed in this project's
implementation.** The binary 1/0 feature and the zero-based rank are exactly what the code
does, and were so before the clarification — Phase 6D.2A already recorded that "this
project's decoded values were produced with the model card's encoding."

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

## Part 2 — The five artifacts, kept distinct

Section 6 of this phase requires these to be separated. They are five different things and
the repository has conflated none of them, but prose elsewhere has occasionally blurred the
first and the fifth.

| # | Artifact | Device / decoding | Budget | Tokens | Termination | Entries |
|---|---|---|---|---|---|---|
| 1 | **T4 greedy reference** — `benchmarks/gpu_reference/greedy/` — *the production reference* | Tesla T4, `do_sample=False`, torch 2.14.1+cu130, transformers 5.24.0 | `max_new_tokens=50` | not recorded | **not recorded** | 25 signed (13 `+`, 12 `−`) |
| 2 | **T4 sampled run** — `benchmarks/gpu_reference/sampled/` | Tesla T4, `do_sample=True`, **temperature 0.7**, **no seed recorded** | `max_new_tokens=50` | not recorded | not recorded | 25 signed; shares 11 of 25 genes with (1), including the first three, with no sign conflicts |
| 3 | **M4 Pro short greedy** — `benchmarks/phase3/baseline50_mps/` | Apple M4 Pro, MPS, bfloat16, no quantization, torch 2.15.0, revision `6212145e…` | `max_new_tokens=50` | 50 | **`token_budget`** (`hit_budget: true`) | 25 signed (13 `+`, 12 `−`), strictly alternating |
| 4 | **M4 Pro completed greedy** — `benchmarks/phase3/long8192_mps/`, reproduced byte-identically by `long_repeat_mps` | same | `max_new_tokens=8192` | 1,026 | **`eos`** (`hit_budget: false`) | 512 signed (256 `+`, 256 `−`), 507 distinct, strictly alternating |
| 5 | **The first 25 entries of (4)** | an extraction from (4), not a run | — | — | — | 25 signed |

All of (3), (4) and (5) come from the **same prompt**, sha256
`f8285f27be81ce75379e6b1747b8e861861ff15feb24eabfee9ffd30da47c512`, 4,484 prompt tokens, same
cell (`k562`, index 0, `GGGACCTGTCATGGCC-1`), same pinned revision.

### The distinctions that must be preserved, re-verified

* **A generation budget is not proof of the termination reason.** (3) and (4) make this
  concrete from the same model and prompt: at a budget of 50 the run ends on
  `token_budget`; at a budget of 8,192 it ends on `eos` at 1,026 tokens. The budget
  determined which happened.
* **The T4 reference's termination reason was not recorded.** Confirmed again: its
  `run_info.json` carries `max_new_tokens: 50`, `do_sample: False`, and no termination field.
  Whether it stopped on the budget or on an end-of-turn token is **unknown**, and a 50-token
  budget with 25 complete entries is consistent with either.
* **The 4.9% figure is a length comparison.** 25 of 512 entries = 4.88%. It compares sizes.
  It is not a claim that (1) is a prefix of (4).
* **The T4 reference is not the literal prefix of the M4 Pro run.** Against (5) it shows
  **22 of 25 gene overlap** and **12 of 25 positional signed agreement**. The two direction
  lists differ in membership. Cause not established.
* **But (3) *is* the literal prefix of (4).** The committed comparison records
  `baseline50_mps_vs_long8192_mps_first_25` as `identical: true` **and**
  `token_ids_identical: true`, asserted by `tests/test_phase3_artifacts.py:262-263`. So the
  prefix relationship holds **within one device and decoding setting** and fails **across
  devices** — which is the cleanest statement of what the T4/M4 Pro divergence is.
* **The controlled prefix comparison uses identical signed entries from one generation.**
  The 0/25 versus 25/25 result is (5) decoded twice: once alone, once in place within (4).
  Same entries, same genes, same order.
* **Each retained gene keeps its within-direction rank in that controlled comparison**, and
  **only the positive and negative list-length features change** — from `N_up = 13,
  N_down = 12` when the 25 entries are decoded alone, to `N_up = 256, N_down = 256` when they
  are decoded within the completed generation. That is the whole difference in the decoder's
  input.

## Part 3 — Implications of the observed behaviour

| Observation | Class | What it means now |
|---|---|---|
| **0/25 isolated-prefix agreement** | OBS | Decoding 25 entries alone inverts **every** sign against the decoded residual. With CLAR E and PP §M.1.3's unconstrained output, the likely cause is identified: `N_up`/`N_down` of 13/12 sit far below the hundreds-to->1,000 per direction the decoder was fitted on (CLAR D), and BatchNorm plus an unconstrained linear head can move the output across zero |
| **25/25 in-context agreement** | OBS | The same entries, at the same within-direction ranks, with list lengths of 256/256, agree perfectly. This is the controlled evidence that the list-length features — not the genes, not the ranks — carry the inversion |
| **273/512 full-generation agreement** | OBS | Even a completed generation agrees on only 53% of signs overall. **The truncation explanation does not account for this**, because these features are in distribution |
| **0/64 in each direction list's bottom quarter** | OBS | Agreement collapses to zero at the deepest ranks of a *completed* generation: 59/64 and 64/64 in the top quarter, 12/64 and 19/64 in the third, 0/64 and 0/64 in the fourth. **Unexplained by anything in this phase** |
| **Five repeated genes** | OBS | In 512 entries, each repeat keeps the first occurrence's sign, and the same gene decodes to different values at its two ranks (`−WDR43`: −0.5876 at rank 1, +0.0053 at rank 152, the second disagreeing with its token). CLAR F offers a rationale for *why* greedy decoding is not recommended; it does not make the repeats harmless |
| **The trailing sign before EOS** | OBS | The text ends `... -MARS2 +` then EOS: one dangling sign with no gene, dropped by the released parser without comment, as the frozen protocol §206 records |
| **No hard decoder sign constraint** | PUB + CLAR | PP §M.1.3's "unconstrained raw residual shift" confirms the architecture permits a decoded residual whose sign contradicts its token. The non-negative exponential bounding constrains **expression**, not the residual's sign |

### Short-prefix disagreement versus deep-rank disagreement — these are two problems

**Likely explained (HYP, well supported).** The 0/25 isolated-prefix result. The mechanism is
named by CLAR E, is consistent with PP §M.1.3's unconstrained output and CLAR D's training
distribution, and is demonstrated by this project's own controlled comparison in which the
list-length features are the only thing that changes. It also predicts the right direction:
decoding a 25-entry list is an out-of-distribution query. **This phase treats it as the
leading explanation, not as established** — no experiment has varied `N_up`/`N_down` while
holding the released weights' training distribution fixed, and the committed factorial probe
over list length, composition, rank and baseline is exploratory.

**Unexplained.** The 273/512 and 0/64 results. Those come from a **completed** generation
whose list lengths are exactly what the decoder was trained on, so truncation cannot be the
cause. Whether the deep-rank collapse reflects the asymmetric loss (α = 50 penalising
magnitude overprediction, PP §M.1.3), the vanishing magnitudes expected at depth, a rank
feature extrapolating beyond its fitted range, or something else, **is not established by any
source available to this phase**. It is the most important open decoder question.

## Part 4 — Is the current reference still appropriate?

For each use: verdict, rationale, required safeguards. **No prediction is replaced, removed,
regenerated or activated by this phase.**

### A. Historical reproducibility — **Yes, appropriate**
It is a checksummed artifact with a recorded model id, revision, library versions and device,
reproduced byte-for-byte by the eleven Phase 6C examples' machinery and by this project's
`np.allclose` decoder reproduction. Nothing in this phase weakens it.
**Safeguards:** keep the recorded gap explicit — the termination reason was never recorded,
and library versions differ from the M4 Pro runs.

### B. Engineering demonstration — **Yes, appropriate**
It exercises the whole path: load, verify checksums, parse signed tokens, rank, retrieve,
prompt, validate, render, export. The clarifications change none of that.
**Safeguards:** none beyond those in place.

### C. Literature retrieval demonstration — **Yes, with the existing caveat**
Retrieval uses the first 8 genes of each sign, which fall in the top quarter of the
completed generation's direction lists — where token/residual agreement is highest (59/64 and
64/64). The retrieval demonstration therefore rests on the part of the output that behaves
best.
**Safeguards:** keep stating that token order carries no magnitudes and that rank is not a
strength claim; do not let the queries imply the genes are validated targets.

### D. Biological interpretation — **No, and now for a third reason**
Already blocked by the residual-versus-control distinction and by the absence of independent
validation. This phase adds that **the model was not fitted on this condition** (CLAR, §2 of
[training-and-validation-implications.md](training-and-validation-implications.md)) and that
the condition was excluded by a filter whose purpose is to remove insufficiently responsive
conditions. The prediction is an extrapolation for a condition the training pipeline judged
unsuitable for training.
**Safeguards:** the existing prohibition stands unchanged. No biological claim, no
directional agreement claim, no validation claim.

### E. Quantitative magnitude claims — **No, and the case is now stronger**
Decoded values for a 25-entry list are produced with `N_up = 13, N_down = 12`, far outside the
decoder's fitted range, through an unconstrained head. Every sign in that configuration
inverts. The application already presents decoded values as experimental with a caveat above
the chart.
**Safeguards:** keep decoded values experimental and keep the caveat. **Consider — as a
proposal only — stating in the caveat that the released decoder is intended for completed
generations and that a 25-entry list is outside its training distribution.** Recorded as a
proposal in [recommendations.md](recommendations.md); no production change is made here.

### F. A future default prediction — **No. Do not promote it, and do not replace it yet either**
Three things are now true at once: the reference diverges from the released usage example on
**both** decoding mode (greedy, where T = 0.7 is published and is the default) and length (50
tokens, where 8,192 is the released default); a completed generation exists but was produced
greedily on a different device and is itself a single run with no seed; and Phase 6B's
standing requirement — **no additional genuine prediction may be activated before its token
semantics are independently established** — is unaffected by anything in this phase.

The clarifications make the *case for a better reference* clearer without making any
particular candidate eligible. The completed M4 Pro generation is not a candidate: it is one
greedy run, on one device, with an unrecorded seed concept (greedy has none), and its own
deep-rank sign behaviour is unexplained.
**Safeguards:** any future reference must come from the protocol in
[generation-experiment-protocol.md](generation-experiment-protocol.md), under its
pre-registered selection policy, and must still satisfy Phase 6B's activation requirement.
**Computational consistency would not satisfy it.**

### Summary

| Use | Verdict |
|---|---|
| A. Historical reproducibility | **Appropriate** |
| B. Engineering demonstration | **Appropriate** |
| C. Literature retrieval demonstration | **Appropriate, with the existing caveats** |
| D. Biological interpretation | **Not appropriate** — three independent reasons |
| E. Quantitative magnitude claims | **Not appropriate** — the case is stronger than before |
| F. A future default prediction | **Not appropriate, and no replacement is eligible** |

The reference remains correct for what the application actually uses it for (A, B, C) and
remains unsuitable for what the application already refuses to do with it (D, E, F). **Nothing
in this phase requires a change to the shipped prediction, and nothing authorizes one.**
