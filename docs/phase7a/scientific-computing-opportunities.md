# Scientific computing and accelerator opportunities

**No benchmark was run, no hardware was provisioned, no model was downloaded and no
accelerator was used for this document.** Everything marked *measured* comes from figures
already committed in this repository; everything else is explicitly marked *hypothetical*
and carries the experiment that would settle it.

## Deployment observations

The [deployment log](../step6-deployment-testing.md#measurements) records five
runs in a 3 GB Linux container. Durations below are seconds. Coverage counts
successful queries. The last column counts Gemini requests including retries.

| Run | Coverage | Papers | Total | Europe PMC | Embedding | Ranking | Gemini | Requests |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Before fixes, cold | 2/4 | 49 | 335 | 44.9 | 22.5 | 0.7 | 229.6 | 1 |
| Before fixes, loaded | 1/4 | 25 | 138 | 48.8 | 11.6 | 0.6 | 76.7 | 2 |
| After fixes, shared cold | 4/4 | 98 | 151 | 35.8 | 26.9 | 0.5 | 59.3 | 2 |
| After fixes, personal | 4/4 | 98 | 110 | 20.8 | 42.9 | 0.7 | 45.1 | 1 |
| After fixes, shared in same process | 4/4 | 98 | 198 | 24.4 | 41.8 | 0.9 | 130.8 | 1 |

Use the logged totals. The final status box showed 200 s. The 151 s run included
about 28 s for model download and load. The personal run's roughly 32 s load was
in an earlier outage check. Pre-fix runs had incomplete coverage. These are individual
observations with different startup costs, coverage and attempt counts. The 110–198 s
range describes the three complete-coverage runs only. No latency distribution or
controlled cache, provider or device comparison follows.

Gemini was the longest stage in all three complete runs. Search took longer than
embedding in the 151 s run and less in the other two. Eliminating just the 26.9 s
embedding stage in the 151 s case would save at most 17.8% of that run with all
other times fixed. The corresponding stage shares were 39.0% and 21.1% in the
110 s and 198 s runs. A separate local mock-provider run with live retrieval and
embedding ranked 98 papers in 55 s with 1.07 GB peak memory.

---

## Workload 1 — Embedding ~98 abstracts per report

**Measured.** 26.9–42.9 s on a shared hosted CPU; part of the 55 s local mock run. Batch
size 8 under runtime retrieval, 32 otherwise (`app/hosting_mode.py:55`,
`src/models/embeddings.py:102`). Model: `google/embeddinggemma-300m`, 300 M parameters,
~1.26 GB download.

**Hypothesis.** Profile model load, batching, transfer and encoding separately.
The reference runtime plan can return up to 100 records before deduplication.
Changing the final selection depth alone does not increase that fetch limit. A
saved local index can contain more papers.

**Candidate optimizations.**

1. **Record the resolved embedding device.** An automatic device request leaves
   the actual choice unknown in current reports. Read the device from the loaded
   model where available, otherwise record unknown. Changing the device policy
   would be a separate experiment.
2. **Raise the runtime batch size from 8.** `scripts/check_embedding_batches.py` already
   exists to show that batch size changes neither the embeddings nor the selected evidence;
   the 8 was chosen for a 3 GB container, not measured as optimal. *Effort: hours, plus the
   check.*
3. **GPU or MPS execution.** A 300 M model on ~98 documents is a small job; a batch this
   size is plausibly dominated by model load and transfer rather than by compute, so the
   speedup may be far below the device's headline ratio. *Effort: days.*

**Priority.** Provenance first. No device speedup was measured.

**The experiment.** On one machine, embed an authorized fixed paper set at batch sizes
8/16/32/64 on CPU and on the available accelerator, five repetitions, reporting median
wall time, peak RSS and — using the existing checker — that the selected evidence and its
order are unchanged. Separate model-load time from encode time; without that split the
result is uninterpretable.

---

## Workload 2 — Europe PMC acquisition (four sequential queries)

**Measured.** 20.8–35.8 s for four queries.

**Candidate.** The current loop issues queries sequentially. Bounded concurrency
could overlap waiting time. A change from roughly 24 s to 8–12 s is an untested
scenario. Service limits, retries, contention and the slowest query could erase it.

**Experiment.** Compare sequential and bounded execution on identical offline
responses, including out-of-order completion, duplicates, failures, rate limits,
timeouts and partial coverage. Restore query order before insertion and compare
error records, deduplicated paper order, scores and selected IDs. Preserve the
request cap and deadline. Live comparisons would need separate approval and
service-limit review. Report latency and coverage together. Offline timings alone
cannot establish a live speedup. Estimated effort is several days.

---

## Workload 3 — Vector store growth and ranking

**Measured.** Ranking took 0.5–0.9 s on the three 98-paper runs. The log does
not isolate vector growth.

**Bottleneck.** `VectorStore.add` does `np.vstack([self._vectors, new])` on every add, which
potentially quadratic copying for repeated small additions. Ranking scores each
ranking text against indexed vectors. Profile with larger stores before assuming
either operation dominates.

**Candidate.** Pre-allocate and grow geometrically; batch all ranking texts into one
`(texts × dim) @ (dim × papers)` matmul. *Effort: hours.* **Hypothetical** — no measurement
shows this costs anything today.

**Justified?** **No, not now.** Worth doing when a conversation-scoped store or a large
on-disk index exists, and not before. Recording it here prevents it being discovered as a
surprise later.

---

## Workload 4 — Gemini generation

**Measured.** 45.1–130.8 s for one or two requests across the three post-fix
runs. The 229.6 s observation came from an earlier incomplete-coverage run.
Track attempts, output length, provider latency and time to first display separately
before proposing a change. Faster local hardware cannot speed up remote execution.

---

## Workload 5 — CellGemma generation (research, not in the application)

**Measured.** `benchmarks/phase3/`: one greedy run on an Apple M4 Pro, bf16, no
quantization, stopping at `<eos>` after 1,026 tokens (512 signed entries, 507 distinct
genes). The committed reference is a Tesla T4 run with `max_new_tokens=50`, torch 2.14.1+cu130,
transformers 5.24.0 (`run_info.json`).

**Scope.** Autoregressive decoding is a plausible accelerator workload. The two
runs differ in token budget and hardware. Their lengths alone cannot establish
linear runtime scaling, a device effect or a shared prediction prefix.

**Candidates.** Batch generation across many cells or perturbations (the one case with a
real accelerator argument — throughput, not latency); TPU v6e execution, which
`docs/limitations.md` records as blocked on hardware availability; KV-cache and
quantization work.

**Priority.** Defer benchmarking. The application loads precomputed results.
A faster generator would leave the Phase 6B activation rule unchanged.

**Possible future experiment, subject to separate authorization.** Use one perturbation, fixed
seed and settings, generated on each available device, comparing tokens exactly (not just
timing) — `docs/phase3/findings.md` already records that the T4 and M4 Pro runs differ in
membership, cause not established, which is itself the reason to compare outputs before
comparing speeds.

---

## Workload 6 — Decoder analysis (research)

**Measured.** See `benchmarks/phase3/long8192_mps/decoder_occurrences.csv` and the
decoder factorial probe over list length, composition, rank and baseline, plus per-occurrence
decoding of a 512-entry list, all on CPU.

**Bottleneck.** A 13-dimensional input through BatchNorm and three 32-unit ReLU layers,
per gene. This is **trivially small**: the whole decoder is a few thousand parameters.

**Candidate.** Vectorize across genes and grid points with NumPy — probably already
effectively so.

**Justified?** **No.** The cost of this analysis is in designing and interpreting it, not
in running it. Accelerating it would be optimization theatre.

---

## Workload 7 — Report validation

**Measured.** Validation took less than 0.1 s in each logged run. The checks
include string matching against cited abstracts.

**Justified?** **No.** Named only so that the inventory is complete.

---

## Workload 8 — The test suite

**Measured.** 986 tests in **about a minute** locally; in CI 979/7 in 87 s and 985/1 in 90–123 s.

**Bottleneck.** Process startup and I/O, not computation; the hashing embedder and mock
provider keep real models out.

**Candidate.** `pytest-xdist` across cores. *Hypothetical:* perhaps 62 s → 20 s on a
multi-core machine.

**Justified?** **Marginally, and it is the cheapest item here.** A minute is not painful;
four CI jobs each paying it is mildly so. *Effort: hours.* Caveat: the network guard and
any state-sharing fixtures must be checked under parallel execution.

---

## Workload 9 — Memory

**Measured.** Application peak 1.68–1.78 GB hosted, 1.07 GB for the local mock run; the
container's own counter reached its 3 GB limit while the application stayed near 1.8 GB,
with no confirmed out-of-memory restart. The model is ~1.26 GB.

**Bottleneck.** One EmbeddingGemma instance per process. Everything else — ~100 papers ×
768 float32, roughly 300 KB — is noise.

**Candidates.** Quantize the embedding model; share one instance across workers; unload it
between reports (and pay the reload). All *hypothetical*.

**Justified?** **Only if hosting resumes on a small container.** For a local install, 1.8 GB
is unremarkable. Note that quantizing the embedder would change the embeddings and
therefore the ranking, so it is an evaluation question, not a configuration change — and
the reserved question sets are spent.

---

## Summary

| Workload | Measured? | Accelerator-relevant | Justified now | Effort |
|---|---|---|---|---|
| 2. Europe PMC concurrency | sequential only | no | test offline first | days |
| 1. Embedding device + batch | stage only | yes | record device | hours–days |
| 8. Test parallelism | serial only | no | marginal | hours |
| 9. Memory | yes | no | only if hosting resumes | days |
| 3. Vector store / ranking | ranking only | no | defer | hours |
| 5. CellGemma generation | separate runs | yes | defer | weeks |
| 6. Decoder analysis | yes | no | no | — |
| 4. Gemini | yes | not possible | n/a | — |
| 7. Validation | yes | no | no | — |

Keep the measured times alongside their conditions. Record the resolved embedding
device first. Treat query concurrency, batch changes and follow-up reuse as separate
hypotheses. Each needs a correctness check as well as a timing comparison.
