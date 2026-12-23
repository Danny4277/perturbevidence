# Research across multiple questions

This is a design proposal. The running app retains reports by request key within a
session. Selecting a matching result can avoid a new run. A new question receives
no prior turn, even when both reports remain available in memory. A saved local
index can contribute papers from other searches. See [state lifetimes](architecture-audit.md#state-lifetimes).

## Four questions, one search plan

Trace through [the plan builder](../../src/pipelines/evidence.py#L168-L222) with
the same reference prediction, context, gene order, group size (eight) and released
strategy. This is a code walkthrough. No queries were sent.

1. `MYC AND K562`
2. `MYC AND (knockdown OR CRISPRi OR depletion OR "loss of function" OR inhibition)`
3. `MYC AND (...)` with the first positive-group symbols joined by `OR`.
4. `MYC AND (...)` with the first negative-group symbols joined by `OR`.

The signs determine grouping and do not appear as search constraints. Only the
question ranking text changes across the four turns below. Each fresh runtime run
with fetching enabled plans all four queries. The final column models exact query
deduplication in a hypothetical investigation with successful, still-fresh results.

| Turn | Standalone question about MYC knockdown in K562 | Planned queries today | Additional distinct queries with reuse |
|---|---|---:|---:|
| 1 | Which evidence concerns erythroid differentiation? | 4 | 4 |
| 2 | What evidence concerns mitochondrial function? | 4 | 0 |
| 3 | Which papers discuss ribosome biogenesis? | 4 | 0 |
| 4 | What evidence concerns apoptosis? | 4 | 0 |

Sixteen planned query executions represent four distinct strings. Retries, paging,
cache hits, disabled fetching and failures can change the actual request count.
Reranking may surface different papers from the same pool. Deduplication alone
cannot find a missing paper on apoptosis. A repeated live query may return newer
results. Query equality by itself establishes neither freshness nor topical coverage.

## Four changes to review separately

1. **Group independent reports (E3).** Show a named investigation with ordered
   turns, parent links and explicit standalone questions. Use the current single-turn
   pipeline. Ask the user to expand “What about that paper?” into a full question.
   Show “Previous answers are not sent to the model.” Test the actual provider inputs
   against standalone calls with the same evidence. Grouping promises no speedup.
2. **Reuse a bounded collection and rerank it.** A future opt-in mode could search
   an investigation's existing records. Display “Reranked saved papers. No new
   search.” Show age, source turns, query failures and coverage. A different pool
   can change the prompt and conclusions with the same template. Evaluate separately.
3. **Acquire literature for a new topic.** This requires new query planning.
   Preview proposed terms before sending them externally, record the user's choice
   and allow an explicit refresh. Compare coverage and relevance on fresh questions
   against the existing plan before proposing a new default.
4. **Interpret context (O1).** Only a separately versioned, evaluated prompt could
   use previous turns to resolve references. Keep the released prompt frozen.
   Isolate this test from acquisition changes by supplying identical evidence to both
   arms. Ambiguous references require clarification.

## Nine design checks

| Area | Required behavior for a future implementation |
|---|---|
| Investigation identity | Bind the investigation to the verified prediction digest, context and provenance. Recheck before each new turn. An unavailable or changed selection permits historical inspection only. Start a separate investigation after an explicit switch. |
| History | Give every turn an immutable ID, parent, timestamp, question, settings and result status. Preserve prior revisions on regeneration. A display of a cached result links to its origin and records no fictitious requests. |
| Storage | Start with session state. Keep durable storage local and opt-in under the [roadmap's safeguards](development-roadmap.md#local-storage-contract). Exclude private collections and contextual turns from shared caching. Separate lookup by investigation, evidence snapshot, history version and prediction digest. |
| Acquisition | Key reuse by provider, full query, parameters, result limits and snapshot time under an explicit expiry policy. Keep failures and partial results visible. Retry failed or stale queries only through authorized controls. Preserve earlier snapshots on refresh. |
| Evidence | Retain stable paper keys, source versions or digests and original query/turn membership. Track the selected set and the evidence actually supplied for each generation. An old report alone cannot reconstruct the whole candidate pool. |
| Claims | Treat earlier prose as untrusted generated material. Link each revisited claim to the originating turn, status and cited sources. Show changed judgments side by side. Repetition adds no support. |
| Uncertainty | Carry prediction caveats, conflicting evidence, incomplete coverage and insufficiency into every view and export. Missing source text prevents fresh excerpt checks. Never silently present an old check as a new one. |
| Cost | Bound investigation turns, input size, output size and provider attempts. Check limits before each outbound attempt, including retries. Report actual calls, token usage where available, cache hits and failures separately. |
| Export | Reopen the immutable report, prompt version and digest, per-turn retrieval and generation records, validation results and limitations without rerunning. Omit secrets and respect redistribution limits on abstracts. |

### A citation can change its meaning across turns

If turn 1 assigns `E1` to paper A and turn 2 assigns `E1` to paper B, a literal
reference to `E1` in the history is ambiguous. Resolve it by turn and stable paper
key. To cite A again, include A's source text in the new evidence, assign a current
ID and validate against that source. Each independent generation needs its own
evidence payload. A previous answer or verified string cannot substitute for it.
A matching excerpt still requires a reader to judge whether it supports the claim.

Test ID collisions, missing abstracts, contradictory updates, failed refresh,
expired snapshots, changed prediction digests and context overflow with offline
fixtures. When the budget cannot accommodate the evidence, narrow the question or
mark coverage incomplete. Never silently remove caveats or sources for retained claims.

### What reuse might save

In [one deployment run](scientific-computing-opportunities.md#deployment-observations)
search and document embedding took 35.8 + 26.9 = 62.7 seconds. Avoiding both entire
stages would remove about a minute **in that example** before accounting for lookup,
freshness checks and reranking. The app has no measured follow-up speedup. A reuse
experiment must also compare evidence coverage, stale records and answer quality.
