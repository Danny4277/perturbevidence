# Compute and hardware feasibility

For the experiment proposed in
[generation-experiment-protocol.md](generation-experiment-protocol.md): 12 completed
generations (1 greedy, 1 greedy repeat, 10 sampled seeds) for one fixed prompt, plus decoder
analysis on CPU.

**Nothing was provisioned, installed, downloaded, started or executed for this assessment.**
No accelerator framework was installed, no weights were downloaded, no notebook was started,
no cloud credit was used, and no inference was run. **Total expenditure for this phase: $0.**

Every figure below is labelled **measured**, **estimated** or **unavailable**.

## What is already measured, on hardware this project has used

From the committed `run.json` records — these are real, recorded measurements, not estimates.

| Quantity | Value | Source |
|---|---|---|
| Device | Apple M4 Pro, MPS backend | `benchmarks/phase3/long8192_mps/run.json` |
| Precision | bfloat16, no quantization, no device map, nothing offloaded to CPU | same |
| **MPS memory *allocated* after load** | **14.53 GB** current allocation, identical across all three runs. **Not a peak measurement** | same |
| Process peak RSS | 0.93–0.96 GB | same |
| **Load time** | **13.9 – 16.5 s** | the three runs |
| Prompt tokens | 4,484 | same |
| **Completed generation** | **1,026 tokens, terminating on `eos`** | `long8192_mps`, `long_repeat_mps` |
| **Generation wall time, completed run** | **216.71 s and 240.48 s** (4.73 and 4.27 tokens/s) | the two long runs |
| Generation wall time, 50-token run | 48.32 s (1.03 tokens/s — includes first-call warm-up) | `baseline50_mps` |
| Determinism within the environment | byte-identical token ids across the two long greedy runs | `reproduction_comparison.json` |
| Software | python 3.14.3, torch 2.15.0, macOS 15.6.1 arm64 | same |

**Measured allocation is not peak memory, and peak memory is unavailable on this device.**
`docs/phase3/findings.md:72` records that "MPS exposes current, not peak, allocation, and the
scripts sampled it only after load and after generation." So:

* **14.53 GB is a measured *current allocation*** sampled at two points, and is a sound
  indication of the resident model's footprint.
* **The peak is not measured and cannot be recovered** from the committed records. Transient
  allocation during the forward pass, and KV-cache growth over a 4,484-token prompt plus up to
  8,192 generated tokens, are not captured by either sample.
* Process peak RSS (0.93–0.96 GB) is a measured peak but is **not** the accelerator figure — on
  MPS the model lives in unified memory, accounted separately.

**Any memory-headroom argument below therefore rests on an allocation figure, not a peak**, and
is labelled accordingly.

Published hardware context, for reference only: CellGemma was **trained** on TPU v5p pods,
8×8×8 3D torus, 512 chips, bfloat16 activations with float32 master weights (PP §M.1.2). The
preprint states nothing about inference hardware requirements.

## The four environments

### 1. Apple M4 Pro — **recommended**

* **Memory:** **measured allocation** of 14.53 GB for the bf16 model, on a machine that has
  already loaded and generated with it three times. The peak was not measured; what is
  established is that the three runs completed on this machine, not how much headroom remained.
* **Generation length:** measured — a completed generation for this exact prompt is 1,026
  tokens and terminates naturally well inside the 8,192 budget.
* **Runtime: length-dependent, not a single number.** **Correction, 2026-12-23:** an earlier
  draft gave an unconditional "≈ 45–50 minutes" for twelve runs. That assumed every sampled run
  terminates at the same length as the two measured greedy runs — which is exactly what the
  experiment exists to find out. Scenarios, built from the **measured** M4 Pro rate of
  **4.27–4.73 tokens/s** (1,026 tokens in 216.71 s and in 240.48 s) and one **measured** load of
  13.9–16.5 s:

  **The scenario formula, stated explicitly — revised 2026-12-24.** The batch is **two greedy
  generations of 1,026 tokens** (conditions G and G′, whose length is *measured*) plus **ten
  sampled generations** of a length that is *not* measured. So for a sampled length `L`:

  > total generated tokens = `2 × 1,026 + 10 × L`
  > generation-only wall time = total ÷ rate, at **4.27–4.73 tokens/s**

  | Scenario | Sampled `L` | Total tokens | **Generation only** | Basis |
  |---|---|---|---|---|
  | Sampled runs half as long | 513 | 7,182 | **≈ 25–28 min** | Projection at the measured rate |
  | **As measured** | 1,026 | 12,312 | **≈ 43–48 min** | **Measured** for the two greedy runs; **assumed** for the ten sampled |
  | Sampled runs twice as long | 2,052 | 22,572 | **≈ 80–88 min** | Projection at the measured rate |
  | Every sampled run reaches the budget | 8,192 | 83,972 | **≈ 4.9–5.5 h** | Projection at the measured rate |

  *Each figure above was recomputed from the formula this phase. An earlier draft gave ≈ 83–92
  min for the doubled scenario and ≈ 5.4–6.0 h for the budget scenario; both were arithmetic
  errors and are corrected.*

  **Loading and analysis overhead are separate, and are not inside those figures.** One model
  load is **measured at 13.9–16.5 s** and is incurred once for the batch if all twelve runs
  share a process, or twelve times if they do not — stated as a choice to be recorded, not
  assumed. Decoder analysis is CPU-only and is a few minutes; it is not part of the generation
  figure.

  **No runtime bound is claimed.** *Corrected 2026-12-24:* an earlier draft said "the budget
  bounds the worst case at about six hours on one laptop". The last row is a **projection at the
  measured rate**, not a bound: the rate itself was measured on greedy generation of this one
  prompt, and **throughput under sampling is untested here**, so a slower rate would push every
  figure up proportionally. The token *count* is bounded by the budget; the *time* is not
  bounded by anything measured. How many tokens a sampled run emits is exactly what P1 and the
  entry-count endpoints exist to measure.
