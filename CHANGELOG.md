# Changelog

## 0.1.0rc5 — 2026-12-20

- Compare LaTeX tables with CSV results using rak paper.
- Package an offline paper review skill for Codex, Claude Code and WorkBuddy.
- Annotate pull requests with cell discrepancies and declared claim impacts.
- Add a manual Trusted Publishing workflow for PyPI.

- Require `setuptools>=77.0.3` for both isolated builds and development tooling,
  matching the SPDX license expression used in package metadata.
- Clarify development dependency setup and update evidence documentation to
  identify the graph and impact commands as included in RC4.

## 0.1.0rc4 — 2026-11-02

- Guide users through authoring an explicit asset list with `rak evidence wizard`.
  Preview/confirmation, safe new-file publication and no implicit file discovery.
- Render GitHub Markdown evidence reports with `--format markdown`; canonical
  JSON and operation exits are preserved. Includes Job Summary integration guide.
- Introduce the claim-impact workflow in the README and ship the evidence
  initialization, impact and anchored-check features developed since RC3.


- Development: add `rak evidence check` with a separately supplied graph anchor,
  exact unresolved Claim allowances, fail-closed file/health/impact requirements,
  and distinct mechanical gate and evidence statuses. Existing commands retain
  their report and exit semantics.

- Development: apply evidence initialization, doctor and impact to first-party
  candidate build artifacts with a separately retained capture digest, a fresh
  wheel-installed check environment and a read-only, non-publishing CI workflow.

- Development: initialize evidence graphs from explicit asset lists and optional
  user-declared claims/links; preserve unresolved asset identities and never overwrite inputs.
- Add opt-in human evidence reports while preserving existing JSON defaults,
  canonical stored results and exits; package an executable onboarding walkthrough.

- Development: add bounded `rak evidence impact` reports from observed artifact
  identity issues to explicitly linked evidence and claims, with current and
  historical witness paths and explicit incomplete-analysis status.

- Development feature: add explicit versioned evidence graph validation, tracing
  and local artifact checks, with a packaged synthetic CLI demo that preserves
  unresolved claim declarations. This does not announce a release.

- Local development: harden stable file hashing against observable equal-size,
  preserved-mtime replacements and rewrites; reject nonregular inputs and
  invalid chunk sizes. See `docs/integrity_hash_hardening.md`.

- Documentation: refresh the existing self-owned CoordCap integration evidence
  from its historical RC2 wheel/`rak inventory` stage to the immutable RC3
  Action/`rak audit` integration and successful public-main run. This remains
  one consumer and does not establish independent external adoption.

## 0.1.0rc3 — 2026-08-28

- Add the zero-configuration `rak audit [PATH]` front door with conservative
  built-in policy, optional `.rak/policy.yaml`, human output, and versioned
  `researchauditkit.audit/v1` JSON.
- Organize the primary product journey as `AUDIT → FREEZE → VERIFY → GATE` while
  preserving every existing command and schema.
- Add a composite GitHub Action that self-provisions Python
  3.12.14 and hash-locked PyYAML 6.0.3, uploads no repository content, does not
  install or execute target code, preserves CLI exit status, and writes a safe
  Job Summary.
- Identify the release source and distribution as `0.1.0rc3`, with the annotated
  prerelease target `v0.1.0-rc.3` and GitHub Releases as availability authority.
- Add deterministic PASS, WARNING, and RELEASE_BLOCKER fixtures and replays.
- Reject non-portable or symlink-escaping `policy.required_files` entries before
  inventory, hashing, serialization, or baseline creation; diagnostics retain the
  list index and stable reason code without echoing the rejected value.
- Document CoordCap as the first verified, self-owned public consumer of the RC2
  GitHub Release wheel and bind the record to its exact commit and successful
  `rak inventory` workflow run.
- Clarify that this public integration is mechanical evidence only and does not
  establish scientific validity, general reproducibility, independent demand, or
  use by an unrelated organization.
- Retain GitHub Releases as the only package distribution channel; no PyPI,
  TestPyPI, Marketplace, mutable Action alias, or stable release is claimed.

## 0.1.0rc2 — 2026-08-25

- Finalize version and publication metadata for the `v0.1.0-rc.2` GitHub
  prerelease.
- Add local-only prediction sealing and verification for opaque declarations.
- Add structural workspace isolation auditing and role-based evidence indexing.
- Reject duplicate keys in the closed JSON contracts used by the new commands and
  validate portable relative references.
- Rework the public entry point around a tested three-minute source-checkout demo.
- Add consolidated command, use-case, limitation, architecture, CI, release-delta,
  and distribution documentation.
- Add consumer-focused issue/PR templates and package curated public docs plus the
  synthetic integrity demo in the sdist.
- Declare the build frontend and backend tools used by package-content tests so the
  Python 3.10-3.12 CI matrix does not depend on runner-preinstalled packaging tools.
- Clarify the public scope as mechanical repository auditing rather than scientific
  or research-decision evaluation.
- Mark the project as experimental and maintained in response to concrete consumer
  requirements.
- Add clean-room synthetic tests and custody/isolation documentation with explicit non-scientific claim boundaries.
- Add no scientific interpretation, predictive scoring, recommendation, or
  decision-making capability.

## 0.1.0rc1 — Release Candidate 1

- Select Apache-2.0 and add the verified standard `LICENSE` text.
- Add Apache-2.0 packaging metadata and document the current NOTICE decision.
- Integrate SPDX license identifiers into maintained package source files.
- Revalidate distribution license inclusion and prepare local GitHub handoff material.

- Add Python 3.10-compatible TOML parsing for release-metadata tests.
- Declare the conditional test dependency on `tomli` for Python versions below 3.11.
- Update CI to install the declared development extra.
- Initialize independent package architecture.
- Add integrity, support, optimization-result, validation, governance, reporting, and CLI utilities.
- Add synthetic fixtures, examples, tests, and clean-room audit records.
- Use the package constant as the single version source for build metadata and CLI output.
- Harden CSV validation, atomic writes, baseline self-exclusion, symlink handling, and CLI errors.
- Add release-risk tests, minimal CI configuration, and publication-readiness audit records.
