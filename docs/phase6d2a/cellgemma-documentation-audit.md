# Phase 6D.2A — audit of authoritative CellGemma documentation

Status: **documentation research only, 2026-12-22.** No model, decoder, tokenizer or dataset file
was downloaded; no inference was run; no maintainer was contacted. The only files retrieved were
public *documents* — a model card, three Google pages and the technical report PDF — read outside
this repository and not committed.

## Sources, with what each is

| Key | Source | URL | What it is |
|---|---|---|---|
| **MC** | CellGemma model card | `https://huggingface.co/google/cellgemma-e4b` (and its `raw/main/README.md`) | First-party model card for the released checkpoint. Shows no revision or commit hash and no last-updated date in its fetched content |
| **TR** | *Predicting Transcriptional Responses to Diverse Perturbations with CellGemma*, dated 2026-12-01 | `https://storage.googleapis.com/deepmind-media/gemma/cellgemma-report.pdf` | The first-party technical report. sha256 `2f2e085527f7a0a925aa0cc0222b9aecd1cfa3628cf0afda2b332fe3b2c801ff`, 18,031,525 bytes, read as text. Section numbers below are the report's own (`M.*` = Methods) |
| **PP** | The same work as a preprint | `https://www.biorxiv.org/content/10.64898/2026.12.02.770332v1` | Linked from the launch blog. Europe PMC record `PPR1036669`, licence `cc by-nc`. Its full text was **not** readable during this session (the host returned HTTP 429), so nothing below rests on it |
| **DOC** | Model-card documentation page | `https://gemma.ai/models/cellgemma/model-card/` | First-party, substantially the same content as MC |
| **BLOG** | Launch blog, dated 2026-12-01 | `https://blog.google/innovation-and-ai/models-and-research/google-deepmind/cellgemma/` | First-party announcement |
| **DM** | DeepMind model page | `https://deepmind.google/models/gemma/cellgemma/` | First-party summary |
| **HFD** | Community discussions on the model repository | `https://huggingface.co/google/cellgemma-e4b/discussions` | **Not first-party.** 41 open threads. No reply carries a Google or DeepMind organisation badge; the one account that answers in the model's voice writes of "the CellGemma team" in the third person, so **no statement there is treated as a maintainer answer** anywhere in this audit |

**No CellGemma-specific code repository, issue tracker or maintainer contact channel is published.**
MC links the generic `https://github.com/google-gemma` organisation; BLOG gives a collaboration
interest form; TR names corresponding authors with addresses on its first page. There is no
first-party channel for technical questions other than the discussions board and those addresses.

## The eleven questions

Classifications are the ones the authorization defines: **explicitly documented**, **supported by
available evidence**, **inferred but unverified**, **unknown**, **conflicting evidence**. An
inference is never promoted to a documented fact, and an absence is never reported as a finding
about biology.

### 1. Signed-token semantics — **explicitly documented** (generative side); **conflicting evidence** (decoder feature encoding)

TR §M.1.1, Equation (M.8) and its surrounding text: expressed genes "are ranked by absolute
residual magnitude", genes with "positive residual shifts (𝛿res,𝑔 > 0) receive a + prefix", and
"downregulated residuals (𝛿res,𝑔 < 0) receive a − prefix", interleaved into a "signed, alternating
Residual Response Sequence of variable length". When the two directions are unequal in length,
"once the minority direction is exhausted, the remaining genes from the predominant direction are
appended consecutively as unipolar signed tokens". MC says the same in one line: "`+GENE` for
upregulated, `-GENE` for downregulated", "relative to the mean-shift prediction".

So the sign is the sign of the residual against the serialized baseline state, and the rank is the
order of |residual|. That is the model-side definition this project's protocol needed.

**The conflict is one level down.** TR §M.1.3 describes the decoder's feature vector as carrying a
"directional sign +1 or −1" and a "predicted rank position 𝑟𝑔 ∈ {1, 2, . . . }". MC's own worked
example builds the same feature vector with an `is_up` flag of `1.0` or `0.0` and a rank taken from
a zero-based enumeration. Both are first-party, and they are not the same encoding. Which one the
released decoder weights were fitted against is **not stated**, and this project's decoded values
were produced with the model card's encoding.

