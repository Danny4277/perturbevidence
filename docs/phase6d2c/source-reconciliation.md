# Source reconciliation

Every claim this phase relies on, with where it came from. **Access date for all web
sources: 2026-12-23.** No model weights or datasets were downloaded; no inference was run.

## Evidence classes

Each claim below is tagged with exactly one class. The classes are not interchangeable and
the rest of this phase keeps them apart.

| Class | Meaning |
|---|---|
| **PUB** | Published technical documentation — the preprint or the technical report |
| **IMPL** | A released implementation example — the model card's own code |
| **CLAR** | Authorized maintainer clarification, received by direct correspondence and summarized with permission |
| **OBS** | This project's own experimental observation, from a committed artifact |
| **HYP** | A hypothesis or an unresolved question |

## Sources

| Key | Source | Location | Version / date | Accessed | Status |
|---|---|---|---|---|---|
| **PP** | Wang, E. *et al.*, *Predicting Transcriptional Responses to Diverse Perturbations with CellGemma*, bioRxiv | `https://www.biorxiv.org/content/10.64898/2026.12.02.770332v1` | v1, posted **2026-12-07**, DOI `10.64898/2026.12.02.770332`, CC-BY-NC 4.0 | 2026-12-23 | **Read in full this phase.** Abstract and full text retrieved. Section numbers below are the preprint's own (`M.*` = Methods, `A.*` = Appendix) |
| **MC** | CellGemma model card | `https://huggingface.co/google/cellgemma-e4b/raw/main/README.md` | No revision or last-updated date shown in the fetched content | 2026-12-23 | Read. 28,072 characters |
| **TR** | *Predicting Transcriptional Responses to Diverse Perturbations with CellGemma* (technical report PDF), dated 2026-12-01 | `https://storage.googleapis.com/deepmind-media/gemma/cellgemma-report.pdf` | sha256 `2f2e085527f7a0a925aa0cc0222b9aecd1cfa3628cf0afda2b332fe3b2c801ff` | Phase 6D.2A | **Not re-fetched this phase.** Quoted only as Phase 6D.2A recorded it |
| **CORR** | A member of the CellGemma team, by direct correspondence | — | Received before 2026-12-23 | — | **Summarized with permission.** Not quoted, not committed, not attributable to any named individual |

**The preprint is the primary scholarly citation for this work.** It is cited as
*Wang et al., bioRxiv 2026, DOI 10.64898/2026.12.02.770332*. The technical report and the
preprint are the same work in two forms; where both state something, the preprint is cited.

### What this phase could not access

* **Table M.4** (dataset curation and preprocessing parameters, including DEG response
  selection thresholds) and **Table A.2** (dataset-by-dataset QC rationale) are referenced
  in the preprint's text but **their contents are not rendered in the full-text HTML** —
  only their captions are. Two tables render in that page and both are resource tables
  (cell-line RRIDs and software RRIDs). So the per-dataset filtering regime for the
  Nadig & Replogle Perturb-seq K562 screen **could not be read**, and nothing here rests on it.
* The preprint's figures, including Figure A.4 (decoder reconstruction fidelity), were not
  inspected.
* The technical report PDF was not re-fetched; no claim new to this phase rests on it.

## Has the public documentation changed since Phase 6D.2A?

| Item | Phase 6D.2A | Now | Change |
|---|---|---|---|
| **PP full text** | "**not** readable during this session (the host returned HTTP 429), so nothing below rests on it" | Read in full on 2026-12-23 | **Yes — access, not content.** The preprint is now a usable primary source. This is the single largest difference, and most of this phase's published-source findings come from it |
| PP posting date | not recorded | posted 2026-12-07 | Newly recorded. The DOI string carries `2026.12.02`; the posted date is 2026-12-07 |
| MC decoder example | `is_up` of `1.0`/`0.0`, rank from a zero-based enumeration | unchanged — verbatim `for is_up, g_list in ((1.0, up), (0.0, down)): for rank, g in enumerate(g_list):` | No change |
| MC generation defaults | not recorded as such in the audit table | `generate(prompt, temperature: float = 0.7, max_new_tokens: int = 8192)` with `do_sample=True` | **Newly recorded here.** `docs/limitations.md` already stated "the official notebook says to use 8192 for full predictions", so the 8,192 figure was known; the `temperature=0.7` default was not recorded in the Phase 6D.2A audit table |
| MC revision metadata | no revision or last-updated date in fetched content | same | No change — the model card still cannot be pinned by its own content |

