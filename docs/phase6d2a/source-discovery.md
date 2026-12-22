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

**No qualifying independent dataset was identified within the documented search scope.** The
qualifying set is empty, and that is reported as the outcome rather than filled by relabelling a
training-family dataset. The classes and the per-candidate evidence are in
[candidate-matrix.tsv](candidate-matrix.tsv), with independence reasoning in
[training-independence-audit.md](training-independence-audit.md).

**"Within the documented search scope" is meant literally**, and is the wording used throughout
these documents in place of anything that could be read as "no such dataset exists": the scope is
the catalogues listed above, the queries quoted verbatim, the records read, and the search date
2026-12-22. Its limitations are listed at the end of this document.

### Records reviewed, and distinct experiments, counted separately

| | |
|---|---|
| GEO hits returned across the seven queries | **2,340** |
| GEO record summaries actually read | **183** (the first 40–60 of each query in date order, and all 32 of query 7; the queries overlap, so the distinct-record count is lower and was not tracked across all seven) |
| GEO records read in detail (full summary, sample list, or SOFT metadata) | **9** |
| Europe PMC titles reviewed | **75** across four queries, with abstracts read where the title was relevant |
| First-party CellGemma documents read | **6** |
| Repository APIs queried | **3** (BioStudies, CELLxGENE collections, Zenodo) plus two figshare record reads |
| **Rows in the candidate matrix** | **16** — 15 dataset-level identifiers plus one catalogue nil-return |
| **Distinct underlying experimental datasets or programmes those 15 identifiers represent** | **about 11** — three rows stand over one underlying screen family (the Replogle pseudobulk release, the Nadig & Replogle family entry and the 2026 Zenodo reanalysis), two series belong to one study, and the ENCODE row stands for a block of dozens of series from one consortium programme |

A record count is not a dataset count, and neither is a hit count. They are kept apart here so that
the breadth of the search is not overstated by the arithmetic of catalogue indexing.

### Final classes

| Class | Count | What it means here |
|---|---|---|
| **A** — documented candidate satisfying all assessable screening requirements, with sufficient evidence of independence | **0** | Nothing reached it |
| **B** — plausible, needs additional information or file-level verification before eligibility can be established | **0** | The one former Class B, GSE339461, was screened to completion from primary sources and moved to D |
| **C** — training-family consistency evidence only | **4** | The Replogle/Nadig and Norman releases and a third-party reanalysis of one of them |
| **D** — ineligible or incompatible | **12** | Recorded with the specific criterion each fails; one row is a catalogue nil-return rather than a dataset |

### GSE339461, screened to completion and reclassified D

Primary sources: Grabski et al., *Cell* 2026, `10.1016/j.cell.2026.09.017`, PMID 42854686; the
preprint `10.1101/2025.09.19.676866` (posted 2025-09-20), whose full text was read; and the GEO
SOFT metadata for GSE339461, GSM9896011 and GSM9896012. **No file was downloaded**, and
Supplementary Table 2 — which holds the guide and gene list — is supplementary scientific data and
**was not retrieved**.

*What the experiment is.* The deposited K562 CRISPRi experiment is the paper's **HDAC perturbation
screen**, confirmed twice over: the sample's supplementary file is
`GSM9896011_hdac_perturbation_screen.rds`, and the methods section is headed "HDAC perturbation
screen experimental details". The design: one guide pool with "four guides per gene", two guides
per gene from the Genome-Wide Perturb-seq CRISPRi guide library and two from Dolcetto; transduction
of K562-CRISPRi-v2 cells at MOI 0.05–0.1; eight days of puromycin selection; one direct-capture
Perturb-seq run (10x 3′ v3 with Feature Barcoding), processed with Cell Ranger against GRCh38.

