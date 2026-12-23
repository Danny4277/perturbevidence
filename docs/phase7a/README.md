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

## The five findings that matter

1. **The product is complete for one question type and has no second step.** Every
   capability in the original vision except conversational research is implemented and
   reachable; what is missing is not a component but a *loop*. A researcher can ask one
   question and read one report; asking a second discards everything the first established
   and re-runs the whole pipeline from Europe PMC. See
   [feature-inventory.md](feature-inventory.md) and
   [conversational-research-design.md](conversational-research-design.md).
2. **Nothing a researcher produces survives the browser tab.** Reports live in
   `st.session_state` and nowhere else; there is no save, no reopen, no history, no
   workspace. The CLI writes to `data/reports/` — the application does not. This is the
   single largest gap between what the application does and what the people it is built
   for do all day.
3. **Two finished capabilities are invisible in the interface.** Prediction comparison
   (1,307 lines, 77 tests) and multi-prediction selection exist and work, but comparison is
   CLI-only by instruction and selection appears only when a local registry is configured.
   The shipped surface is narrower than the built surface.
4. **The architecture is sound for what it does and is the binding constraint on what
   comes next.** Streamlit's whole-script rerun model and session-scoped state are an
   excellent fit for one-shot report generation and a poor fit for multi-turn research. The
   recommendation is **not** to migrate: it is to move state out of `st.session_state`
   behind a persistence interface first, which is the part a migration would need anyway.
   See [architecture-audit.md](architecture-audit.md).
5. **The scientific limitations block less than they appear to.** Of the ten standing
   limitations, none blocks conversational research, saved investigations, literature
   exploration or interface work; they block exactly three things — activating a second
   genuine prediction, reporting biological directional agreement, and any claim of
   validation. See [scientific-risks.md](scientific-risks.md).

## Documents

| Document | What it contains |
|---|---|
| [product-vision.md](product-vision.md) | The six intended capabilities, each marked achieved, partial, deferred, superseded or missing; scope drift; historical ambition against current capability |
| [feature-inventory.md](feature-inventory.md) | Twenty-six features, each with status, source files, four accessibility columns, tests, limitations, what is missing and a priority |
| [researcher-workflows.md](researcher-workflows.md) | Five researcher profiles against twelve capabilities, with the friction, missing capabilities, confusing terminology and incorrect assumptions found |
| [ux-audit.md](ux-audit.md) | Eighteen aspects of the running application, with seventeen screenshots |
| [architecture-audit.md](architecture-audit.md) | The execution path end to end, a diagram of the current implementation, coupling, bottlenecks, and the Streamlit question answered against explicit requirements |
| [conversational-research-design.md](conversational-research-design.md) | What follow-up questions would require, nine design areas, and a four-step incremental strategy |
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
