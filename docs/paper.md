# Check a paper against a rerun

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

Use simple literal tabular blocks with l/c/r columns, a header and numeric cells.
Common booktabs rules and simple bold, italic and underlined values work.
Values round half up at the precision printed in the paper. Use the same
units by default. Pass `--percent` only when all bare CSV metrics are
fractions to multiply by 100. Explicit percent signs retain their scale.

| Exit | Interpretation |
| --- | --- |
| 0 | All parsed cells match at displayed precision |
| 1 | At least one different value |
| 2 | Missing metric, ambiguous input or incomplete comparison. Inspect JSON for any additional differences. |

No TeX execution or file discovery. Includes, conditionals, custom macros,
merged headers, uncertainty expressions and arbitrary TeX syntax are outside
scope. Give the checker a separate literal table file when needed. Additional
CSV rows and columns are ignored. Limit each file to 2 MB and the report to
10,000 cells. Each field may have up to 512 characters and each table up to 256 columns. Checks do not determine the provenance of a run.

## Codex, Claude Code and WorkBuddy

Build a self-contained local package from a reviewed checkout.

```bash
python tools/package_skill.py rak-paper.zip
```

Extract the archive into one of the following directories. Keep the inner
`rak-paper/SKILL.md` and `rak-paper/scripts/paper.py` together. Avoid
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

Copy this into .github/workflows/paper.yml in the paper repository. Replace
REVIEWED_SHA with a full reviewed ResearchAuditKit commit containing paper-action.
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
      - uses: ernestoleo777-dotcom/ResearchAuditKit/paper-action@REVIEWED_SHA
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
for research-audit-kit, owner ernestoleo777-dotcom, repository ResearchAuditKit,
workflow publish-pypi.yml and environment pypi. No API token is needed.
Verify the build summary before approving deployment. Only after publication,
the pinned install command is `python -m pip install research-audit-kit==0.1.0rc5`.
