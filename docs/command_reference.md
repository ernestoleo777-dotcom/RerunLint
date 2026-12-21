# Command Reference

The canonical executable is `rak`, provided by
`research_audit_kit.cli:main`. Use `rak --version`, `rak --help`, and
`rak COMMAND --help` to inspect the installed parser.

Use `--format json` where available for machine-readable output. Input errors
return 2. The table checker defaults to a human-readable report.

| Command | Required arguments | Optional arguments | Written output | Exit and overwrite behavior |
| --- | --- | --- | --- | --- |
| `rak precision` | 2–64 scores, `--mean`, `--sd` | `--digits` (3) | [JSON](precision.md) on stdout | 0 direct or compatible, 1 excluded, 2 inconclusive or invalid. |
| `rak paper` | TeX and CSV paths | `--best`, `--format`, `--percent` | stdout | 0 on match, 1 for discrepancies, 2 for input errors or incomplete checks. |
| `rak audit` | none; optional positional `PATH` defaults to `.` | `--policy`, `--format human\|json`, `--output`, `--fail-on release-blocker\|warning` | none unless `--output` writes canonical `researchauditkit.audit/v1` JSON | 0 on PASS and default WARNING; 2 on RELEASE_BLOCKER, ABSTAIN/UNRESOLVED, input error, or WARNING with `--fail-on warning`. Output file is atomically replaced. |
| `rak init` | `--root ROOT --policy POLICY` | none | `ROOT/.rak/project.json` | 0 on creation; 2 if `.rak` exists or input fails. Never replaces existing state. |
| `rak inventory` | `--root ROOT --policy POLICY --out DIR` | none | `inventory.csv`, `inventory.json`, `summary.json`, `summary.yaml` | 0 when required files are present; 2 when any are missing or input fails. Reports are atomically replaced. |
| `rak freeze` | `--root ROOT --policy POLICY --baseline FILE` | `--force` | baseline CSV and `FILE.sha256` | 0 on success; 2 on error. Existing baseline/companion is refused unless `--force`; forced replacement is recorded. |
| `rak verify` | `--root ROOT --baseline FILE --out DIR` | none | `verification.csv`, `summary.json` | 0 on PASS or warnings; 2 on FAIL/error. Reports are replaced. |
| `rak prediction-seal` | `--input JSON --out JSON` | `--force` | canonical seal JSON | 0 on success; 2 on invalid input/refused overwrite. Existing seal requires `--force`. |
| `rak prediction-verify` | `--input JSON --seal JSON --out DIR` | none | `summary.json`, `summary.yaml` | 0 on supplied-byte match; 2 on mismatch/error. Reports are replaced. |
| `rak isolation-audit` | `--root ROOT --manifest JSON --out DIR` | none | `isolation_audit.json`, `summary.json`, `summary.yaml` | 0 on declared structural PASS; 2 on structural failure/error. |
| `rak evidence-index` | `--roles JSON --records JSON --out DIR` | none | `evidence_index.json`, `evidence_index.csv`, summary JSON/YAML | 0 for a valid index; 2 on invalid input. It does not gate evidence quality. |
| `rak support-audit` | `--data CSV --features CSV_LIST --out DIR` | `--discrete CSV_LIST`, `--schema YAML` | `observed_combinations.csv`, `support_summary.json` | 0 for a valid report; 2 on invalid input. Descriptive support findings are not a failing gate. |
| `rak pareto-audit` | `--candidates CSV --objectives NAME:min,... --support-column COLUMN --out DIR` | `--selected-column`, `--claimed-column` | `pareto_audit.json` | 0 for a valid report; 2 on invalid input. Supplied objectives/labels are not validated as truth. |
| `rak split-audit` | `--data CSV --manifest CSV --id-column COLUMN --out DIR` | `--coordinate-columns`, `--group-column`, `--time-column`, `--branch-column` | `summary.json`, `summary.yaml` | 0 on PASS; 2 on detected declared leakage/error. |
| `rak gate` | `--metrics JSON --policy YAML --out DIR` | none | `summary.json`, `summary.yaml` | 0 for PASS, INCONCLUSIVE, or SKIPPED; 2 for FAIL, BLOCKED, UNADJUDICATED, or error. |
| `rak deviation record` | `--config YAML --out CSV` | none | deviation ledger CSV | 0 on append; 2 on invalid input. Existing rows are read and rewritten with the appended record. |
| `rak claims evaluate` | `--claims CSV --evidence CSV --out DIR` | none | `claim_evaluation.csv`, `summary.json`, `summary.yaml` | 0 for a valid evaluation; 2 on invalid input. It checks references/status rules, not claim truth. |

## Machine-readable status boundary

Statuses include `PASS`, `WARNING`, `RELEASE_BLOCKER`, `NOT_APPLICABLE`,
`UNRESOLVED`, `ABSTAIN`, `PASS_WITH_WARNINGS`, `INCONCLUSIVE`, `FAIL`, `BLOCKED`,
`SKIPPED_BY_GATE`, and `UNADJUDICATED`, plus command-specific finding codes. Their
meaning is defined by the local command and policy. A status is not a scientific,
publication, or project-quality judgment.

## Filesystem and safety behavior

- Paths stored in baselines are relative and SHA-256 digests cover bytes.
- Inventory does not execute repository code.
- Escaping symlinks and unsafe normalized paths are rejected where applicable.
- JSON/YAML/CSV inputs are parsed as data; model serialization formats are not
  loaded.
- Report output generally replaces files atomically. The explicit baseline/seal
  exceptions protect existing records by default.

## `rak evidence`

- `rak evidence wizard [--root DIR] [--out assets.json]`: interactively author and confirm an explicit asset list; no discovery or asset-content reads.

- `rak evidence init --manifest ASSETS.json --out GRAPH.json`: generate a declared graph from an explicit asset list; optional `--namespace`, `--version`, and `--root`. Defaults to a human receipt; use `--format json` for the initialization receipt. See [onboarding](evidence_onboarding.md).

- `rak evidence validate GRAPH.json`: bounded structural validation.
- `rak evidence trace CLAIM_ID --graph GRAPH.json`: declared support/contradiction and provenance closure.
- `rak evidence doctor GRAPH.json`: local artifact identity and graph health.
- `rak evidence impact GRAPH.json`: declared downstream paths from artifact identity issues.
- `rak evidence check GRAPH.json --graph-sha256 DIGEST`: opt-in mechanical CI policy against a separately retained graph anchor; exact `--allow-unresolved-claim ID` exceptions cover only unresolved Claim declarations. See [the check contract](evidence_check.md).

Validate/trace/doctor/impact/check accept `--format human` or `--format markdown` for readable stdout; their JSON default, stored JSON and exits are unchanged.

Each accepts `--root DIR` (defaults to the graph directory) and `--out REPORT.json`.
An output must be a new file within that root; input files and existing outputs are never overwritten.
For validate/trace/doctor/impact, exits: 0 mechanical checks complete, 1 invalid structure/path or definite identity failure,
2 unresolved required evidence or an explicit ABSTAIN/UNRESOLVED. See [the B1 contract](evidence_graph.md).

## Paper tables

`rak paper` compares literal LaTeX tabular cells with a results CSV.
See [examples, exit codes and PR annotations](paper.md).

## Project checks and leaderboard sensitivity

- [`rak scan`](project.md) discovers LaTeX tables and CSVs under a directory or inside a ZIP. Use `--results` to select a run and `--sync-dir` for rechecked copies.
- [`rak stress`](stress.md) reads a complete model × task CSV and emits JSON. Use `--mode task` to give tasks equal weight.
