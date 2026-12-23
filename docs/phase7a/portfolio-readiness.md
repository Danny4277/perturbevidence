# Portfolio and research readiness

The repository as it stands, against six professional expectations. **Scientific integrity
takes precedence over presentation throughout**, and the "claims to avoid" sections are the
most important part of this document.

## What the repository actually contains

11,546 lines of application and library code, 986 tests passing offline with no
key, index, model download or network; four CI jobs on Ubuntu and Windows; 80
documentation files, including 41 phase research records across eleven phase directories; checksummed prediction
artifacts; eleven reproducible comparison examples; four releases; and a documented,
measured and now discontinued test deployment.

## 1. Machine learning engineering

**Demonstrable.** Integration of three models with distinct roles (a generative biological
foundation model, a 300 M embedding model run locally, a hosted LLM) and genuinely
different failure modes. Schema-constrained generation with a single retry and bounded
timeouts. Provider and embedder as protocols with offline implementations — the reason the
whole suite runs with no network. Prompt versioning with a content hash, frozen in
production, with two labelled unvalidated candidates kept separate. A cache identity that
includes the prompt variant and template digest. The application loads precomputed
CellGemma results. The generation experiments are separate.

**Evidence boundary.** Phase 4's provisional P@5 (0.343 versus 0.514 and 0.457)
motivated [Phase 5A ablations](../phase5a/findings.md). [Phase 5B](../phase5b/findings.md)
then tested candidate depth and equal-pool rankers. Results depended on the proxy
grader. No strategy earned a default change. A human retrieval pilot is prepared.
The interpretation comparison remains a design. Neither yields a human quality
figure today. No prompt superiority or end-to-end scientific accuracy is established.

## 2. Applied AI engineering

**Demonstrable, and the strongest category.** A production RAG pipeline where the
validation layer is the product: unknown citations removed, quotations checked verbatim
against their source, gene identity and direction checked against the prediction, every
action counted and displayed. Prompt-injection handling at the untrusted-text boundary.
Secret handling with a real threat model — a personal key held in session memory only,
never logged, written, cached, exported or placed in provenance, with a test that asserts
no leak using a marker question and fabricated keys, and no silent fallback to a shared
key. An error taxonomy that distinguishes this application's limits from the provider's and
always says whether anything was sent. Cost control at four levels. A terms-of-use gate.
Graceful degradation: a failed literature query becomes recorded incomplete coverage, not a
crash.

**Needs more evidence.** No live instance a reader can try. No concurrency beyond one
report at a time. The discontinued deployment restarted twice in about ten hours with the
cause not established.

**Avoid claiming.** Production scale — it is one report at a time with in-memory state.
That validation checks meaning; it checks form, and the repository says so in three places.

## 3. Healthcare AI

**Demonstrable.** Correct and consistent refusal of clinical framing: the CellGemma model
card's prohibition is quoted, "not for clinical use" appears in the README, the terms and
the application, and no output is presented as medical advice. An explicit instruction not
to submit patient information, confidential research or unpublished findings, repeated at
the point of entry. A data-privacy document covering what is sent, to whom, and under whose
terms, including the free-tier training-data implication. A licensing review with a
file-by-file inventory, and third-party content kept out of the repository.

**Needs more evidence.** No clinical, regulatory or ethics review. No PHI handling —
correctly, because none is accepted.

**Avoid claiming.** Any clinical readiness, any regulatory posture, or healthcare-domain
experience. This is cell-biology research software that is careful about not being mistaken
for a clinical tool. That is the claim, and it is a good one.

## 4. Bioinformatics and computational biology

**Demonstrable.** Correct, consistent handling of a subtle and easily-botched distinction —
CellGemma's tokens are residuals against a dataset-wide mean shift, **not** changes versus
an untreated control — surfaced in the interface, the prompt, the reports and the
documentation. A decoder-free direction check that identifies exactly the two genes
(`−VIM`, `+UROD`) whose direction versus control does not follow arithmetically. Knockdown
versus knockout handled as the real distinction it is. A frozen pre-data evaluation
protocol (`docs/phase6d1/biological-evaluation-protocol.md`) with eligibility criteria,
outcome precedence, randomization nulls and a non-circular replicate analysis, amended only
by dated pre-data amendments. A dataset-discovery audit that screened candidates to
completion and **returned an empty qualifying set** rather than substituting a
training-family dataset.

