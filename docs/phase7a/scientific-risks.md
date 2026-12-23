# Scientific and product risks

The standing limitations from Phases 3 to 6D.2A, preserved verbatim in substance, each with
what it actually blocks. **No requirement is relaxed here, no threshold is changed, and no
limitation is retired.** Where a proposed feature is affected, the safeguard is named.

The purpose of this document is narrow and worth stating: several of these limitations are
regularly treated as blocking everything, and they do not. Knowing precisely what each one
blocks is what makes a roadmap possible without weakening any of them.

## The ten preserved limitations

### 1. Unresolved CellGemma split membership
The [public documentation audit](../phase6d2a/cellgemma-documentation-audit.md)
records the holdout rule but no list of members. The materials available in the
repository cannot establish MYC's split status. No held-out generalization claim
follows. An investigation can still display the reference and its provenance.

### 2. Decoder feature-encoding uncertainty
Two first-party sources disagree: the technical report describes the decoder's directional
feature as **+1 or −1** (§M.1.3); the model card's own example uses a **1.0 / 0.0** flag
with a zero-based rank. This project used the model card's encoding. Recorded as a
documentation conflict, **not** as a defect.
**Blocks:** treating any decoded magnitude as a quantity. **Does not block:** the token
signs and their order, which the reports actually use.

### 3. Prediction-length sensitivity
Decoding the first 25 signed entries **in isolation** versus **inside the same 512-entry
generation** gives 0/25 and 25/25 sign agreement respectively; across that full generation
agreement is 273/512, and **0/64 in the bottom quarter of each direction list**. The
truncated-list explanation is supported for the top of the list; **the decoder is still not
validated**, and no decoded value has been compared with measured expression.
**Blocks:** decoded values entering a prompt (they do not, since `research-report-v2`);
any magnitude claim; any use of the lower half of a long list. **Does not block:** the
committed 25-entry prediction's use as a ranked, signed token list.

### 4. Unresolved independent biological validation
Phase 6D.2A found **no qualifying independent dataset within the documented search scope**
(final classes A 0, B 0, C 4, D 12). This is not a claim that none exists; six limitations
on the search are recorded.
This blocks a claim of independent biological validation. It leaves software
testing and usability evaluation open.

### 5. E1 remains external proxy agreement
The §0.2 compatibility conditions are assessed one at a time; the two that bear on E1's
classification — a candidate-specific normalization mapping, and the clip's compatibility
with a measured comparator — are **both open**. E1 is therefore external **proxy
agreement**, not validation of the model-defined direction.
**Blocks:** describing agreement with measured data, if it were ever obtained, as
validation. **Does not block:** anything buildable.

### 6. E2 remains blocked
Quantitative magnitude evaluation is blocked: the decoder's output scale is supported by
the pipeline description but not documented, and the manifest schema records no units and
no normalization.
**Blocks:** every quantitative magnitude claim, and any feature that would display one as
a result. **Does not block:** displaying decoded values **as experimental**, which the
application already does correctly.

### 7. Pending human retrieval annotation
Phase 4 reported provisional P@5 of 0.343 for the full strategy versus 0.514
and 0.457. [Phase 5A](../phase5a/findings.md) tested R1. Removing gene-group
ranking texts improved proxy results. Phase 5A reported identical ordered top-12
rankings for `released_full` and `expansion_no_diversity` across all 14 development
questions. A subsequent inspection of the committed reserved-split rankings confirms
the same result for all eight reserved questions, giving 22/22 identical ordered
top-12 lists across both splits ([`ablation_development.json`](../../benchmarks/phase5a/ablation_development.json),
[`ablation_reserved.json`](../../benchmarks/phase5a/ablation_reserved.json)). That inspection re-reads
artifacts already committed in Phase 5A; it is not a new experiment, not an
independent evaluation and not a renewed use of the reserved split for selection.
The observation is specific to the evaluated corpus, questions, ranking configuration
and cutoff, and **the reserved split remains spent**. Candidate pools varied. The R2 sort explanation was withdrawn
because the service already defaults to relevance.

[Phase 5B](../phase5b/findings.md) found identical measured metrics across candidate
depths on both splits. The equal-pool experiment compared five rankers over 424
papers. Lexical and semantic graders favored methods sharing their similarity
functions. Corrected full-depth fusion placed in the top two across both graders
and splits. That stability cannot establish relevance. No replacement was selected.

The [frozen human analysis plan](../../benchmarks/phase5b/human_label_analysis_plan.md)
distinguishes a 144-pair feasibility pilot (45–50% coverage per method) from the
316-pair union covering every method's top five. Neither has human labels at this
baseline. Only the latter supports a planned comparison, subject to adequate
judgments, uncertainty and disagreement rules.

