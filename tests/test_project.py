# SPDX-License-Identifier: Apache-2.0
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from research_audit_kit import project
from research_audit_kit.cli import main

ROOT = Path(__file__).parents[1]
DEMO = ROOT / "examples/scan"
TEX = (DEMO / "main.tex").read_text()
CSV = (DEMO / "rerun.csv").read_text()


def test_roundtrip(tmp_path, capsys):
    out = tmp_path / "new"
    assert main(["scan", str(DEMO), "--format", "json", "--sync-dir", str(out)]) == 1
    report = json.loads(capsys.readouterr().out)
    stale = report["cells"][2]
    assert (stale["line"], stale["csv_line"], stale["replacement"]) == (6, 3, "81.0")
    assert (out / "main.tex").read_text() == TEX.replace("83.0", "81.0")
    assert (DEMO / "main.tex").read_text() == TEX
    assert main(["scan", str(DEMO), "--sync-dir", str(out)]) == 2
    (out / "run.csv").write_text(CSV)
    assert main(["scan", str(out)]) == 0


def test_fail_closed():
    data = {"a.tex": TEX, "new.csv": CSV, "old.csv": CSV.replace(",81,", ",83,")}
    report, copies = project.analyze(data)
    assert report["code"] == 2 and not copies and "old.csv" in report["issues"][0]
    assert project.analyze(data, "old.csv")[0]["code"] == 0
    assert project.analyze(data, "new.csv")[1]
    for extra in [
        {"broken.tex": TEX[:-12]},
        {"broken.csv": "id,x,x"},
        {"new.csv": CSV.replace("78.2", "")},
    ]:
        report, copies = project.analyze({"a.tex": TEX, "new.csv": CSV, **extra})
        assert report["code"] == 2 and not copies
        assert all("replacement" not in c for c in report["cells"])


def test_multiple_tables_and_precision():
    text = TEX + TEX.replace("Accuracy", "AP").replace("F1", "R")
    report, copies = project.analyze(
        {
            "p.tex": text,
            "a.csv": CSV,
            "b.csv": CSV.replace("Accuracy,F1", "AP,R").replace(",81,", ",80.85,"),
        }
    )
    assert [c["csv"] for c in report["cells"]] == ["a.csv"] * 4 + ["b.csv"] * 4
    assert "80.9" in copies["p.tex"] and "81.0" in copies["p.tex"]


@pytest.mark.parametrize(
    "source", [TEX.replace("83.0", r"\textbf{83.0}"), TEX.replace("81.5", "83.0")]
)
def test_no_unsafe_change(source):
    report, copies = project.analyze({"main.tex": source, "run.csv": CSV})
    assert report["code"] == 1 and not copies


def test_zip_and_escape(tmp_path):
    path = tmp_path / "paper.zip"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("sub/main.tex", TEX.replace("Ours", "<script>"))
        z.writestr("run.csv", CSV.replace("Ours", "<script>"))
    report, copies = project.analyze(project.inputs(path))
    assert "sub/main.tex" in copies
    assert "<script>" not in project.render(report, "html")
    assert "<script>" not in project.render(report, "markdown")
    with zipfile.ZipFile(path, "a") as z:
        z.writestr("../evil.tex", TEX)
    with pytest.raises(ValueError):
        project.inputs(path)


def test_skip_walk(tmp_path):
    (tmp_path / "alias.tex").symlink_to(DEMO / "main.tex")
    (tmp_path / ".hidden.csv").write_text(CSV)
    (tmp_path / "data.csv").write_text(CSV)
    assert project.inputs(tmp_path) == {"data.csv": CSV}
    with pytest.raises(ValueError):
        project.collect([("huge.tex", project.LIMIT + 1, lambda: b"")])


def test_packed_scan(tmp_path):
    archive = tmp_path / "pack.zip"
    subprocess.run([sys.executable, ROOT / "tools/package_skill.py", archive], check=True)
    with zipfile.ZipFile(archive) as z:
        z.extractall(tmp_path)
    result = subprocess.run(
        [sys.executable, "-ISB", tmp_path / "rak-paper/scripts/project.py", "--format", "json"],
        cwd=DEMO,
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1 and json.loads(result.stdout)["code"] == 1


def test_grouped_table_explicit_source():
    files = project.inputs(ROOT / "examples/paper")
    report, copies = project.analyze(files, "grouped-rerun.csv", "grouped.tex")
    assert report["code"] == 1 and not copies
    assert [row["status"] for row in report["cells"]] == ["MATCH", "MATCH", "MISMATCH", "MATCH"]
    assert report["cells"][2]["line"] == 8 and report["cells"][2]["csv_line"] == 3