**Needs more evidence.** The app's genuine reference uses one cell, one perturbation
and 25 signed entries. Phase 4's training-family consistency check and the separate
full-length generation study do not establish independent biological validation.

**Avoid claiming.** Biological validation of anything. That literature agreement is
evidence the prediction is correct. That the decoded values mean anything quantitatively.
That the 25-gene list says anything about genes further down.

## 5. Research engineering

**Demonstrable, and the clearest signal in the repository.** Eleven phases of records in
which negative results are reported as prominently as positive ones: a ranker that lost to
its own embedder, a decoder whose signs invert, a dataset search that found nothing
qualifying. Protocols distinguish exploratory work, spent splits and the need for
fresh reserved questions. Corrections are dated and retain the earlier findings.
The repository records provenance for each run, including available
artifact checksums, commits, modification status, model and prompt versions, each query and
its count. Reproducibility that is actually checked — eleven comparison examples regenerated
byte for byte by a test. An explicit refusal to promote an inference to a documented fact,
carried through hundreds of pages.

**Needs more evidence.** Only one researcher, so no inter-rater reliability anywhere. No
external replication.

**Avoid claiming.** That the work has been independently reviewed. Note that most of what
makes this category strong is **invisible in the application** — it lives in `docs/` and
`benchmarks/`, and a visitor who only opens the app sees none of it.

## 6. Scientific computing

**Demonstrable.** Honest measurement of a real deployment: per-stage timings, peak RSS, CPU
utilisation, cgroup limits, with the figures kept even where unflattering. Correct, small
numerical work: L2-normalised float32 vectors so a dot product is cosine similarity;
`np.allclose` reproduction of a committed decoder output on CPU; a factorial probe that
isolates list length, composition, rank and baseline. A batch-size invariance checker that
verifies the embeddings *and* the resulting evidence selection are unchanged. Cross-device
reproduction reported with its disagreement intact (T4 against M4 Pro: 22 of 25 genes,
12 of 25 positions, cause not established).

**Needs more evidence.** The T4 and M4 Pro runs demonstrate execution and output
differences under different conditions. A controlled device speedup or TPU result
requires separate evidence. The app does not record the actual embedding device.
In [one 151-second deployment run](scientific-computing-opportunities.md#deployment-observations)
embedding accounted for 26.9 seconds. Other runs had different stage shares.

**Avoid claiming.** A measured concurrency benefit, a general local-compute ceiling
or a controlled accelerator comparison.

## The three claims that are genuinely strong

1. **"I built a RAG system where the validation layer is the product, and I can show you
   every check it makes and every check it does not."** Unusual, verifiable in the code,
   and visible in the running application.
2. **“I tested retrieval against provisional graders, found that rankings depended
   on the grader, and kept the released default.”** The equal-pool experiment and
   the corrected fusion analysis make that decision inspectable.
3. **"I designed a biological validation protocol, froze it before seeing data, searched
   for a dataset, found none that qualified, and reported the empty result rather than
   substituting a training-family dataset."** This is the single most distinguishing thing
   in the repository.

## The three claims to avoid

1. Anything about biological validation. The protocol exists; the validation does not.
2. Human-confirmed retrieval quality or interpretation accuracy. The 144-pair
   pilot covers feasibility only. Human assessment of interpretations is separate.
3. A measured hardware speedup or production-scale capacity.

## Highest-value remaining work

Demonstrate the [local workflow](development-roadmap.md) first. Save a report by
choice, reopen its provenance after restart, inspect the selected papers and group
independent questions. Test the privacy and error paths as carefully as the successful
path. Present the resulting demonstration as software evidence.

For a scientific audience, report pilot feasibility, comparative retrieval and
interpretation assessment separately, with their own denominators and limitations.
Independent biological validation still requires an eligible dataset.
