# Decoder direction caveat

Status: **updated 2026-12-15 (v0.1.4).** A real, naturally terminated prediction now
supports truncation as the explanation for the reference's top-of-list sign
disagreement. The decoder is **not** validated: its signs collapse in the lower half of
a full-length list, and no decoded value has been compared with measured expression.
Nothing here changes the committed GPU reference outputs. Decoded values stay
experimental and out of every report and prompt.

See also the consolidated [scientific limitations](limitations.md).

## What CellGemma predicts

CellGemma's primary output is a ranked list of signed gene tokens (`+GYPB -VIM ...`). A
token's sign is the predicted **residual**: the perturbation-specific shift relative to
the dataset-wide **mean-shift baseline** (the control cell plus the average response
across perturbations). It is not necessarily a change relative to the untreated control.

The official notebook then turns the tokens into numbers with a small MLP, the
`ExpressionDecoder`. Its input for each gene is the notebook's `is_up` flag (1 for `+`,
0 for `−`), the gene's rank within its direction, the lengths of the `+` and `−` lists, a
task indicator, and the gene's baseline value. Then:

- `residual` = decoder output
- `predicted_expr` = baseline + residual
- `LFC` = predicted_expr − control

## What we observed (unchanged)

Rebuilding the notebook's k562 decoder on CPU from the published weights at the pinned
revision reproduces both committed runs' `predicted_expr` within numerical tolerance
(`np.allclose`, absolute tolerance 1e-4). On the 25-gene MYC/K562 predictions:

| Comparison | Greedy run | Sampled run |
|---|---|---|
| Token sign vs decoded residual sign (notebook encoding) | 0 of 25 | 0 of 25 |
| Same, `is_up` flipped (diagnostic only) | 22 of 25 | 21 of 25 |
| Token sign vs decoded LFC sign | 11 of 25 | 13 of 25 |

The LFC also carries the mean shift, so its sign can legitimately differ from a token.

## What the 2026-12-14 investigation found

`scripts/investigate_decoder.py` reproduces everything below offline, at the pinned
revision and decoder checksums. It writes
[`benchmarks/decoder_investigation/k562_myc_cell0.json`](../benchmarks/decoder_investigation/k562_myc_cell0.json).
`--check` recomputes and compares.

**Confirmed (measured):**

1. **The stored training-feature statistics describe long lists.** The decoder's first
   BatchNorm layer stores running means and variances of its training inputs. The stored
   mean of the `+` list-length feature is 1,022 genes (SD 594), of the `−` list-length
   feature 625 (SD 434), and of the within-direction rank 489. These predictions have 13
   and 12 genes, 1.4–1.7 SD below those means. A mean and a standard deviation do not give
   the full training range, or how often lists this short occurred in training; they show
   only that these lists are far shorter than the average.
2. **The flag pairing matches the notebook.** In training, `is_up` averaged 0.6205 — a 62.05%
   up share under a 1/0 reading. The share implied by the two length features,
   1,022 / (1,022 + 625) = 62.06%, is **close but not equal**
   *(corrected 2026-12-24: this read "that equals", and the two figures agree to three decimal
   places rather than being identical; the near-agreement is a consistency check between two
   stored statistics, not an identity)*. The flag and the two length features are paired as the
   notebook builds them.
3. **Changing both list-length features restores agreement in the tested
   configurations.** The counterfactual keeps each run's own 25 genes, within-direction
   ranks and baselines, and changes only the two direction-specific list-length features
   (`n_up` and `n_down`), together:

   | Total list length | 25 | 50 | 100 | 200 | 400 | 800 | 1,600 | 3,200 |
   |---|---|---|---|---|---|---|---|---|
   | Greedy: sign agreement | 0/25 | 1/25 | 9/25 | 25/25 | 25/25 | 25/25 | 25/25 | 25/25 |
   | Sampled: sign agreement | 0/25 | 0/25 | 8/25 | 25/25 | 25/25 | 25/25 | 25/25 | 25/25 |

   62% of each total is placed in the `+` list (the share implied by the stored means).
   Both features change together at this fixed allocation, so the counterfactual does not
   separate the effect of total length from that of the `+`/`−` composition. The inputs
   are synthetic, not predictions.

   This counterfactual is relevant because greedy decoding is deterministic. A longer
   greedy generation for the same prompt is expected to begin with the same 25 tokens, so
   that only the list lengths would change for them. That is an expectation to test, not a
   guarantee: different hardware, software versions or numerical precision can change
   greedy output. *(Tested 2026-12-15: on one machine the long generation began with
   exactly the same 25 entries as a 50-token run, but the T4 reference was not
   reproduced; see below.)*
