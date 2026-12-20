# What the checker found in three public papers

A match means that a displayed value agrees at the precision printed in the
paper. For these checks we used saved runs, with no model training and no
execution of code from any of the projects. The projects informed development.
They are examples of compatibility, not an independent estimate of accuracy.

| Source | Compared | Match | Different | Unresolved |
| --- | ---: | ---: | ---: | ---: |
| PULLM, recomputed from individual runs | 648 | 553 | 86 | 9 |
| PULLM, same cells against published summaries | 648 | 648 | 0 | 0 |
| Developmental World Models, recomputed from seed JSON | 21 | 14 | 0 | 7 |
| Embedder’s Dilemma, recomputed from per-task scores | 216 | 216 | 0 | 0 |

### [PULLM supplement](https://github.com/kapacc/pullm/blob/ed2955844ab744742c1c73bafa6f39c263a76263/paper/supplement.tex)

The twelve tables cover six datasets, two labelling strategies, six methods,
three rates and three metrics. We recomputed means and sample standard
deviations over ten seeds from [2,160 run rows](https://github.com/kapacc/pullm/blob/ed2955844ab744742c1c73bafa6f39c263a76263/outputs/benchmark_runs.csv).
A mean and SD share one cell. The adapter omits SD if it rounds to zero
at three decimal places. Nine cells had a different number of components.

The [joint rounding check](precision.md) covers 582 cells with both statistics.
496 match directly. For each of the 86 discrepancies, at least one constructed
set of ten scores reproduces every rounded run and both printed statistics.
This leaves the original comparison counts unchanged. The other 66 omit SD.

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

### [Embedder’s Dilemma](https://github.com/embeddings-benchmark/embedders-dilemma/blob/12205e1582f7522efc9e3e55487cba3fee83d36f/tables/full_results_by_category.tex)

We used [saved task scores](https://github.com/embeddings-benchmark/embedders-dilemma/blob/12205e1582f7522efc9e3e55487cba3fee83d36f/data/scores.csv)
for the 36 models with all 37 tasks (1,332 of 1,450 rows). Seven incomplete
models were outside the table. We computed the mean within each of the five
categories, then the unweighted mean of those five means. We converted these
values to percentages and checked all 216 displayed numbers. The adapter
[links model IDs to labels](../tools/embedding_models.json) and removes
rank and model type, keeping original TeX lines. Rank, bolding and individual
predictions were not checked. These are task-level scores, not raw predictions.

### Replay

[Try one PULLM cell](https://ernestoleo777-dotcom.github.io/RerunLint/#pullm).
Both references point to the same printed number. Each seed links to its
upstream line. The browser uses an abbreviated table, so its TeX line 3
corresponds to line 35 of the supplement.


From the RerunLint checkout with SciPy installed, run the following command.
It fetches 26 data and TeX files (under 1 MiB total) from the pinned GitHub
commits, checks each against [its SHA-256](../tools/paired_papers.sha256)
and removes the temporary inputs on exit. It never runs upstream code.

```bash
python tools/paired_papers.py --fetch --verify
```

With `--verify`, the command compares every table ID, TeX line, row,
metric, printed string and outcome against fingerprints of the four reports
at commit 2ce69c0. It also verifies the demo values and source locations.
An unavailable input, changed outcome or failed controlled edit exits nonzero.
Without that flag the tool reports observations without checking the baseline.

We changed the last digit of the first number in each matching cell in memory,
one at a time, by one unit at its displayed precision. A trial passes only if
the targeted cell changes to MISMATCH and every other entry stays identical.
All 878 edits were isolated (648 PULLM summary, 14 World Models, 216 embedding
scores). This targets the adapted tables, skips unresolved counts, and avoids
double-counting PULLM. It does not test independent papers, undetected missing
cells, changes to SD alone or the prevalence of errors in research.

Add `--json` for the original TeX path, line, table, row, metric, printed
value, reference value and status for every comparison. For PULLM the reference field also gives the upstream
CSV, line numbers, metric and seed values or published mean and SD. The
[GitHub workflow](../.github/workflows/paired-papers.yml) runs on demand
and on pull requests changing the checker, replay or baseline. It uses
Python 3.12 with NumPy 2.2.6 and SciPy 1.15.3 wheels and saves a seven-day
JSON artifact. A successful verification includes the known
differences and unresolved comparisons. Inspect the counts for disagreements.

For example, [line 35](https://github.com/kapacc/pullm/blob/ed2955844ab744742c1c73bafa6f39c263a76263/paper/supplement.tex#L35)
prints 0.089 ± 0.017 for Naive AUC at 0.2. The rounded runs give an SD
of 0.0175325, which rounds to 0.018. The published summary agrees with
the paper. This is a reason to request more precision before claiming an error.

#### Offline replay

Use local copies of the linked repositories at the commits below. Place
them under a common parent as pullm, developmental-world-models and
embedders-dilemma. The last directory needs only data/scores.csv and
tables/full_results_by_category.tex. Omitting that directory replays the
original two projects with a notice on stderr.
Only paper/supplement.tex and the two outputs CSVs are needed for pullm.
For the second project, use papers/world-models/arxiv/main.tex and
results/{adult_scratch,curriculum_only,grown,growth_only}/seed0 through seed4
with their metrics.json files. Local mode reads your files as supplied without downloading or checking hashes.

```text
embedders-dilemma           12205e1582f7522efc9e3e55487cba3fee83d36f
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

| Layout | Tables | Before (1e10b50) | Now | Newly parsed | No longer parsed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Simple | 27,655 | 18,515 | 18,924 | 412 | 3 |
| Moderate | 10,647 | 3,426 | 5,334 | 1,909 | 1 |
| Complex | 5,349 | 1,875 | 2,770 | 898 | 3 |

Complex structural coverage rose from 35.05% to 51.79%. Overall coverage
was 27,028 of 43,651 tables. Among tables parsed by both versions,
15 reports changed (9 moderate, 6 complex). Seven tables that previously
parsed are now rejected. A structural pass does not establish numeric
accuracy. Inspect row keys and line numbers before trusting a new layout.
