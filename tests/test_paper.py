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


@pytest.mark.parametrize("source", ["", TEX.replace("lrr", "Qrr"), TEX.replace("lrr", "lr"),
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
        assert set(archive.namelist()) == {"rak-paper/scripts/project.py", "rak-paper/SKILL.md", "rak-paper/LICENSE",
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


GROUPED = (DEMO / "grouped.tex").read_text()
VALUES = (DEMO / "grouped.csv").read_text()


def test_grouped_header_mean_std_rank_and_rerun():
    cells = compare(GROUPED, VALUES)
    assert all(c["status"] == "MATCH" for c in cells)
    assert [c["best"] for c in cells] == [False, True, True, False]
    assert cells[2]["line"] == 8 and cells[2]["metric"] == "test/accuracy"
    diff = compare(GROUPED, (DEMO / "grouped-rerun.csv").read_text())
    assert [c["status"] for c in diff] == ["MATCH", "MATCH", "MISMATCH", "MATCH"]
    assert diff[0]["best"] and not diff[2]["best"]
    assert compare(GROUPED, VALUES.replace("0.2,", "0.4,"))[2]["status"] == "MISMATCH"
    assert compare(GROUPED, VALUES.replace("0.2,", "-0.4,"))[2]["status"] == "UNRESOLVED"


def test_ranks_are_explicit_and_ties_keep_all_winners():
    assert all("best" not in c for c in compare(TEX, CSV))
    cells = compare(TEX, CSV, directions=["accuracy=min"])
    assert cells[2]["status"] == "WRONG_BOLD"
    tied = compare(TEX, CSV.replace("83", "80"), directions=["accuracy=max"])
    assert tied[0]["best"] and tied[2]["best"]
    partial = compare(TEX, CSV.replace("83", "NA"), directions=["accuracy=max"])
    assert partial[0]["best"] is None and partial[2]["best"] is None
    with pytest.raises(ValueError):
        compare(GROUPED, VALUES, directions=["test/accuracy=min"])
    with pytest.raises(ValueError):
        compare(TEX, CSV, directions=["absent=min"])


def test_unsupported_headers_do_not_gain_a_pass():
    for bad in [GROUPED.replace("{2}{c}", "{3}{c}"), GROUPED.replace("Latency", "Accuracy")]:
        with pytest.raises(ValueError):
            compare(bad, VALUES)
    with pytest.raises(ValueError):
        compare(GROUPED, VALUES.replace("Model,", "Model,Test/Accuracy,")
                .replace("Base,", "Base,81,").replace("Ours,", "Ours,83,"))


def test_longtable_repeated_header_and_precision():
    tex = r"""\begin{longtable}{lr}
\caption{Times}\label{tab:times}\\
Model & FPS \\
\endfirsthead
Model & FPS \\
\endhead
\bottomrule
\endlastfoot
A & 15.525 \\
B & 1,250 \\
\end{longtable}"""
    data = "Name,FPS\nA,15.524966030031266\nB,1250\n"
    assert [(c["status"], c["line"]) for c in compare(tex, data)] == [("MATCH", 9), ("MATCH", 10)]
    with pytest.raises(ValueError):
        compare(tex.replace("FPS", "Rate", 1), data)


def test_inline_uncertainty_and_units():
    tex = TEX.replace("80.0", r"80.0 $\pm$ 0.4")
    data = CSV.replace("80,", "0.8±0.004,").replace("78.2", "0.782")
    assert compare(tex, data, percent=True)[0]["status"] == "MATCH"
    assert compare(tex, CSV)[0]["status"] == "UNRESOLVED"
    assert compare(tex, CSV.replace("80,", "80+/-0.3,"))[0]["status"] == "MISMATCH"


def test_stacked_headers_and_composite_row_ids():
    tex = r"""\begin{tabular*}{\linewidth}{ll*{2}{r}}
\multirow{2}{*}{Dataset} & \multirow{2}{*}{Model} & \multicolumn{2}{c}{\textbf{Eval}} \\
\cline{3-4}
 & & \makecell{Top\\one} & F1 \\
\multirow{2}{*}{A} & Base & {0.4} & 0.7 \\
 & Ours & 0.6 & 0.8 \\
\end{tabular*}"""
    data = "row,Eval/Top one,Eval/F1\nA/Base,0.4,0.7\nA/Ours,0.6,0.86\n"
    cells = compare(tex, data)
    assert [(c["row"], c["metric"], c["line"]) for c in cells if c["status"] != "MATCH"] == [
        ("A/Ours", "eval/f1", 6)]
    assert len(cells) == 4
    for bad in [tex.replace(" & Ours", " B & Ours"), tex.replace("{2}{*}{A}", "{3}{*}{A}"),
                tex.replace("*{2}", "*{999}"), tex.replace(" & &", " & Missing &")]:
        with pytest.raises(ValueError):
            compare(bad, data)


def test_span_one_is_not_a_second_header():
    source = TEX.replace("Accuracy", r"\multicolumn{1}{c}{\textbf{Accuracy}}")
    assert len(compare(source, CSV)) == 4
    with pytest.raises(ValueError):
        compare(source.replace("80.0", r"\multicolumn{2}{l}{80.0}"), CSV)


def test_pandoc_longtable_negative_and_unresolved_count():
    tex = r"""\begin{longtable}[]{@{}lll@{}}
\caption{Example.}\tabularnewline
\toprule\noalign{}
Model & Effect & n \\
\endfirsthead
Model & Effect & n \\
\endhead
\bottomrule\noalign{}
\endlastfoot
A & \ensuremath{-}0.32 & 4/5 \\
\end{longtable}"""
    cells = compare(tex, "id,effect,n\nA,-0.32,4/5\n")
    assert [c["status"] for c in cells] == ["MATCH", "UNRESOLVED"]


def test_x_columns_and_literal_escaped_ampersand():
    tex = TEX.replace("{tabular}", "{tabularx}").replace("{lrr}", r"{\textwidth}{Xrr}")
    tex = tex.replace("Base", r"A\&B")
    assert all(c["status"] == "MATCH" for c in compare(tex, CSV.replace("Base", r"A\&B")))


def test_stacked_inner_table_sections_and_lines():
    source = r"""\begin{tabular*}{0.9\linewidth}{@{\extracolsep{\fill}}lr}
Model & \begin{tabular}[c]{@{}c@{}}Top\\
one $\uparrow$\end{tabular} \\
\multicolumn{2}{l}{Easy}\\
Base & \textbf{8} \tabularnewline
\multicolumn{2}{l}{Hard}\\
Base & \textbf{5} \\
\end{tabular*}"""
    data = "Model,Top one\nEasy/Base,8\nHard/Base,5"
    cells = compare(source, data)
    assert [(c["line"], c["status"], c["best"]) for c in cells] == [
        (5, "MATCH", True), (7, "MATCH", True)]
    for bad in [source.replace("@{}c", "@{}cc"), source.replace("Top", "Top &"),
                source.replace("Hard", "Easy"), source.replace("Hard", "42")]:
        with pytest.raises(ValueError):
            compare(bad, data)


def test_hierarchical_groups_and_shared_value():
    source = r"""\begin{tabular}{lllrr}
\multicolumn{2}{c}{\multirow{2}{*}{Dataset}} & \multirow{2}{*}{Model} & \multicolumn{2}{c}{Test} \\
\multicolumn{2}{c}{} & & A & B \\
\multirow{2}{*}{X} & \multirow{2}{*}[0.5ex]{Y} & M & 1 & \multirow{2}{*}{3} \\
 & & N & 2 & \\
\end{tabular}"""
    data = "id,Test/A,Test/B\nX/Y/M,1,3\nX/Y/N,4,3"
    assert [c["status"] for c in compare(source, data)] == [
        "MATCH", "UNRESOLVED", "MISMATCH", "UNRESOLVED"]
    for bad in [source.replace(" & & N", " & Z & N"), source.replace("2 & ", "2 & 3"),
                source.replace("{2}{*}{X}", "{3}{*}{X}")]:
        with pytest.raises(ValueError):
            compare(bad, data)


def test_group_heading_cannot_swallow_measurement():
    source = r"""\begin{tabular}{llr}
\multicolumn{2}{c}{Setting} & Score \\
A & Base & 4 \\
B & Other & 3 \\
\end{tabular}"""
    with pytest.raises(ValueError):
        compare(source, "id,Score\nB,3\n")


def test_action_summary_and_counts_on_incomplete_check(tmp_path, monkeypatch):
    outputs, summary = tmp_path / "counts", tmp_path / "summary"
    monkeypatch.setenv("GITHUB_OUTPUT", str(outputs))
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    (tmp_path / "p.tex").write_text(TEX.replace("Base", "[private]"))
    (tmp_path / "r.csv").write_text(CSV.replace("83", "81"))
    result = action(tmp_path)
    assert result.returncode == 2
    assert dict(line.split("=") for line in outputs.read_text().splitlines()) == {
        "checked": "4", "matched": "1", "mismatches": "1", "wrong_bold": "0", "unresolved": "2"
    }
    assert "| 4 | 1 | 1 | 0 | 2 |" in summary.read_text()
    assert "private" not in summary.read_text()
    outputs.unlink()
    (tmp_path / "p.tex").write_text("bad")
    assert action(tmp_path).returncode == 2
    assert not outputs.exists()


def test_scientific_display_precision():
    for shown, actual, expected in [
        ("2.8e-17", "2.75E-17", "MATCH"), ("2.8e-17", "2.85e-17", "MISMATCH"),
        ("1.20e+3", "1204", "MATCH"), ("1.20e+3", "1206", "MISMATCH"),
        ("1e-99", "9999999999999999", "MISMATCH"), ("1e-100", "0", "UNRESOLVED"),
        ("1e99", "0", "UNRESOLVED"), ("2e", "2", "UNRESOLVED"),
    ]:
        table = r"\begin{tabular}{lc} Run & Metric \\ X & " + shown + r" \\ \end{tabular}"
        assert compare(table, "Run,Metric\nX," + actual)[0]["status"] == expected