* **Software compatibility:** **already proven.** torch 2.15.0 + MPS ran this model, this
  prompt and this decoder to completion. No framework installation, no CUDA, no XLA.
* **Reproducibility:** measured — byte-identical greedy repeats within this environment.
  Seeds for sampled runs are settable in the same stack.
* **Accelerator utilization:** 4.27–4.73 tokens/s is slow in absolute terms. Whether MPS is
  poorly utilized *relative to other hardware* is **not measured here**, and no comparison is
  asserted. What matters for this decision is that **every scenario above is hours, not days,
  on hardware the project already has** — the slowest projection is ≈ 4.9–5.5 h. *(Revised
  2026-12-24: this read "even the worst case is bounded at roughly six hours". It is a
  projection at a rate measured under greedy decoding, not a bound.)*
* **Cost: $0.** No billing, no credits, no provisioning.

### 2. Google Colab GPU — **not recommended**

* **Memory:** a free-tier T4 has 16 GB. The model's **allocated** footprint was measured at
  ~14.5 GB in bf16 on MPS, which would leave ~1.5 GB for the KV cache over a 4,484-token prompt
  plus up to 8,192 generated tokens — and **peak memory was never measured**, so the real
  headroom is not known. Whether a completed generation fits is **unavailable**: not measured,
  and not safely estimable from an allocation figure.
* **T4 and bf16:** T4 is Turing (compute capability 7.5) and has **no native bfloat16
  support**. The existing T4 reference was produced in some precision the record does not
  state. Running bf16 on T4 means emulation or a dtype change, and a dtype change is a
  different experiment.
* **Reproducibility:** **poor.** Colab reassigns hardware between sessions, and the runtime's
  library versions move. The project's single worst reproducibility problem — the T4-versus-M4
  Pro divergence — originated on exactly this kind of ephemeral GPU.
* **Software:** would require installing the stack fresh per session.
* **Cost:** $0 on the free tier, with a queue and a session limit; Colab Pro is a paid
  subscription and is **not justified**.
* **Verdict:** more uncertainty, no measured benefit, and the same device class that produced
  the project's existing irreproducibility.

### 3. A higher-memory GPU (A100/H100 class, rented) — **not recommended; not needed**

* **Memory:** 40–80 GB would hold the model comfortably. No constraint.
* **Runtime: unavailable.** **Correction, 2026-12-23:** an earlier draft estimated "likely
  10–40×" the M4 Pro's throughput. **That figure had no measured basis and is withdrawn.** This
  model's throughput has never been measured on an A100- or H100-class GPU, neither the preprint
  nor the model card states inference throughput, and generation of this kind is latency-bound
  in ways that do not follow from peak FLOPS. **No speedup is claimed.**
* **The case does not depend on a speedup figure.** The experiment is bounded at roughly six
  hours on hardware the project already owns, at no cost, and a faster environment would
  shorten a run that is already short enough while introducing a third hardware and precision
  configuration to a project whose central unresolved engineering question is a
  two-configuration divergence.
* **It would require** downloading the weights to a new environment, installing CUDA torch,
  and introducing a **third** hardware/precision configuration to a project whose central
  unresolved engineering question is a two-configuration divergence.
* **Cost:** **unavailable as a committed figure** — it depends on the provider, the region and
  the instance, and no provider was consulted for this assessment. It is not $0, and $0 is
  this project's standing constraint.
* **Verdict:** justified only if the experiment grew to hundreds of generations, or if a
  deliberate CUDA-versus-MPS comparison were authorized — which is a different experiment and
  is not proposed here.

### 4. A Google Cloud TPU — **not recommended; no contribution to this experiment's endpoints identified**