4. **Agreement deteriorates toward the bottom of a long list.** On synthetic long lists
   (200–3,200 genes), the decoded residual has the flag's sign for every tested gene in
   the top quarter of each list. At the midpoint the results are mixed. In the bottom
   quarter the sign is reversed. See `whole_list_profile` in the results.
5. **The flip's agreements are an artefact.** Under the flipped flag, the residuals that
   still disagree all belong to `+` genes with low baselines (≤ 0.52). Flipping does not
   repair the decoder's behaviour on short lists.

**Most likely explanation (the v0.1.3 hypothesis; see the 2026-12-15 results below):**

- The **0/25 sign agreement** — that is, **25 disagreements out of 25**
  *(wording corrected 2026-12-23: this read "the 0/25 disagreement", which inverts the sense;
  `sign_agreement_notebook_encoding` is 0)* — is most likely a consequence of decoding a truncated 25-gene list,
  far shorter than the average list lengths in the decoder's stored training-feature
  statistics. Those statistics cannot show how often lists this short occurred in
  training.
- It is most likely not an error in how the notebook encodes `is_up`. The earlier
  suggestion of a "possible direction-encoding issue" is withdrawn as the leading
  explanation.

**Not established in v0.1.3** (the first two were addressed on 2026-12-15, below):

- A full-length prediction had not been decoded. The counterfactual used synthetic list
  lengths, and the actual lengths for this cell were unknown.
- Whether total length or the `+`/`−` composition drives the change; they were varied
  together.
- That the decoder issue is resolved. It is not.
- Why signs reverse in the lower part of long synthetic lists, and whether decoded magnitudes are
  accurate anywhere. Sign agreement would not make decoded numbers trustworthy: that needs
  comparison with measured expression.
- Whether the `tahoe` (drug) decoder behaves the same way.
- How the 50-token walkthrough setting interacts with the decoder upstream. This is not
  reported as an upstream bug.

## What a real full-length prediction showed (2026-12-15, v0.1.4)

Full results, with every number recomputable from committed token IDs:
[docs/phase3/findings.md](phase3/findings.md) and `benchmarks/phase3/`. These runs are
experimental and local; the application still interprets the original reference
prediction.

**The prediction.** Greedy generation for the same prompt, at the pinned revision, on an
Apple M4 Pro (bf16, no quantization), with an 8,192-token budget, stopped on its own at
`<eos>` after 1,026 tokens: **512 valid signed entries** (256 `+`, 256 `−`) naming **507
distinct genes**, with five genes repeated and one dangling sign before EOS. That is one
prediction for this model, cell, perturbation and configuration. Other predictions may be
longer or shorter, and natural termination does not show that the list is biologically
complete.

**Supported:** decoding the truncated list explains the reference's top-of-list sign
disagreement.

| Decoded set | Token vs residual sign |
|---|---|
| First 25 entries, decoded alone (a 25-entry list) | 0 of 25 |
| The same first 25 entries, decoded inside the full list | **25 of 25** |
| The 25 genes of the committed T4 reference, inside the full list | **25 of 25** |
| First 50 / 128 / 256 entries, inside the full list | 50 / 50 · 123 / 128 · 242 / 256 |
| All 512 entries | 273 of 512 |
| Bottom quarter of each direction list | 0 of 64 (`+`) · 0 of 64 (`−`) |

Repeats are counted per occurrence, as the notebook builds its decoder input. Counted
once per gene (first occurrence), the whole list gives 269 of 507.

**Not supported:** that the decoder is validated or usable. Its signs agree for roughly
the top half of each direction list and collapse below that, in a real prediction as in
the synthetic lists. Sign agreement says nothing about magnitudes, and nothing has been
compared with measured expression. Decoded values stay out of reports and prompts.

**Length and composition, separated (synthetic, tested grid only).** A factorial probe
varied total length, `+`/`−` share, within-direction rank and baseline independently.
Within the tested levels, total length and rank had strong effects; composition showed an
effect only at the most lopsided share tested (90% `+`), and baseline a small one. That
does not show composition or baseline never matter.

**Reproduction.** The T4 reference was not reproduced exactly: the M4 Pro output shares 22
of its 25 genes, with different membership in both direction lists (Spearman 0.992 over
the shared genes). Same-machine runs were identical. Teacher-forcing shows several greedy
steps decided by margins at bf16's resolution, which supports sensitivity to numerical
precision; it does not establish the cause of the difference, since hardware, software,
kernels and the original run's unrecorded configuration also differ.

## A decoder-free direction check

The tokens alone settle the direction versus the untreated control for most genes:

- `baseline = max(0, control + mean_shift)` and `predicted = baseline + residual`.
- So when a token's sign and the gene's mean shift have the same sign, the prediction is
  on that side of the control.
- This holds for **23 of 25** greedy tokens. For `−VIM` and `+UROD` the direction versus
  the control depends on magnitudes that the tokens do not carry.
