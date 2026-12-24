# Recommendations

Everything this phase recommends, separated by whether it is done here, proposed for later, or
explicitly refused. **Nothing in the "proposals" section is implemented by this phase.**

## Done in this phase

| # | Change | File | Why |
|---|---|---|---|
| 1 | **Eight → eleven comparison examples** | `docs/phase6c/limitations.md` | A verified count error. Eleven JSON examples exist, `docs/phase6c/examples/README.md` says "Eleven", and `scripts/phase6c_examples.py --check` reports 11 |
| 1a | **"Its first 4.9%" → a length ratio** | `docs/limitations.md` | 25/512 compares sizes. The T4 prediction is **not** the first 4.9% of the M4 Pro generation: they differ in **3 of 25 genes by membership and 13 of 25 positions by gene identity** (positional signs agree 25 of 25 — an artefact of strict sign alternation; **corrected 2026-12-24**) |
| 1b | **"The 0/25 disagreement" → the 0/25 agreement, i.e. 25/25 disagreement** | `docs/decoder-direction-caveat.md` | An inverted count. `sign_agreement_notebook_encoding: 0` is zero agreement out of 25 |
| 1c | **"That equals" → close but distinct** | `docs/decoder-direction-caveat.md` | *Added 2026-12-24.* The `is_up` mean (0.6205) and the share implied by the length means (0.6206) agree to three decimals, not four, and are not identical |
| 1d | **"12 of 25 positional signs" → 12 of 25 identical signed gene tokens at corresponding positions** | `docs/limitations.md` | *Added 2026-12-24.* Positional **signs** agree 25 of 25, because both runs alternate sign strictly; the informative figure is the 12 positions matching on sign **and** gene |
| 2 | **Dated reconciliation note** recording that the MYC membership question has been answered by authorized maintainer clarification, and that the published sources still do not state it | `docs/limitations.md` | The repository's current-facing limitations should not leave a resolved question open-ended, and the resolution's provenance must be visible |
| 3 | **Dated note** recording that the released example recommends and defaults to **sampling at temperature 0.7**, which the preprint also reports for evaluation, while this project's **reference** is greedy — *and* that a committed sampled run at T = 0.7 exists | `docs/limitations.md`, `docs/decoder-direction-caveat.md` | The divergence was under-recorded. **Corrected 2026-12-23:** the first version of this note said every prediction was greedy, which is wrong — `benchmarks/gpu_reference/sampled/` uses `do_sample=true, temperature: 0.7` |
| 4 | **Dated note** recording that the **measured** list-length sensitivity (committed since v0.1.3) now has a maintainer-supplied explanation, that the published architecture is consistent with it, and that the deep-rank collapse remains unexplained | `docs/decoder-direction-caveat.md` | Keeps the measurement and the explanation apart, and keeps the two problems apart. **Corrected 2026-12-23:** the first version credited the clarification with more than it supplies and implied no such experiment existed |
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
| P4 | **Execute Phase 6D.3** as designed in [generation-experiment-protocol.md](generation-experiment-protocol.md), stage 1 and stage 2 only, on the Apple M4 Pro, at $0 | **Not authorized.** Requires separate written authorization, and is blocked on P4a until then |
| P4a | **Close the two blocking generation-script gaps**: a `--do-sample`/`--temperature` path, and a `--seed` that seeds torch, numpy and `random` and is recorded | **Not authorized. Implementation work**, documented only. Without it the sampled conditions cannot be run |
| P4b | Close the non-blocking record-completeness gaps: resolved generation-config readback, a named dangling-sign count, a multi-run manifest covering failed attempts, a serving-context-window check, a recorded tokenizer revision, and **enforcement of an expected prompt hash** distinct from the existing prompt-input checks | **Not authorized. Implementation work**, documented only |
| P4c | **Added 2026-12-24.** Close the four **harness** requirements before any multi-run batch: **persist the raw sequence before parsing it** (today `scripts/phase3_generate.py:311` parses before `:316` writes `token_ids.json`, so a parser exception loses the generation); **refuse an existing non-empty output directory** (today `:260` proceeds and overwrites in place); **unique run identifiers** per attempt; and **immutable raw artifacts** with their checksums recorded in P4b's manifest | **Not authorized. Implementation work**, documented only. Not a defect in the completed Phase 3 work — every committed run parsed successfully — but a twelve-run batch that expects failures is where it would matter |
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
| R6 | **Provisioning a GPU or TPU** | The proposed experiment projects to ≈ 43–48 min of generation at the measured length and ≈ 4.9–5.5 h if every sampled run reaches the budget — *projections at a measured greedy rate, not bounds* (**corrected 2026-12-24**; the earlier "bounded at ≈ 6 hours" is withdrawn) — at $0 on hardware already used, and its endpoints are indifferent to the accelerator. **No GPU speedup is claimed** — the earlier draft's "10–40×" estimate had no measured basis and is withdrawn. See [compute-feasibility.md](compute-feasibility.md) |
| R8 | **Selecting, promoting or activating any run through the proposed protocol** | Reference selection was removed from the protocol entirely by the dated 2026-12-23 amendment |
| R7 | **Any outreach** | No contact of any kind. |

