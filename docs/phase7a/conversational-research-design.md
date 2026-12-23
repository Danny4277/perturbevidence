# Conversational research — what it would take

**The priority area. Nothing here is implemented, and nothing here is authorized to be
implemented.** This is a design assessment with an incremental strategy.

## What exists today

Nothing. `state.reports` is a flat dictionary keyed by a hash of *(question, settings,
prediction digest)*. It has no ordering, no parent links and no notion of a turn. Asking a
second question runs the entire pipeline again — four Europe PMC queries, roughly 98
embeddings, one Gemini request, 110–198 s as measured — and the resulting report knows
nothing about the first. Evidence is reused only under index retrieval, and only as a side
effect of a shared index, which brings its own documented problem: evidence can then come
from outside this report's queries and depend on what was asked before.

## The nine things a follow-up must retain

| # | What must be retained | Where it is today | Difficulty |
|---|---|---|---|
| 1 | **The selected prediction** | `state.prediction_id` + a re-verified digest on every rerun | **Easy.** Already session-scoped and already checked. A turn must simply carry the digest it was made under, and the conversation must end — not silently re-base — if the prediction changes |
| 2 | **Biological context** | `selection.context` (`ExperimentContext`), rebuilt per report | **Easy.** Deterministic from the selection |
| 3 | **Retrieved publications** | A `VectorStore` that is discarded when the run ends | **Moderate.** The store must outlive the turn. Under runtime retrieval it is in memory and deliberately never saved; a conversation-scoped store is a new lifetime, between "one report" and "a saved index" |
| 4 | **Previously verified evidence** | `report.evidence` inside the stored report | **Easy to carry, hard to use correctly.** Reusing a verified excerpt in turn 3 is sound; *re-labelling* it is a new model judgment and must be recorded as one |
| 5 | **Existing interpretations** | `report.interpretations` | **Moderate, and the main scientific risk.** See "preventing accumulation" below |
| 6 | **Conversation history** | Does not exist | **Moderate.** A new structure, and the thing the current state layer cannot express |
| 7 | **Source provenance** | `GenerationRecord` and `RetrievalRecord` per report | **Moderate.** Provenance is per report today; it must become per turn, with the conversation carrying the invariants (prediction, checksums, prompt hash) once and each turn carrying its own queries, latency, tokens and validation counts |
| 8 | **Scientific uncertainty** | `automatic_limitations` recomputed per report | **Easy mechanically, important editorially.** Every turn must carry them; they must not degrade into a footnote the user scrolls past by turn four |
| 9 | **Experimental limitations** | Same | Same |

Items 1, 2, 4, 8 and 9 are close to free. Item 3 is a lifetime question. Items 5, 6 and 7
are the design.

## The nine design areas

### Session-based research conversations
A `ResearchConversation` holding an immutable header — prediction id, verified digest,
context, prompt variant, settings — and an ordered list of turns, each with its question,
its retrieval record, its generation record, its validated report and its own limitations.
The header is what makes the conversation safe: if the prediction's digest changes
mid-conversation, the conversation ends rather than continuing under a new subject. That
rule already exists for single reports (`state.current` is dropped when the digest
changes) and would simply be inherited.

### Persistent research investigations
A conversation is the unit worth saving, not a report. Recommended: **SQLite on the local
install, nothing on a hosted deployment.** Reports are already pydantic models, so
serialization is free; a single-file store needs no service, survives restarts, and is
greppable. Hosted persistence would mean accounts, data retention, deletion and a privacy
policy for third-party abstracts — the right answer there is to keep the hosted app
stateless and offer export.

### Follow-up retrieval
Three options, and the recommendation is explicit.
* **(a) Never retrieve again.** Cheapest, ~60 s saved per turn, and wrong — a follow-up
  about a gene the first retrieval never covered would be answered from unrelated
  abstracts.
* **(b) Always retrieve.** Correct and costs the full 110–198 s each turn, which destroys
  the feeling of a conversation.
* **(c) Retrieve conditionally, and say so.** Build the follow-up's plan, compare its
  queries with those already run, and fetch only the new ones into the conversation's
  store. **Recommended.** Each turn then records which queries were new and which were
  reused, which keeps the audit trail intact — and the honest display is a line per turn
  saying *no new literature was searched for this question*.

### Evidence reuse
Rank the conversation's whole store for each turn, not just that turn's additions. This is
index retrieval's behaviour scoped to one conversation, which also contains index
retrieval's documented hazard: evidence can come from a query the user no longer remembers
asking. The mitigation is display, not mechanism — each evidence item should say which turn
first retrieved it.

