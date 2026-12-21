# Check a paper against a rerun

[Open the live checker](https://ernestoleo777-dotcom.github.io/RerunLint/checker.html) · The example runs automatically. Your files stay in the browser.

From the project root with Python 3.10+, run the following after installing this checkout.

```bash
rak paper examples/paper/main.tex examples/paper/results.csv
rak paper examples/paper/main.tex examples/paper/rerun.csv --format json
```

The second command intentionally exits 1. In the same table, F1 still matches.
Supply your own UTF-8 files as relative paths. The first CSV column identifies
rows. All other columns are keyed by metric header, so their order can change.
Names ignore case and repeated whitespace. The report uses source line numbers
and the ordinal of each tabular block in the supplied file.

Use literal tabular blocks with l/c/r or fixed-width p columns and numeric cells.
Common booktabs rules and simple bold, italic and underlined values work.
Values round half up at the precision printed in the paper. Use the same
units by default. Pass `--percent` only when all bare CSV metrics are
fractions to multiply by 100. Explicit percent signs retain their scale.

| Exit | Interpretation |
| --- | --- |
| 0 | All parsed cells match at displayed precision |
| 1 | At least one different value or nonwinning bold cell |
| 2 | Missing metric, ambiguous input or incomplete comparison. Inspect JSON for any additional differences. |

No TeX execution or file discovery. Includes, conditionals, custom macros,
multirow metric cells, confidence intervals and arbitrary TeX syntax are outside
scope. Give the checker a separate literal table file when needed. Additional
CSV rows and columns are ignored. Limit each file to 2 MB and the report to
10,000 cells. Each field may have up to 512 characters and each table up to 256 columns. Checks do not determine the provenance of a run.

## Grouped metrics, uncertainty and winners

Run the [animated example](paper-review.gif) from the repository root.

```bash
rak paper examples/paper/grouped.tex examples/paper/grouped.csv
rak paper examples/paper/grouped.tex examples/paper/grouped-rerun.csv --format json
```

The first check passes. The rerun changes the mean and standard deviation
on line 8 and moves the best accuracy from Ours to Base.

- A two-line header with `\multicolumn` groups uses CSV keys such as
  `Test/Accuracy`. Use empty cells above ungrouped columns. A simple
  longtable may repeat the same header with endfirsthead, endhead and endlastfoot.
- Write `$83.0 \pm 0.2$` in TeX and either `83.0±0.2` in one CSV field
  or separate `Test/Accuracy_mean` and `Test/Accuracy_std` fields.
  Both values must match at their respective printed precision. A missing
  component is unresolved. The checker does not estimate variance from runs.
- Header arrows `$\uparrow$` and `$\downarrow$` select maximum and minimum.
  Without arrows use repeated options such as `--best Accuracy=max --best Latency=min`.
  The action accepts one such assignment per line in its `best` input.
- Ranking uses unrounded CSV means for the rows in each table. Exact ties
  share first place. Missing values suppress ranking for that column.
  A bold nonwinner produces WRONG_BOLD when its numeric value otherwise matches.
  Bold is optional. Rankings do not test significance.
- Scientific notation such as `2.8e-17` uses the last displayed place as
  the rounding unit. Use an E or e and at most two exponent digits. Values
  of magnitude 10¹⁶ or more remain unsupported.
- Numeric commas in groups of three are interpreted as thousands separators.
  Use decimal points. Give CSV entries with thousands separators proper CSV quotes.

## Grouped rows and deeper headers

Use up to four literal header rows. Give each vertical span its empty placeholders
on the following lines. A leading body `\multirow` combines the group and model
into a CSV row key such as `A/Base`. Each group must cover exactly the declared
rows. Repeated column layouts such as `*{2}{r}`, stacked labels, and simple
`tabularx` and `tabular*` layouts are supported. The parser rejects overlapping
spans, duplicate keys and horizontally merged result cells. It cannot expand
user-defined macros. Inspect JSON before adopting any new table layout.

A full-width text \multicolumn heading adds a section prefix such as
Hard/Base and starts a separate ranking group. Consecutive leading
\multirow columns form keys such as Dataset/Task/Model. A shared
score farther to the right stays unresolved. For a nested, single-column
tabular used as a stacked label, join lines with spaces in the CSV.
Multi-column inner tables remain unsupported.

See [public paired checks](validation.md) for replay instructions and failures.

## Testing on external tables

[arXiv LaTeX Tables 43k](https://huggingface.co/datasets/piushorn/arxiv-latex-tables-43k)
provides source tables for structural testing. Review its license before obtaining
the data. With pyarrow installed separately, run
`python tools/table_coverage.py path/to/train-00000-of-00001.parquet`.
The script uses an empty results body. A parsed row means the parser emitted a
report. It does not measure extraction accuracy or validate a paper's values.
The paired synthetic fixtures in examples/paper exercise numeric correctness.

## Codex, Claude Code and WorkBuddy

[Download the skill](https://ernestoleo777-dotcom.github.io/RerunLint/rak-paper.zip)
and [SHA-256 file](https://ernestoleo777-dotcom.github.io/RerunLint/rak-paper.sha256).
Save both in the same folder and check with `shasum -a 256 -c rak-paper.sha256`.
This detects a damaged download. Review the included script before using it.
You can also build a self-contained package from a reviewed checkout.

```bash
python tools/package_skill.py rak-paper.zip
```

Extract the archive into one of the following directories. Keep the inner
`rak-paper/SKILL.md` and both Python files in `rak-paper/scripts/` together. Avoid
overwriting existing skills. WorkBuddy also supports local package import
through [Skills](https://www.workbuddy.ai/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills).

| Client | Destination |
| --- | --- |
| Codex | .agents/skills/ in your project |
| Claude Code | .claude/skills/ in your project |
| WorkBuddy | ~/.workbuddy/skills/ |

Try “Use rak-paper to check main.tex against rerun.csv. List mismatches and
unresolved cells with line numbers. Leave the files untouched.”

## GitHub pull requests

[Download a revision-pinned workflow](https://ernestoleo777-dotcom.github.io/RerunLint/rerunlint.yml)
and save it as `.github/workflows/rerunlint.yml`. Set `tex` and `csv` to
project-relative paths and review the commit. The action writes a counts-only
job summary. Annotations and logs can include values, so run it only where
the inputs are suitable for CI. A step with ID `paper` exposes
`steps.paper.outputs.checked`, `matched`, `mismatches`, `wrong_bold` and
`unresolved` under the same prefix. Input errors return no counts.
Use `if: always()` to read them in a follow-up step even on differences.
Missing outputs do not mean zero. Claim checks can fail independently.

For manual setup, copy this into .github/workflows/paper.yml in the paper repository. Replace
REVIEWED_SHA with a full reviewed RerunLint commit containing paper-action.
Use a hosted Linux runner with Python 3.10+. The check annotates discrepancies
in the workflow and fails on incomplete coverage. GitHub controls which
annotations appear inline on changed lines.

```yaml
name: Paper review
on: pull_request
permissions:
  contents: read
jobs:
  review:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09
        with:
          persist-credentials: false
      - uses: ernestoleo777-dotcom/RerunLint/paper-action@REVIEWED_SHA
        with:
          tex: main.tex
          csv: results.csv
```

Optional inputs include `percent: 'true'` and a project-root `graph` file
paired with a reviewed `digest` from outside the PR. See the
[baseline guide](evidence_onboarding.md). Use `claims` for a space-separated
list of exact unresolved claim IDs explicitly accepted by the reviewer.
A changed file can flag a linked abstract sentence even when rounded cells match.
Annotations can expose result values and claim text to readers of workflow logs.
Only check files intended for that audience.

## Maintainer release

The manual publish-pypi.yml workflow requires the main branch and the exact
reviewed commit. Before the first authorized upload, configure a protected
GitHub environment named pypi and a [pending PyPI publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)
for research-audit-kit, owner ernestoleo777-dotcom, repository RerunLint,
workflow publish-pypi.yml and environment pypi. No API token is needed.
Verify the build summary before approving deployment. Only after publication,
the pinned install command is `python -m pip install research-audit-kit==0.1.0rc5`.
