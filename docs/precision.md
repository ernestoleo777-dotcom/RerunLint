# Could the difference come from rounding?

[Try the lab](https://ernestoleo777-dotcom.github.io/RerunLint/#precision) · [中文实验室](https://ernestoleo777-dotcom.github.io/RerunLint/?lang=zh#precision) · [Data and provenance](validation.md)

The [PULLM supplement](https://github.com/kapacc/pullm/blob/ed2955844ab744742c1c73bafa6f39c263a76263/paper/supplement.tex#L35)
reports 0.089 ± 0.017. The ten saved scores yield a sample SD of 0.0175325…,
which rounds to 0.018. Can one set of higher-precision scores reproduce all
twelve numbers at once?

```sh
rak precision --mean 0.089 --sd 0.017 --digits 3 \
  0.082 0.093 0.082 0.089 0.092 0.088 0.113 0.106 0.047 0.093
```

From a checkout, substitute `python3 -ISB src/research_audit_kit/precision.py`
for `rak precision`. The browser runs this same Python module locally.

| Try this SD | Result | What you can conclude |
| --- | --- | --- |
| 0.017 | COMPATIBLE | The JSON contains one constructed example satisfying all constraints. |
| 0.018 | DIRECT | The saved scores themselves work. |
| 0.019 | EXCLUDED | The requested SD would have to reach 0.0185. Even the upper bound is below 0.017886. |

Only the first row is the published case. An example establishes possibility.
It cannot recover the original measurements or establish how the paper was calculated.
For EXCLUDED, first check units, weighting, aggregation order, missing runs and the SD convention.
INCONCLUSIVE means the bounds overlap but the search did not certify a solution.
Keep the original table diff in review and request higher precision where needed.

## Model and numerical guarantees

Use 2–64 equally weighted scores in [0,1], the arithmetic mean and the sample
SD (denominator n−1). All printed numbers share 1–6 decimal places, with
optional trailing zeros. Assume nearest rounding with half ties rounded up.
This model does not cover standard errors, population SD, truncated logs,
mixed precision or dependencies between cells.

1. For half a display unit h, a printed score r permits [r−h, r+h) intersected
   with [0,1]. Intersect the sum of these intervals with n times the printed
   mean interval. An empty intersection excludes the mean.
2. Relax open endpoints to closed endpoints for the variance bounds.
   At a fixed sum S, minimizing variance minimizes the sum of squares.
   Equalizing free coordinates and clipping at the box limits achieves this.
   Between consecutive limits the derivative of variance with respect to S
   is 2(level−S/n)/(n−1). Check the zero clipped to each allowed segment.
3. For the maximum, both lower and upper limits are sorted in score order.
   Any inverted pair can swap without violating its boxes. Starting at all
   lower limits, allocate the remaining sum to the largest scores first.
   Every suffix then reaches the smaller of its total capacity and S minus
   the required prefix minimum. This vector majorizes every feasible sorted
   vector, maximizing the sum of squares. Variance is convex along each fill
   segment, so its maximum occurs at a segment endpoint or a sum cutoff.
4. Compare exact rational variance bounds with the squared printed SD
   interval. JSON `variance_bounds` stores fractions. `sd_bounds` and chart
   labels are approximate. Overlap alone never produces a positive result.
5. For a constructed example, move both extrema toward an interior point,
   bisect along the connecting segment and round candidates to 12 decimal
   places. Verify every exported score, the mean and squared SD against the
   original intervals using fractions. A finite search can miss a feasible
   case, especially at a boundary. Such cases return INCONCLUSIVE.

For background on interval variance, see [Ferson et al.](https://www.reliable-computing.org/interval.02/fers.pdf).
For means of discrete observations, see [GRIM in scrutiny](https://cran.r-project.org/web/packages/scrutiny/vignettes/grim.html).

## Reproduce the checks

`python3 -m pytest tests/test_precision.py` compares both extrema with
exhaustive face enumeration on 120 deterministic small problems (2–5 scores).
For the public replay, follow the [validation setup](validation.md) and run
`python3 tools/paired_papers.py --fetch --verify --json > report.json`.

Of 648 PULLM cells, 582 printed both statistics. Decimal arithmetic independently
rechecked 496 direct examples and 86 constructed examples. The remaining 66
omit SD and receive no precision result. The replay also changes each printed
SD by 0.002, moving away from the recomputed SD when possible and keeping it
nonnegative. All 582 synthetic controls were excluded. This is a regression
test on one project. It does not estimate detection rates on other papers.

中文说明：只适用于同精度、等权重、四舍五入的 0 到 1 之间的成绩及样本标准差。
网页中两条色带使用同一刻度。展开示例可以复算每个成绩、均值和标准差。
示例不代表真实原始记录。缺少标准差的单元格不参与判断，原表格差异全部保留。