### Distinguishing previous generated claims from published evidence
**The hardest requirement, and the one that decides whether this is safe.** By turn three
the model's context contains its own earlier prose, and a model asked to build on its own
output will treat it as established. Required:
* Prior turns enter the prompt in a **separate, explicitly labelled section** —
  *previously generated interpretation, not evidence* — never interleaved with abstracts.
* Prior *interpretations* enter as claims-with-provenance, never as findings.
* Evidence ids stay stable across the conversation, so `[E7]` means the same paper in turn
  one and turn five.
* Validation runs per turn against the conversation's full evidence set, so a citation to
  a paper retrieved in turn one is valid in turn four and a citation to nothing is still
  removed.
* **A new prompt variant is required.** `research-report-v2` is frozen and takes no prior
  turns; a conversational variant is a new, unvalidated candidate and must be labelled as
  one, exactly as `v2-context` and `v3-experimental` are today.

### Preventing unsupported claims from accumulating across turns
Four mechanisms, in increasing cost:
1. **Re-validate every turn against the full evidence set** — mechanical, already built,
   just needs the wider set.
2. **Never let a prior interpretation become a citation.** A turn may refer to what was
   said before; it may not cite it as evidence. Enforceable in the validator: evidence
   markers must resolve to retrieved papers, which they already must.
3. **Carry a per-turn claim ledger** — each interpretation records the turn it first
   appeared in and the evidence it rested on then, so a claim that has quietly lost its
   support becomes visible.
4. **Cap the chain.** After *n* turns (suggested: five) require a fresh retrieval, or
   start a new conversation. Crude, effective, and honest about what it is for.

Without at least 1 and 2, a conversation is a mechanism for laundering generated text into
apparent evidence, which is the one thing this project has spent five phases refusing to do.

### Managing model context length
Measured today: 4,687 prompt tokens, 1,572 output, 2,899 thinking, 9,158 total for one
report with *k* = 12 abstracts. Abstracts dominate. Naively appending full turns would
reach roughly 25,000 prompt tokens by turn four — within Gemini's window but increasingly
expensive and increasingly self-referential. Recommended: send the **full abstracts once**
(they do not change), then per prior turn send **only its summary and its interpretation
headings**, not its full prose. That holds growth to a few hundred tokens a turn.

### Cost and request limits
One Gemini request per turn, so a five-turn conversation costs five requests. The existing
machinery mostly covers it — `GenerationGate`, `DailyBudget`, `SharedPause`,
per-session allowances — but **the per-session allowance counts reports, and a
conversation turn is a report**, so a hosted deployment would need a per-conversation turn
cap as well, or one visitor exhausts the daily budget in one conversation.

### Research conversation exports
Extend rather than invent: a conversation export is the ordered turns with the header's
invariants stated once and each turn's own provenance beneath it, in the same JSON and
Markdown shapes. A reader must be able to see, for any claim, which turn produced it and
what evidence existed at that point. The existing exports already carry everything needed.

## Incremental strategy

Four steps, each shippable, each useful on its own, in dependency order. **Steps 1 and 2
are worth doing whether or not conversation is ever built.**

**Step 1 — Extract the controller and introduce a store.** *(1–2 weeks.)* Move
`generate()` / `_run()` out of `streamlit_app.py` behind a plain function over a request
and a store protocol; implement the protocol with today's session dictionary so behaviour
is unchanged. *Done when:* a report can be generated in a test with no Streamlit, and the
application behaves identically.

**Step 2 — Persist investigations.** *(1 week.)* A SQLite implementation of the same
protocol on local installs; a saved-reports list; reopening a report with its full
provenance. *Done when:* a report generated before a restart opens after it, byte-identical
in its export. This alone removes the largest gap in [feature-inventory.md](feature-inventory.md).

**Step 3 — Conversation structure, without a conversational prompt.** *(1–2 weeks.)*
Group turns under a conversation with the immutable header; show them in order; carry the
evidence store across turns and reuse it; display which queries were new. **Each turn is
still generated independently** — the model does not see prior turns. The user gets
continuity, evidence reuse and roughly 60 s a turn; the scientific risk is nil, because
nothing new enters the prompt. *Done when:* a three-turn conversation exports as one
document with per-turn provenance and no prompt change.

**Step 4 — The conversational prompt variant.** *(2–3 weeks, and the only step with real
scientific risk.)* A new labelled variant that receives prior turns in a separate
*previously generated, not evidence* section; per-turn validation against the full
evidence set; the claim ledger; the turn cap. **Gated on a reserved question set existing**
(see the roadmap), because this is a prompt change and the Phase 4, 5A and 5B question sets
are spent — without new held-out questions there is no way to show the conversational
variant is not worse. *Done when:* the variant is evaluated against single-shot v2 on the
new set with a recorded result, whichever way it comes out.

**Total: five to eight weeks**, of which the first three weeks are architecture work that
is valuable regardless and carries no scientific risk at all.
