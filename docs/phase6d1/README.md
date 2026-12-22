# Phase 6D.1 — independent biological validation: feasibility and design

Status: **assessment and design only, 2026-12-22.** No CellGemma inference, no model or dataset
download, no API request, no GPU or TPU execution, no new prediction, and no change to any
prediction artifact, benchmark, production default, prompt or cache identity.

**The headline result is a blocker, not a validation.** Independent biological validation
cannot be established from anything this project has. Every measurement available — the
previously assessed Replogle 2022 release and three preprocessed files already on this machine
— belongs to a family CellGemma's model card lists as perturbation fine-tuning data, and the
single local file whose recorded cell type is K562 contains no MYC perturbation at all, so it
cannot even repeat Phase 4's training-family consistency check. (A second file is published as
K562 but records `A549`; it is of unresolved provenance, not a confirmed K562 file.)

**Protocol amendments, 2026-12-22 (both pre-data).** The frozen protocol carries two dated
amendments. The **first** (§11, thirteen entries) corrects chiefly that a residual direction is
**not** invariant under a monotone rescaling, and that E1 is therefore **external proxy
agreement** rather than validation of the model-defined direction. The **second** (§12, seven
entries) separates a circular replicate-consistency check into a consensus-filtered primary
analysis and a replicate-level robustness analysis, with a worked counterexample; reconciles the
vocabulary evidence against this repository's committed `genes.npy`; and separates screening
conditions from analysis-time findings. No candidate dataset has been identified, no data file
has been opened as evidence and no outcome has been computed or seen, so both are methodological,
not outcome-driven. The E1 / E2 separation stands and **E2 remains blocked**.

| Document | What it contains |
|---|---|
| [evidence-audit.md](evidence-audit.md) | The four categories of existing evidence kept apart, and a field-by-field audit of what the documentation and artifacts support about prediction semantics, with unknowns marked |
| [independence-assessment.md](independence-assessment.md) | What is locally available, why Replogle-family membership limits the conclusions precisely, the ten unresolved requirements for an independent dataset, and the request for separate authorization to look for one |
| [biological-evaluation-protocol.md](biological-evaluation-protocol.md) | The frozen protocol, with a dated pre-data amendment (§11): eligibility, alignment, the per-replicate measured comparator, mapping, exclusions, metrics, baselines, the two randomization nulls, uncertainty, leakage prevention, and success / failure / inconclusive / not-run declared in advance with their precedence |
| [execution-proposal.md](execution-proposal.md) | Datasets and sizes, licensing, software and revisions, hardware recommended by the workload (CPU, not GPU or TPU), compute estimates, $0 expenditure, and the eleven proposed Phase 6D.2 steps |

## The four categories, in one line each

1. **Reproduced decoder arithmetic** — established. The published decoder's numbers are
   reproduced to 1e-4. A statement about arithmetic.
2. **Signed tokens versus decoded residuals** — established and conditional. 25/25 inside a
   full list, 0/25 decoded alone, collapsing to 0/64 in each list's bottom quarter. Agreement
   between two components of one model.
3. **Consistency with a training-data family** — established and weak. 74.4% directional
   accuracy on 437 genes, which reduces to a **six-gene advantage on the cases where the
   prediction and CellGemma's own shipped baseline vector genuinely disagree about direction** —
   within an overall net of eleven, the other five being genes the vector does not call at all —
   with poor ranking precision.
4. **Independent biological validation** — **not established and not attempted.**

The first three can all hold for a model that reproduces its training distribution and
generalizes to nothing. Only the fourth separates those cases.

## Blocking conditions

1. No independent dataset has been identified; everything available here is training family.
   Discovery has not been authorized, so this says what has been examined, not that no such
   dataset exists anywhere.
2. No local file contains the reference perturbation.
3. The model's units and normalization are unknown, so quantitative decoder validation cannot
   even be defined.
4. The **generative** gene vocabulary is not recorded, so a gene's absence from a prediction
   cannot be read as inability to emit. The committed `genes.npy` is the **decoder output gene
   order** — 18,238 unique symbols, checksum verified — which does give the protocol's
   10,000-gene criterion a denominator, so that threshold is evaluable against the decoder gene
   order and stands unchanged; the interpretation of absence is what remains blocked
   (protocol §1.1).
5. The model's token sign is defined against an averaged, clipped baseline, so its direction is
   **not** invariant under a monotone rescaling (protocol §0.1), and the measured comparator is
   not shown to be the same quantity (§3.7). E1 is therefore **external proxy agreement**, not
   validation of the model-defined direction.
6. Biological replicates are scarce in public perturbation screens.
7. The decoder direction caveat is unresolved.

Conditions 1 and 3 are independent of each other: resolving one does not unblock the other.

## Remaining uncertainties

* Whether MYC was held out when the released checkpoint was trained — the model card reports an
  unseen-perturbation split without naming its members.
* Whether any independent human K562 CRISPRi knockdown screen with replicates and recorded
  efficiency exists in the public record. Discovery has not been authorized.
* What units and normalization the decoder's inputs and outputs are in.
* Why the decoder's signs reverse in the lower half of a full-length list.
* Whether the committed T4 reference is reproducible on other hardware (22 of 25 genes shared
  with an M4 Pro run, 12 of 25 positional signed agreement, different membership in both
  direction lists). It is not the prefix of the full-length run, and is not a truncation of it.
* Whether the local Norman copy's recorded `A549` cell type is a relabelling, a re-derivation
  or a mislabelling.

## What was not done

No previously completed experiment was repeated. The decoder investigation, the full-length
generation and Phase 4 Track A are cited, not re-run. Local files were inspected read-only for
metadata — group keys and categorical labels — with no expression matrix loaded, nothing
modified and nothing copied into this repository.
