# Phase 6D.1 — what Phase 6D.2 would cost and how it would run

Status: **proposal only, 2026-12-22. Nothing here is authorized and nothing here was run.**
Phase 6D.2 is blocked at step 0 below; the rest is costed so the decision can be made with
numbers rather than guesses.

## 0. The blocker comes first

**No qualifying dataset has been identified.** That is a statement about what this project has
looked at, not a claim that none exists: source discovery has not been authorized and has not
been performed, so the public record is simply unexamined. Every measurement available *here* is
CellGemma training family, and
the local K562 file does not contain the reference perturbation at all
([independence-assessment.md](independence-assessment.md)). Phase 6D.2 as a validation
experiment cannot start. What can start, with separate authorization, is **source discovery**
(§7.1 of that assessment): public metadata only, no bulk download, $0.

Everything below is conditional on discovery finding a dataset that passes §1 of the
[frozen protocol](biological-evaluation-protocol.md).

## 1. Datasets and sizes

| Item | Size | Status |
|---|---|---|
| A qualifying independent CRISPRi K562 screen | **unknown until discovery names one** | not identified |
| Comparator shape, for planning: Replogle 2022 pseudobulk | 0.08 GB (essential), 0.37 GB (genome-wide) | assessed in Phase 3; training family, so not usable for validation |
| Same, single cell | 10.7 GB / 65.8 GB per copy | would only be needed for replicate-level aggregation if a candidate ships no pseudobulk |
| Local GEARS-format files already on this machine | 2.2–2.9 GB each | training family and no MYC row; **not usable** |

**Planning assumption, to be replaced by a real figure:** a pseudobulk or per-replicate
aggregate of **0.1–1 GB**. A candidate that ships only single-cell data at tens of gigabytes
changes the storage and compute picture and should be flagged during discovery, not after.

## 2. Access and licensing

