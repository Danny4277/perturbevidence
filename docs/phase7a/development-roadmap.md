# Prioritized development roadmap

Derived from the audit, not from a wish list. Every item traces to a finding in
[feature-inventory.md](feature-inventory.md), [researcher-workflows.md](researcher-workflows.md),
[ux-audit.md](ux-audit.md) or [architecture-audit.md](architecture-audit.md), and every item
is checked against [scientific-risks.md](scientific-risks.md) before it appears.

Effort estimates assume one developer working at the pace the existing phases demonstrate.
**Nothing here is authorized; this is a recommendation.**

## Essential — the path to v1.0

### E1. Extract the controller and introduce a store interface
**Benefit.** None directly for a researcher — this is the enabling change for E2, E3 and
everything conversational.
**Scientific value.** None, and no risk: behaviour is unchanged by construction.
**Complexity.** Moderate. Move `generate()` / `_run()` out of `app/streamlit_app.py` behind
a plain function over a request and a store protocol; implement the protocol with today's
session dictionary.
**Dependencies.** None. **Risks.** Regression in the access gate, the cache or failure
recording — mitigated by the 986 existing tests, several of which exercise exactly those paths.
**Effort.** 1–2 weeks.
**Measurable outcome.** A report can be generated in a test with no Streamlit import.
**Acceptance.** All 986 tests pass unchanged; a new test generates a report through the
controller with a mock provider and no Streamlit; `streamlit_app.py` falls below ~500 lines.
**Priority: P1.**

### E2. Persist and reopen research
**Benefit.** The largest gap in the product. Today the CLI can keep a report and the
application cannot; reload loses everything.
**Scientific value.** Indirect but real: reproducibility means little if the artifact
cannot be reopened.
**Complexity.** Low given E1. SQLite on local installs; hosted stays stateless and offers
export.
**Dependencies.** E1. **Risks.** Storing third-party abstracts on disk — already true of
`data/index/`, and the same licensing note applies; schema migration as the report model
evolves, mitigated by storing the pydantic JSON whole.
**Effort.** 1 week.
**Measurable outcome.** A report generated before a restart opens after it.
**Acceptance.** Saved list; reopen with full provenance; export byte-identical to the
original; delete works; hosted mode stores nothing and a test asserts it.
**Priority: P1.**

### E3. Conversation structure without a prompt change
**Benefit.** The priority area, at zero scientific risk. Turns grouped under one
conversation with an immutable prediction header; the evidence store carried across turns
and reused; new queries only. Roughly 60 s saved per follow-up.
**Scientific value.** Neutral: each turn is still an independent, fully validated report,
because the model never sees prior turns.
**Complexity.** Moderate. **Dependencies.** E1, E2.
**Risks.** Evidence reuse brings index retrieval's documented hazard — evidence from a
query the user no longer remembers asking — mitigated by showing which turn first retrieved
each item.
**Effort.** 1–2 weeks.
**Measurable outcome.** A three-turn conversation exports as one document with per-turn
provenance; turns 2 and 3 are measurably faster than turn 1.
**Acceptance.** The conversation ends rather than re-bases if the prediction digest
changes; each turn records which queries were new and which were reused; `research-report-v2`
and its hash are untouched.
**Priority: P1.**

### E4. Make the Publications tab explorable
**Benefit.** The cheapest large improvement available. Sort, filter by label and by cited
state, search, and access to papers ranked below *k*. In the shipped example the
top-ranked paper is **not cited** — the case a researcher most wants to pull on, and today
cannot.
**Scientific value.** Positive: it makes the gap between what was retrieved and what was
cited visible rather than implicit.
**Complexity.** Low — all the data is already in the report.
**Dependencies.** None. **Risks.** Adding any control that implies validated relevance;
mitigated by labelling scores as cosine similarity, which the tab already does.
**Effort.** 3–5 days.
**Measurable outcome.** Every retrieved paper, including those below *k*, is reachable in
at most two interactions.
**Acceptance.** Sort by score and by cited state; filter by label; the uncited top-ranked
paper is findable in one click; no new scientific claim appears anywhere on the tab.
**Priority: P1.**

### E5. Human annotation — retrieval relevance and interpretation quality
**Benefit.** Indirect for users, decisive for everything else.
**Scientific value.** **The highest in the project.** Two pilots are prepared and waiting:
the 144-pair retrieval set (`benchmarks/phase5b/`, with its analysis plan and dated
pre-annotation clarification) and the Phase 5C interpretation taxonomy. Neither has a single
human label. Until they do, no quality claim about retrieval or interpretation can be made
at all, and the only measured retrieval result on the table is that the shipped strategy
ranked **last of three**.
**Complexity.** Low technically, real in effort — this is reading and judging.
**Dependencies.** None. **Risks.** A single annotator is a single annotator; record it as
such, and prefer a second rater on a subset.
**Effort.** 1–2 weeks of annotation.
**Measurable outcome.** The first quality numbers the project has ever had.
**Acceptance.** Labels recorded under the frozen plan with no post-hoc changes to the
rubric; results published whichever way they come out.
**Priority: P1.**

### E6. A new reserved question set
**Benefit.** None directly; unblocks four other items.
**Scientific value.** High. The Phase 4, 5A and 5B sets are **all spent**, so no retrieval
change, prompt change or conversational variant can currently be shown not to be worse.
Phase 4's recommendations already say this is the first thing to do, and that it is cheap:
the frozen 424-paper pool supports new questions with no new fetching.
**Complexity.** Low. **Dependencies.** None, and it must be written **before** any change it
will evaluate.
**Risks.** Writing questions with a change in mind biases the set — mitigated by writing and
freezing them first, as the earlier phases did.
**Effort.** 2–4 days.
**Measurable outcome.** A frozen, committed set with its protocol.
**Acceptance.** Committed before any retrieval or prompt change; never used for selection
and evaluation at once.
**Priority: P1.**

