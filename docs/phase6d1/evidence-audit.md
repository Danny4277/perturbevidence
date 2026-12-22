# Phase 6D.1 — what the existing evidence establishes, and what it does not

Status: **audit only, 2026-12-22.** No inference was run, no model or dataset was downloaded,
no prediction was made and no measurement was compared. Everything here is either a restatement
of a result already committed to this repository, a reading of a committed artifact, or a
statement that something is unknown. Nothing previously completed was repeated.

## 1. Four categories that are not the same thing

The project has four kinds of evidence about CellGemma's predictions. They are listed in
increasing order of what they would license, and **each is established independently of the
others**: the first three can all hold while the fourth is absent, which is the present state.

### 1.1 Reproduced decoder arithmetic — *established*

Rebuilding the notebook's `k562` `ExpressionDecoder` on CPU from the published weights at the
pinned revision reproduces both committed runs' `predicted_expr` within `np.allclose` at
absolute tolerance `1e-4`
([decoder-direction-caveat.md](../decoder-direction-caveat.md)). The run's provenance sidecar
records that check with the decoder's file checksums.

**What it licenses.** That this repository computes the same numbers the published decoder
computes from the same inputs. It is a statement about arithmetic and file integrity.

**What it does not license.** Anything about whether those numbers describe a cell. A
faithful reimplementation of a function says nothing about the function's correctness.

### 1.2 Agreement between signed tokens and decoded residuals — *established, and conditional*

Measured in Phase 3 on a real naturally terminated 512-entry prediction
([phase3/findings.md](../phase3/findings.md)):

| Decoded set | Token sign vs residual sign |
|---|---|
| First 25 entries decoded alone (a 25-entry list) | 0 / 25 |
| The same 25 entries decoded inside the full list | 25 / 25 |
| The committed T4 reference's 25 genes, inside the full list | 25 / 25 |
| All 512 entries | 273 / 512 |
| Bottom quarter of each direction list | 0 / 64 (`+`), 0 / 64 (`−`) |

**What it licenses.** That the truncated 25-entry decode explains the reference's
top-of-list sign disagreement, and that the decoder's own list-length features drive it.

**What it does not license.** That the decoder is validated. Its signs collapse in the lower
half of a real list exactly as in synthetic ones, and the same gene decodes to a different
value at a different rank. Above all, **this is agreement between two components of one
model** — the language model's tokens and that model's own decoder. Internal consistency is
not biological correctness, and treating it as such is the specific error this audit exists to
prevent.

### 1.3 Consistency with measurements from a known training-data family — *established, and weak*

Phase 4 Track A ([phase4/findings.md](../phase4/findings.md)) compared the full-length
507-gene prediction against Replogle 2022 K562 CRISPRi pseudobulk:

* **325 of 437 measurable genes (74.4%)** directionally correct against the measured residual;
  375 / 437 (85.8%) against the change versus untreated control.
* A size- and composition-matched random signed list scores 0.5047 [0.4668, 0.5424]; **0 of
  1,000 draws** reach 74.4%. Permuting signs over the same genes: 0 of 1,000 at or above.
* **The advantage over CellGemma's own shipped baseline is six genes.** Against the clipped
  `max(0, control + mean_delta_global) − control` vector the token sign simply repeats the
  vector's direction on 412 of 437 genes; the two genuinely differ on 18. The net +11
  decomposes exactly as +6 from those 18 and +5 from 7 genes where the vector is exactly zero.
* **Ranking is poor and the negative result stands**: positive list P@10 0.20, P@25 0.12;
  negative list P@10 0.00, P@25 0.04.
* The production 25-entry reference scores 17/25 against the residual, with 4.9% of random
  draws at or above it — **not distinguishable from chance on 25 genes**.

**What it licenses.** That the inference pipeline works end to end and that signs attach to
the right genes rather than being shuffled.

**What it does not license.** Generalization. The dataset belongs to a family CellGemma's
model card lists under perturbation fine-tuning (*Nadig & Replogle Perturb-seq*, four cell
lines including K562), and the `k562` decoder is that dataset's decoder. The measured mean
shift and CellGemma's shipped mean-delta vector correlate at Spearman **0.9752**, which is the
quantitative form of the problem: the model is being scored against something it already
carries.

### 1.4 Independent biological validation — **not established, and not attempted**

No prediction from this project has been compared with a measurement that is known to lie
outside CellGemma's training data. Nothing in Phases 1–6C claims otherwise, and this phase
does not change it. Section 3 of
[independence-assessment.md](independence-assessment.md) states why it cannot be established
from anything available now.

## 2. What the documentation and artifacts actually support about prediction semantics

Each row is marked **recorded** (in a committed artifact, its provenance sidecar, or the model
documentation quoted in this repository), **derived** (measured here from recorded inputs) or
**unknown**. "Unknown" is not a gap to be filled by inference from another row.

### 2.1 Signed-token definitions

| Question | Status |
|---|---|
| A token's sign is the predicted residual relative to the dataset-wide mean-shift baseline | **recorded** — the model documentation quoted in [decoder-direction-caveat.md](../decoder-direction-caveat.md); the schema's `direction_reference` carries it |
| A `+` means expression rises relative to the **untreated control** | **unknown**. It does not follow: the baseline is the control plus the average response, so a token's sign and the change against control differ whenever the mean shift dominates |
| How a sign maps to a magnitude | **unknown** — the token carries no magnitude |
| Decoder-free direction check against control | **derived**: with `baseline = max(0, control + mean_shift)`, a token whose sign matches the gene's mean shift is on that side of the control. Holds for 23 of 25 reference tokens; `−VIM` and `+UROD` depend on magnitudes the tokens do not carry. **This is arithmetic on the prediction, not evidence about a cell** |

