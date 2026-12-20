# What the checker found in two public papers

A match means that a displayed value agrees at the precision printed in the
paper. For these checks we used saved runs, with no model training and no
execution of code from either project. The projects informed development.
They are examples of compatibility, not an independent estimate of accuracy.

| Source | Compared | Match | Different | Unresolved |
| --- | ---: | ---: | ---: | ---: |
| PULLM, recomputed from individual runs | 648 | 553 | 86 | 9 |
| PULLM, same cells against published summaries | 648 | 648 | 0 | 0 |
| Developmental World Models, recomputed from seed JSON | 21 | 14 | 0 | 7 |

### [PULLM supplement](https://github.com/kapacc/pullm/blob/ed2955844ab744742c1c73bafa6f39c263a76263/paper/supplement.tex)

The twelve tables cover six datasets, two labelling strategies, six methods,
three rates and three metrics. We recomputed means and sample standard
deviations over ten seeds from [2,160 run rows](https://github.com/kapacc/pullm/blob/ed2955844ab744742c1c73bafa6f39c263a76263/outputs/benchmark_runs.csv).
A mean and SD share one cell. The adapter omits SD if it rounds to zero
at three decimal places. Nine cells had a different number of components.

The [saved summaries](https://github.com/kapacc/pullm/blob/ed2955844ab744742c1c73bafa6f39c263a76263/outputs/benchmark_summary.csv)
match the supplement. Both CSV files store rounded values. Across the 648
comparisons, the largest absolute differences between recomputed and summary
values were 0.000700 for means and about 0.000651 for SDs. Under nearest
rounding to 0.001, the respective conservative bounds are 0.001 and
0.0005 × (1 + √(10/9)). The latter follows from projecting the vector of
rounding errors onto the mean-centered subspace and applying the triangle
inequality to its length. The observed differences fit these bounds. Full
precision would be needed to attribute them to rounding. We retained every
discrepancy in the first row.

### [Developmental World Models](https://github.com/pikulsomesh/developmental-world-models/blob/f198977cdceb3fecdb490e0074272e6dddef589d/papers/world-models/arxiv/main.tex)

We used the planned-comparisons longtable and [20 seed records](https://github.com/pikulsomesh/developmental-world-models/tree/f198977cdceb3fecdb490e0074272e6dddef589d/results)
across four regimes. We recomputed Hedges' g using the paper's correction
and two-sided Welch p-values at the last checkpoint. All 14 numbers matched.
The seven sample-count pairs such as 5/5 are left unresolved because they
are neither individual numeric measurements nor mean ± SD values.

### Replay

From the RerunLint checkout with SciPy installed, run the following command.
It fetches 24 data and TeX files (under 1 MiB total) from the pinned GitHub
commits, checks each against [its SHA-256](../tools/paired_papers.sha256)
and removes the temporary inputs on exit. It never runs upstream code.

```bash
python tools/paired_papers.py --fetch
```

Add `--json` for the original TeX path, line, table, row, metric, printed
value, reference value and status for every comparison. Exit 0 means the
replay completed. Inspect the counts for disagreements.

For example, [line 35](https://github.com/kapacc/pullm/blob/ed2955844ab744742c1c73bafa6f39c263a76263/paper/supplement.tex#L35)
prints 0.089 ± 0.017 for Naive AUC at 0.2. The rounded runs give an SD
of 0.0175325, which rounds to 0.018. The published summary agrees with
the paper. This is a reason to request more precision before claiming an error.

#### Offline replay

Use local copies of the two linked repositories at the commits below. Place
them under a common parent as pullm and developmental-world-models.
Only paper/supplement.tex and the two outputs CSVs are needed for pullm.
For the second project, use papers/world-models/arxiv/main.tex and
results/{adult_scratch,curriculum_only,grown,growth_only}/seed0 through seed4
with their metrics.json files. Local mode reads your files as supplied without downloading or checking hashes.

```text
pullm                        ed2955844ab744742c1c73bafa6f39c263a76263
developmental-world-models   f198977cdceb3fecdb490e0074272e6dddef589d
```

```bash
python tools/paired_papers.py /path/to/common-parent
```

### Structural coverage

Run `python tools/table_coverage.py path/to/train-00000-of-00001.parquet`
with pyarrow installed against [arXiv LaTeX Tables 43k](https://huggingface.co/datasets/piushorn/arxiv-latex-tables-43k).
The file SHA-256 is `2815d5aea47493358e41b75f2f0eadd9a5ec54f3beaf99101409aca3f82b4f2a`.
We used the same corpus for development and comparison. No reference CSV
is provided. A table counts as parsed if the checker returns a cell report
using an empty reference body. The values remain unresolved by design.

| Layout | Tables | Before (f2c945e) | Now | Newly parsed | No longer parsed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Simple | 27,655 | 17,199 | 18,515 | 1,378 | 62 |
| Moderate | 10,647 | 1,416 | 3,426 | 2,361 | 351 |
| Complex | 5,349 | 707 | 1,875 | 1,269 | 101 |

Stricter handling of ambiguous header keys and spans can reject previously
accepted tables. A further 880 tables produced different reports while
remaining parseable. These counts measure coverage only. Inspect extracted
keys and line locations when adopting a new layout.
