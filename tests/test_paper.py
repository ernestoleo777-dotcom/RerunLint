from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

import pytest
import yaml

from research_audit_kit.cli import main
from research_audit_kit.evidence.initialize import initialize
from research_audit_kit.paper import compare

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples/paper"
TEX = (DEMO / "main.tex").read_text()
CSV = (DEMO / "results.csv").read_text()


def test_reordered_columns_rows_precision_and_comments():
    data = "Model,F1,Accuracy\nours,0.815,0.8295\nBase,0.782,0.8\n"
    rows = compare("% ignored\n" + TEX + TEX, data, percent=True)
    assert len(rows) == 8
    assert {r["status"] for r in rows} == {"MATCH"}
    assert rows[2]["csv_line"] == 2
    assert rows[2]["line"] == 7 and rows[6]["line"] == 15
    assert rows[6]["table"] == 2
    assert compare(TEX, data)[0]["status"] == "MISMATCH"
    assert compare(TEX.replace("83.0", r"83.0\%"), CSV)[2]["status"] == "MATCH"


@pytest.mark.parametrize("data", [CSV + "ours,83,82\n", CSV.replace("F1", "accuracy"),
                                  CSV + "X,1", ""])
def test_ambiguous_csv(data):
    with pytest.raises(ValueError):
        compare(TEX, data)


@pytest.mark.parametrize("source", ["", TEX.replace("lrr", "p{4cm}rr"), TEX.replace("lrr", "lr"),
                                    TEX.replace("Ours", "BASE"), TEX[:-12]])
def test_invalid_table(source):
    with pytest.raises(ValueError):
        compare(source, CSV)


def test_cli_missing_source_and_partial_coverage(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    Path("p.tex").write_text(TEX)
    Path("r.csv").write_text(CSV.replace("83,81.5", "81,NA"))
    assert main(["paper", "p.tex", "r.csv", "--format", "json"]) == 2
    cells = json.loads(capsys.readouterr().out)["cells"]
    assert [r["status"] for r in cells] == ["MATCH", "MATCH", "MISMATCH", "UNRESOLVED"]
    assert main(["paper", "p.tex", "missing.csv"]) == 2
    Path("link").symlink_to("r.csv")
    assert main(["paper", "p.tex", "link"]) == 2
    assert main(["paper", "../p.tex", "r.csv"]) == 2


def action(root, **options):
    env = dict(os.environ, PAPER_TEX="p.tex", PAPER_CSV="r.csv", **options)
    return subprocess.run([sys.executable, "-ISB", ROOT / "paper-action/review.py"],
                          cwd=root, env=env, capture_output=True, text=True, timeout=15)


def test_review_annotates_and_does_not_execute_project(tmp_path):
    (tmp_path / "p.tex").write_text(TEX)
    (tmp_path / "r.csv").write_text(CSV.replace("83", '"81\n::warning::injected"'))
    (tmp_path / "csv.py").write_text("raise RuntimeError()")
    result = action(tmp_path)
    assert result.returncode == 2
    assert "::error file=p.tex,line=6::" in result.stdout
    assert "\n::warning::" not in result.stdout
    (tmp_path / "r.csv").write_text(CSV.replace("83", "81"))
    result = action(tmp_path)
    assert result.returncode == 1 and "MISMATCH" in result.stdout


def test_changed_bytes_reach_abstract_even_when_table_matches(tmp_path):
    (tmp_path / "p.tex").write_text(TEX)
    (tmp_path / "r.csv").write_text(CSV)
    manifest = tmp_path / "assets.json"
    manifest.write_text(json.dumps({
        "schema": "researchauditkit.asset-list/v1",
        "assets": [{"name": "scores", "path": "r.csv"}],
        "claims": [{"name": "abstract", "statement": "We gain three points.",
                    "supports": ["scores"]}]}))
    receipt = initialize(manifest, output="graph.json")
    opts = dict(PAPER_GRAPH="graph.json", PAPER_DIGEST=receipt["graph_content_sha256"],
                PAPER_CLAIMS="urn:rak:project:claim:abstract@1")
    assert action(tmp_path, **opts).returncode == 0
    (tmp_path / "r.csv").write_text(CSV.replace("83", "83.01"))
    result = action(tmp_path, **opts)
    assert result.returncode == 1 and "4 cells checked, 0 to review" in result.stdout
    assert "::warning::Review" in result.stdout and "We gain three points." in result.stdout
    opts["PAPER_DIGEST"] = "0" * 64
    assert action(tmp_path, **opts).returncode != 0


def test_skill_archive_works_in_isolation(tmp_path):
    package = tmp_path / "skill.zip"
    subprocess.run([sys.executable, ROOT / "tools/package_skill.py", package], check=True)
    with zipfile.ZipFile(package) as archive:
        assert set(archive.namelist()) == {"rak-paper/SKILL.md", "rak-paper/LICENSE",
                                           "rak-paper/scripts/paper.py"}
        archive.extractall(tmp_path)
    result = subprocess.run([sys.executable, "-ISB", tmp_path / "rak-paper/scripts/paper.py",
                             "main.tex", "rerun.csv"], cwd=DEMO, capture_output=True, text=True)
    assert result.returncode == 1 and "main.tex:6" in result.stdout


def test_manual_publication_separates_build_and_oidc():
    wf = yaml.load((ROOT / ".github/workflows/publish-pypi.yml").read_text(), Loader=yaml.BaseLoader)
    assert list(wf["on"]) == ["workflow_dispatch"]
    assert "inputs.commit == github.sha" in wf["jobs"]["verify"]["if"]
    assert wf["permissions"] == {"contents": "read"}
    publish = wf["jobs"]["publish"]
    assert publish["needs"] == "verify" and publish["environment"] == "pypi"
    assert publish["permissions"] == {"id-token": "write"}
    assert all("run" not in step for step in publish["steps"])