### 2.2 Perturbation-specific residuals

| Question | Status |
|---|---|
| The decoder's output is a residual, added to a baseline to give predicted expression | **recorded** |
| Decoder inputs: `is_up`, within-direction rank, the `+` and `−` list lengths, a task indicator, the gene's baseline | **recorded** |
| A residual depends on how many other entries were generated | **derived**: `+GYPB` first occurrence decodes to −0.1115 at 25 entries, +0.0311 at 128, +0.3737 at 512 |
| Whether any residual is quantitatively accurate | **unknown** — no decoded value has ever been compared with a measurement |
| Why signs reverse in the lower half of a long list | **unknown** |

### 2.3 Mean-shift baselines

| Question | Status |
|---|---|
| The baseline is the control cell plus the dataset-wide average response, floored at zero | **recorded** |
| The floor changes the value on 371 of 437 genes and the sign on 7 | **derived** (Phase 4) |
| CellGemma's shipped mean-delta vector vs the measured mean shift: Spearman 0.9752 | **derived** (Phase 4) |
| The exact normalization and units of the quantity the baseline is expressed in | **unknown** — see 2.6 |

### 2.4 Untreated-control expression changes

| Question | Status |
|---|---|
| `LFC = predicted_expr − control` as computed by the notebook | **recorded** |
| That this quantity is a log2 fold change in the usual sense | **unknown**. It is a difference of the decoder's expression-scale values; nothing recorded states the scale, and the name in the notebook is not evidence of the quantity |
| Token sign vs decoded LFC sign on the reference | **derived**: 11 of 25 (greedy), 13 of 25 (sampled). The LFC carries the mean shift, so disagreement is expected |

### 2.5 Gene vocabulary and identifier mapping

| Question | Status |
|---|---|
| Out-of-vocabulary or malformed tokens in the full-length prediction | **derived**: 0 of 512 entries |
| The full gene vocabulary, as a list, recorded anywhere in this repository | **unknown**. Phase 3 recorded a vocabulary size of 18,238 genes from the model's own files at assessment time; the list itself is not committed, and the artifact manifest schema has no vocabulary field (a Phase 6C limitation) |
| Identifier namespace of the tokens | **recorded as symbols** in every artifact; no Ensembl mapping is recorded |
| Symbol-version drift against measured data | **derived**: 995 measured symbols did not match by exact symbol in the Phase 3 assessment (e.g. `AARS` vs `AARS1`) |
| A symbol absent from a prediction versus one the model could not emit | **unknown, and unknowable without the vocabulary**. Every set metric in Phase 6C inherits this |

### 2.6 Decoder inputs, units, normalization and output representation

| Question | Status |
|---|---|
| The input features and the output arithmetic | **recorded** (2.2) |
| The decoder reproduces the committed runs to 1e-4 | **recorded** in the provenance sidecar |
| **Units** of the baseline, the residual and the predicted expression | **unknown**. No committed artifact, manifest or sidecar records a unit; the manifest schema has no units field |
| **Normalization** applied to the quantity the decoder was trained on | **unknown**, same |
| Whether two artifacts declaring `log2_fold_change` hold comparable numbers | **unknown**, and the reason every quantitative magnitude comparison is refused in Phase 6C |
| Decoder training-input statistics | **recorded**: stored BatchNorm running means of 1,022 (`+` length, SD 594), 625 (`−` length, SD 434), 489 (within-direction rank), and `is_up` true on 62.05% of training rows. A mean and an SD do not give the training range or how often short lists occurred |

### 2.7 Natural termination, truncation and repeated genes

| Question | Status |
|---|---|
| Natural termination | **derived**: one greedy run for this cell stopped at `<eos>` after 1,026 tokens with an 8,192 budget — 512 signed entries, 256 `+` and 256 `−`, signs strictly alternating |
| Whether natural termination means the list is biologically complete | **unknown, and not implied** |
| Repeated genes | **derived**: 5 repeats in 512 entries, each with the first occurrence's sign. The notebook keeps repeats as separate decoder inputs, so **the same gene decodes to different values at its two ranks** (`−WDR43`: −0.5876 at rank 1, +0.0053 at rank 152, where the second disagrees with its token) |
| Dangling sign before EOS | **derived**: 1 (`... -MARS2 +` then EOS); the notebook's parser drops it without comment |
| Truncation | **derived**: the committed 25-entry reference is the first 4.9% of that prediction's entries, and decoding it alone is what produced 0/25 sign agreement |
| Whether another cell or perturbation terminates at a similar length | **unknown** — one run, one cell, one configuration |
| Whether the released T4 reference is reproducible | **unknown**: an M4 Pro greedy run shares 22 of 25 genes with different membership in both direction lists (Spearman 0.992 over the shared genes). Hardware, kernels, software versions and the original run's unrecorded generation configuration all differ |

## 3. The rule this audit enforces

**Biological correctness is never inferred from agreement between components of the same
model.** Categories 1.1–1.3 are all internal or training-family evidence: the decoder against
the notebook, the decoder against the language model's tokens, and the model against data from
its own fine-tuning family. Each of the three can be fully satisfied by a model that has
learned its training distribution and generalizes to nothing. Only category 1.4 could
distinguish those cases, and it is absent.
