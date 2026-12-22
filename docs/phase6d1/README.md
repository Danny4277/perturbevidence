# Phase 6D.1 — independent biological validation: feasibility and design

Status: **assessment and design only, 2026-12-22.** No CellGemma inference, no model or dataset
download, no API request, no GPU or TPU execution, no new prediction, and no change to any
prediction artifact, benchmark, production default, prompt or cache identity.

**The headline result is a blocker, not a validation.** Independent biological validation
cannot be established from anything this project has. Every measurement available — the
previously assessed Replogle 2022 release and three preprocessed files already on this machine
— belongs to a family CellGemma's model card lists as perturbation fine-tuning data, and the
one local K562 file contains no MYC perturbation at all, so it cannot even repeat Phase 4's
training-family consistency check.

| Document | What it contains |
|---|---|
| [evidence-audit.md](evidence-audit.md) | The four categories of existing evidence kept apart, and a field-by-field audit of what the documentation and artifacts support about prediction semantics, with unknowns marked |
| [independence-assessment.md](independence-assessment.md) | What is locally available, why Replogle-family membership limits the conclusions precisely, the ten unresolved requirements for an independent dataset, and the request for separate authorization to look for one |
| [biological-evaluation-protocol.md](biological-evaluation-protocol.md) | The frozen protocol: eligibility, alignment, the measured reference, mapping, exclusions, metrics, baselines, uncertainty, leakage prevention, and success / failure / inconclusive / not-run declared in advance |
| [execution-proposal.md](execution-proposal.md) | Datasets and sizes, licensing, software and revisions, hardware recommended by the workload (CPU, not GPU or TPU), compute estimates, $0 expenditure, and the eleven proposed Phase 6D.2 steps |

## The four categories, in one line each

1. **Reproduced decoder arithmetic** — established. The published decoder's numbers are
   reproduced to 1e-4. A statement about arithmetic.
2. **Signed tokens versus decoded residuals** — established and conditional. 25/25 inside a
   full list, 0/25 decoded alone, collapsing to 0/64 in each list's bottom quarter. Agreement
   between two components of one model.
3. **Consistency with a training-data family** — established and weak. 74.4% directional
   accuracy on 437 genes, which reduces to a six-gene advantage over CellGemma's own shipped
   baseline vector, with poor ranking precision.
4. **Independent biological validation** — **not established and not attempted.**

The first three can all hold for a model that reproduces its training distribution and
generalizes to nothing. Only the fourth separates those cases.

## Blocking conditions

1. No independent dataset has been identified; everything available is training family.
2. No local file contains the reference perturbation.
3. The model's units and normalization are unknown, so quantitative decoder validation cannot
   even be defined.
4. The gene vocabulary is not recorded, so coverage cannot be computed exactly.
5. Biological replicates are scarce in public perturbation screens.
6. The decoder direction caveat is unresolved.

Conditions 1 and 3 are independent of each other: resolving one does not unblock the other.

## Remaining uncertainties

* Whether MYC was held out when the released checkpoint was trained — the model card reports an
  unseen-perturbation split without naming its members.
* Whether any independent human K562 CRISPRi knockdown screen with replicates and recorded
  efficiency exists in the public record. Discovery has not been authorized.
* What units and normalization the decoder's inputs and outputs are in.
* Why the decoder's signs reverse in the lower half of a full-length list.
* Whether the committed T4 reference is reproducible on other hardware (22 of 25 genes shared
  with an M4 Pro run, different membership in both direction lists).
* Whether the local Norman copy's recorded `A549` cell type is a relabelling, a re-derivation
  or a mislabelling.

## What was not done

No previously completed experiment was repeated. The decoder investigation, the full-length
generation and Phase 4 Track A are cited, not re-run. Local files were inspected read-only for
metadata — group keys and categorical labels — with no expression matrix loaded, nothing
modified and nothing copied into this repository.
