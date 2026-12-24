# Repository-wide scientific claims audit

Every statement in the repository that the new information bears on, with its classification
and the recommended action. **No historical research result or prior reasoning is rewritten.**
Where a current-facing statement is superseded, the recommendation is a dated reconciliation
note or a forward reference, never a silent edit.

## Classification scheme

| # | Class | Meaning |
|---|---|---|
| 1 | **Confirmed** | The new information agrees with what the repository already said |
| 2 | **Previously unresolved, now clarified** | The repository recorded an open question; it now has an answer |
| 3 | **Superseded current-status statement** | A statement about *what is currently known* that is no longer accurate as a status |
| 4 | **Still unresolved** | Open before, open now |
| 5 | **Historical observation that remains correct** | A dated record of what was observed or known at the time; correct as history and not to be altered |
| 6 | **Potential future production change requiring separate approval** | Nothing changes now; recorded as a proposal |

Evidence classes (**PUB**, **IMPL**, **CLAR**, **OBS**, **HYP**) are as defined in
[source-reconciliation.md](source-reconciliation.md).

## The audit table

| # | File and statement | Class | Source | Recommended action |
|---|---|---|---|---|
| 1 | `docs/phase6d2a/README.md:144` — "**Whether MYC was held out — still unknown.** The rule is documented; the membership is not published, and the public request for split manifests is unanswered. This is unchanged from Phase 6D.1 and is the most consequential unknown." | **3** | CLAR A | **Dated forward reference.** Add a 2026-12-23 note: the membership question has since been answered by authorized maintainer clarification — neither partition — and point to this phase. Leave the sentence itself, which was accurate on its date |
| 2 | `docs/phase6d2a/evaluation-feasibility.md:89–91` — "The membership is not published, and the public request for split manifests is unanswered. **Whether MYC was held out remains unknown.**" | **3** | CLAR A | Same dated forward reference. The first clause stays true: the membership is *still* not published |
| 3 | `docs/phase6d2a/evaluation-feasibility.md:196` — the inquiry "needs no data and could resolve, in one exchange, whether MYC was held out and what [the encoding is]" | **2** | CLAR A, B | **Dated note:** an exchange did resolve both. Preserve the sentence as the prediction it was |
| 4 | `docs/phase6d1/README.md:75` — "Whether MYC was held out when the released checkpoint was trained — the model card reports an unseen-perturbation split without naming its members." | **3** | CLAR A | **Dated forward reference only.** `docs/phase6d1/` holds the frozen protocol's phase; the protocol file itself must stay byte-identical, and this README is not the protocol. Even so, prefer a note over an edit |
| 5 | `docs/phase6d2a/cellgemma-documentation-audit.md:274` — "**Whether MYC was held out** \| **Unchanged — unknown.** The holdout *rule* is now documented; the *membership* is not published" | **3** | CLAR A | Dated forward reference |
| 6 | `docs/phase6d2a/cellgemma-documentation-audit.md:45–50` — "**The conflict is one level down.** TR §M.1.3 describes … a 'directional sign +1 or −1' and a 'predicted rank position 𝑟𝑔 ∈ {1, 2, . . . }'. MC's own worked example builds the same feature vector with an `is_up` flag of `1.0` or `0.0` and a rank taken from a zero-based enumeration. Both are first-party, and they are not the same encoding. Which one the released decoder weights were fitted against is **not stated**, and this project's decoded values were produced with the model card's encoding." | **2** and **5** | CLAR B, PUB (PP §M.1.3) | **Both.** The *finding* is confirmed — the preprint carries the same ±1 / one-based prose, so the published record really does conflict with the released code. The *open question* ("not stated") is now answered: the weights match the code. Add a dated note; keep the finding, which is correct and was correctly reported |
| 7 | `docs/phase6d2a/cellgemma-documentation-audit.md:275` — "**Decoder direction caveat** \| **Unchanged.** No source discusses rank-depth reliability or truncation, and the two first-party descriptions … **conflict**" | **2** (truncation), **4** (rank depth) | CLAR E, PUB | **Split it.** Truncation is now addressed by an authorized clarification. **Rank-depth reliability is still unresolved by every source**, and the 273/512 and 0/64 results remain unexplained |
| 8 | `docs/decoder-direction-caveat.md:3–6` — "A real, naturally terminated prediction now supports truncation as the explanation for the reference's top-of-list sign disagreement. The decoder is **not** validated: its signs collapse in the lower half of a full-length list, and no decoded value has been compared with measured expression." | **1** | CLAR D, E; PUB (PP §M.1.3 "unconstrained raw residual shift") | **Confirmed, and strengthened.** Add a dated note recording that the mechanism is now named by the maintainer clarification and is consistent with the published architecture. Every limitation in the sentence stays |
| 9 | `docs/decoder-direction-caveat.md:94–97` — "The 0/25 disagreement is most likely a consequence of decoding a truncated 25-gene list, far shorter than the average list lengths in the decoder's stored training-feature statistics." | **1** | CLAR D, E | **Confirmed.** CLAR D gives the training distribution (hundreds to >1,000 per direction) the repository could only infer. Add a dated note; the hypothesis was right |
| 10 | `docs/decoder-direction-caveat.md:98–100` — "It is most likely not an error in how the notebook encodes `is_up`. The earlier suggestion of a 'possible direction-encoding issue' is withdrawn as the leading explanation." | **1** | CLAR B, IMPL | **Confirmed outright.** The encoding the project uses is the encoding the released weights were fitted against. The withdrawal was correct |
| 11 | `docs/decoder-direction-caveat.md:193–194` — next step 2, "Ask the CellGemma maintainers whether the decoder is meant for truncated lists, and why its signs reverse in the lower half of a full-length list." | **2** (first half), **4** (second half) | CLAR C, D | **Dated note.** The first half is answered: the decoder is intended for completed generations. **The second half is not answered by anything in this phase** and is now the leading open decoder question |
| 12 | `docs/decoder-direction-caveat.md:109` — "Why signs reverse in the lower part of long synthetic lists, and whether decoded magnitudes are accurate anywhere" listed as not established | **4** | — | **No change.** Still not established. The truncation explanation cannot cover it, because a completed generation's list lengths are in distribution |
| 13 | `docs/limitations.md:18` — "The notebook's walkthrough value of `max_new_tokens=50` was kept; the official notebook says to use 8192 for full predictions." | **1** | IMPL (`max_new_tokens: int = 8192`) | **Confirmed.** Already accurate. Optionally note that 8,192 is the released default in the model card's own `predict`/`generate` signatures |
| 14 | `docs/limitations.md:14–15` and `docs/phase3/findings.md:8` — the reference and all Phase 3 runs are **greedy** | **1** as a fact; **3** as a characterisation of released practice | PUB (PP §M.1.2 "stochastic temperature sampling (T = 0.7)"), IMPL, CLAR F | **Add the divergence explicitly.** The repository records that the reference is greedy but does not record that **the published evaluation setting and the released default are sampling at T = 0.7**. This is the most under-recorded fact found by this audit. Recommended as a dated note in `docs/limitations.md` and `docs/decoder-direction-caveat.md` |
| 15 | `docs/limitations.md:35–37` — "A second, **sampled** run (temperature 0.7, no seed recorded) is kept for comparison only. It shares 11 of the 25 genes, including the first three, with no sign conflicts." | **5** | OBS | **Historical observation, remains correct.** Worth a forward reference: T = 0.7 is now known to be the published and default setting, so this run is closer to released practice than the reference is — while being a 50-token run, and so still truncated |
| 16 | `docs/limitations.md:24–28` — the M4 Pro full-length run "stopped on its own at EOS after 512 signed entries naming 507 distinct genes; the 25 entries here are its first 4.9%. That run did not reproduce this one exactly: they share 22 of 25 genes" | **5** | OBS | **Correct as written.** Re-verified from `run.json` this phase. Keep |
| 17 | `docs/limitations.md:16–17` — "**Termination:** whether generation stopped on the token budget or on an end-of-turn token was not recorded" | **4** | OBS | **No change.** Still unrecorded, and unrecoverable without re-running |
| 18 | `docs/phase4/findings.md:45–50` — "**This is a training-family consistency check, not independent biological validation** — CellGemma's training data includes the Nadig & Replogle Perturb-seq K562 CRISPRi family … correlate at Spearman **0.9752**." | **1** | PUB (PP §M.2.1, §M.1.3) | **Confirmed in every part.** Perturbation-level exclusion does not remove the cell line, assay, preprocessing, prior or decoder from the training family. **Do not promote to independent validation.** Add a dated note stating that the new information narrows *why* it is not independent without changing *that* it is not |
| 19 | `README.md:204–209` — "**Decoded expression values are experimental.** … The decoder is still not validated: agreement falls to zero in the bottom quarter … Decoded values are experimental" | **1** | PUB, CLAR | **Confirmed.** No change required. Optionally add that the released decoder is intended for completed generations — a **class 6** wording proposal, not a change made here |
| 20 | `README.md:200` — "**Token directions are residuals** against a dataset-wide mean-shift baseline, not [changes versus an untreated control]" | **1** | PUB (PP §M.1.1, Eq. M.2) | **Confirmed.** Unchanged |
| 21 | `docs/phase6d2a/README.md:23` — "[The sources] do **not** say whether MYC was held out, and no source enumerates any held-out pool." | **1** as to publication; **3** as to the open question | PUB, CLAR | **Still true of the sources.** Dated forward reference for the resolution |
| 22 | `docs/phase6d2a/README.md:146` — "**The generative vocabulary's membership is unknown**, so a gene's absence from a prediction still cannot be read as inability to emit." | **4** | — | **No change.** PP confirms the count (19,881) and not the membership |
| 23 | `docs/phase6d2a/README.md:148` — the unresolved relationship between the 19,881 generative tokens and the committed 18,238-symbol decoder order | **4** | — | **No change.** Not addressed by any source read this phase |
| 24 | `docs/phase6d2a/README.md:139` — "**The `k562` decoder was trained on the Nadig & Replogle K562 training partition only**, one decoder per cell line. (§M.1.3.)" | **1** | PUB (PP §M.1.3, verbatim: "a separate reconstruction decoder is trained independently for each dataset (and for each cell line within the genome-scale Nadig & Replogle Perturb-seq CRISPRi screens) strictly on its respective training partition") | **Confirmed verbatim in the preprint.** No change |
| 25 | `docs/phase6d1/biological-evaluation-protocol.md` — the whole frozen protocol, including §10.1/§10.2 outcomes, the §4 gene-mapping floor and criterion 3 | **5**, and **frozen** | — | **Byte-identical. No change, no amendment, no relaxation.** The new information affects one *argument* about candidate eligibility (see item 26), not any criterion |
| 26 | `docs/phase6d2a/` — the conclusion that no qualifying independent dataset was found (classes A 0, B 0, C 4, D 12), and that E2 remains blocked | **1** / **4** | CLAR A | **Unchanged as a conclusion.** Add a dated note: a future candidate measuring MYC CRISPRi in K562 can no longer be objected to on the ground that the perturbation might be in the training partition. Every other criterion still applies and **Phase 6D.2B remains blocked** |
| 27 | `docs/phase6c/limitations.md:39` — "**The comparison examples are synthetic.** All **eight** compare labelled fixtures with invented numbers." | **3** — a plain count error | OBS | **Correct to eleven.** Verified this phase: 11 JSON examples in `docs/phase6c/examples/`, `docs/phase6c/examples/README.md:3` says "Eleven comparisons", `scripts/phase6c_examples.py --check` reports "11 examples match the current code", and the script's own docstring says "Every example compares two **labelled synthetic fixtures**". This is the correction section 9 of this phase requires |
| 28 | `docs/limitations.md:167` — "TPU verification of CellGemma (Step 1.4) is incomplete, blocked on v6e capacity" | **4** | — | **No change.** See [compute-feasibility.md](compute-feasibility.md): a TPU is not required for the proposed experiment |
| 29 | Application text, prompt text and in-app caveats — the residual-versus-control statement, the experimental decoded section, the "not for clinical use" statement | **1** | PUB | **No change.** All remain accurate. `research-report-v2` and its hash are untouched; the prompt contains no decoded values (`decoded_lfc_in_prompt: false`) |
| 30 | `CHANGELOG.md` and release notes v0.1.0–v0.1.4, including the withdrawn "suspected direction-encoding issue" wording | **5** | — | **Historical records. Do not alter.** `docs/decoder-direction-caveat.md` already states that the earlier wording "remains in the v0.1.0–v0.1.2 release notes and CHANGELOG entries, which are historical records" |