No first-party source was found to have been edited since Phase 6D.2A. The change is that
one previously unreadable source is now readable.

## Claim-by-claim reconciliation of the authorized clarifications

The six authorized clarifications, each checked against what the public record actually says.

### A. MYC knockdown in K562 was excluded during effect-size filtering, belonging to neither the K562 training partition nor the held-out perturbation split

* **CLAR** — the membership statement itself.
* **PUB — the mechanism is documented.** PP §M.2.2, *Differential Expression Analysis and
  Quality Filtering*: conditions are filtered across two QC regimes so as "to prevent
  inactive conditions (such as sub-therapeutic doses or non-functional guide RNAs) from
  producing identity mappings"; "filtered screens require conditions to pass calibrated
  Wilcoxon effect scores (3.0 to 4.2) or absolute LFCs (LFC 2.0) to isolate genuine
  transcriptional shifts, whereas targeted screens and standardized benchmarks bypass
  filtering." The dataset-by-dataset rationale is in Table A.2, **which could not be read**.
* **PUB — the quarantine rule is documented.** PP §M.2.3 and the split-harmonization text:
  "All single-gene or combinatorial test targets from Virtual Cell Challenge or Norman
  Combinatorial CRISPRa, plus the held-out Nadig & Replogle Perturb-seq knockdown pool, are
  quarantined into the test partition across all four Nadig & Replogle Perturb-seq cell
  lines to reduce cross-dataset leakage into Nadig & Replogle Perturb-seq training."
* **Not published:** no membership list. The preprint names no perturbation as excluded,
  and gives no MYC effect size or per-condition threshold.
* **Verdict.** The clarification is **consistent with** the published methodology and adds
  the membership fact the methodology does not carry. It is CLAR, not PUB, and is cited
  as such everywhere in this phase.

### B. The released expression decoders were trained with binary directional features using 1/0 encoding and zero-based ranks, matching the model card implementation

* **CLAR** — which encoding the released **weights** were fitted against.
* **PUB says the opposite about the description.** PP §M.1.3, *Feature Representation and
  Reconstruction Architecture*: "we construct a 12-dimensional feature vector fg composed
  of four sequence-level DEG features (**directional sign +1 or −1**, predicted **rank
  position rg ∈ {1, 2, ...}**, and total predicted DEG counts Nup, Ndown) alongside an
  8-dimensional one-hot encoding of the conditioning task type". This is the same ±1 /
  one-based description Phase 6D.2A recorded from TR, now confirmed in the preprint.
* **IMPL agrees with the clarification.** MC's released example builds
  `[is_up, float(rank), float(len(up)), float(len(down))] + task_oh` from
  `for is_up, g_list in ((1.0, up), (0.0, down))` and `for rank, g in enumerate(g_list)` —
  binary 1/0 and zero-based.
* **Verdict.** **This resolves the documented conflict in favour of the implementation.**
  The published description (PP §M.1.3, TR) and the released code (MC) disagree; the
  clarification states that the shipped weights match the code. **Do not attribute this
  resolution to the preprint — the preprint documents the other encoding.**

### C. The expression decoder is intended for completed generations; the team used a maximum of 8,192 output tokens

* **CLAR** — the intent ("for completed generations").
* **IMPL** — the figure is public: MC's `predict(..., max_new_tokens: int = 8192)` and
  `generate(prompt, temperature: float = 0.7, max_new_tokens: int = 8192)`. This project
  already recorded it: `docs/limitations.md` says "the official notebook says to use 8192
  for full predictions".
* **PUB — not stated.** The preprint gives no output-token budget. Its only token-window
  figure is a **training** parameter: "dense sequence packing with a maximum context window
  of 16,384 tokens" (§M.1.2, *Training Setup and Hardware Infrastructure*). That is not an
  output budget and must not be quoted as one.