### E7. Interface corrections
**Benefit.** Removes the misreadings most likely to matter.
**Scientific value.** Positive: the current hierarchy makes the least validated content the
most prominent.
**Complexity.** Low; most of it is CSS and strings.
**Scope.** Constrain prose line length; put *model-labelled* on the evidence group headings
rather than in a caption below the counts; rename *verified* to *quote checked*; a
mobile-first onboarding pass with the example above the explanation and the badge row kept
horizontal; **record the embedding device in provenance** (the one provenance hole in the
application).
**Dependencies.** None. **Risks.** None material.
**Effort.** 1 week total.
**Measurable outcome.** On a 375 px viewport, a control is reachable without scrolling past
the introduction; every report records its embedding device.
**Acceptance.** No claim is weakened or strengthened by any wording change — each one is
reviewed against `CONTRIBUTING.md`'s first rule.
**Priority: P1.**

## Optional enhancements

### O1. The conversational prompt variant
A new labelled variant receiving prior turns in a separate *previously generated, not
evidence* section, with per-turn validation against the full evidence set, a claim ledger
and a turn cap. **Dependencies: E3 and E6.** Risk: the accumulation failure described in
[scientific-risks.md](scientific-risks.md) item 10 — this is the one item on the list with
real scientific risk. Effort 2–3 weeks. Acceptance: evaluated against single-shot v2 on the
new reserved set, with the result published whichever way it falls. **P2.**

### O2. Europe PMC concurrency
Four queries in parallel; expected ~24 s → 8–12 s (hypothetical). Dependencies: none.
Risks: per-query error recording and deterministic ordering must be preserved. Effort:
days. Acceptance: identical retrieved set and identical evidence selection, asserted by a
test. **P2.**

### O3. Export improvements
BibTeX or RIS for the cited papers; a per-hypothesis export. Effort: days. **P2.**

### O4. Gene-to-evidence linking
Clicking a gene in the token list filters the evidence and publications to items mentioning
it. Dependencies: E4. Effort: 3–5 days. **P2.**

### O5. A second historical example
A `research-report-v2` example, which would retire three of the four dated annotations the
current example carries. Effort: days plus one live run. **P2.**

### O6. A light theme
Real work: the three data colours must be re-stepped and re-validated against a light
surface, as `app/styles.py` records was done for the dark one. Worth doing only alongside a
print or figure export. Effort: 1 week. **P3.**

### O7. Resume a hosted deployment
The software is complete and was measured. Needs durable budget and cache state first, which
the observed restarts expose. Effort: days plus operations. **P3.**

## Explicitly not recommended

* **In-application prediction comparison.** Blocked by the Phase 6B/6C requirements; with
  one genuine prediction and labelled fixtures it would invite the misreading those
  limitations exist to prevent.
* **Activating a second genuine prediction.** Blocked until its token semantics are
  independently established.
* **Accelerator benchmarking of CellGemma.** Blocked by the same gate; faster generation of
  predictions that may not be activated has no scientific value.
* **A frontend/API migration.** E1 delivers the benefit at a fifth of the cost; revisit only
  if a deployment must serve concurrent researchers or stream generation.
* **Semantic citation checking.** An unvalidated semantic check would be worse than the
  current honest mechanical one.
* **Any new infrastructure** — a queue, a vector database, a container platform,
  accounts. Nothing in this audit needs one. A SQLite file is the whole persistence story.

## The shortest credible path to v1.0

**E1 → E2 → E4 → E7 → E3**, with **E5 and E6 run in parallel** since they need no code.

**Elapsed: six to eight weeks.**

| Week | Work |
|---|---|
| 1–2 | E1 controller + store interface; **E6 question set** written and frozen alongside |
| 3 | E2 persistence; **E5 annotation** begins |
| 4 | E4 publications exploration |
| 5 | E7 interface corrections; E5 annotation completes and is published |
| 6–7 | E3 conversation structure |
| 8 | Release preparation |

### What "v1.0" means, stated so it can be checked

PerturbEvidence v1.0 is **a research application in which one researcher can conduct and
keep a multi-question investigation of one precomputed perturbation prediction against the
literature, with every claim traceable to a checked source, and with the project's own
quality measured rather than asserted.**

It is reached when all nine of these hold:

1. A researcher can ask a question, read the report, ask a follow-up, and see both in one
   investigation.
2. That investigation survives a restart and reopens with full provenance.
3. Every retrieved paper, cited or not, is reachable and inspectable.
4. Every report records its prediction, checksums, prompt version and hash, settings,
   queries, coverage, timings, tokens, validation log **and the embedding device**.
5. Human-annotated retrieval relevance and interpretation quality figures exist and are
   published, whatever they say.
6. A new reserved question set is frozen and unused.
7. The documented scientific limitations are unchanged, unrelaxed and visible in the
   application.
8. All four CI jobs pass; the application installs and runs offline on macOS, Linux and
   Windows with one command.
9. No claim of biological validation appears anywhere.

**What v1.0 deliberately is not.** It does not run CellGemma, does not interpret a second
genuine prediction, does not claim validation, does not compare predictions in the
interface, and does not need a public deployment to be complete. Every one of those is
blocked by a documented scientific requirement rather than by effort, and v1.0 is defined
to be reachable without weakening any of them.

**When to stop.** When the nine criteria hold. The strongest recommendation in this audit
is to resist adding a tenth: the project's risk is not that it will do too little, it is
that research phases will continue to accumulate while the application a researcher
actually uses stays where Phase 6B left it.
