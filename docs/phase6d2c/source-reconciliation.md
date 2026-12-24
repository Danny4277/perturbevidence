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
  selection thresholds) and **Table A.2** (dataset-by-dataset QC rationale) are referenced in
  the preprint's text but **their contents are not rendered in the full-text HTML** — only
  their captions are. Two tables render in that page and both are resource tables (cell-line
  RRIDs and software RRIDs).
  **Correction, 2026-12-23: this is a limitation of the preprint's HTML, not of the project's
  knowledge.** Phase 6D.2A read **TR Table M.4** from the technical-report PDF and recorded its
  Nadig & Replogle row — pseudobulk k = 3, target library depth S = 12,142, DEG selection
  threshold Wilcoxon ≥ 3.7 — at `docs/phase6d2a/cellgemma-documentation-audit.md:92-94`. An
  earlier draft of this document said Table M.4 "could not be read" without that qualification,
  which was misleading. What genuinely remains unreadable is **Table A.2's per-screen QC regime
  assignment**, so whether the Nadig & Replogle K562 screen is a filtered screen or one that
  bypasses filtering is still unknown. The reconciliation of the 3.7 figure with PP §M.2.2's
  3.0–4.2 range, and the distinction between gene-selection and condition-level criteria, is in
  [training-and-validation-implications.md](training-and-validation-implications.md).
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
* **Verdict.** The clarification is **consistent with** the published methodology and adds the
  membership fact the methodology does not carry. It is CLAR, not PUB, and is cited as such
  everywhere in this phase. **It supports no reading of MYC's biology**: neither that the
  response was strong nor that the perturbation was inactive. See
  [training-and-validation-implications.md](training-and-validation-implications.md) §3.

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
* **OBS — and the shipped weights themselves agree with the code.** The first BatchNorm layer's
  `is_up` running statistics, read out of the released decoder and committed in
  `benchmarks/decoder_investigation/k562_myc_cell0.json`, are **mean 0.6205, sd 0.4853**.
  **Strengthened 2026-12-24:** the mean alone does not discriminate, since it shows range rather
  than definition. **The variance does.** A binary 0/1 feature at mean `μ` has variance
  `μ(1 − μ)`, so sd **0.48526** at this mean; a signed ±1 feature has variance `1 − μ²`, so sd
  **0.78421**. The stored sd of **0.4853** matches the binary prediction to four decimal places
  and is nowhere near the signed one. This is **numerical corroboration from the weights**,
  independent of both the clarification and the model card's prose. It is **not proof**: it
  does not independently establish the training encoding, exact population frequencies or rank
  indexing — see the assumptions recorded in
  [decoder-and-reference-assessment.md](decoder-and-reference-assessment.md). The project had
  these figures since v0.1.3 without recognising what they showed.
* **Verdict.** **This resolves the documented conflict in favour of the implementation.** The
  published description (PP §M.1.3, TR) and the released code (MC) disagree; the clarification
  states that the shipped weights match the code, and the weights' own BatchNorm **mean and
  variance together** corroborate it, without independently proving it. **Do not attribute this resolution to the preprint — the preprint documents
  the other encoding.**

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
* **A budget is a maximum, not a required output length.** `max_new_tokens=8192` caps a
  generation; it does not prescribe how many tokens an output has. This project's own records
  show the distinction directly: the same model and prompt produced 1,026 tokens under a budget
  of 8,192, terminating on `eos` with `hit_budget: false`. **No statement here treats 8,192 as
  an expected or required length.**
* **Verdict.** The figure is public (IMPL), as an example's default. The intent — that the
  decoder is *for* completed generations — is CLAR, and so is the team's own use of that
  maximum.

### D. The decoder was trained exclusively on full-length outputs, typically containing hundreds to more than 1,000 genes per direction

* **CLAR** — "exclusively", and the per-direction magnitude.
* **PUB — consistent, not quantified.** PP §M.1.3 states the decoder is trained "over
  ground-truth differential gene sequences" and "strictly on its respective training
  partition"; §M.1.1 describes the Residual Response Sequence as "of variable length
  determined by the number of responsive differential shifts". The preprint gives no typical
  gene count per direction, and the DEG selection thresholds that would bound it are in
  Table M.4, **which could not be read**.
* **OBS — corroborated in order of magnitude by the shipped weights.** The decoder's stored
  BatchNorm running means for the two list-length features are **1,021.94 (`n_up`)** and
  **624.74 (`n_down`)**, committed since v0.1.3. These are consistent with "hundreds to more
  than 1,000 genes per direction". **They bound a centre, not a support:** as
  `scripts/investigate_decoder.py` itself records, "means and variances do not give the training
  range or how often short lists occurred." **Nothing in this phase describes any list length
  as inside or outside a *validated* training range** — no such range is published or
  recoverable.
* **Verdict.** CLAR for the distribution as stated; OBS corroborates its order of magnitude. The
  preprint supports "trained on ground-truth full sequences" but does not state the
  distribution, so the magnitude is not cited to it.

### E. The decoder has no hard sign constraint; decoding a short truncated prefix can place the positive and negative list-length features far outside their training distribution, a likely explanation for the observed sign inversions

