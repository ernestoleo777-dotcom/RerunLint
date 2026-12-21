# Scan a paper project · 论文项目核对

[Try the demo](https://ernestoleo777-dotcom.github.io/RerunLint/) · [中文演示](https://ernestoleo777-dotcom.github.io/RerunLint/?lang=zh)

Open a folder, drop a set of files, or select an Overleaf source ZIP and a CSV together. The browser loads its Python engine from this site. The check runs locally and does not compile TeX. Select a row to see both source lines. Use **Recheck all copies** for a preview, then return to the original to save a corrected file. The report can contain unpublished names and values. Review before sharing.

在「选择文件或 ZIP」中可以同时选 Overleaf 源码压缩包和外部 CSV。按行名和指标核对，多个结果文件命中同一张表时必须选择来源。点击问题行查看论文和实验行号。先预览全部副本，再返回原稿下载对应的修正文件。报告可能含未公开数据，请审阅后分享。

## CLI

From a checkout install with `python -m pip install -e .`. In your own project run

```sh
rak scan .
rak scan paper.zip --format json > checks.json
rak scan . --paper paper/main.tex --results runs/latest.csv --sync-dir ../review-copy
rak scan . --lang zh --format html > review.html
```

Exit **0** means all checked cells agree, **1** means discrepancies, **2** means incomplete or invalid input. Exit status describes the original, even when a copy was produced. Use a new output directory outside the input tree. Copies contain only changed TeX files. JSON includes input SHA-256 digests and proposed replacements. For fractions, explicit best directions or a single table, see [rak paper](paper.md).

- CSV column one identifies rows. Remaining headers identify metrics. Use the same units and a unique row key. A single overlapping row and metric with a recorded value makes a CSV a candidate. Check the run identity yourself. Neither timestamps nor score proximity select the source.
- One source per table. Split unrelated runs into separate checks. Unsupported tables, invalid CSVs, unmatched rows or ambiguous bindings block all copies. Discovery covers literal tabular-family and longtable environments in individual files, without expanding includes, conditionals or custom macros.
- Only uniquely located plain decimal cells on single-row lines qualify. Round half up at the displayed precision. Recompare the whole file before offering changes. Review formatting, ties, claims in prose and other remaining discrepancies yourself.
- UTF-8, 100 candidate files, 2 MB each, 10 MB combined, 128 pairs, 10,000 reported cells. ZIP input up to 20 MB. Hidden paths and common build folders are skipped. Local traversal skips symbolic links. Narrow the input directory for larger repositories.

## GitHub, Overleaf and WorkBuddy

Save the [pinned workflow](https://ernestoleo777-dotcom.github.io/RerunLint/project-check.yml) under `.github/workflows/project-check.yml`. Adjust the manuscript path or add explicit selectors for large repositories. Summary rows are visible to people with Actions access. The check has read-only permissions.

For Overleaf, download the source ZIP. Compare the new TeX copy with the original before manually applying edits. For WorkBuddy, [install the portable skill](paper.md#codex-claude-code-and-workbuddy) and ask it to scan the project, cite both source lines and flag ambiguous runs. No account connection is required by the checker.
