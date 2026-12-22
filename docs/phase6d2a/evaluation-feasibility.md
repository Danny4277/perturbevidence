# Phase 6D.2A — is the frozen protocol practically assessable, and what would execution cost?

Status: **review only, 2026-12-22. The frozen protocol is not modified by anything in this
document.** Where a criterion turns out to be hard to establish from public metadata, that is
recorded here as a limitation. No threshold is relaxed, and none is revisited now that the
candidate set is known to be empty — relaxing a criterion after seeing which datasets exist is
exactly what a pre-data protocol exists to prevent.

## 1. Practical feasibility of the frozen requirements

### 1.1 The fifty-other-perturbation cutoff (criterion 5b)

**Justification, as the protocol gives it.** The protocol's primary endpoint compares a predicted
sign against a measured residual taken from a **leave-one-out mean shift** (§3.5): the measured
comparator subtracts a mean shift computed from the dataset's *other* perturbations, so that the
comparator is a dataset-wide shift rather than a near-copy of the evaluated condition. Below some
number of other conditions, that quantity stops being a dataset-wide mean and becomes an average of
a handful of arbitrary conditions, and the §3.5 residual is then not the quantity the protocol
names. Fifty is the protocol's stated floor for that, fixed before any dataset was in hand.

**How well the documentary record now supports the number.** The technical report's definition of
the model's own global shift (§M.1.1, Eq. M.6) is an average "across all observed condition pairs"
of a screen, over training cells — a genome-scale average over thousands of perturbations. Against
that, fifty is a *low* floor, not a demanding one: a fifty-perturbation leave-one-out mean is a far
coarser object than the one the model's prior is built from. The cutoff is therefore conservative
in the direction that matters, and nothing found in this phase argues for moving it in either
direction.

**Assessability from public metadata: good, when it matters.** Whether a screen has fifty or
twenty thousand targeting perturbations is usually plain from a series title or abstract
("genome-scale", "all expressed genes", "seven transcription factors"). The harder half of 5b —
**that the comparator is constructible in *each replicate***, which needs fifty other targets
measured *within* each replicate rather than across their union — is frequently **not** stated, and
is a real limitation. Of everything surveyed, only one dataset documented a per-replicate structure
at all (a proliferation screen with "replicate 1" and "replicate 2" in its sample titles, and no
transcriptome).

### 1.2 Independent biological replicates (criterion 5)

**This is the binding practical constraint, and this phase confirms Phase 6D.1's expectation.**
Public pooled transcriptomic CRISPR screens are overwhelmingly single large experiments; replication
is at the level of guides per gene and cells per guide, not of independent transductions or
independent biological preparations, and the deposited metadata usually does not distinguish them.
The one surveyed dataset with a documented multi-replicate design in the right spirit is the
genome-scale CD4+ T-cell screen (four donors), and it is the wrong cell type; the one with explicit
"replicate 1 / replicate 2" sample titles is a growth screen with no expression readout.

The requirement is **correct and expensive**. It is what separates "uncertainty across genes within
one experiment", which is what every result this project has produced so far rests on, from
uncertainty across experiments. It stays as written.

### 1.3 Verifying the 10,000-gene overlap with the decoder gene order

**Assessable in principle, not from metadata alone, and now with a documented complication.**

The denominator is settled: the committed `benchmarks/gpu_reference/genes.npy`, 18,238 unique
symbols, checksum `c88e6495…`. A candidate's *panel size* is usually documented; its *overlap with
those 18,238 symbols* is not, because overlap needs the candidate's own gene list, and symbol
nomenclature drifts (Phase 3 recorded 995 symbol mismatches from version drift against a single
release). So the criterion is decidable only once a candidate's feature list is in hand — which is
a file, not metadata. The protocol anticipates this: panel size is "a dataset-level necessary
condition, never a coverage measurement" (§1), and prediction-specific coverage is the §4 mapping
rate.

**One thing this phase adds, and one it deliberately does not.** The technical report gives the
generative gene vocabulary as **19,881** canonical HGNC protein-coding tokens (§M.1.1, §M.2.2),
while the shipped `k562` decoder's gene order holds **18,238** checksum-verified symbols. Both
numbers are established, and **the relationship between them is unresolved**: no primary
documentation states that the same gene space is required for both, and there is documentary reason
to think it need not be — decoders are trained per dataset and per cell line, and the model card
tells callers to discard tokens outside their own dataset's gene list
([cellgemma-documentation-audit.md](cellgemma-documentation-audit.md) question 8). The protocol's
operative denominator is the committed 18,238-symbol order and stays so; what this phase adds is
only that a count against it must not be reported as a count against the model's 19,881-token
vocabulary. **No decoder defect is inferred, and no missing-gene count is derived from the
difference in cardinality** — without the vocabulary's membership there is no set difference to
take.