- For the sampled run, it holds for 22 of 25; the exceptions are `−VIM`, `+HBG2` and
  `+HBG1`.

This is arithmetic on the prediction. It is not evidence that the prediction is
biologically right.

## How the project handles it

- **Primary prediction:** the ranked signed tokens, labelled as residuals relative to the
  mean-shift baseline (app, reports, prompt v2).
- **Decoded values:** shown only in a secondary, experimental section of the app, with the
  revised caveat. They are excluded from Gemini's prompt (since `research-report-v2`) and
  from report conclusions.
- **Historical reports:** the Step 3 (`research-report-v1`) report and the Step 4 report
  are preserved as recorded, with dated annotations.

## Possible next steps (each needs approval)

1. ~~Generate a full-length prediction for the same cell and decode it.~~ Done
   2026-12-15 on local hardware (above).
2. Ask the CellGemma maintainers whether the decoder is meant for truncated lists, and
   why its signs reverse in the lower half of a full-length list.
3. Compare predictions with measured K562 CRISPRi expression for MYC. The Replogle 2022
   data are free (CC BY 4.0) but belong to CellGemma's training-data family, so a
   comparison would be a training-family consistency check, not independent validation
   ([assessment](phase3/biological-evaluation-feasibility.md)).
4. Re-run on CUDA with a recorded configuration, to separate hardware and kernels from
   precision in the T4-versus-MPS difference.

## History

- **2026-12-05.** First recorded as a "suspected, unconfirmed direction-encoding issue",
  from the 0/25 and 22/25 results.
- **2026-12-14.** Explanation revised as above. The earlier wording remains in the
  v0.1.0–v0.1.2 release notes and CHANGELOG entries, which are historical records.
- **2026-12-15 (v0.1.4).** A real full-length prediction supports the truncation
  explanation for the top of the list (25/25) and shows signs collapsing in the bottom
  quarter. The v0.1.3 wording ("unconfirmed"; "no full-length prediction has been
  decoded") remains in the v0.1.3 release notes as a historical record.
- **2026-12-23 (Phase 6D.2C).** Clarifications from a member of the CellGemma team, received
  by direct correspondence and summarized with permission, bear on this page. They do not
  imply collaboration, affiliation, endorsement or approval of this project. Reconciled
  against the primary sources in [phase6d2c/](phase6d2c/README.md):
  - **The truncation explanation is supported.** The decoder is intended for completed
    generations and was trained on full-length outputs, typically hundreds to more than 1,000
    genes per direction — an order of magnitude matching the decoder's own stored BatchNorm
    running means of 1,022 and 625 — so a 25-entry list sits well below the list-length features
    it was fitted on. The preprint independently describes the reconstruction head as emitting
    an **unconstrained** raw residual shift, so nothing in the architecture prevents a decoded
    sign from contradicting its token. The hypothesis recorded on 2026-12-14 and 2026-12-15 was
    right.
  - **The withdrawal of the "direction-encoding issue" is confirmed.** The released decoders
    were trained with binary 1/0 directional features and zero-based ranks, matching the model
    card implementation — which is the encoding this project has always used. The preprint and
    the technical report both describe ±1 and one-based ranks; that published description
    conflicts with the released code, and the weights follow the code.
  - **The deep-rank collapse is still unexplained.** 273/512 overall and 0/64 in each direction
    list's bottom quarter come from a *completed* generation, whose list lengths are exactly what
    the decoder was fitted on, so truncation cannot account for them. Next step 2 below is
    answered for truncated lists and **unanswered** for the lower half of a full-length list.
  - **Released practice is sampling at temperature 0.7**, recommended and defaulted to in the
    released example and reported by the preprint for evaluation. The runs analysed on this page
    are greedy, **except** the sampled run in the comparison table above, which used
    `do_sample=true` and `temperature: 0.7` under a 50-token budget.
    *(Corrected 2026-12-23: the first version of this note said "Every run on this page is
    greedy", which contradicts this page's own Sampled-run column.)*
  - **The list-length sensitivity was measured here, not supplied by the clarification.**
    `scripts/investigate_decoder.py` experiment 4, committed since v0.1.3, holds the 25 genes,
    their ranks and their baselines fixed and varies only `n_up` and `n_down`: agreement moves
    0/25 → 1/25 → 9/25 → 25/25 as the pair rises from (16, 9) to (124, 76). The clarification
    explains *why* those values are unfavourable; the sensitivity itself was already on record.
  - **Natural termination does not place a generation's list lengths inside a validated training
    distribution.** The full-length run's (256, 256) sits at z ≈ −1.29 and −0.85 against the
    decoder's stored BatchNorm running means (1,022 up, 625 down), and those means bound a centre,
    not a support. No validated range is published.
  - No decoded value, prediction or committed artifact was changed.
