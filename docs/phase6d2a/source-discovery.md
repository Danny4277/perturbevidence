# Phase 6D.2A — public source discovery

Status: **metadata research only, search date 2026-12-22.** Every query below was a free,
read-only, unauthenticated request for catalogue metadata or published text. **No expression
matrix, no `.h5ad`, no counts file, no model file and no dataset archive was downloaded**, and no
candidate's data was opened. Total external expenditure: **$0**.

## What was being looked for

The frozen protocol's eligibility list ([§1](../phase6d1/biological-evaluation-protocol.md)) and
the ten unresolved requirements
([independence-assessment.md §3](../phase6d1/independence-assessment.md)) define the target
exactly, so discovery was not open-ended. For the committed reference prediction, a qualifying
dataset is:

human **K562**, **CRISPRi knockdown** (dCas9-based interference, not knockout and not a drug), of
**MYC**, with **non-targeting guide controls from the same experiment**, **≥ 2 documented
biological replicates**, **≥ 50 other targeting perturbations measured in each replicate** (so the
leave-one-out comparator of §3.5 is constructible), **≥ 10,000 measured genes mapping into the
committed 18,238-symbol decoder gene order**, **recorded knockdown efficiency**, **≥ 30 cells**
behind the aggregate, Ensembl identifiers, a published and reproducible normalization, an open
licence, and **positive evidence of independence** from every training family — not merely a late
publication date.

Two of those requirements do most of the filtering. *Fifty other targeting perturbations per
replicate* excludes every small CROP-seq style screen, leaving only genome-scale or
large-dictionary Perturb-seq. *K562 CRISPRi of MYC* then excludes almost all of what remains.

## Catalogues and indexes consulted

| Source | Interface used | What was asked for |
|---|---|---|
| **NCBI GEO DataSets** | E-utilities `esearch` / `esummary` over `db=gds`, no API key, no e-mail parameter | Seven queries, below |
| **Europe PMC** | REST `search`, `format=json`, `resultType=core` | Four literature queries, below |
| **EBI BioStudies / ArrayExpress** | REST `search?query=…&type=study` | `K562 CRISPRi single-cell` |
| **CZ CELLxGENE Discover** | Curation API `/curation/v1/collections?visibility=PUBLIC` | All 415 public collections, filtered locally for `k562`, `perturb`, `crispr` |
| **Zenodo** | REST `/api/records?q=…&sort=mostrecent` | `K562 AND CRISPRi` |
| **figshare / figshare+** | REST `/v2/articles/search`, then `/v2/articles/{id}` | `X-Atlas Orion Perturb-seq`, then the full record |
| **Single Cell Portal** | Web search against the site, not its API | Recent K562 CRISPRi perturbation studies |
| **Hugging Face datasets** | Reached only as a link named in a figshare record | Confirming a mirror's existence, not its contents |

### GEO queries, verbatim

1. `K562[All Fields] AND CRISPRi[All Fields] AND "expression profiling by high throughput sequencing"[Filter]` — **138 hits**, 60 inspected
2. `MYC[All Fields] AND (knockdown[All Fields] OR CRISPRi[All Fields]) AND K562[All Fields]` — **68 hits**
3. `Perturb-seq[All Fields] AND K562[All Fields] AND 2026[PDAT]` — **4 hits**
4. `K562[All Fields] AND (genome-wide[Title] OR genome-scale[Title] OR genomewide[All Fields]) AND (CRISPRi[All Fields] OR Perturb-seq[All Fields])` — **7 hits**
5. `MYC[All Fields] AND K562[All Fields] AND CRISPRi[All Fields]` — **43 hits**
6. `(CRISPRi[All Fields] OR "Perturb-seq"[All Fields]) AND K562[All Fields] AND ("2026/01/01"[PDAT] : "2026/12/31"[PDAT])` — **2,048 hits**, 40 inspected in date order
7. `("Perturb-seq"[All Fields] OR "CROP-seq"[All Fields]) AND K562[All Fields] AND "gse"[Filter]` — **32 hits**, all inspected