## Counts

| Class | Items |
|---|---|
| 1 — Confirmed | 8, 9, 10, 13, 18, 19, 20, 24; parts of 14, 21, 26 |
| 2 — Previously unresolved, now clarified | 3, 6, 7 (truncation half), 11 (first half) |
| 3 — Superseded current-status statement | 1, 2, 4, 5, 21 (question half), 27; 14 as a characterisation of released practice |
| 4 — Still unresolved | 7 (rank depth), 11 (second half), 12, 17, 22, 23, 26 (dataset), 28 |
| 5 — Historical observation, remains correct | 15, 16, 25, 30 |
| 6 — Future production change needing approval | the wording proposals in 19 and 14, carried to [recommendations.md](recommendations.md) |

## The three documentation changes this phase actually makes

Everything else is recorded as a note or a proposal. This phase edits:

1. **`docs/phase6c/limitations.md`** — eight → eleven (item 27), a verified count correction.
2. **Dated reconciliation notes** in `docs/limitations.md`, `docs/decoder-direction-caveat.md`
   and `docs/phase6d2a/README.md`, each pointing forward to this phase rather than rewriting
   the statement it annotates.
3. **The new `docs/phase6d2c/` documents.**

No frozen protocol, benchmark artifact, prediction, schema, prompt, application file, script
or test is modified.
