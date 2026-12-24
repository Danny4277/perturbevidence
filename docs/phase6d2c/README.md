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
| **A** | MYC knockdown in K562 was excluded during effect-size filtering. It belongs to neither the K562 training partition nor the held-out perturbation split | The filtering mechanism and thresholds are published; **the membership is not** |
| **B** | The released expression decoders were trained with binary directional features using 1/0 encoding and zero-based ranks, matching the model card implementation | The published prose says ±1 and one-based; **the released code says 1/0 and zero-based**. The clarification resolves this in favour of the code |
| **C** | The expression decoder is intended for completed generations; the team used a maximum of 8,192 output tokens | **8,192 is the released default** in the model card. The intent is the clarification |
| **D** | The decoder was trained exclusively on full-length outputs, typically hundreds to more than 1,000 genes per direction | Consistent with the published training description; **the magnitude is not published** |
| **E** | The decoder has no hard sign constraint; decoding a short truncated prefix can place the list-length features far outside their training distribution, a likely explanation for the observed sign inversions | The **unconstrained output is published**. The truncation explanation is the clarification, and remains a hypothesis |
| **F** | Sampling at temperature 0.7 is recommended over greedy decoding, because greedy decoding has exhibited repeated genes | **T = 0.7 is the published evaluation setting and the released default.** The repetition rationale is the clarification |

Four are substantially supported by the public record; B is contradicted by the published
prose and confirmed by the released code; A rests on correspondence for the fact that matters.

## Documents

| File | What it covers |
|---|---|
| [source-reconciliation.md](source-reconciliation.md) | Every source, with version and access date; the evidence classes; claim-by-claim reconciliation of all six clarifications; what could not be accessed; whether the public documentation changed since Phase 6D.2A |
| [scientific-claims-audit.md](scientific-claims-audit.md) | Thirty repository statements, each classified across the six categories, with file, statement, source and recommended action |
| [training-and-validation-implications.md](training-and-validation-implications.md) | Training membership, held-out membership, perturbation-level exclusion, dataset-family overlap, exposure through other sources, independent measurements, and selection bias; and the effect on the Phase 4 analysis |
| [decoder-and-reference-assessment.md](decoder-and-reference-assessment.md) | The encoding conflict and its resolution; this project's implementation checked line by line; the five generation artifacts kept distinct; verdicts A–F on the current reference |
| [generation-experiment-protocol.md](generation-experiment-protocol.md) | The proposed Phase 6D.3 design: conditions, seeds, controls, parameters, recording rules, endpoints, uncertainty, and a reference-selection policy fixed before any outcome is seen |
| [compute-feasibility.md](compute-feasibility.md) | M4 Pro, Colab GPU, higher-memory GPU and Cloud TPU, with measured figures separated from estimates and from what is unavailable |
| [recommendations.md](recommendations.md) | What this phase changed, what is proposed for separate approval, what is refused, whether research-only inference is justified, and the blockers |

## What was resolved

1. **MYC/K562's membership** — neither the training partition nor the held-out split (CLAR).
2. **The ±1-versus-1/0 encoding conflict** — the released weights match the model card's
   code, which is what this project has always used (CLAR + IMPL).
3. **The decoder's intended input** — completed generations, not truncated prefixes (CLAR).
4. **The truncation hypothesis for the 0/25 prefix inversion** — supported by an authorized
   clarification and consistent with the published unconstrained architecture.
5. **Released generation practice** — sampling at T = 0.7 with a budget of 8,192, published
   and default. This project's reference diverges on both counts.
6. **The filtering methodology** — Wilcoxon effect scores 3.0 to 4.2 or |LFC| ≥ 2.0 for
   filtered screens, with the documented purpose of removing *inactive* conditions (PUB).
7. **A plain count error** — the Phase 6C comparison examples are eleven, not eight.

## What remains unresolved

1. **Why decoder signs collapse at deep ranks** in a completed generation — 273/512 overall,
   0/64 in each direction list's bottom quarter. **Unexplained by every source read.** The
   truncation explanation cannot cover it.
2. **Why MYC/K562 was excluded, and at what effect size.** Table M.4 and Table A.2 do not
   render in the preprint's HTML, so the per-screen QC regime is unknown.
3. **Possible exposure to MYC through pretraining, other screens or PPI priors.**
4. **The generative vocabulary's membership**, and its relationship to the committed
   18,238-symbol decoder order.
5. **Whether any qualifying independent dataset exists.** Phase 6D.2B remains blocked.
6. **The T4 reference's termination reason**, never recorded.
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

## Historical record

Prior findings are preserved as written. Where a statement about *what is currently known* has
been overtaken, this phase adds a dated note pointing forward rather than rewriting the
statement — including in `docs/phase6d2a/`, whose conclusion that the encoding was "not
stated" and the membership "unknown" was **accurate on its date and remains the correct record
of what the public sources said.**