Query 7 is the important one: it enumerates, as GEO indexes them, essentially the whole universe of
K562 pooled single-cell CRISPR screens. All 32 were read. **None is an independently generated
genome-scale K562 CRISPRi screen containing MYC.** The large-perturbation entries in it are the
training families themselves (for example GSE133344, *Exploring genetic interaction manifolds*, the
Norman screen CellGemma lists) or enhancer-targeting screens.

### Europe PMC queries, verbatim

1. `(K562) AND (CRISPRi) AND ("Perturb-seq" OR "Perturb seq") AND (FIRST_PDATE:[2025-06-01 TO 2026-12-31])` — 71 hits
2. `(K562) AND ("genome-wide" OR "genome-scale") AND (CRISPRi) AND ("single-cell RNA sequencing" OR "scRNA-seq") AND (FIRST_PDATE:[2025-01-01 TO 2026-12-31])` — 87 hits
3. `(MYC) AND (K562) AND (knockdown) AND ("RNA sequencing" OR "transcriptome") AND (FIRST_PDATE:[2025-01-01 TO 2026-12-31])` — 275 hits
4. `DOI:"10.1101/2025.06.11.659105"` — 1 hit, used only to read one preprint's abstract and licence

The first 25 results of each, in publication-date order, were read by title and where relevant by
abstract.

## Result

**No Class A candidate exists in anything searched.** The qualifying set is **empty**, and that is
reported as the outcome rather than filled by relabelling a training-family dataset. The classes
and the per-candidate evidence are in [candidate-matrix.tsv](candidate-matrix.tsv), with
independence reasoning in [training-independence-audit.md](training-independence-audit.md).

| Class | Count | What it means here |
|---|---|---|
| **A** — documented candidate satisfying all assessable screening requirements, with sufficient evidence of independence | **0** | Nothing reached it |
| **B** — plausible, needs more information or file-level verification before eligibility can be established | **1** | GSE339461 |
| **C** — training-family consistency evidence only | **4** | The Replogle/Nadig and Norman releases and a third-party reanalysis of one of them |
| **D** — ineligible or incompatible | **11** | Recorded with the specific criterion each fails |

### The single Class B, stated honestly

**GSE339461**, *Mapping transcriptional responses to cellular perturbation dictionaries with RNA
fingerprinting [k562_crispri]*, released 2026-07-27, PubMed 42854686, *Homo sapiens*, platform
GPL18573. Its two samples are titled "K562 cells with CRISPRi perturbations, gene expression" and
"K562 cells with CRISPRi perturbations, guide capture" — one transcriptome library and one
guide-capture library from one pooled experiment. It is K562, it is CRISPRi, and it is recent.

What is not established from its public metadata, and what would have to be before it could be
screened at all:

* whether **MYC** is among its targets — the series description does not list perturbations;
* whether **≥ 2 biological replicates** are documented — one gene-expression library at the series
  level is, on its face, one replicate, which would fail criterion 5 outright;
* whether **≥ 50 other targeting perturbations** are measured in each replicate (criterion 5b);
* the **gene coverage** of the released matrices against the 18,238-symbol decoder gene order;
* whether **knockdown efficiency** is recorded;
* **independence** — the paper's method maps new experiments onto *reference perturbation
  dictionaries*, and the reference dictionaries in this field are the Replogle-family screens
  CellGemma was fine-tuned on. Whether the new K562 arm is independent of those cells is unresolved.

It is classified B and not promoted. Resolving the first four items needs the publication's own
methods and supplementary tables, which is further reading, and in the end the replicate question
would likely decide it negatively.

### Notable near misses, and why they are not candidates