### 2. Residual definition — **explicitly documented**

TR §M.1.1, Equation (M.2): `y_pert = max(0, x_ctrl + Δ̄) + δ_res`, and "defining the reference
baseline state as `x_base = max(0, x_ctrl + Δ̄)`, the target residual vector is `δ_res = y_pert −
x_base`". TR §M.1.3 repeats it as the decoder's ground truth: "𝛿res,𝑔 = 𝑦pert,𝑔 − 𝑥base,𝑔 is the
ground-truth expression shift from the reference baseline".

The clip is therefore part of the **baseline state**, not of the shift vector, and the residual is
defined against a clipped, averaged reference — which is exactly the structure the frozen protocol
§0.1 built its counterexample around.

### 3. Decoder input and output units — **supported by available evidence**, not explicitly stated

What is documented is the preprocessing of everything the model and decoder were trained on
(question 4). What is **not** documented anywhere in MC, TR, DOC, BLOG or DM is a sentence saying
"the decoder's input baseline and output expression are in log1p units". TR §M.1.3 says only that
the decoder maps to "continuous single-cell gene expression profiles `ŷ_pert ∈ R^G`", concatenates
"the scalar reference baseline expression `x_base,g`", and bounds the shift so that predicted
expression stays non-negative.

The inference — that the decoder operates in the same log1p, depth-normalized pseudobulk space its
training targets were in — is strongly supported (same pipeline, same quantity `δ_res`, a
separately trained decoder per dataset precisely "because sequencing depth normalization targets
(𝑆, Table M.4) and baseline expression distributions vary", TR §M.1.3) and is **not** written down.
It is recorded here as supported, not as documented.

### 4. Expression normalization — **explicitly documented**

TR §M.2.2, *Count-Depth Normalization and Logarithmic Transformation*: "Aggregated pseudobulk
expression vectors are normalized for sequencing depth variations by scaling total counts per
profile to a target library size 𝑆 (dataset-specific median library size, Table M.4), followed by a
natural log(1 + 𝑥) transformation." Before that, *Pseudobulking*: single cells within a condition
are aggregated into "variance-preserving micro-pseudobulks via balanced 𝑘-means clustering in PCA
space", summing raw counts within each cluster of size 𝑘; "Conditions yielding fewer than 3
pseudobulks are discarded". Gene features are standardized against "a curated protein-coding gene
vocabulary containing 𝐺 = 19,881 canonical HGNC gene symbols", with Ensembl identifiers and
aliases mapped to uppercase HGNC symbols. MC states the same recipe in one line under *Input
Expression Preprocessing*: "Pseudobulk the raw counts, subset to protein-coding genes, library-size
normalize, and apply `log1p`."

**The parameters for this project's own decoder family are in TR Table M.4**: Nadig & Replogle
Perturb-seq, single-cell genetic, **𝑘 = 3**, **target library depth 𝑆 = 12,142**, DEG selection
threshold **Wilcoxon score ≥ 3.7**. A third-party reproduction reports that the comparable figure
for another dataset reconciles only if 𝑆 is read as a per-cell median over that decoder's gene set
(HFD #20); that is **not** a maintainer statement and is recorded only as a caution about
reproducing 𝑆 exactly.

### 5. `mean_delta_global` — **explicitly documented** as a definition; **inferred but unverified** for the shipped JSON

TR §M.1.1, Equation (M.6), *Global Shift*: `Δ̄_global` is "the dataset-wide average transcriptional
shift across all observed condition pairs", the mean of `(ȳ_{c,p} − x̄_c)` over every perturbation
`p` and every context `c` in which `p` was assayed, where `x̄_c` and `ȳ_{c,p}` are the
context-specific control and perturbed means defined "over training cells". The same section says
the serialized prior given to the model is `max(0, x_ctrl + Δ̄)`.

Two consequences this project needed, both now documented: the **averaging universe** is all
observed condition pairs of that screen, taken over **training** cells; and the **clip** is applied
when the baseline state is formed, not to `Δ̄` itself.

What is **not** documented is that the `decoders/k562/mean_delta_global.json` shipped on Hugging
Face is that quantity computed over that screen's training partition. It is the obvious reading and
it is unverified. Separately, HFD #10 reports that MC's *Mean Shift Baseline* column disagrees with
TR Table A.9 in 19 rows; that report is unanswered, and the two first-party tables being compared
are both first-party, so **the baseline column is recorded as conflicting evidence** — this audit
relies on neither number.

### 6. Intended decoder behaviour on truncated generations — **unknown**

MC's sampling block sets `max_new_tokens=8192` and says it "matches the evaluation setup"; the
property table gives a 16K context. MC *Output Handling* says to discard tokens that are not in the
dataset's gene list, and TR §M.1.3 says genes omitted from the sequence keep `δ̂_res,g = 0`.
**Nothing states how many genes should be generated, what a truncated generation means, or whether
a run that reaches the cap without an end-of-sequence token should be used at all.** TR reports no
truncation analysis. Third-party reports on HFD (#9, #23) describe runs reaching the 8,192-token
cap without stopping; they are not maintainer statements and resolve nothing.

### 7. Intended interpretation of lower-ranked predictions — **documented as intent, unknown as reliability**

MC *Output Handling*: "Ranks carry meaning: genes listed earlier are predicted to have larger
residual changes. Keep the order when passing outputs to the decoder." TR §M.1.3 confirms the rank
enters the decoder as a feature. **No source states how far down a list predictions remain
reliable**, and TR reports no accuracy-versus-depth analysis. This project's own observation — that
decoded signs collapse in the lower half of a full-length list — has no documentary counterpart in
either direction.

### 8. Decoder gene order versus generative gene vocabulary — **unresolved**

TR is unambiguous about the generative side: the tokenizer extends the base vocabulary with
**19,881** dedicated protein-coding gene tokens (§M.1.1, §M.1.2, §M.2.2, and the overlap analysis
in §M.2.3 which calls them "the 19,881 gene tokens"), each gene one token, randomly initialized at
the start of CellGemma training. MC rounds this to "20K human protein-coding gene symbols" with a
total vocabulary of 282K, and adds that "genes outside the extended vocabulary are tokenized using
the base Gemma 4 tokenizer" and that callers should "discard tokens that aren't in the gene list
for your dataset" — a sentence that presupposes a dataset's gene list and the emittable vocabulary
are **not** required to be the same set.

**This repository's own committed artifact is a different number.**
`benchmarks/gpu_reference/genes.npy`, checksum-verified at sha256 `c88e6495…`, is the `k562`
decoder gene order and holds **18,238** unique symbols, index-aligned with the 18,238-entry baseline
vector. The number 18,238 appears nowhere in MC, TR, DOC, BLOG or DM.

**What follows, and what does not.**

| | |
|---|---|
| The **size** of the generative gene vocabulary | **explicitly documented** — 19,881 |
| Its **membership** | **unknown** — no source enumerates it |
| The **size** of the shipped `k562` decoder's output space | **established in this repository** — 18,238, checksum-verified |
| Its **membership** | **enumerated and committed** — `genes.npy` |
| The **relationship between the two** | **unresolved** |

The relationship is recorded as **unresolved, not as a discrepancy to be explained and not as a
defect.** No primary documentation states that the decoder's output space and the generative
vocabulary are required to be the same gene space, and there is positive documentary reason to
think they need not be: TR §M.1.3 says a decoder is trained independently per dataset (and per cell
line within the Nadig & Replogle screens) precisely because baseline distributions and depth targets
differ, and MC instructs callers to discard tokens outside *their dataset's* gene list. A
per-dataset decoder fitted over the genes that dataset measures is a coherent design in which 18,238
and 19,881 are both correct and simply count different things.

TR §M.1.3's sentence that continuous profiles are assembled "across all 𝐺 = 19,881 genes" is
written about the method as described, and this audit does **not** read it as a specification the
shipped `k562` decoder must meet.

**Specifically, nothing here supports an exact missing-gene count.** The difference of 1,643 between
the two cardinalities is **not** a list of absent genes: without the generative vocabulary's
membership, set difference cannot be computed, and two sets of different size need not nest at all.
No claim about which genes the model can or cannot emit is made anywhere in this phase's documents
on the strength of the cardinalities.

The frozen protocol's distinction between A (decoder output gene order), B (generative vocabulary)
and C (observed prediction list) therefore stands exactly as written, and the interpretation of a
gene's **absence** from a prediction remains blocked: knowing that B has 19,881 members does not say
which they are, and does not establish that B and A are the same space.

### 9. Published training-data provenance — **explicitly documented**, and broader than the fine-tuning list

TR §M.2.1 names, with citations: **chemical** — Tahoe-100M, EmeraldBay, SciPlex 3, LINCS L1000;
**genetic** — Norman Combinatorial CRISPRa, **Nadig & Replogle Perturb-seq** ("Genome-scale
single-cell CRISPRi screens of essential and non-essential gene knockdowns across HepG2, Jurkat,
K562 and RPE1 cells … paired with batch-matched non-targeting sgRNA controls"), Virtual Cell
Challenge (2025 Edition, human embryonic stem cells); **cytokine and clinical** — Parse 10M PBMC,
Dong PBMC, TISCH2 Cohorts. **Pretraining** adds two corpora that the Phase 6D.1 assessment did not
weigh as training families: **CZ CELLxGENE Discover & HCA**, described as "aggregating 717 curated
public scRNA-seq datasets", and **scBaseCount**, "spanning 24 species", plus the WikiCrow text
corpus.

This matters for independence and is recorded in the independence audit: a candidate dataset can be
absent from all ten perturbation families and still sit inside a 717-dataset pretraining aggregate.

### 10. Training cutoff and validation splits — **split regimes documented, membership unknown, CellGemma's own cutoff not stated**

TR §M.2.3 defines seven benchmark split regimes (unseen cell lines and lineages; unseen donors;
unseen MoAs and pathways; unseen perturbations; unseen contextual combinations; combinatorial
multi-target; clinical cohorts) and describes *Cross-Dataset Holdout Harmonization* in detail: for
genetic screens, "gene targets are mapped to canonical HGNC symbols and synchronized around a
master evaluation pool anchored on the fixed Virtual Cell Challenge and Norman Combinatorial
CRISPRa benchmark splits", and "All single-gene or combinatorial test targets from Virtual Cell
Challenge or Norman Combinatorial CRISPRa, plus the held-out Nadig & Replogle Perturb-seq knockdown
pool, are quarantined into the test partition across all four Nadig & Replogle Perturb-seq cell
lines". Three symbols (ARID1A, PTPN1, TGFBR2) are named as deliberate exceptions.

**No source enumerates the held-out pool.** TR gives the rule, not the list. The request for split
manifests on HFD #1 is unanswered, as is the leakage question on HFD #17.

On dates, TR §M.2.3 states one cutoff and only one: "The Gemma 4 backbone was pretrained on data
with a cutoff of January 2025", with Tahoe-100M, Virtual Cell Challenge and EmeraldBay released
after it, the prospective validation conducted after it, and a 13-gram overlap analysis against the
Gemma 4 pretraining corpus observing "zero overlap". **CellGemma's own perturbation fine-tuning
corpus has no stated cutoff date**, so "published after the checkpoint's training data" cannot be
decided from a date alone — which is what the frozen protocol's eligibility criterion 1 already
requires.

### 11. Is MYC identified as held out for the K562 evaluation? — **unknown**

MYC appears in TR exactly twice, both as illustration: once in a figure's example residual sequence
(`-MYC` among `+CDKN1A`, `+GDF15`) and once in the sentence defining the `−` prefix. MC names MYC
only in its worked example (`kg["MYC"]`, commented "Genetic knockdown (K562)"). **No source says
whether MYC was in the Nadig & Replogle K562 training partition or in the quarantined held-out
pool.** The only K562 row published is "Nadig/Replogle K562 | Unseen Perturbation | 0.45 ± 0.02 |
0.34 ± 0.01".

This is the single most consequential unknown for this project, and it is unchanged from Phase
6D.1. One route to an answer now exists that did not before: TR says the genetic holdout pool is
*anchored on the fixed public Virtual Cell Challenge and Norman benchmark splits*, both of which
are public. That narrows where the answer might be found; it does not supply it, and checking it
would require reading those benchmarks' own split files, which is not authorized here.

## What this phase resolved, against the Phase 6D.1 blocking conditions

The frozen protocol is **not modified** by this audit, and nothing here is an amendment to it. This
section records what the documentary record now shows, so a future authorized amendment has the
evidence in front of it.

### The §0.2 compatibility conditions, one at a time

An earlier draft of this phase said that "three of protocol §0.2's four conditions are resolved".
**That statement was too coarse and is withdrawn.** §0.2 asks what would have to be recorded before
E1 could be called validation of the model-defined direction rather than external proxy agreement,
and the answer differs by *which* question is asked. Six separable things are involved, and they do
not have the same status:

| # | The thing | Status | Evidence, or what is missing |
|---|---|---|---|
| 1 | **Documented training preprocessing** | **Explicitly documented** | Pseudobulk by balanced k-means in PCA space, scale total counts to a dataset-specific target library size, natural log(1+x); for the Nadig & Replogle family, k = 3 and S = 12,142 (TR §M.2.2, Table M.4) |
| 2 | **The released decoder's input and output units** | **Supported, not documented** | No source states the units of `x_base` fed to the shipped decoder or of the `δ̂_res` it returns. TR §M.1.3 says only "continuous". That they are condition 1's units is the obvious reading of a decoder trained on condition 1's targets, and it is an inference |
| 3 | **A mapping from a candidate dataset's normalization onto that scale** | **Unknown, and unknowable in general** | This is not a property of the model at all: it is per-candidate. It requires a candidate's own published normalization and a demonstrated mapping onto a log1p-of-depth-normalized-pseudobulk scale with that dataset's own depth target. There is no candidate, so this condition is not merely unresolved — **it has no subject** |
| 4 | **The definition of the training mean shift** | **Explicitly documented** | `Δ̄_global` is the mean of `(ȳ_{c,p} − x̄_c)` across all observed condition pairs, over **training** cells (TR Eq. M.6) |
| 5 | **The provenance of the actual shipped mean-delta vector** | **Inferred but unverified** | That `decoders/k562/mean_delta_global.json` is condition 4's quantity computed over that screen's training partition is the obvious reading and is stated nowhere. HFD #10 separately reports that MC's mean-shift baseline column disagrees with TR Table A.9 in 19 rows, which is unanswered; this audit relies on neither column |
| 6 | **The clip, and its compatibility with a measured comparator** | **Behaviour documented; compatibility NOT established** | TR Eq. M.2 settles the *behaviour*: `x_base = max(0, x_ctrl + Δ̄)`, so the clip forms the baseline state and not the shift. **Compatibility is a separate question and is unresolved.** A measured leave-one-out mean-shift residual built from a candidate's counts has no clip in it, is computed over a different averaging universe, and is not shown to be the same quantity — which is exactly what frozen protocol §3.7 says and what §0.1's counterexample turns on |

**Conditions 3 and 6 are the ones that matter for E1's classification, and neither is resolved.**
Conditions 1 and 4 are definitions on the model's side; 2 and 5 are supported readings of shipped
artifacts; 3 cannot be addressed without a candidate dataset, and 6 is settled only as mechanism,
not as compatibility. So **E1 remains external proxy agreement and E2 remains blocked**, and this
audit asserts no change to either.

### The other Phase 6D.1 blockers

| Phase 6D.1 blocker | Status after this audit |
|---|---|
| **Generative vocabulary not recorded** (README condition 4) | **Partly resolved**: size documented as 19,881 tokens. Membership still unknown, and its relationship to the shipped 18,238-symbol decoder order is **unresolved** (question 8). The meaning of a gene's absence stays blocked |
| **Whether MYC was held out** | **Unchanged — unknown.** The holdout *rule* is now documented; the *membership* is not published |
| **Decoder direction caveat** | **Unchanged.** No source discusses rank-depth reliability or truncation, and the two first-party descriptions of the decoder's direction feature (±1 versus 1/0) **conflict** |
| **No independent dataset** | Unchanged by this audit; see [source-discovery.md](source-discovery.md) |
