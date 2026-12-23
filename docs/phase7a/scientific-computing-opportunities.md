# Scientific computing and accelerator opportunities

**No benchmark was run, no hardware was provisioned, no model was downloaded and no
accelerator was used for this document.** Everything marked *measured* comes from figures
already committed in this repository; everything else is explicitly marked *hypothetical*
and carries the experiment that would settle it.

## What the measurements already say

From `README.md` (private test deployment, 2026-12-10/11, a Linux container with a 3 GB
memory limit) and `docs/step6-deployment-testing.md`:

| Stage | Measured range | Share of a 151 s cold-start report | Bound by |
|---|---|---|---|
| Europe PMC, 4 queries | 20.8–35.8 s | ~24% | Network latency; **sequential requests** |
| Embedding ~98 abstracts | 26.9–42.9 s | ~18% | Local CPU |
| Gemini, 1 request | 45.1–130.8 s (45–230 s overall) | ~39% | A remote provider |
| Everything else | remainder | ~19% | Process startup, ranking, validation, rendering |
| **End to end** | **110–198 s** | | |

Local mock run (Apple M4 Pro, real Europe PMC retrieval and real EmbeddingGemma, no
Gemini): **98 papers ranked in 55 s, 1.07 GB peak**. Application process peak in the
hosted deployment: **1.68–1.78 GB**.

**The headline is unwelcome for an accelerator story and should be stated first: the
largest single term is a remote model this project does not run, and the second largest is
four sequential HTTP requests. No accelerator touches either.** Of a 151 s report, the
portion that any local compute change could affect is the ~27 s of embedding. The honest
ceiling for accelerating the application as it stands is **roughly 15–18% of wall time**.

The workloads where acceleration genuinely matters are the *research* workloads —
CellGemma generation and decoder analysis — and those are not in the application.

---

## Workload 1 — Embedding ~98 abstracts per report

**Measured.** 26.9–42.9 s on a shared hosted CPU; part of the 55 s local mock run. Batch
size 8 under runtime retrieval, 32 otherwise (`app/hosting_mode.py:55`,
`src/models/embeddings.py:102`). Model: `google/embeddinggemma-300m`, 300 M parameters,
~1.26 GB download.

**Bottleneck.** CPU matrix multiplication in a 300 M-parameter transformer over ~98 short
documents. Memory is not binding (1.07 GB peak locally against a 1.26 GB model).

**Scaling.** Linear in paper count at fixed batch size. Four queries × 25 results caps it
near 100 papers, so this does not grow unless *k*, the query count or the per-query cap
changes.

**Candidate optimizations.**
1. **Pass `device` explicitly.** `SentenceTransformerEmbedder` accepts `device` and the
   application never passes it, so sentence-transformers chooses — and **no report records
   what it chose**. On Apple Silicon that means MPS may or may not be in use and nobody can
   tell from the artifact. *Effort: hours.* This is a provenance fix first and a performance
   change second, and it should be done either way.
2. **Raise the runtime batch size from 8.** `scripts/check_embedding_batches.py` already
   exists to show that batch size changes neither the embeddings nor the selected evidence;
   the 8 was chosen for a 3 GB container, not measured as optimal. *Effort: hours, plus the
   check.*
3. **GPU or MPS execution.** A 300 M model on ~98 documents is a small job; a batch this
   size is plausibly dominated by model load and transfer rather than by compute, so the
   speedup may be far below the device's headline ratio. *Effort: days.*

**Justified?** **Operationally, modestly.** Best realistic case is ~20 s off a ~151 s
report — real, and not what makes the product feel different. Optimization 1 is justified
on provenance grounds alone.

**The experiment.** On one machine, embed the same committed 98-paper set at batch sizes
8/16/32/64 on CPU and on the available accelerator, five repetitions, reporting median
wall time, peak RSS and — using the existing checker — that the selected evidence and its
order are unchanged. Separate model-load time from encode time; without that split the
result is uninterpretable.

---

## Workload 2 — Europe PMC acquisition (four sequential queries)

**Measured.** 20.8–35.8 s for four queries.

**Bottleneck.** Network round trips, issued one after another in
`evidence.fetch_into_index`. No CPU is involved.

**Scaling.** Linear in query count. Phase 4's R2 proposes an explicit sort parameter, which
would not change the count.

**Candidate.** Run the four queries concurrently (`ThreadPoolExecutor`, four threads, or
async). Expected: ~24 s → roughly the slowest single query, perhaps 8–12 s. *Hypothetical.*

**Effort.** Days. Needs care: per-query error recording and incomplete-coverage semantics
must be preserved exactly, deterministic ordering of results must be preserved so the
retrieval plan stays a pure function, and Europe PMC should not be hit with bursts — four
parallel requests is polite, forty would not be.

**Justified?** **Yes — this is the best wall-time-per-unit-effort change in the
application**, and it is *not* an accelerator change. It is also the one most likely to be
noticed, because it shortens the part of the wait that happens before anything appears.

**The experiment.** Replay the four committed queries sequentially and concurrently,
ten repetitions each, median and p95 wall time; assert the returned paper set and the
resulting evidence selection are identical.

