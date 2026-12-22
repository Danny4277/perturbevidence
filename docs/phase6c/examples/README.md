# Phase 6C — example comparisons

Eight comparisons, each between two **labelled synthetic fixtures** with invented numbers.
They are engineering demonstrations of the comparison engine and are evidence about no gene,
no pathway and no treatment.

Regenerate or verify them:

```bash
python scripts/phase6c_examples.py          # rewrite
python scripts/phase6c_examples.py --check  # fail if out of date
```

The fixtures are built into a temporary directory and deleted; nothing but the outputs is
written here, and no artifact, manifest or `.npy` is committed. A test asserts both.

Each example is a `.txt` (the CLI's summary) and a `.json` (the complete structured result:
both identities, both full experimental contexts, the configuration, the metric definitions,
shared and unique ranked tokens, computable metrics, unavailable metrics with their reasons,
the context differences, the comparability decisions and the limitations).

| Example | What it shows |
|---|---|
| `identical-signatures` | The same five tokens in the same order, every recorded condition matching. The only pair here that reaches the `matched_conditions` class — and even then, nothing was varied, so nothing can be attributed. |
| `partial-overlap` | Three of five symbols shared, two unique to each side, shared symbols at different ranks. Jaccard 3/7, Spearman 0.5 over 3 genes. |
| `opposite-token-signs` | Same symbols, same ranks, every sign flipped: 0/5 identical, 5/5 opposite, rank correlation 1.0. Sign agreement and rank agreement are independent, and neither is a biological claim. |
| `disjoint-genes` | No shared symbol. Jaccard is a defined `0.0` (the union is not empty) while every per-gene metric is `undefined` with a reason — never a zero. |
| `unequal-lengths` | Five tokens against three. Every top-*k* denominator shrinks to 3; the shorter list is not padded and is not divided by a *k* it could not reach. |
| `different-cell-lines` | Identical tokens recorded in K562 and HepG2: `cross_context`. Perfect overlap that says nothing about either cell line. |
| `incompatible-representations` | Both sides record decoded values, in different representations against different baselines. The magnitude comparison is refused and names each failed requirement. |
| `insufficient-shared-genes` | One shared gene: the rank correlation is `insufficient_data`, not zero. |

Two things every example shows, because they are refusals built into the engine rather than
caveats added to the text:

* `quantitative_magnitude_comparison` is **unavailable in all eight**, because the manifest
  schema records no units and no normalization for a decoded value. Two artifacts can both
  declare `log2_fold_change` and mean different things.
* `biological_directional_agreement` is **unavailable in all eight**, because it requires each
  prediction's token semantics to have been independently established — the requirement
  Phase 6B recorded as blocking. Signed-token agreement is reported in its place and is a
  string comparison.