* **X-Atlas/Orion** (figshare+ `10.25452/figshare.plus.29190726.v3`, v3 published 2025-11-12,
  preprint `10.1101/2025.06.11.659105`): two genome-wide Perturb-seq experiments, eight million
  cells, and **absent from every family CellGemma's report lists** — the strongest structural
  match found anywhere. Its figshare record states the cell lines plainly: **HCT116 and HEK293T**.
  Not K562, so it cannot evaluate the committed reference at all. Recorded fully because it is the
  dataset most likely to be mistaken for a candidate: licence **CC BY-NC-SA 4.0**, total
  **559,682,423,767 bytes (≈ 560 GB)**, with the two dual-guide `.h5ad` files alone at 209 GB and
  350 GB.
* **Genome-scale Perturb-seq in primary human CD4+ T cells** (*Cell*, 2026-08-28,
  `10.1016/j.cell.2026.08.002`): all expressed genes perturbed across 22 million cells from **four
  donors**, at rest and stimulated. Four donors is the replicate structure public K562 screens
  almost never have, and this dataset is in none of CellGemma's listed families. It is **primary
  CD4+ T cells, not K562**, and its readout is probe-based, so it is ineligible for this
  prediction. It is recorded because it answers a feasibility question the protocol raises: a
  dataset of the required *shape* does exist in the public record — just not for K562 MYC CRISPRi,
  and not for a prediction this project is permitted to make.
* **CZ CELLxGENE Discover**: of 415 public collections, **none** is a K562 CRISPR perturbation
  screen. The fourteen keyword matches are all false positives from the word "perturbation" in
  unrelated titles. This matters twice over, because CELLxGENE is also a CellGemma *pretraining*
  corpus (717 datasets, report §M.2.1), so a hit there would have been evidence against
  independence rather than for availability.
* **ENCODE K562 CRISPR screens** (the `GSE3223xx` / `GSE3224xx` block released 2026-02-28, dozens
  of series): Flow-FISH, proliferation and control screens. Their readout is a sorted or growth
  phenotype, not a per-perturbation transcriptome, so no measured residual exists to compare
  against.
* **Zenodo**: 32 records matched `K562 AND CRISPRi`. None is a new measurement. The closest is a
  **reanalysis of Replogle et al. (2022)** (`10.5281/zenodo.21631935`, 2026-07-27) — a clean
  example of the re-release trap the protocol's criterion 1 is written against: new accession, new
  date, same cells, training family.
* **BioStudies / ArrayExpress**: the query returned 39,806 hits dominated by unrelated K562
  pharmacology literature. No single-cell CRISPRi perturbation screen in K562 surfaced in the first
  25. Recorded as a weak search, not as a negative result.

## Limitations of this discovery, stated so the gap is visible

1. **Searching is not enumeration.** These catalogues are keyword-indexed and incompletely curated.
   "No qualifying dataset was found by these queries on this date" is not "no such dataset exists".
2. **One preprint could not be read.** bioRxiv returned HTTP 429 for both the CellGemma preprint's
   full text and the X-Atlas/Orion full text throughout the session. The CellGemma technical report
   was read instead, from its first-party PDF; the Orion facts here come from its figshare record
   and Europe PMC abstract, not from its methods. Its **mechanism (CRISPRi versus knockout), its
   replicate structure and its per-gene efficiency reporting are therefore unverified** — which
   does not affect its classification, since the cell lines alone disqualify it.
3. **Four GEO series were read at summary level only**, which is enough to reject them on a named
   criterion but not enough to confirm anything positive.
4. **No file was opened**, so every "documented coverage" or "documented replicate" field in the
   matrix is what the *documentation* says, never what a file contains. Protocol §1 requires
   exactly this, and §10 keeps anything a file later reveals in the inconclusive branch.
5. **Supplementary tables and methods sections were not systematically read.** For GSE339461 that
   is the difference between Class B and a decision.
6. **The only MYC-and-K562-and-CRISPRi transcriptome experiments GEO indexes target MYC's
   enhancers**, not MYC itself (for example GSE225157, ChIP-seq after CRISPRi of MYC enhancers,
   2023). An enhancer perturbation is not a knockdown of the predicted target by the same
   mechanism, and the readout is not transcriptome-wide expression.