---

## Workload 3 — Vector store growth and ranking

**Measured.** Not separately measured; it disappears inside the 55 s local run.

**Bottleneck.** `VectorStore.add` does `np.vstack([self._vectors, new])` on every add, which
is O(n²) copying over a conversation or a growing index, and ranking is a
`(n × 768) @ (768,)` product per ranking text — about nine products over ~100 rows.

**Scaling.** Ranking is trivially linear and negligible below ~10⁴ papers. The `vstack`
pattern becomes measurable in the tens of thousands, which only index retrieval reaches.

**Candidate.** Pre-allocate and grow geometrically; batch all ranking texts into one
`(texts × dim) @ (dim × papers)` matmul. *Effort: hours.* **Hypothetical** — no measurement
shows this costs anything today.

**Justified?** **No, not now.** Worth doing when a conversation-scoped store or a large
on-disk index exists, and not before. Recording it here prevents it being discovered as a
surprise later.

---

## Workload 4 — Gemini generation

**Measured.** 45–230 s; the largest single term.

**Bottleneck.** A remote provider. **Nothing in this repository can accelerate it.**
Streaming would change perceived latency, not elapsed time.

**Justified?** Not applicable. Listed because any honest performance discussion of this
application has to name the term it cannot touch.

---

## Workload 5 — CellGemma generation (research, not in the application)

**Measured.** `benchmarks/phase3/`: one greedy run on an Apple M4 Pro, bf16, no
quantization, stopping at `<eos>` after 1,026 tokens (512 signed entries, 507 distinct
genes). The committed reference is a Tesla T4 run with `max_new_tokens=50`, torch 2.14.1+cu130,
transformers 5.24.0 (`run_info.json`).

**Bottleneck.** Autoregressive decoding of a ~4 B-parameter model: memory-bandwidth bound,
one token at a time, no batching across a single greedy generation.

**Scaling.** Linear in generated tokens. A 25-entry prediction costs 50 tokens; a
full-length one cost 1,026 — a twentyfold difference, which is exactly why the top-of-list
decoder behaviour was only resolved once a full-length run existed.

**Candidates.** Batch generation across many cells or perturbations (the one case with a
real accelerator argument — throughput, not latency); TPU v6e execution, which
`docs/limitations.md` records as blocked on hardware availability; KV-cache and
quantization work.

**Justified?** **Scientifically yes, and blocked.** The Phase 6D prerequisites and
Phase 6B's standing requirement mean no additional genuine prediction may be activated
before its token semantics are independently established. **Faster generation of
predictions that may not be activated has no scientific value.** The blocker is not
compute.

**The experiment.** Deferred by the same gate. When it is lifted: one perturbation, fixed
seed and settings, generated on each available device, comparing tokens exactly (not just
timing) — `docs/phase3/findings.md` already records that the T4 and M4 Pro runs differ in
membership, cause not established, which is itself the reason to compare outputs before
comparing speeds.

---

## Workload 6 — Decoder analysis (research)

**Measured.** `benchmarks/phase3/decoder_occurrences.csv` and `decoder_factorial.json`:
a factorial probe over list length, composition, rank and baseline, plus per-occurrence
decoding of a 512-entry list, all on CPU.

**Bottleneck.** A 13-dimensional input through BatchNorm and three 32-unit ReLU layers,
per gene. This is **trivially small**: the whole decoder is a few thousand parameters.

**Candidate.** Vectorize across genes and grid points with NumPy — probably already
effectively so.

**Justified?** **No.** The cost of this analysis is in designing and interpreting it, not
in running it. Accelerating it would be optimization theatre.

---

## Workload 7 — Report validation

**Measured.** Not separately; inside the ~19% "everything else".

**Bottleneck.** Regular expressions and substring matching over roughly twelve abstracts.
Milliseconds.

**Justified?** **No.** Named only so that the inventory is complete.

---

## Workload 8 — The test suite

**Measured.** 986 tests in **62 s** locally; in CI 979/7 in 87 s and 985/1 in 90–123 s.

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
| 2. Europe PMC concurrency | yes | **no** (I/O) | **yes — best value** | days |
| 1. Embedding device + batch | yes | yes | **device: yes** (provenance); speed: modest | hours–days |
| 8. Test parallelism | yes | no | marginal | hours |
| 9. Memory | yes | no | only if hosting resumes | days |
| 3. Vector store / ranking | no | no | not yet | hours |
| 5. CellGemma generation | yes | **yes, strongly** | **blocked scientifically** | weeks |
| 6. Decoder analysis | yes | no | no | — |
| 4. Gemini | yes | not possible | n/a | — |
| 7. Validation | no | no | no | — |

**The conclusion to carry into the roadmap.** This application is network- and
provider-bound, not compute-bound, and the honest accelerator story here is a short one:
the measured local compute is ~18% of a report, the one real accelerator workload
(CellGemma generation) is blocked for scientific reasons that compute cannot remove, and
the best available performance work — making four HTTP requests concurrent — involves no
accelerator at all. Writing it up any other way would be the kind of overstatement this
repository has consistently avoided.
