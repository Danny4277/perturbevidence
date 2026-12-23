# Scientific and product risks

The standing limitations from Phases 3 to 6D.2A, preserved verbatim in substance, each with
what it actually blocks. **No requirement is relaxed here, no threshold is changed, and no
limitation is retired.** Where a proposed feature is affected, the safeguard is named.

The purpose of this document is narrow and worth stating: several of these limitations are
regularly treated as blocking everything, and they do not. Knowing precisely what each one
blocks is what makes a roadmap possible without weakening any of them.

## The ten preserved limitations

### 1. Unresolved CellGemma split membership
Whether **MYC** was in the K562 training partition or in the quarantined held-out pool for
the released checkpoint is **not published**. The technical report documents the holdout
rule (§M.2.3) and not its membership; `docs/phase6d2a/cellgemma-documentation-audit.md`
records this as unknown, and `docs/phase6d2a/maintainer-inquiry-draft.md` is the prepared,
unsent question.
**Blocks:** any statement that a result on this prediction is held-out generalization — in
*either* direction. **Does not block:** anything in the application.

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
**Blocks:** every claim of validation. **Does not block:** development, which is the point
of this document.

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
`benchmarks/phase5b/`: the 144-pair pilot is prepared, the analysis plan is written with a
dated pre-annotation clarification, and **"No human has annotated."**
**Blocks:** any claim about retrieval quality beyond the proxy-graded measurements already
recorded — including the uncomfortable one, that the full strategy ranked **last of three
rankers** (P@5 0.343 against 0.514 and 0.457), cause not isolated. **Does not block:**
building retrieval *features*; it blocks claiming they are better.

### 8. Pending human evaluation of scientific interpretations
`docs/phase5c/findings.md`: **"No real Gemini report has been scored against this taxonomy
by a human."**
**Blocks:** any accuracy figure for evidence labels or interpretations. **Does not block:**
shipping them with the qualifications already in place.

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
| Report persistence and saved investigations | nothing | **Proceed.** Storing a report changes no scientific claim |
| Conversational follow-up, **structure only** (step 3: no prompt change, no prior turns in the prompt) | nothing | **Proceed.** Each turn is still an independent, validated report |
| Conversational follow-up, **with a conversational prompt** (step 4) | **10**, and the spent question sets | **Proceed only with safeguards**: prior turns in a separate *previously generated, not evidence* section; per-turn validation against the full evidence set; a claim ledger; a turn cap; a **new reserved question set** before the variant may be called no worse than v2 |
| Interactive literature exploration (sort, filter, drill, papers below *k*) | **7** for any *claim*, nothing for the feature | **Proceed.** Showing more of what was retrieved adds no claim. Do not add a relevance score that implies validated quality |
| Research workspaces | nothing | **Proceed** |
| In-application prediction comparison | **9**, and Phase 6C prerequisites 1–3 | **Do not build.** With only one genuine prediction plus labelled fixtures, a comparison UI would invite exactly the misreading the Phase 6C limitations exist to prevent |
| Activating a second genuine prediction | **9**, **1**, **2**, **3** | **Blocked.** The gate is scientific and compute cannot remove it |
| Interface improvements, mobile, line length, terminology | nothing | **Proceed** |
| Recording the embedding device in provenance | nothing | **Proceed.** It closes a provenance hole |
| Europe PMC concurrency | nothing scientific | **Proceed**, with the assertion that the retrieved set and the resulting evidence selection are identical |
| Retrieval improvements (the R1 ablation, the R2 sort) | **7**, and spent question sets | **Blocked until a new reserved question set exists.** Writing the questions *before* any change is the first step, and it is cheap: the frozen 424-paper pool supports new questions with no new fetching |
| Human annotation (retrieval and interpretation) | nothing but effort | **Proceed. This is the highest-value unblocking move in the project** |
| Accelerator benchmarking of CellGemma | **9** | **Blocked.** Faster generation of predictions that may not be activated has no scientific value |
| A public hosted deployment | nothing new; operational only | **Proceed if wanted**, with the known in-memory budget and cache caveats |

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
4. **All reserved question sets are spent.** Risk: any retrieval or prompt change is
   unevaluable, and the temptation is to ship it anyway. Mitigation: write new questions
   before the change, every time.
5. **The most prominent number in the interface is the least validated.** The four
   relationship counts are the largest elements on the Report tab. Mitigation is in
   [ux-audit.md](ux-audit.md) and costs one string per group heading.

## What must not change

E1 stays external proxy agreement. E2 stays blocked. The frozen Phase 6D.1 protocol stays
byte-identical. The `research-report-v2` prompt and its hash stay frozen. No additional
genuine prediction is activated before its token semantics are independently established.
No generated hypothesis is presented as an established experimental result. Phase 6D.2B
remains unauthorized.