* **Technical justification for *this* question: none identified.** The experiment is twelve
  generations from one prompt, and its endpoints — termination behaviour, cross-seed overlap,
  decoder sign agreement by rank depth — are properties of the model's outputs, not of the
  accelerator. Published TPU use is for **training** (512 v5p chips, PP §M.1.2); the preprint
  states nothing about released inference hardware.
* **Software compatibility:** would require a JAX or torch_xla path for this model.
  **torch_xla is excluded by this project's standing constraints**, and whether the released
  checkpoint runs under a TPU serving path at all is **unavailable** — PP documents training
  on TPU, not released inference.
* The project's own record (`docs/limitations.md:167`) already states that "TPU verification
  of CellGemma (Step 1.4) is incomplete, blocked on v6e capacity." That remains true and this
  phase does not change it.
* **Cost:** not $0, and against the standing $150 GCP cap and the $0 constraint.
* **Does a TPU contribute research value here?** **Correction, 2026-12-23:** an earlier draft
  answered with an unqualified "No" and asserted that a TPU would contribute no research value.
  That stated a judgement about scope as a fact. Precisely: **no contribution to P1, P2 or P3
  has been identified**, because those endpoints are indifferent to the accelerator. Whether
  this checkpoint can be served on a TPU is a real engineering question, and a TPU is the only
  way to answer it — but **it is a different question from the one this experiment asks**, and
  nothing in this phase bears on it.

## Recommendation

| Environment | Memory | Runtime for 12 runs | Reproducibility | Cost | Verdict |
|---|---|---|---|---|---|
| **Apple M4 Pro (MPS)** | **measured 14.53 GB allocated** (peak unmeasured); has run this model three times | **≈ 43–48 min** generation at the measured length, **≈ 4.9–5.5 h** projected if every sampled run reaches the budget, from the measured 4.27–4.73 tok/s. **Projections, not bounds** | **measured: identical token ids across two greedy repeats, one environment** | **$0** | **Recommended as the initial platform** |
| Colab GPU (T4) | **unavailable** whether a completed generation fits in 16 GB | unavailable | poor — ephemeral hardware, moving library versions | $0 free tier | Not recommended |
| Higher-memory GPU | ample | **unavailable** — no measured throughput for this model | good if pinned | **unavailable**, not $0 | Not recommended — not necessary for this question |
| Cloud TPU | unavailable | unavailable | unavailable | not $0 | **Not recommended** — no contribution to these endpoints identified |

**Recommended as the initial platform: the Apple M4 Pro already used for every Phase 3
artifact.** It is the lowest-cost environment with measured evidence of adequacy, on three
measured grounds: the model has loaded and generated on it three times at 14.53 GB allocated; a
completed generation took 216.71 s and 240.48 s; and two greedy runs at the same budget produced
**identical token ids** within that environment. It also keeps the new runs in the **same
environment** as the existing completed artifact, which is what makes them comparable with it —
a different device would reintroduce precisely the confound this project has not resolved.

**Total compute requirement:** model loading (**measured** at 13.9–16.5 s per load) plus twelve
completed generations, plus a few minutes of CPU for decoder analysis — the three reported
separately, not as one number. Generation alone, at the measured rate of 4.27–4.73 tokens/s:
**≈ 43–48 minutes** if the sampled runs match the measured greedy length, and **≈ 4.9–5.5 hours**
if every sampled run instead reaches the 8,192-token budget. **Neither figure is a bound**
(*corrected 2026-12-24* — the earlier "≈ 6 hours, which is the bound" is withdrawn): sampling
throughput is untested, so the rate underlying both projections may not hold. Memory ~14.5 GB
**allocated** (peak unmeasured). **$0.**

**Why neither accelerator is presently necessary.** The question this experiment asks — how this
model's generations behave across seeds, and how its decoder's sign agreement varies with rank
depth — is a question about model outputs. Those outputs are determined by the checkpoint, the
prompt, the decoding settings and the seed, none of which is a property of the accelerator. The
one accelerator-dependent risk this project does have, cross-device divergence, is made **worse**
by adding a third configuration, not better. A GPU or TPU would become necessary if the
experiment grew to hundreds of generations, or if cross-device reproducibility itself were the
question — and that is a different experiment, not authorized here.

## Pre-execution checks required before any run

1. **Read the serving context window** from the released configuration. PP §M.1.2's 16,384 is
   a *training* figure. A prompt of 4,484 plus a budget of 8,192 is 12,676; if the serving
   window is smaller, reduce the budget and record the reduction.
2. **Verify the prompt hash** (`f8285f27…`) and the pinned revision
   (`6212145e…`) before each run; abort on mismatch.
3. **Confirm free disk and memory** before the batch; record both.
4. **Confirm the weights are already present locally** from the earlier authorized work.
   **Downloading weights is not authorized by this phase**, and the experiment itself is not
   authorized.
