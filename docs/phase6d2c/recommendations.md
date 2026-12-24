# Recommendations

Everything this phase recommends, separated by whether it is done here, proposed for later, or
explicitly refused. **Nothing in the "proposals" section is implemented by this phase.**

## Done in this phase

| # | Change | File | Why |
|---|---|---|---|
| 1 | **Eight → eleven comparison examples** | `docs/phase6c/limitations.md` | A verified count error. Eleven JSON examples exist, `docs/phase6c/examples/README.md` says "Eleven", and `scripts/phase6c_examples.py --check` reports 11 |
| 2 | **Dated reconciliation note** recording that the MYC membership question has been answered by authorized maintainer clarification, and that the published sources still do not state it | `docs/limitations.md` | The repository's current-facing limitations should not leave a resolved question open-ended, and the resolution's provenance must be visible |
| 3 | **Dated note** recording that the released usage example and the published evaluation setting are **sampling at temperature 0.7**, while this project's reference is greedy | `docs/limitations.md`, `docs/decoder-direction-caveat.md` | The single most under-recorded fact this audit found. The repository recorded "greedy" as a fact but never as a divergence from released practice |
| 4 | **Dated note** recording that the truncation hypothesis is now supported by an authorized clarification and by the published architecture, and that the deep-rank collapse remains unexplained | `docs/decoder-direction-caveat.md` | Confirms a standing hypothesis without overstating it, and keeps the two problems apart |
| 5 | **Dated forward reference** to this phase from the Phase 6D.2A record | `docs/phase6d2a/README.md` | So a reader of the audit's "still unknown" finds the answer, without the finding being rewritten |
| 6 | The eight documents in `docs/phase6d2c/` | — | This phase's record |

Every one of (2)–(5) is an **addition** carrying the date 2026-12-23 and a forward reference.
No prior statement is deleted, reworded or back-dated.

## Proposals — require separate approval, not implemented here

### Application, prompt and schema

| # | Proposal | Scope | Status |
|---|---|---|---|
| P1 | Extend the decoded-values caveat in the application to say that the released decoder is **intended for completed generations**, and that a 25-entry list is outside its training distribution | `app/` text only. No logic, no schema, no prompt | **Proposal.** Needs approval. It would be the first app text change since the frozen v2 prompt and would not alter `PROMPT_VERSION` or its hash, since decoded values are not in the prompt |
| P2 | Add the released generation defaults (`temperature=0.7`, `max_new_tokens=8192`) to the provenance shown for the reference prediction | `app/` text only | **Proposal.** Informational; makes the divergence visible to a reader of the app, not only of the docs |
| P3 | **No schema change is proposed.** The report schema, the validation rules and `research-report-v2` need nothing from this phase | — | **None** |

### Research

| # | Proposal | Status |
|---|---|---|
| P4 | **Execute Phase 6D.3** as designed in [generation-experiment-protocol.md](generation-experiment-protocol.md), stage 1 and stage 2 only, on the Apple M4 Pro, at $0 | **Not authorized.** Requires separate written authorization. See below for whether it is justified |
| P5 | Read the preprint's **Table M.4** and **Table A.2** from the PDF, which the HTML does not render, to establish whether the Nadig & Replogle K562 screen is a filtered or a bypassed screen | **Proposal.** Reading a public PDF; no download of weights or data. Would firm up one limitation in [source-reconciliation.md](source-reconciliation.md) |
| P6 | Investigate the **deep-rank sign collapse** (273/512, 0/64) as its own question, since the truncation explanation does not cover it | **Proposal only — no design offered.** This phase did not find a source that addresses it, and designing an experiment for it is out of scope |

### Explicitly refused by this phase

| # | Not recommended | Why |
|---|---|---|
| R1 | **Replacing the shipped 25-entry reference** with the existing completed M4 Pro generation | One greedy run, one device, deep-rank behaviour unexplained, and Phase 6B's activation requirement unsatisfied. See verdict F in [decoder-and-reference-assessment.md](decoder-and-reference-assessment.md) |
| R2 | **Relaxing any Phase 6D.1 eligibility criterion** | The protocol is frozen and byte-identical. The new information changes one *argument* about a candidate, not any criterion |
| R3 | **Beginning Phase 6D.2B** | Still blocked: no qualifying independent dataset exists within the documented search scope |
| R4 | **Promoting the Phase 4 analysis to independent biological validation** | The training-family overlap is confirmed by the preprint and is untouched by perturbation-level exclusion |
| R5 | **Claiming demonstrated zero-shot generalization** | Exclusion from two partitions is not absence from the model's experience, and the published zero-shot regimes are defined by deliberate withholding, which this is not |
| R6 | **Provisioning a GPU or TPU** | The proposed experiment runs in under an hour at $0 on hardware already used. See [compute-feasibility.md](compute-feasibility.md) |
| R7 | **Any outreach** | No contact of any kind. |

## Is research-only inference justified under a separate authorization?

**Yes, on the merits — and it is a question for the user, not a recommendation to act.**

**The case for it.** Four things now point the same way. The released usage example and the
published evaluation setting both specify sampling at T = 0.7, while every prediction this
project holds was generated greedily (PP §M.1.2, IMPL). The decoder is intended for completed
generations (CLAR C), and the application's reference is a 50-token truncation. The leading
explanation for the reference's sign inversion is now named and is consistent with the
published architecture (CLAR D, E; PP §M.1.3), but has never been tested by varying the
list-length features under controlled conditions. And the single most important open question
— the deep-rank collapse — cannot be approached at all from one generation.

**What makes it tractable.** The cost is **$0** and the runtime is **under an hour** on the
laptop that produced every existing Phase 3 artifact, in the same environment, so the new runs
are directly comparable with the old ones. The endpoints, seeds, depths and selection policy
are fixed in advance, in writing, before any outcome is seen.

**What it would not do.** It would not validate the decoder, would not produce any biological
finding, and would not authorize activating any prediction. Stage boundaries 3 and 4 are
unaffected, and Phase 6B's requirement — that token semantics be independently established
before any additional genuine prediction is activated — is untouched by any computational
result.

**Recommended scope if authorized:** stages 1 and 2 only, on the M4 Pro, exactly as
specified, with the pre-registered selection policy binding and the default outcome being to
select nothing.

## Blockers

**Scientific.**

1. **The deep-rank sign collapse is unexplained** (273/512 overall, 0/64 in each direction
   list's bottom quarter, in a *completed* generation whose list lengths are in distribution).
   No source read this phase addresses it. This is the most consequential open decoder
   question and it blocks any quantitative use of decoded values.
2. **No qualifying independent dataset.** Unchanged. Blocks Phase 6D.2B and all of stage 3.
3. **Table M.4 and Table A.2 could not be read**, so the per-screen QC regime for the
   Nadig & Replogle K562 screen is unknown, and the reason for the MYC exclusion cannot be
   narrowed beyond "effect-size filtering".
4. **The generative vocabulary's membership, and its relationship to the 18,238-symbol decoder
   order, remain unknown.** Unchanged from Phase 6D.2A.
5. **The T4 reference's termination reason was never recorded** and cannot be recovered
   without re-running on T4, which is not proposed.

**Engineering.**

6. **The T4-versus-M4 Pro divergence is unresolved.** Hardware, kernels and precision are
   confounded. The proposed experiment deliberately does not try to resolve it.
7. **Phase 6B's activation requirement is unsatisfied** and nothing in this phase or the
   proposed experiment would satisfy it.

**Not blockers.** Compute, cost and software are not blockers: the proposed experiment is
feasible at $0 on existing hardware with a stack that has already run this model.
