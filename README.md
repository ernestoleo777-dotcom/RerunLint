# RerunLint

**Catch stale numbers in LaTeX tables after a rerun.**

## [Scan a project](https://ernestoleo777-dotcom.github.io/RerunLint/) · [Stress-test a leaderboard](https://ernestoleo777-dotcom.github.io/RerunLint/stress.html)

Open a folder or an Overleaf ZIP with results. In the demo, line 6 says **83.0** but the rerun says **81**. Click **Recheck all copies** to see what changes. The original stays intact. Files stay in your browser.

[![A mismatch traced from a LaTeX table to a CSV row](web/project-preview.png)](https://ernestoleo777-dotcom.github.io/RerunLint/)

From a checkout, install with `python -m pip install -e .`. Run `rak scan .` in your paper directory or try these examples from the checkout.

```sh
rak scan examples/scan --format html > review.html   # expected exit 1 for the stale value
rak stress examples/stress/embedding.csv              # which task changes the winner?
```

[Project guide](docs/project.md) · [PR workflow ↓](https://ernestoleo777-dotcom.github.io/RerunLint/project-check.yml) · [Stress test explained](docs/stress.md)

[简体中文](README.zh-CN.md) · [CLI & GitHub Action](docs/paper.md) · [Real paper checks](docs/validation.md) · [Run locally](web/README.md)

[**Trace 1,182 paper cells across five public projects →**](https://ernestoleo777-dotcom.github.io/RerunLint/#evidence) Switch between seed runs and an author summary, follow exact source lines, or share one check.

[**Could it be rounding?**](https://ernestoleo777-dotcom.github.io/RerunLint/#precision) Ten saved scores give an SD of `0.018`. The paper says `0.017`. Try `0.019` and see why the answer changes. [Reproduce with `rak precision`](docs/precision.md).

[Open the single-table editor](https://ernestoleo777-dotcom.github.io/RerunLint/checker.html). Click the highlighted mismatch to select line 6. Change `83.0` to the CSV value `81.0` and press **Run check**. The review count drops from one to zero.

[Replay a published AUC from 10 seeds](https://ernestoleo777-dotcom.github.io/RerunLint/#pullm) · [Watch the 16.5 s demo](https://ernestoleo777-dotcom.github.io/RerunLint/pullm-demo.mp4) · [Get the PR workflow](https://ernestoleo777-dotcom.github.io/RerunLint/rerunlint.yml) · [WorkBuddy & agent setup](docs/paper.md#codex-claude-code-and-workbuddy)

[![Open the live checker with a sample accuracy mismatch on line 6](web/preview.png)](https://ernestoleo777-dotcom.github.io/RerunLint/checker.html)

Open your own `.tex` and `.csv` files, up to 2 MB each. The same Python checker as `rak paper` runs in your browser. No installation or file upload required.

## When does a mismatch matter?

All 648 cells in the PULLM supplement agree with the published summaries. Recomputing from rounded runs gives 86 differences and 9 unresolved cells. Check the precision of the saved results before changing the paper.

[See results and limitations for five projects](docs/validation.md) · [Watch the mean ± SD demo](docs/paper-review.gif) · [Grouped table example](examples/paper/grouped.tex)

With SciPy installed, replay the checks from the repository root.

```bash
python tools/paired_papers.py --fetch --verify
```

## Catch a stale table cell before submission

Run from this checkout with Python 3.10+. No installation needed. This example
intentionally exits 1 because one accuracy value changed.

```bash
python -ISB src/research_audit_kit/paper.py examples/paper/main.tex examples/paper/rerun.csv
```

```text
4 cells checked, 1 to review
examples/paper/main.tex:6  MISMATCH table 1 Ours / accuracy prints 83.0, examples/paper/rerun.csv:3 has 81
```

Rows and metrics match by name. After installing this checkout, run
`rak paper main.tex results.csv` on numeric tables.
Missing metrics are reported as unresolved.

[Add PR annotations or install the Codex, Claude Code and WorkBuddy skill](docs/paper.md)

Previously ResearchAuditKit. Keep the `rak` command and Python package.
Update existing Action references to `ernestoleo777-dotcom/RerunLint` and retain your pinned SHA.

**Experimental — release candidate v0.1.0rc5 — GitHub prerelease — no stable release**

[![CI](https://github.com/ernestoleo777-dotcom/RerunLint/actions/workflows/ci.yml/badge.svg)](https://github.com/ernestoleo777-dotcom/RerunLint/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

## Trace a changed file to the abstract

From the repository root, use Python 3.10+. This synthetic example changes accuracy
from 83% to 81% against an 80% baseline in a temporary directory. The abstract and
Table 2 share the scores. Table 3 uses a separate timing file.

```bash
python -ISB examples/evidence_graph_demo/paper.py
```

```text
Baseline: PASS  |  After rerun: FAIL
scores.csv  IDENTITY_MISMATCH
timing.csv  MECHANICALLY_VERIFIED
REVIEW  Abstract: We gain 3 percentage points.
REVIEW  Table 2: Our accuracy is 83%.
```

The [example declares the statements and links](examples/evidence_graph_demo/paper.py).
PASS and FAIL refer to file checks. You decide whether the science still holds.

[Use your own results](docs/evidence_onboarding.md) · [Check in CI](docs/evidence_check.md) · [Sample full report](examples/evidence_graph_demo/expected_guided_report.md)

## Install

Install RC5 from the reviewed source checkout. Check the
[GitHub Releases page](https://github.com/ernestoleo777-dotcom/RerunLint/releases)
for published builds. RC4 lacks the paper command. This project is
not distributed through PyPI or TestPyPI.

```bash
python -m pip install .
rak paper examples/paper/main.tex examples/paper/results.csv
```

## First project: list → capture → check

From your project directory, start the guide:

```bash
rak evidence wizard
```

Name a result file and enter its relative path. Optionally write a claim and
explicitly name the assets supporting or contradicting it. Preview and confirm.
The guide writes a new `assets.json`; it never scans your project or reads assets.

```bash
rak evidence init --manifest assets.json --out graph.json --format json
```

Save the receipt's `graph_content_sha256` separately as your reviewed baseline
anchor. Replace `SAVED_DIGEST` and the optional claim ID below with your values:

```bash
rak evidence check graph.json --graph-sha256 SAVED_DIGEST --allow-unresolved-claim urn:rak:project:claim:main@1 --format markdown --out check.json
```

Omit the allowance if you declared no claim. It accepts only that exact Claim's
unresolved declaration; other missing or unresolved evidence still blocks.
Outputs are exclusive new files; use a new report name for each local rerun.

A changed result file produces this kind of report (synthetic example):

| Problem file | Observation | Claim to review |
| --- | --- | --- |
| results.csv | IDENTITY_MISMATCH | main@1 |

Declared path: results.csv → listed evidence → main@1.
Review the file change and declaration before deliberately updating the baseline.
Matching bytes do not establish claim truth. Relationships are supplied by you.

[Actual synthetic demo report](examples/evidence_graph_demo/expected_guided_report.md) ·
[Five-minute guide and GitHub Job Summary](docs/evidence_onboarding.md) ·
[Anchored CI checks](docs/evidence_check.md) ·
[Replayable synthetic demo](examples/evidence_graph_demo/README.md)

## Audit and freeze an ML repository before public release

The existing repository audit remains available with no required configuration:

<!-- quickstart-commands:start -->
```bash
python -m pip install -e .
rak --version
rak audit .
rak audit examples/audit_demo/pass_repo
rak audit examples/audit_demo/warning_repo
set +e
rak audit examples/audit_demo/blocker_repo
RAK_BLOCKER_CODE=$?
set -e
test "$RAK_BLOCKER_CODE" -eq 2
```
<!-- quickstart-commands:end -->

`rak audit` inventories local files and applies mechanical checks and an optional
`.rak/policy.yaml`. PASS is not scientific correctness or reproducibility certification.
See the [audit quickstart](docs/quickstart.md).

The warning returns 0 under the default `--fail-on release-blocker`; use `--fail-on warning` to make warnings fail CI. `ABSTAIN`/`UNRESOLVED` and `RELEASE_BLOCKER` always return 2. See the [audit command contract](docs/audit_command.md) and [step-by-step quickstart](docs/quickstart.md).

## Research-release lifecycle

```text
AUDIT → FREEZE → VERIFY → GATE
```

| Stage | Command | Purpose |
| --- | --- | --- |
| Audit | `rak audit .` | Find universally observable warnings/blockers and apply an optional project policy. |
| Freeze | `rak freeze ...` | Create a portable, policy-bound content baseline. |
| Verify | `rak verify ...` | Compare current governed bytes with the frozen baseline. |
| Gate | `rak gate ...` | Evaluate user-declared metrics against a user-declared gate policy. |

See the [workflow guide](docs/research_release_workflow.md) for consumed evidence, emitted records, and non-claims at each stage.

## Project policy

With no configuration, `rak audit` applies the conservative built-in `rak-generic-release-v1` policy. A repository may provide `.rak/policy.yaml`, or pass `--policy PATH`, to replace inventory classification and declare required files. Universal path-safety, README/license presence, symlink reporting, and deterministic inventory checks still run.

Every `policy.required_files` value must be a canonical, POSIX-style relative
file path confined to the repository. Absolute, traversal, backslash, control-
character, non-canonical, and symlink-escaping values are rejected as policy
errors without reproducing the unsafe value.

Copy [the documented default policy](configs/audit_policy.default.yaml) to inspect the exact built-in contract. Policy files are data; the audit never runs target-project dependencies.

## Machine-readable output

```bash
rak audit . --format json --output audit-result.json
```

The canonical additive schema is [`researchauditkit.audit/v1`](schemas/audit-result-v1.schema.json). Findings use `PASS`, `WARNING`, `RELEASE_BLOCKER`, `NOT_APPLICABLE`, or `UNRESOLVED`; the aggregate result uses `PASS`, `WARNING`, `RELEASE_BLOCKER`, or `ABSTAIN`. Ordering and the content digest are deterministic for identical paths, bytes, and policy.

SARIF is deferred because its result/severity model cannot preserve `NOT_APPLICABLE`, `UNRESOLVED`, and the product's mechanical non-certification boundary without a documented mapping.

## GitHub Action

The composite Action self-provisions a fixed Python runtime and hash-locked
PyYAML dependency, runs only `rak audit`, writes a GitHub Job Summary, preserves
CLI exit status, requests no token, and does not install or execute target code.
Bootstrap requires official Action and package infrastructure; the audit itself
remains local and uploads no repository content. After confirming the RC4
prerelease exists, use the exact versioned ref:

```yaml
- uses: ernestoleo777-dotcom/RerunLint@v0.1.0-rc.4
  with:
    path: .
    fail-on: release-blocker
```

No mutable `v0`, `v0.1`, `main`, or `latest` Action alias is published. Users
seeking maximum immutability may replace the tag with its resolved commit SHA.
See [GitHub Action integration](docs/github_action.md).

## Advanced commands

The front-door workflow does not remove or rename any existing command:

```text
rak init --root REPO --policy POLICY
rak inventory --root REPO --policy POLICY --out DIR
rak freeze --root REPO --policy POLICY --baseline FILE [--force]
rak verify --root REPO --baseline FILE --out DIR
rak prediction-seal --input DECLARATION.json --out SEAL.json [--force]
rak prediction-verify --input DECLARATION.json --seal SEAL.json --out DIR
rak isolation-audit --root ROOT --manifest WORKSPACES.json --out DIR
rak evidence-index --roles ROLES.json --records RECORDS.json --out DIR
rak support-audit --data CSV --features a,b --discrete a,b --out DIR
rak pareto-audit --candidates CSV --objectives loss:min,cost:min --support-column COLUMN --out DIR
rak split-audit --data CSV --manifest CSV --id-column ID --out DIR
rak gate --metrics JSON --policy YAML --out DIR
rak deviation record --config YAML --out LEDGER.csv
rak claims evaluate --claims CSV --evidence CSV --out DIR
```

These advanced commands require their documented inputs and are not guessed or automatically invoked by `rak audit`. Consult the [command reference](docs/command_reference.md).

## Public integration evidence

[CoordCap](https://github.com/ernestoleo777-dotcom/CoordCap) is the first and
currently only verified public consumer. At its [consumer merge
commit](https://github.com/ernestoleo777-dotcom/CoordCap/commit/14cef46b3813e20ee26266faebb72a72aad7ac76),
this self-owned integration—not independent external adoption—pins the
[v0.1.0-rc.3](https://github.com/ernestoleo777-dotcom/RerunLint/releases/tag/v0.1.0-rc.3)
Action to its [immutable release
commit](https://github.com/ernestoleo777-dotcom/RerunLint/commit/72ee132038a36d8678da11e86d3b953726a5e9a7),
runs `rak audit` with the committed
`.rak/policy.yaml`, and uses RerunLint only as a mechanical
repository-integrity preflight. The [successful public-main
run](https://github.com/ernestoleo777-dotcom/CoordCap/actions/runs/33190211004)
reported aggregate `PASS` and rendered a GitHub Job Summary. See [public
integration evidence](docs/public_integrations.md).

## Documentation

- [Research-release workflow](docs/research_release_workflow.md)
- [Audit command](docs/audit_command.md)
- [Quickstart](docs/quickstart.md)
- [GitHub Action](docs/github_action.md)
- [Command reference](docs/command_reference.md)
- [CI integration](docs/ci_integration.md)
- [Extension boundaries](docs/extension_boundaries.md)
- [Limitations](docs/limitations.md)
- [Architecture](docs/architecture.md)
- [Public integrations](docs/public_integrations.md)
- [First-party candidate release preflight](docs/release_evidence_preflight.md)
- [Project status](PROJECT_STATUS.md)
- [Security](SECURITY.md)
- [Contributing](CONTRIBUTING.md)

RerunLint is an experimental, consumer-driven engineering asset. Licensed under the Apache License, Version 2.0. It has no stable release and is not distributed through PyPI or TestPyPI. Reports may reveal local filenames and hashes; review generated files before sharing them.

## Evidence graph

`rak evidence` adds an explicit, versioned evidence graph alongside the existing audit commands.
Use `rak evidence validate graph.json`, `rak evidence trace CLAIM_ID --graph graph.json`,
`rak evidence doctor graph.json`, or `rak evidence impact graph.json`. The additive schema is `researchauditkit.evidence/v1`.
Relationships and verification labels in input are user declarations. A matching file hash is
mechanical evidence of current bytes; it is not scientific adjudication or historical identity.
Start with [asset-list initialization and readable reports](docs/evidence_onboarding.md),
or replay the [synthetic CLI demo](examples/evidence_graph_demo/README.md).
Use [anchored project checks](docs/evidence_check.md) to gate listed file identities in CI while retaining unresolved claim declarations.
See [Evidence Graph B1](docs/evidence_graph.md) for paths, limits, exits and uncertainty.
The evidence commands are included in RC4.

[Share a minimal layout example](https://github.com/ernestoleo777-dotcom/RerunLint/issues/new?template=table-layout.yml) · [Demo kit / 演示素材](docs/share.md)
