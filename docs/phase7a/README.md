# Phase 7A — product, architecture and research-workflow audit

**Read-only audit. No production functionality was added, changed or removed.**
Baseline `111da7a28c8e76b3136dc267391f70a13732e15f`; the diff is documentation and
screenshots only, and `git diff --name-only main -- '*.py' app src scripts tests benchmarks data`
returns nothing.

## What this audit is, and what it is not

Everything here is drawn from four sources, named per finding: the code as it stands at the
baseline, the committed research records of Phases 3 to 6D.2A, the test suite, and the
application run locally in its approved offline configuration
(`BIOCOPILOT_RETRIEVAL=runtime`, no API key, historical example mode). The walkthroughs in
[researcher-workflows.md](researcher-workflows.md) are **expert heuristic assessments
performed by reading the running application and its code** — they are not human usability
testing, no person other than the author used the application for them, and no participant
was recruited, observed or surveyed.

No Gemini request, Europe PMC request, model download, dataset acquisition, inference or
accelerator execution took place. External expenditure: **$0**.

## What a researcher can do today

1. **Ask separate questions about a prediction.** A session can hold several reports and
   reuse a matching request. The model receives no previous turn. A new topic changes
   ranking but leaves the reference prediction's four Europe PMC searches unchanged.
   See the [worked example](conversational-research-design.md#four-questions-one-search-plan).
2. **Keep exports, but lose the in-app history on reload.** Users can download JSON and
   Markdown. Local index mode can save papers. A limited hosted cache can serve eligible
   reports across sessions. None provides a named investigation that can be reopened.
   See [state lifetimes](architecture-audit.md#state-lifetimes).
3. **Inspect selected papers.** The historical example shows twelve cards. The highest
   ranked paper has no citation, which invites inspection. Relevance to a particular
   claim requires judgment. The report omits the wider candidate list.
4. **Use different tools for different tasks.** A local registry enables prediction
   selection. Comparison is available through the CLI and library. Keep Streamlit for
   now and review controller extraction separately from opt-in local storage.
5. **Evaluate different claims separately.** Offline tests can establish workflow
   behavior. The 144-pair pilot is designed to test feasibility. Comparative retrieval,
   interpretation quality and independent biological validation each need separate
   evidence. See the [release criteria](development-roadmap.md#three-separate-decisions).

The proposed changes are planning estimates. This audit implements none of them.
The roadmap uses E1 and E2 as engineering item IDs. In the scientific status below,
E1 and E2 refer to the Phase 6D.1 endpoints.

## Documents

| Document | What it contains |
|---|---|
| [product-vision.md](product-vision.md) | Six intended capabilities, their availability and the remaining gaps |
| [feature-inventory.md](feature-inventory.md) | Twenty-six features, each with status, source files, four accessibility columns, tests, limitations, what is missing and a priority |
| [researcher-workflows.md](researcher-workflows.md) | Five researcher profiles against twelve capabilities, with the friction, missing capabilities, confusing terminology and incorrect assumptions found |
| [ux-audit.md](ux-audit.md) | Eighteen aspects of the running application, with seventeen screenshots |
| [architecture-audit.md](architecture-audit.md) | The execution path end to end, a diagram of the current implementation, coupling, bottlenecks, and the Streamlit question answered against explicit requirements |
| [conversational-research-design.md](conversational-research-design.md) | A four-question trace, four separate proposals and nine design checks |
| [scientific-computing-opportunities.md](scientific-computing-opportunities.md) | Nine candidate workloads, measured against hypothetical, and the experiment that would establish each benefit |
| [scientific-risks.md](scientific-risks.md) | The ten preserved limitations, what each blocks, and what may proceed with which safeguard |
| [development-roadmap.md](development-roadmap.md) | Prioritized phases with benefit, complexity, dependencies, risks, effort, measurable outcome and acceptance criteria; the shortest credible path to v1.0 |
| [portfolio-readiness.md](portfolio-readiness.md) | The repository against six professional expectations; what is demonstrable, what needs evidence, what should not be claimed |
| [screenshots/](screenshots/) | Seventeen captures of the application at this baseline |

## What this audit does not change

The frozen Phase 6D.1 evaluation protocol, the `research-report-v2` prompt and its hash, the
retrieval defaults, `CACHE_VERSION`, the reference prediction and every benchmark record are
untouched and were verified unchanged. E1 remains external proxy agreement, E2 remains
blocked, Phase 6D.2B remains unauthorized, and no eligibility threshold is relaxed anywhere
in these documents.
