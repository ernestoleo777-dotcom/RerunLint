from __future__ import annotations

import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from packaging.requirements import Requirement
from packaging.version import Version
import pytest
import yaml
from research_audit_kit import __version__

from _toml_compat import TOML_BACKEND, tomllib

ROOT = Path(__file__).parents[1]
RELEASE_SOURCE_VERSION = "0.1.0rc4"
HISTORICAL_RC2_VERSION = "0.1.0rc2"
HISTORICAL_RC1_VERSION = "0.1.0rc1"
RELEASE_DATE = "2026-11-02"


def test_single_version_source():
    metadata = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert "version" not in metadata["project"]
    assert metadata["tool"]["setuptools"]["dynamic"]["version"]["attr"].endswith(".__version__")
    assert __version__ == RELEASE_SOURCE_VERSION


def test_spdx_license_uses_a_compatible_build_backend():
    metadata = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert isinstance(metadata["project"]["license"], str)
    build = {
        req.name: req for req in map(Requirement, metadata["build-system"]["requires"])
    }
    development = {
        req.name: req
        for req in map(Requirement, metadata["project"]["optional-dependencies"]["dev"])
    }
    # PEP 639 SPDX strings are unsupported by the previously allowed backend.
    # Both isolated builds and the documented no-isolation dev workflow need
    # the same compatible lower bound. This leaves newer versions available.
    for requirements in (build, development):
        assert Version("68.0.0") not in requirements["setuptools"].specifier
        assert Version("76.1.0") not in requirements["setuptools"].specifier
        assert Version("77.0.3") in requirements["setuptools"].specifier
    assert build["setuptools"].specifier == development["setuptools"].specifier


def test_cli_version_matches_package():
    result = subprocess.run([sys.executable, "-m", "research_audit_kit.cli", "--version"], cwd=ROOT, env={"PYTHONPATH": str(ROOT / "src")}, text=True, capture_output=True, check=False)
    assert result.returncode == 0
    assert result.stdout.strip().endswith(__version__)


def test_release_candidate_documents_and_historical_rc1_are_consistent():
    citation = yaml.safe_load((ROOT / "CITATION.cff").read_text())
    assert citation["version"] == RELEASE_SOURCE_VERSION
    assert str(citation["date-released"]) == RELEASE_DATE
    changelog = (ROOT / "CHANGELOG.md").read_text()
    assert f"## {RELEASE_SOURCE_VERSION} — {RELEASE_DATE}" in changelog
    assert f"## {HISTORICAL_RC2_VERSION} — 2026-08-25" in changelog
    assert f"## {HISTORICAL_RC1_VERSION} — Release Candidate 1" in changelog
    assert "# ResearchAuditKit v0.1.0-rc.1" in (
        ROOT / "license_release" / "RELEASE_NOTES_DRAFT.md"
    ).read_text()

    parsed = Version(__version__)
    assert parsed.is_prerelease
    assert not parsed.is_devrelease
    assert parsed.base_version == "0.1.0"
    assert parsed.pre == ("rc", 4)
    assert parsed.dev is None


def test_readme_source_install_and_release_candidate_status_are_consistent():
    readme = (ROOT / "README.md").read_text()
    assert "python -m pip install -e ." in readme
    assert f"release candidate v{RELEASE_SOURCE_VERSION}" in readme
    project_status = (ROOT / "PROJECT_STATUS.md").read_text()
    assert f"DISTRIBUTION_SOURCE_VERSION = {RELEASE_SOURCE_VERSION}" in project_status
    assert "RELEASE_TARGET = v0.1.0-rc.4" in project_status
    assert "RELEASE_AVAILABILITY_AUTHORITY = GITHUB_RELEASES" in project_status
    assert "GitHub Releases page" in readme
    assert "not distributed through PyPI or TestPyPI" in readme


def test_rc2_candidate_manifest_is_non_self_referential_and_unpublished():
    path = ROOT / "release_audit" / "v0.1.0-rc.2" / "RC2_CANDIDATE_MANIFEST.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    assert manifest["authority_scope"] == "PREPUBLICATION_CANDIDATE_SNAPSHOT"
    assert manifest["current_release_status_authority"] == "GITHUB_TAG_AND_RELEASE_ASSETS"
    assert "not the post-release status authority" in manifest["snapshot_note"]
    assert manifest["version"] == HISTORICAL_RC2_VERSION
    assert manifest["candidate_commit"] == "RESOLVED_AFTER_COMMIT"
    assert manifest["candidate_tree"] == "RESOLVED_AFTER_COMMIT"
    assert manifest["preparation_parent_commit"] == "7936913552a4ac0d53529d64793e45e8820f3609"
    assert manifest["rc1_tag"] == "v0.1.0-rc.1"
    assert manifest["rc1_commit"] == "9ae2bfeead9cbf4c6779011b601666ffc0cff833"
    for flag in (
        "release_authorized",
        "tag_created",
        "github_release_created",
        "pypi_published",
        "testpypi_published",
    ):
        assert manifest[flag] is False


