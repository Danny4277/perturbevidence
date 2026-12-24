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
| **Model memory after load** | **14.53 GB** MPS allocated (identical across all three runs) | same |
| Process peak RSS | 0.93–0.96 GB | same |
| **Load time** | **13.9 – 16.5 s** | the three runs |
| Prompt tokens | 4,484 | same |
| **Completed generation** | **1,026 tokens, terminating on `eos`** | `long8192_mps`, `long_repeat_mps` |
| **Generation wall time, completed run** | **216.71 s and 240.48 s** (4.73 and 4.27 tokens/s) | the two long runs |
| Generation wall time, 50-token run | 48.32 s (1.03 tokens/s — includes first-call warm-up) | `baseline50_mps` |
| Determinism within the environment | byte-identical token ids across the two long greedy runs | `reproduction_comparison.json` |
| Software | python 3.14.3, torch 2.15.0, macOS 15.6.1 arm64 | same |

**Peak memory is unavailable on this device**: `docs/phase3/findings.md:72` records that "MPS
exposes current, not peak, allocation, and the scripts sampled it only after load and after
generation." The 14.53 GB figure is current allocation after load, which is a sound estimate
of the resident model but not a measured peak.

Published hardware context, for reference only: CellGemma was **trained** on TPU v5p pods,
8×8×8 3D torus, 512 chips, bfloat16 activations with float32 master weights (PP §M.1.2). The
preprint states nothing about inference hardware requirements.

## The four environments

### 1. Apple M4 Pro — **recommended**

* **Memory:** measured 14.53 GB for the bf16 model. Fits in unified memory on a machine that
  has already run it three times.
* **Generation length:** measured — a completed generation for this exact prompt is 1,026
  tokens and terminates naturally well inside the 8,192 budget.
* **Runtime, measured basis → estimate:** ~16 s load (once) + ~217–240 s per completed
  generation. For 12 generations: **≈ 45–50 minutes of generation** plus one load, if the
  model is loaded once and reused. Sampling at T = 0.7 may terminate at a different length,
  so this is an estimate anchored on two measured greedy runs, not a measurement.
* **Software compatibility:** **already proven.** torch 2.15.0 + MPS ran this model, this
  prompt and this decoder to completion. No framework installation, no CUDA, no XLA.
* **Reproducibility:** measured — byte-identical greedy repeats within this environment.
  Seeds for sampled runs are settable in the same stack.
* **Accelerator utilization:** 4.3–4.7 tokens/s is slow in absolute terms and MPS will be
  poorly utilized compared with a datacentre GPU. **For 12 runs of ~1,000 tokens this does not
  matter** — the whole experiment is under an hour.
* **Cost: $0.** No billing, no credits, no provisioning.

### 2. Google Colab GPU — **not recommended**

* **Memory:** a free-tier T4 has 16 GB. **Estimated** to be marginal: the model occupies
  ~14.5 GB in bf16 by measurement, leaving ~1.5 GB for KV cache over a 4,484-token prompt plus
  up to 8,192 generated tokens. Whether it fits is **unavailable** — not measured, and
  plausibly not.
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
* **Runtime, estimated:** likely 10–40× the M4 Pro's tokens/s, so the whole 12-run experiment
  might take a few minutes of GPU time. **Estimated from general throughput expectations, not
  measured on this model.**
* **But the experiment is already under an hour on hardware that costs nothing.** Saving 45
  minutes is not worth provisioning.
* **It would require** downloading the weights to a new environment, installing CUDA torch,
  and introducing a **third** hardware/precision configuration to a project whose central
  unresolved engineering question is a two-configuration divergence.
* **Cost:** **unavailable as a committed figure** — it depends on the provider, the region and
  the instance, and no provider was consulted for this assessment. It is not $0, and $0 is
  this project's standing constraint.
* **Verdict:** justified only if the experiment grew to hundreds of generations, or if a
  deliberate CUDA-versus-MPS comparison were authorized — which is a different experiment and
  is not proposed here.

### 4. A Google Cloud TPU — **not recommended; no meaningful research value for this experiment**

* **Technical justification: none.** The experiment is 12 short generations of one prompt.
  TPUs are suited to large-batch or large-scale training; CellGemma was trained on 512 v5p
  chips, and nothing about **inference for a single prompt** calls for that.
* **Software compatibility:** would require a JAX or torch_xla path for this model.
  **torch_xla is excluded by this project's standing constraints**, and whether the released
  checkpoint runs under a TPU serving path at all is **unavailable** — PP documents training
  on TPU, not released inference.
* The project's own record (`docs/limitations.md:167`) already states that "TPU verification
  of CellGemma (Step 1.4) is incomplete, blocked on v6e capacity." That remains true and this
  phase does not change it.
* **Cost:** not $0, and against the standing $150 GCP cap and the $0 constraint.
* **Does a TPU contribute meaningful research value here? No.** It would answer a question
  nobody has asked — can this checkpoint be served on a TPU — at the cost of a third
  configuration, a forbidden framework and real money, while the scientific questions (P1, P2,
  P3) are entirely indifferent to the accelerator.

## Recommendation

| Environment | Memory | Runtime for 12 runs | Reproducibility | Cost | Verdict |
|---|---|---|---|---|---|
| **Apple M4 Pro (MPS)** | **measured 14.53 GB, fits** | **est. 45–50 min**, from measured 217–240 s/run | **measured byte-identical greedy repeats** | **$0** | **Recommended** |
| Colab GPU (T4) | est. marginal at 16 GB; **unavailable** whether it fits | unavailable | poor — ephemeral hardware | $0 free tier | Not recommended |
| Higher-memory GPU | ample | est. minutes | good if pinned | **unavailable**, not $0 | Not recommended — unnecessary |
| Cloud TPU | ample | unavailable | unavailable | not $0 | **Not recommended** — no research value here |

**Recommended: the Apple M4 Pro already used for every Phase 3 artifact.** It is the
lowest-cost environment that is scientifically adequate, and it is adequate for three
measured reasons: the model fits, a completed generation takes under four minutes, and greedy
runs reproduce byte-for-byte. It also keeps the experiment in the **same environment** as the
existing full-length artifact, which is what makes the new runs comparable with it — a
different device would reintroduce exactly the confound this project has not resolved.

**Estimated total compute requirement:** one model load (~16 s) plus 12 completed generations
at ~217–240 s each ≈ **45–50 minutes of wall time on one laptop**, ~14.5 GB of unified memory,
plus a few minutes of CPU for decoder analysis. **$0.**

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