*What it is not.* The paper builds its combined dictionary from **three** sources — sci-Plex,
Genome-Wide Perturb-seq and the HDAC perturbation screen. The first two are pre-existing, and GWPS
was "obtained from Figshare with accession number 20029387": the Replogle 2022 release, which is
CellGemma's *Nadig & Replogle* training family and the same release this project used in Phases 3
and 4. The newly generated measurements and the reference dictionaries are therefore kept distinct
here, as the authorization requires.

*Why it is Class D.*

| Frozen criterion | Verdict | Primary-source basis |
|---|---|---|
| 2 — human, same cell line | **satisfied** | "cell line: K562"; K562-CRISPRi-v2 in the methods |
| 3 — CRISPRi knockdown **of the predicted target** by the same mechanism | **unresolved; not satisfied** | Frozen protocol line 88 requires both halves. The *mechanism* is compatible — a dCas9-based CRISPRi pool read out by direct-capture Perturb-seq — but the *target* half is not established, because the predicted target MYC is not documented in this screen. A compatible mechanism alone does not satisfy criterion 3, so it is recorded as unresolved and not as satisfied |
| **5 — ≥ 2 documented biological replicates** | **FAILS** | No independent biological replicate of this screen is documented anywhere. The paper places its replication at guide level: "our dictionary included Perturb-seq data from 4 different independent gRNA". One guide pool, one transduction, one capture, one gene-expression library (`K562_CRISPRi_GEX`) and one guide-capture library (`K562_CRISPRi_GDO`). The same paper uses explicit "Replicate 1 / Replicate 2" language for *other, pre-existing* datasets and uses none here |
| **5b — ≥ 50 other targeting perturbations per replicate** | **FAILS as documented** | No source states fifty or more targeting perturbations in the deposited experiment. The only perturbation count given is "10 individual HDAC perturbations", and that figure mixes GWPS fingerprints with this study's new profiles |
| MYC present | **not documented** | **MYC occurs zero times** in the full text of the primary publication, and the pool targets HDAC-family genes. Not proof of absence; the classification does not rest on it |
| 1, 4, 6, 7, 8, efficiency, cell counts, the 10,000-gene floor | **unknown** | Not stated in any primary text read; the gene list sits in Supplementary Table 2, not downloaded |

**Guides, libraries, cells and technical replicates are not biological replicates**, and nothing
above treats them as such. Equally, **the pre-existing GWPS dictionary the paper maps onto is not
the newly generated measurement**, and the two are not conflated.

*On the "20 gene targets" lead.* It is **not confirmed by any primary source**. The paper gives
"four guides per gene" and no gene count for the deposited pool. A secondary catalogue reporting 20
could be counting guides (five genes at four guides each) or genes (eighty guides), and no primary
text distinguishes them. The lead is recorded as unconfirmed, and the classification does not depend
on it: criteria 5 and 5b fail on the paper's own wording whatever the gene count turns out to be.

*On deferral.* These are **screening failures**, decided from documentation before any file was
opened — not analysis-time findings. Frozen §1 sends to §10's inconclusive branch only a shortfall
that the data later reveals; a criterion the documentation never states is a screening failure, and
**missing screening metadata cannot be deferred to analysis time** without inverting the protocol.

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
   The finding is that **no qualifying independent dataset was identified within the documented
   search scope** — these catalogues, these queries, this date. It is not "no such dataset exists",
   and nothing in these documents should be read as that claim.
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
5. **Methods sections were read for one candidate only, and supplementary data was never
   downloaded.** GSE339461's primary publication and preprint methods were read in full, which is
   what moved it from B to D. No other candidate received that treatment, and for GSE339461 itself
   the gene and guide list in Supplementary Table 2 remains unread, because retrieving it would be a
   supplementary scientific data download.
6. **The only MYC-and-K562-and-CRISPRi transcriptome experiments GEO indexes target MYC's
   enhancers**, not MYC itself (for example GSE225157, ChIP-seq after CRISPRi of MYC enhancers,
   2023). An enhancer perturbation is not a knockdown of the predicted target by the same
   mechanism, and the readout is not transcriptome-wide expression.