## Is research-only inference justified under a separate authorization?

**Yes, on the merits — and it is a question for the user, not a recommendation to act.**

**The case for it, corrected 2026-12-23.** The earlier version of this section rested partly on
two claims that were wrong — that every prediction was greedy, and that the list-length features
had never been varied under controlled conditions. Both are withdrawn. What remains, and is
sufficient:

* **No committed run is both sampled and completed.** The released example recommends and
  defaults to T = 0.7 and the preprint reports T = 0.7 for evaluation; the one committed sampled
  run is a single unseeded **50-token** T4 run that cannot be regenerated. The two completed
  generations are **greedy**. The combination the released usage example describes — sampling, to
  completion — has never been run here.
* **The decoder is intended for completed generations** (CLAR C), and the application's reference
  is a 50-token truncation.
* **The deep-rank collapse cannot be approached from one generation.** It is the most important
  open decoder question, it is reproducible on synthetic lists, and nothing read in this phase
  explains it. Characterising it needs several completed generations.
* **Cross-seed behaviour is entirely unmeasured.** One unseeded sampled run supports no statement
  about stability of the top eight genes per direction, which is exactly what retrieval uses.

**What makes it tractable.** The cost is **$0**; generation time projects to **≈ 43–48 minutes**
at the measured generation length and **≈ 4.9–5.5 hours** if every sampled run reaches the budget
— **projections at a measured greedy rate, not bounds**, since sampling throughput is untested —
on the laptop that produced every existing Phase 3 artifact — in the same environment, so the new
runs are directly comparable with the old ones. The endpoints, their operational definitions, the
seeds and the depths are fixed in advance, in writing, before any outcome is seen.

**What it would not do.** It would not validate the decoder, would not produce any biological
finding, and **could not nominate a reference** — reference selection was removed from the
protocol by a dated pre-execution amendment, so its output is a characterization of generation
behaviour and nothing else. Stage boundaries 3 and 4 are unaffected, and Phase 6B's requirement
— that token semantics be independently established before any additional genuine prediction is
activated — is untouched by any computational result.

**Two blocking implementation gaps.** `scripts/phase3_generate.py` hard-codes `do_sample=False`
and has no seeding at all, so **the sampled conditions cannot be run or recorded reproducibly
as the tooling stands.** Closing those gaps is implementation work requiring its own
authorization; they are documented, not implemented, in
[generation-experiment-protocol.md](generation-experiment-protocol.md).

**Recommended scope if authorized:** stages 1 and 2 only, on the M4 Pro, exactly as specified,
with no run eligible for selection or promotion.

## Blockers

**Scientific.**

1. **The deep-rank sign collapse is unexplained** — 273/512 overall, and 0/64 in each direction
   list's bottom quarter, independently recomputed this phase. No source read addresses it, and
   it is reproducible on synthetic lists. **Corrected 2026-12-23:** an earlier draft added
   "whose list lengths are in distribution", which is unsupported — (256, 256) sits at z ≈ −1.29
   and −0.85 against the decoder's stored BatchNorm means, and no validated training range is
   published. The collapse remains the most consequential open decoder question, and it blocks
   any quantitative use of decoded values.
2. **No qualifying independent dataset.** Unchanged. Blocks Phase 6D.2B and all of stage 3.
3. **Table M.4 and Table A.2 could not be read**, so the per-screen QC regime for the
   Nadig & Replogle K562 screen is unknown, and the reason for the MYC exclusion cannot be
   narrowed beyond "effect-size filtering".
4. **The generative vocabulary's membership, and its relationship to the 18,238-symbol decoder
   order, remain unknown.** Unchanged from Phase 6D.2A.
5. **Neither T4 run's termination reason was recorded**, along with the seed, the prompt hash,
   the dtype, the raw token ids, the duration and the memory use. None is recoverable without
   re-running on T4, which is not proposed. **No termination reason is inferred here.**
8. **No T4 generation has ever been reproduced on any device** — not bit-exactly and not
   approximately. The committed `np.allclose` check reproduces the *decoder arithmetic* over the
   T4 run's tokens, not the generation.

**Engineering.**

6. **The T4-versus-M4 Pro divergence is unresolved.** Hardware, kernels and precision are
   confounded. The proposed experiment deliberately does not try to resolve it.
7. **Phase 6B's activation requirement is unsatisfied** and nothing in this phase or the
   proposed experiment would satisfy it.

7. **The generation script cannot sample or seed** (`do_sample=False` hard-coded; no
   `manual_seed`), so the proposed sampled conditions are blocked on implementation work that is
   itself unauthorized.

**Not blockers.** Cost and hardware are not blockers: the proposed experiment is feasible at $0
on existing hardware with a stack that has already run this model. **Tooling is a blocker** —
see item 7.