* **Verdict.** Figure public (IMPL); intent CLAR.

### D. The decoder was trained exclusively on full-length outputs, typically containing hundreds to more than 1,000 genes per direction

* **CLAR** — "exclusively", and the per-direction magnitude.
* **PUB — consistent, not quantified.** PP §M.1.3 states the decoder is trained "over
  ground-truth differential gene sequences" and "strictly on its respective training
  partition"; §M.1.1 describes the Residual Response Sequence as "of variable length
  determined by the number of responsive differential shifts". The preprint gives no typical
  gene count per direction, and the DEG selection thresholds that would bound it are in
  Table M.4, **which could not be read**.
* **Verdict.** CLAR. The preprint supports "trained on ground-truth full sequences" but does
  not state the distribution, so the magnitude is cited to CORR only.

### E. The decoder has no hard sign constraint; decoding a short truncated prefix can place the positive and negative list-length features far outside their training distribution, a likely explanation for the observed sign inversions

* **CLAR** — the explanation.
* **PUB — architecturally consistent.** PP §M.1.3 describes the MLP as emitting "an
  unconstrained raw residual shift δ̃res,g = MLP(BatchNorm([fg, xbase,g]))", with the
  non-negative exponential bounding applied to **expression**, not to the residual's sign.
  An unconstrained output and a sign constraint are mutually exclusive, so the absence of a
  sign constraint follows from the published architecture. The preprint makes no statement
  about truncation or out-of-distribution list-length features.
* **OBS — this project measured the effect.** See
  [decoder-and-reference-assessment.md](decoder-and-reference-assessment.md).
* **Verdict.** The *absence of a sign constraint* is PUB-supported. The *truncation
  explanation* is CLAR, and remains a **hypothesis** for the rank-depth behaviour: it
  predicts the prefix result, and the deeper-rank disagreement is not accounted for by it.

### F. Sampling with temperature 0.7 is recommended over greedy decoding, because greedy decoding has exhibited repeated genes

* **PUB — the temperature is published.** PP §M.1.2: "For evaluation, we run inference with
  CellGemma using **stochastic temperature sampling (T = 0.7)**."
* **IMPL — and it is the released default.** MC: `generate(prompt, temperature: float = 0.7,
  ...)` with `do_sample=True`.
* **CLAR — the rationale.** The preprint contains no occurrence of "greedy", no statement
  preferring sampling to greedy decoding, and no statement about repeated genes under greedy
  decoding. The repetition rationale is CLAR only.
* **Verdict.** **T = 0.7 is published and is the released default.** This project's
  committed reference was generated **greedily**, which diverges from both. The rationale is
  CLAR.

## Summary: what is public, what is not

| Clarification | Mechanism / figure in the public record? | Membership / intent / rationale |
|---|---|---|
| A — MYC excluded by effect-size filtering | **Yes** — filtering regimes and thresholds, PP §M.2.2; quarantine rule, PP §M.2.3 | **CLAR only** — no membership list is published |
| B — 1/0 binary, zero-based ranks | **Contradicted** in PP §M.1.3 and TR; **matches** MC's released code | **CLAR** resolves it in favour of the code |
| C — 8,192 output tokens | **Yes** — MC's `max_new_tokens=8192` (already in `docs/limitations.md`) | "Intended for completed generations" is CLAR |
| D — trained on full-length outputs | **Partly** — PP §M.1.3 training description | "Exclusively", and hundreds to >1,000 per direction, are CLAR |
| E — no hard sign constraint | **Yes** — "unconstrained raw residual shift", PP §M.1.3 | The truncation explanation is CLAR, and stays a hypothesis |
| F — temperature 0.7 over greedy | **Yes, published and default** — PP §M.1.2, MC | The greedy-repetition rationale is CLAR |

Four of the six are substantially supported by the public record; one (B) is contradicted by
the published description and confirmed by the released code; one (A) rests on
correspondence for the fact that matters. No clarification is attributed to the preprint
beyond what the preprint states.