* **CLAR** — the explanation.
* **PUB — architecturally consistent.** PP §M.1.3 describes the MLP as emitting "an
  unconstrained raw residual shift δ̃res,g = MLP(BatchNorm([fg, xbase,g]))", with the
  non-negative exponential bounding applied to **expression**, not to the residual's sign.
  An unconstrained output and a sign constraint are mutually exclusive, so the absence of a
  sign constraint follows from the published architecture. The preprint makes no statement
  about truncation or out-of-distribution list-length features.
* **OBS — this project had already measured the sensitivity, in v0.1.3.**
  `scripts/investigate_decoder.py` experiment 4 holds the 25 genes, their within-direction ranks
  and their baselines fixed and varies **only** `n_up` and `n_down`: sign agreement moves 0/25 →
  1/25 → 9/25 → **25/25** as the pair rises from (16, 9) to (124, 76). **The sensitivity is
  measured; the clarification supplies the explanation for it.** Details, and the limitations
  the script records, are in
  [decoder-and-reference-assessment.md](decoder-and-reference-assessment.md) Part 3.
* **Verdict.** The *absence of a sign constraint* is PUB-supported. The *list-length
  sensitivity* is OBS, measured here before the clarification. The *training-distribution
  explanation* for that sensitivity is CLAR. The **deep-rank disagreement remains unexplained**
  by all three.

### F. Sampling with temperature 0.7 is recommended over greedy decoding, because greedy decoding has exhibited repeated genes

* **PUB — the temperature is published.** PP §M.1.2: "For evaluation, we run inference with
  CellGemma using **stochastic temperature sampling (T = 0.7)**."
* **IMPL — and it is the released default.** MC: `generate(prompt, temperature: float = 0.7,
  ...)` with `do_sample=True`.
* **CLAR — the rationale.** The preprint contains no occurrence of "greedy", no statement
  preferring sampling to greedy decoding, and no statement about repeated genes under greedy
  decoding. The repetition rationale is CLAR only.
* **Verdict.** **T = 0.7 is published as the evaluation setting (PP) and is both recommended
  and the default in the released example implementation (MC).** The *rationale* for preferring
  sampling to greedy decoding — repeated genes under greedy decoding — is **CLAR only**: the
  preprint contains no occurrence of "greedy" and no statement about repeated genes.
* **Correction, 2026-12-23, on this project's own inventory.** An earlier draft said every
  prediction this project holds was generated greedily. **That is wrong.** The committed
  `benchmarks/gpu_reference/sampled/` run was generated with `do_sample=true` and
  `temperature: 0.7`. What is true is that **the production *reference* is greedy**, that **both
  T4 runs used a 50-token budget**, and that **no committed run is both sampled and completed**.
  See [decoder-and-reference-assessment.md](decoder-and-reference-assessment.md) Part 2.

## Summary: what is public, what is not

| Clarification | In the public record? | What only the clarification establishes |
|---|---|---|
| A — MYC excluded by effect-size filtering | **Mechanism yes** — condition-level regimes and thresholds, PP §M.2.2; quarantine rule, PP §M.2.3; TR Table M.4's Wilcoxon 3.7 for this family | **The membership.** No list is published, and no reading of MYC's biology follows |
| B — 1/0 binary, zero-based ranks | **Contradicted** in PP §M.1.3 and TR; **matches** MC's released code; the weights' own `is_up` BatchNorm statistics — running mean **0.6205** with running sd **0.4853**, where a binary 0/1 feature at that mean implies sd `sqrt(mu(1-mu))` = **0.48526** and a signed ±1 feature implies `sqrt(1-mu^2)` = **0.78421** — corroborate 1/0 | **Which encoding the released weights were actually trained with**, and **rank indexing**, which the variance test cannot reach |
| C — 8,192 output tokens | **Yes** — MC's example default, which is a **maximum, not a required length** | **That the decoder is intended for completed generations**, and that this was the team's own budget |
| D — trained on full-length outputs | **Partly** — PP §M.1.3; the stored BatchNorm means (1,022 up, 625 down) corroborate the order of magnitude | **"Exclusively", and the stated per-direction distribution** |
| E — no hard sign constraint | **Yes** — "unconstrained raw residual shift", PP §M.1.3. The list-length sensitivity is **OBS**, measured here in v0.1.3 | **The training-distribution explanation** for that measured sensitivity. Deep-rank behaviour stays unexplained |
| F — temperature 0.7 over greedy | **Yes** — PP §M.1.2 reports T = 0.7 for evaluation; MC recommends it and defaults to it | **The rationale** for preferring sampling: repeated genes under greedy decoding |

Four of the six are substantially supported by the public record; one (B) is contradicted by
the published description and confirmed by the released code and by the weights' own
statistics; one (A) rests on correspondence for the fact that matters. **No clarification is
attributed to the preprint beyond what the preprint states.**

**What the maintainer clarification, and only it, establishes:** the actual encoding the
released decoder weights were trained with; that the decoder is intended for use on completed
generations; the generation budget the team itself used; and the rationale for preferring
sampling to greedy decoding. Everything else in the table above is public.

**Kept out of Git, as before:** personal correspondence, names, email addresses, and the
private inquiry draft at `docs/phase6d2a/maintainer-inquiry-draft.md`, which remains listed at
`.git/info/exclude:10` and uncommitted. The summary above is unattributed and published with
permission.
