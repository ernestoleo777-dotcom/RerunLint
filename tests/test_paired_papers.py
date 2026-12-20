# SPDX-License-Identifier: Apache-2.0
import io
import json
from pathlib import Path

import pytest

from tools import paired_papers as papers


def test_manifest():
    inputs = papers.manifest()
    assert len(inputs) == 24
    assert sum(p.name == "metrics.json" for p in inputs) == 20
    assert Path("pullm/paper/supplement.tex") in inputs


def test_fetch_rejects_changed_data(tmp_path, monkeypatch):
    path = Path("pullm/paper/supplement.tex")
    monkeypatch.setattr(papers, "manifest", lambda: {path: "0" * 64})

    def changed(url, timeout):
        assert papers.SOURCES["pullm"][1] in url
        return io.BytesIO(b"changed")

    monkeypatch.setattr(papers, "urlopen", changed)
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        papers.fetch(tmp_path)
    assert not (tmp_path / path).exists()


def test_report_links_to_original_tex(tmp_path, monkeypatch, capsys):
    tex = r"""\begin{tabular}{lc}
model & auc \\
A & 0.45 \\
\end{tabular}"""
    cells = papers.check(tex, [["model", "auc"], ["A", "0.55"]], 1, 32, "tab:results")
    monkeypatch.setattr(papers, "pullm", lambda path: [("pullm/runs", cells)])
    monkeypatch.setattr(papers, "world", lambda path: [])
    papers.replay(tmp_path, True)
    report = json.loads(capsys.readouterr().out)["pullm/runs"]
    assert report["counts"] == {"MISMATCH": 1}
    assert report["source"] == "pullm/paper/supplement.tex"
    cell = report["cells"][0]
    assert cell["table"] == "tab:results"
    assert cell["line"] == 35
    assert "csv_line" not in cell