### 8. Pending human evaluation of scientific interpretations

[Phase 5C](../phase5c/findings.md) exercises deterministic checks on synthetic
fixtures. A real quote may still reverse the source's meaning when removed from
context. No qualified human assessment of real reports is available here. The
[comparison design](../../benchmarks/phase5c/live_protocol.md) requires fresh
questions, qualified reviewers, an authorized budget and a shared-evidence runner.
A retrieval label cannot settle whether a generated interpretation is faithful.

### 9. The restriction on activating additional genuine predictions
Phase 6B's standing requirement, reaffirmed in Phase 6C: **no additional genuine prediction
may be activated before its token semantics have been independently established**, against
held-out measurements or a validated decoder. A manifest asserting a direction reference is
not evidence of one. Phase 6C's six prerequisites (established token semantics; recorded
units and normalization; a recorded gene vocabulary; a matched-pair design; a null
distribution; resolution of the decoder caveat) stand in order, each blocking the ones
after it.
**Blocks:** a second genuine prediction; therefore also any meaningful in-application
prediction comparison, and any benchmark of a second prediction. **Does not block:** the
loading, verification, selection and comparison machinery that already exists and is
correctly fenced.

### 10. The prohibition against presenting generated hypotheses as established results
Hypotheses are generated, untested and labelled as such; evidence labels are the model's
judgment; a verified excerpt shows that the paper says the words, not that it supports the
claim. `CONTRIBUTING.md`'s first rule is that nothing in the interface or a report may
overstate the evidence.
**Blocks:** any interface change that would make generated text read as a finding —
including, specifically, a conversational mode that feeds its own prior output back as
evidence. **Does not block:** conversation, if prior turns are labelled and validation runs
per turn (see [conversational-research-design.md](conversational-research-design.md)).

## What each proposed feature is blocked by

| Proposed feature | Blocked by | Verdict |
|---|---|---|
| Saved investigations | Privacy and integrity | Review opt-in local storage separately. Keep personal keys out, test deletion and verify identity before resuming. |
| Grouped reports | 10 | Keep each request independent. State that earlier turns are unavailable to the model. |
| Reuse, new queries and contextual prompts | 7, 8, 10 | Review each separately. Record the exact evidence supplied, keep prior prose separate, validate each turn and use fresh questions for comparative claims. |
| Publication filters (E4A) | 7 for quality claims | Filter selected evidence with stable IDs. Display uncited records without assuming a missed citation. |
| Wider candidates (E4B) | Missing records, rights, retention | Define a separate candidate record before offering a wider view. |
| In-app comparison and new genuine predictions | 9 and Phase 6C prerequisites | Defer the UI. Keep activation blocked. Descriptive CLI metrics confer no biological direction or magnitude agreement. |
| Interface and device provenance | 10 | Keep limitations adjacent to model judgments. Record observed device or unknown. |
| Concurrent queries | Ordering, service limits and partial results | Test first against deterministic offline responses. Timing benefits remain hypothetical. |
| Retrieval or prompt selection | 7, 8 and spent splits | Keep defaults. Use fresh evaluation questions and appropriate human review before comparative claims. |
| Hosting and accelerators | Separate operational decisions | Defer. Neither resolves scientific eligibility. |

## Product risks that are not scientific

1. **The built surface exceeds the shipped surface.** 2,278 lines of artifact and
   comparison code serve an empty registry and a CLI. Risk: a reader concludes the product
   does more than it does. Mitigation: the documents say plainly that comparison is CLI-only
   and the registry ships empty — this audit repeats it.
2. **The hosted deployment is discontinued while the README describes hosting at length.**
   Risk: a reader looks for an instance. Mitigation: `docs/limitations.md` states it;
   the README's measured-results table is dated and marked "since discontinued".
3. **In-memory budgets and caches reset on restart**, and the test deployment restarted
   twice in about ten hours with the cause not established. Risk: a hosted deployment's
   spending controls silently reset. Mitigation: `docs/step4-limits-and-cache.md` already
   says the counters are not the financial safeguard — the Google project's own
   configuration is.
4. **Existing reserved splits are spent.** They support regression tests and
   documented corrections. New confirmatory comparisons need fresh questions frozen
   before selection.
5. **Relationship counts dominate the Report tab.** Put the model-judgment qualifier
   alongside each count and check the mobile layout. See [UX audit](ux-audit.md).

## What must not change

E1 stays external proxy agreement. E2 stays blocked. The frozen Phase 6D.1 protocol stays
byte-identical. The `research-report-v2` prompt and its hash stay frozen. No additional
genuine prediction is activated before its token semantics are independently established.
No generated hypothesis is presented as an established experimental result. Phase 6D.2B
remains unauthorized.