### 1.4 Evidence needed to establish training independence

**The hardest requirement to satisfy, and this phase makes it harder, correctly so.** Three
findings bear on it:

1. **There is no published cutoff to test a date against.** The only stated cutoff is the Gemma 4
   backbone's (January 2025), and three fine-tuning datasets post-date it, so the fine-tuning
   corpus's own cutoff is unstated.
2. **The held-out pool is defined by a rule, not a list.** The report says the genetic holdout pool
   is "anchored on the fixed Virtual Cell Challenge and Norman Combinatorial CRISPRa benchmark
   splits" and quarantined across all four Nadig & Replogle cell lines (§M.2.3), and names three
   deliberate exceptions. The membership is not published, and the public request for split
   manifests is unanswered. **Whether MYC was held out remains unknown.**
3. **Two pretraining aggregators are in play** — CELLxGENE/HCA (717 datasets) and scBaseCount —
   which a candidate's baseline cells could sit inside even if its perturbations do not.

In practice, independence is establishable only for a dataset that is both **newly generated after
the checkpoint** and **demonstrably outside every listed family and aggregator**, with the evidence
written down before use. Nothing surveyed satisfies that for K562 MYC CRISPRi.

### 1.5 Perturbation duration and biological context, on both sides

**Establishable on the measurement side, still unestablished on the prediction side.** A screen's
time from transduction to readout and its culture conditions are usually in the publication's
methods, so a candidate can supply them. The *prediction* side cannot: the committed reference
carries no duration, the prompt says only "knockdown", and Phase 6C left duration unrecorded for
every registry entry — which is why two genetic predictions cannot reach its matched class. The
technical report does not help: it records a per-dataset preprocessing table, not a per-condition
exposure time, and for the one dataset family where duration is a dose-like variable (LINCS L1000)
it notes the annotation exists without stating what CellGemma conditioned on.

So matching on duration is **asymmetrically blocked**: resolvable for a future dataset, not
resolvable for the prediction it would be compared against, unless the maintainers state what the
`Gene knockdown:` prompt means temporally. That question is in the maintainer inquiry.

### 1.6 Summary

| Frozen requirement | Assessable from public metadata? | Limitation recorded |
|---|---|---|
| 1 Independence | **Partly** | No published fine-tuning cutoff; holdout membership unpublished; two pretraining aggregators |
| 2 Cell line | Yes | — |
| 3 CRISPRi knockdown **of the predicted target** | Mechanism **yes**; target **only where the dataset names it** | Frozen protocol line 88 requires both halves, and they are assessable to different degrees. The *mechanism* — interference versus knockout versus Cas12a suppression — is usually distinguishable from an abstract. The *predicted target* is a separate requirement: criterion 3 is satisfied only where the documentation states that the predicted target itself was perturbed by that mechanism. A compatible mechanism with an undocumented target leaves criterion 3 **unresolved**, and an explicitly absent target makes it **fail** |
| 4 Non-targeting controls | Usually | Counts often absent from catalogue metadata |
| 5 ≥ 2 biological replicates | **Rarely** | The binding constraint; deposited metadata usually cannot distinguish biological from technical replication |
| 5b ≥ 50 other targets per replicate | Scale yes, **per replicate rarely** | Union-level counts are documented; per-replicate counts are not |
| 6 Published normalization | Usually | — |
| 7 Ensembl identifiers | **No** | A file-level property |
| 8 Open licence | Yes | — |
| 10,000-gene floor against the decoder order | **No**, needs the feature list | Plus the unresolved relationship between the 19,881-token vocabulary and the 18,238-symbol decoder order |
| Knockdown efficiency | Sometimes | Often only as a guide-abundance proxy |
| ≥ 30 cells per aggregate | Rarely as documented | Usually a file-level property |