* An open licence permitting research use must be recorded **before** download, as Phase 3 did
  for Replogle (CC BY 4.0, read from the record's own licence field).
* Downloaded measurement data is **not committed to this repository**, consistent with every
  earlier phase: upstream datasets, weights and restricted content stay out of GitHub. Only
  derived, aggregate numbers and checksums are committed.
* An accession requiring registration, a data-use agreement or controlled access is **out of
  scope** and would need its own authorization naming the agreement.

## 3. Software and model revisions

| Component | Version | Needed for |
|---|---|---|
| This repository's offline stack | the Phase 6D.2 head | metrics, mapping, reporting |
| `h5py` 3.16.0, `numpy`, `scipy` | already installed in `.venv` | reading the measurement file, correlations, permutations |
| `anndata` / `scanpy` | **not installed** | only if a candidate needs AnnData-specific handling; prefer plain `h5py`, which was sufficient for the local inspection |
| CellGemma at the pinned revision `6212145e0131d3744171739ea5232afc6aaa7c76` | **not needed** | no new prediction is generated; the evaluated prediction already exists in `benchmarks/phase3/long8192_mps/` with recorded token IDs |
| The `k562` decoder at its recorded revision and checksums | **not needed for E1** | E1 scores token signs. The decoder enters only in E2, which is blocked |
| `benchmarks/gpu_reference/genes.npy` — the **decoder output gene order**, 18,238 unique symbols at the checksum `provenance.json` records | **already committed** | the denominator of the protocol's 10,000-gene panel criterion ([protocol §1.1](biological-evaluation-protocol.md)). The count is evaluable against it, and every such count is reported as *mapping into the decoder gene order* |
| The **generative model's** gene vocabulary as an enumerated list, with the checksums of the files it came from | **not available** | distinguishing a gene the model could not emit from one it did not emit. Still blocked; **no download is authorized** to obtain it, and the decoder gene order is not assumed to be it |

**The key scoping fact: Phase 6D.2 needs no model inference.** The prediction is already
committed. The experiment is a comparison between a stored token list and a measured matrix.

## 4. Hardware

Recommended by the actual workload, not by what is available:

| Option | Verdict |
|---|---|
| **CPU on this machine** | **Recommended.** The workload is: read one aggregate matrix (0.1–1 GB), map a few thousand gene identifiers, compute per-gene signs, and run 2,000 permutations over at most a few thousand genes. That is seconds to a few minutes of NumPy, and the only real resource is memory |
| GPU | **Not recommended.** No neural network is evaluated and no large matrix is multiplied. A GPU would idle |
| TPU | **Not recommended**, and specifically not because TPU capacity exists elsewhere in this account. There is no accelerator-shaped work here. Phase 3's prediction was generated on an accelerator; Phase 6D.2 scores it |

The only case for an accelerator would be regenerating predictions for many perturbations,
which is outside this protocol and would need its own authorization and its own independence
analysis per perturbation.

## 5. Computational requirements

| Step | Estimate |
|---|---|
| Download | minutes at 0.1–1 GB |
| Checksum and licence record | minutes |
| Per-replicate aggregation from cells, if needed | the one step that could need real memory: tens of GB of single-cell data would be streamed, not loaded; an hour of CPU |
| Gene mapping, scoring, baselines, 2,000 permutations | **< 5 minutes CPU** |
| Peak memory | ~2 GB for a pseudobulk route; streaming required above that |
| Total wall clock | **under a day**, dominated by download and by reading documentation to reproduce the published normalization |

## 6. Expenditure

| Item | Cost |
|---|---|
| Source discovery (public metadata) | **$0** |
| Dataset download, open licence | **$0** |
| Compute, local CPU | **$0** |
| Gemini / Europe PMC / model-discovery API | **$0** — none is used; this experiment touches no LLM |
| GPU or TPU | **$0** — none recommended |
| **Total** | **$0** |

**Unresolved costs:** a controlled-access dataset (fees unknown, out of scope as written); a
single-cell-only candidate needing tens of gigabytes of transfer and storage (bandwidth and
disk, no monetary cost expected on this machine); and any cloud compute, which this proposal
does not require and does not request.

## 7. Proposed Phase 6D.2 steps, in order

Each step stops if its check fails, and no later step may change an earlier one's criteria.

1. **Confirm the protocol is unchanged** since freezing, by diffing
   `docs/phase6d1/biological-evaluation-protocol.md` against this baseline. Record the hash.
2. **Record the prediction first.** Fix the evaluated prediction, its generation configuration
   and its file checksums, and commit that record **before** the dataset is opened.
3. **Establish independence in writing** for the candidate, against every training family the
   model card lists, with the evidence, the publication date *and* the deposition date, and a
   check of whether any listed aggregator re-releases the same cells. The publication date alone
   does not settle it. Stop if it fails.
4. **Record screening eligibility** against protocol §1 and §10.1, field by field, from the
   candidate's own documentation: replicate count, targeting-perturbation count per replicate
   (§1-5b), control count, knockdown efficiency, cell count, and the number of measured genes
   mapping into the committed decoder gene order. Stop if any exclusion applies, or if a
   criterion cannot be evaluated from the documentation at all. Analysis-time shortfalls found
   later are §10.2 inconclusive findings, not retroactive screening failures.
5. **Download and checksum** the file; record the licence; keep it out of the repository.
6. **Build the measured reference** per protocol §3, including the leave-one-out mean shift,
   with no input from the prediction.
7. **Map genes** per §4 and freeze the scored gene set per §5, reporting every count, before
   any metric is computed.
8. **Compute E1 on its own scored sets, never on one merged set.** In order: (a) the §8.1
   consensus-filtered primary endpoint on the §5 scored set, against the aggregated measured
   residual; (b) each secondary endpoint on **its own** scored set — the control-relative
   endpoint rebuilds the §5 exclusions on its own quantity — with its own denominator; (c) the
   baseline families and both randomization nulls on the §8.1 set, with the shipped-baseline
   improvement taken only on the **jointly scored, non-abstaining** comparison set and
   abstentions tabulated separately; (d) the §8.2 replicate-level robustness analysis on each
   replicate's **own** eligible genes and **own** comparison set, with no cross-replicate
   inclusion rule and no pooling. Do **not** report §8.1 per-replicate figures as consistency
   (§8.3). Label every number **external proxy agreement**, per protocol §0.2.
9. **Report the outcome** against the pre-declared success, failure, inconclusive and not-run
   conditions of §10, in that section's fixed precedence — an eligibility or uncertainty failure
   outranks any metric already computed — without changing them.
10. **Commit only derived numbers**: the scored set, the counts, the metrics, the baselines, the
    nulls and the checksums. No measurement matrix enters the repository.
11. **Leave E2 blocked** and say so explicitly in the report, with the units and normalization
    unknown as the reason.

## 8. What this proposal deliberately does not include

No new prediction, no inference, no decoder calibration, no application integration, no schema
change, no change to production defaults or prompts, no release and no deployment. Phase 6D.2
as scoped here is a read, a comparison and a report.