def test_public_release_status_text_is_time_invariant():
    paths = (
        ROOT / "README.md",
        ROOT / "PROJECT_STATUS.md",
        ROOT / "CHANGELOG.md",
        ROOT / "docs" / "quickstart.md",
        ROOT / "docs" / "rc2_readiness.md",
        ROOT / "docs" / "releases" / "v0.1.0-rc.2.md",
    )
    text = "\n".join(path.read_text(encoding="utf-8") for path in paths).lower()
    for stale in (
        "not yet tagged",
        "not tagged or published",
        "locally prepared",
        "publication pending",
        "remote_release = not_yet_published",
        "published: pending",
    ):
        assert stale not in text
    assert "distribution_authority = github_releases" in text
    assert "stable_release = none" in text
    assert "pypi_distribution = none" in text


def test_readme_declares_all_cli_commands():
    readme = (ROOT / "README.md").read_text()
    for command in (
        "init",
        "inventory",
        "freeze",
        "verify",
        "prediction-seal",
        "prediction-verify",
        "isolation-audit",
        "evidence-index",
        "support-audit",
        "pareto-audit",
        "split-audit",
        "gate",
        "deviation record",
        "claims evaluate",
    ):
        assert f"rak {command}" in readme


def test_package_source_has_no_network_imports():
    forbidden = {"requests", "httpx", "urllib.request", "socket", "aiohttp"}
    imported: set[str] = set()
    for path in (ROOT / "src").rglob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module)
    assert not imported & forbidden


def test_tracked_tree_has_no_forbidden_binary_assets():
    tracked = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).splitlines()
    forbidden_suffixes = {"." + "pkl", "." + "pickle", ".xlsx", ".xls", ".pdf"}
    assert not [path for path in tracked if Path(path).suffix.lower() in forbidden_suffixes]


def test_apache_license_text_and_metadata_are_consistent():
    license_bytes = (ROOT / "LICENSE").read_bytes()
    assert hashlib.sha256(license_bytes).hexdigest() == "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4"
    assert license_bytes.endswith(b"\n")
    metadata = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert metadata["project"]["license"] == "Apache-2.0"


def test_license_documents_are_consistent():
    assert "LICENSE_SELECTED_APACHE_2_0" in (ROOT / "LICENSE_STATUS.md").read_text()
    assert "Licensed under the Apache License, Version 2.0." in (ROOT / "README.md").read_text()
    citation = yaml.safe_load((ROOT / "CITATION.cff").read_text())
    assert citation["license"] == "Apache-2.0"
    notice = (ROOT / "license_release" / "NOTICE_DECISION.md").read_text()
    assert "NOTICE_NOT_REQUIRED_FOR_CURRENT_CONTENTS" in notice
    assert not (ROOT / "NOTICE").exists()


def test_public_project_status_is_in_source_distribution_manifest():
    manifest_entries = (ROOT / "MANIFEST.in").read_text().splitlines()
    assert "include PROJECT_STATUS.md" in manifest_entries


def test_package_source_has_one_apache_spdx_header_per_file():
    source_files = sorted((ROOT / "src" / "research_audit_kit").rglob("*.py"))
    assert source_files
    for path in source_files:
        assert path.read_text(encoding="utf-8").count("SPDX-License-Identifier: Apache-2.0") == 1


def test_toml_compatibility_interface_and_backend():
    assert callable(tomllib.load)
    assert callable(tomllib.loads)
    assert issubclass(tomllib.TOMLDecodeError, Exception)
    assert TOML_BACKEND == ("tomli" if sys.version_info < (3, 11) else "tomllib")


def test_toml_compatibility_parses_text_and_binary_file(tmp_path):
    content = '[project]\nname = "example"\nenabled = true\n'
    assert tomllib.loads(content)["project"] == {"name": "example", "enabled": True}
    path = tmp_path / "example.toml"
    path.write_bytes(content.encode("utf-8"))
    with path.open("rb") as handle:
        assert tomllib.load(handle)["project"]["name"] == "example"


def test_toml_compatibility_rejects_invalid_toml():
    with pytest.raises(tomllib.TOMLDecodeError):
        tomllib.loads("[project\nname = 'example'")


def test_tomli_is_conditional_dev_dependency_only():
    metadata = tomllib.loads((ROOT / "pyproject.toml").read_text())
    dev_requirements = [Requirement(item) for item in metadata["project"]["optional-dependencies"]["dev"]]
    tomli = [requirement for requirement in dev_requirements if requirement.name == "tomli"]
    assert len(tomli) == 1
    assert tomli[0].marker is not None
    assert tomli[0].marker.evaluate({"python_version": "3.10"})
    assert not tomli[0].marker.evaluate({"python_version": "3.11"})
    assert all(Requirement(item).name != "tomli" for item in metadata["project"]["dependencies"])


def test_python_support_and_ci_dev_install_are_preserved():
    metadata = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert metadata["project"]["requires-python"] == ">=3.10"
    workflow = yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text())
    assert workflow["jobs"]["test"]["strategy"]["matrix"]["python-version"] == ["3.10", "3.11", "3.12"]
    install_step = next(step for step in workflow["jobs"]["test"]["steps"] if step.get("name") == "Install local package and tests")
    assert ".[dev]" in install_step["run"]
    assert "pip install tomli" not in install_step["run"]