Nothing in this table is a reason to change the protocol, and nothing in it licenses a partial
screening pass. **Every mandatory §1 screening criterion must be established from the candidate's own
documentation before the dataset is opened as evidence.** A mandatory criterion that cannot be
evaluated from that documentation does not pass, is not deferred and is not left for the file to
settle: under frozen §10.1 its screening outcome is **`not run`**, exactly as a criterion that is
documented and fails. The analysis-time outcome **`inconclusive`** is reserved for a shortfall
revealed while analysing a dataset that was **already eligible on every mandatory criterion** — the
§10.2 list: fewer than two replicates carrying a defined leave-one-out comparator once the data is
read, no measured residual, gene mapping below §4's 60% floor, fewer than 30 cells behind the
aggregate after the published filters, a direction-uncertain fraction above 25%, or an empty jointly
scored comparison set. The rows above therefore predict **`not run`** for most candidates, not a
deferred screening pass, and the two outcomes are not interchangeable in either direction. This is
the same reading as §2's closing note below.

## 2. Execution feasibility and cost

**No acquisition plan is proposed, and none is contingently sketched, because no plausible candidate
remains.** The qualifying set is empty and so is Class B: the one candidate that held that place,
GSE339461, was screened to completion from its primary publication and GEO metadata and is **Class
D** on frozen criteria 5 and 5b (no documented biological replicate — its replication is at guide
level, "4 different independent gRNA" — and no documented count of fifty or more targeting
perturbations). The authorization's instruction not to force a minimum number of qualifying
candidates applies, and the correct deliverable is this statement rather than a plan for a dataset
that does not qualify.

Two things worth keeping for whenever a candidate does appear:

* **The acquisition profile would be modest.** The workload the frozen protocol describes is a sign
  comparison over at most tens of thousands of genes against a stored prediction: **CPU only**,
  single-core minutes, well under 8 GB of memory, **no GPU or TPU**, and **$0** from any public
  repository. Storage would be whatever one pseudobulk or aggregated file costs, kept outside this
  repository as Phase 3 did.
* **The scientific blockers would survive acquisition.** Even a qualifying dataset would leave E2
  blocked — the decoder's output scale is supported, not documented — the generative vocabulary's
  membership unknown, so absence remains uninterpretable, the ±1-versus-1/0 conflict in the two
  first-party descriptions of the decoder's direction feature unresolved, and E1 at **external proxy
  agreement**. The most such an evaluation could establish is proxy agreement on signed direction
  for the jointly scored, non-abstaining genes.

**Total external expenditure for Phase 6D.2A as executed: $0.** Seven GEO queries, four Europe PMC
queries, one BioStudies query, one CELLxGENE collection listing, one Zenodo query, two figshare
record reads, three GEO SOFT metadata records, six public first-party documents and one preprint
full text — all free, unauthenticated and read-only. No dataset file, expression matrix,
supplementary data table, model file or decoder file was downloaded.

### A note on what cannot be deferred

Several rows in the table above are properties a file would settle, not a catalogue. That is a real
limitation, and it is **not** a licence to screen on partial information and leave the rest to §10.
Frozen §10.1 decides screening *before a file is opened as evidence*, and §1 routes to §10's
inconclusive branch only a shortfall the data later reveals — fewer cells surviving published
filters, a replicate whose targeting conditions turn out too few, a mapping rate below §4's floor.
**A criterion the documentation never states is a screening failure, not an analysis-time finding.**
GSE339461 is the worked example: its replicate structure is not "to be checked when the file is
opened", it is absent from the documentation, and that absence decides criterion 5 at screening.

## 3. The recommended next decision

Three options, stated plainly, with the one this evidence supports marked.

1. **Stop here.** Record that independent biological validation of the committed reference is not
   currently possible, and do not run Phase 6D.2B. This is what the evidence supports, and the
   frozen protocol anticipates it as a legitimate outcome: *"If 7.1 finds no qualifying dataset,
   the honest outcome is that independent validation is not currently possible."* **Recommended.**
2. **Send the maintainer inquiry** (prepared separately for personal review, not committed, not
   sent). It needs no data and could resolve, in one exchange, whether MYC was held out and what
   the decoder's units are — the two unknowns that block the most. It is cheap, it is the only
   route to the split membership, and it is Daniel's to send or not.
3. ~~Finish screening the one Class B candidate.~~ **Done.** GSE339461 was screened to completion
   from its primary publication, preprint and GEO metadata, and is Class D on criteria 5 and 5b. No
   candidate remains to screen.

What this phase does **not** support is acquiring any dataset, running any evaluation, or treating
the newly documented units and normalization as grounds for calling E1 anything stronger than
external proxy agreement. That reclassification would be an amendment to a frozen protocol, and it
is not authorized here.
