# SPDX-License-Identifier: Apache-2.0
import io
import json
from pathlib import Path

import pytest

from tools import paired_papers as papers


def test_manifest():
    inputs = papers.manifest()
    assert len(inputs) == 30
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


def test_embedding_replay_rejects_duplicate_tasks(tmp_path):
    (tmp_path / "data").mkdir()
    (tmp_path / "data/scores.csv").write_text(
        "model,task,task_category,score\n" + "A,t1,Retrieval,0.1\n" * 2
    )
    with pytest.raises(ValueError, match="Duplicate model/task"):
        list(papers.embeddings(tmp_path))


def test_fingerprint_detects_swapped_outcomes_with_equal_counts():
    cells = papers.check(
        "\\begin{tabular}{lr}\nM & Score \\\\\nA & 1 \\\\\nB & 2 \\\\\n\\end{tabular}",
        [["M", "Score"], ["A", "1"], ["B", "3"]], 2, 0, "table")
    changed = [dict(c, status=other["status"]) for c, other in zip(cells, reversed(cells))]
    assert papers.fingerprint(cells) != papers.fingerprint(changed)
    with pytest.raises(ValueError, match="Missing or changed"):
        papers.verify_reports({})


def test_download_retries_transport_failure_only(tmp_path, monkeypatch):
    path = Path("pullm/paper/supplement.tex")
    monkeypatch.setattr(papers, "manifest", lambda: {path: papers.hashlib.sha256(b"ok").hexdigest()})
    monkeypatch.setattr(papers.time, "sleep", lambda seconds: None)
    attempts = []

    def transient(url, timeout):
        attempts.append(url)
        if len(attempts) == 1:
            raise OSError("interrupted")
        return io.BytesIO(b"ok")

    monkeypatch.setattr(papers, "urlopen", transient)
    papers.fetch(tmp_path)
    assert (tmp_path / path).read_bytes() == b"ok"
    assert len(attempts) == 2


def test_single_digit_challenge_preserves_other_cells():
    source = r"""\begin{tabular}{lrr}
Model & A & B \\
X & \textbf{0.99} & $0.1 \pm 0.3$ \\
Y & -2.0 & 5/5 \\
\end{tabular}"""
    trials = {}
    cells = papers.check(source, [["model", "A", "B"], ["X", ".99", ".1±.3"],
                                 ["Y", "-2", "5/5"]], 4, 10, "example", trials)
    assert trials == {"example": 3}
    assert cells[-1]["status"] == "UNRESOLVED"
    assert cells[0]["line"] == 13


def test_duplicate_crc_seeds_fail_closed(tmp_path):
    (tmp_path / "results").mkdir()
    (tmp_path / "results/main_results.csv").write_text("dataset,seed\ncora,0\ncora,0\n")
    with pytest.raises(ValueError, match="Duplicate CRC"):
        list(papers.crc(tmp_path))


def test_public_routes_resolve_and_do_not_double_count():
    import gzip
    from collections import Counter

    index = json.loads(gzip.decompress((Path(__file__).parents[1] / "web/evidence.json.gz").read_bytes()))
    counts = Counter()
    for uid, case in index["cases"].items():
        name, anchor = uid.rsplit("/", 1)
        counts[anchor] += 1
        meta = index["files"][name]
        assert meta["tex"] in meta["sha256"]
        assert case[9]
        for position in case[9]:
            route, path, line, field = index["refs"][position]
            assert route == name and path in meta["sha256"] and field
            assert line is None or line > 0
    assert Counter(counts.values()) == {2: 648, 1: 534}


def test_wrong_task_locator_is_rejected(tmp_path):
    (tmp_path / "p").mkdir()
    (tmp_path / "p/paper.tex").write_text("A & 0.5")
    (tmp_path / "p/scores.csv").write_text("task,task_category,score\nX,Retrieval,0.5")
    c = dict(line=1, printed="0.5", evidence=dict(inputs=[("scores.csv", 2, "score · Retrieval · Y")]))
    with pytest.raises(ValueError, match="Wrong task"):
        papers.verify_locations(tmp_path, {"p": dict(source="p/paper.tex", cells=[c])})


def test_exact_offline_reverse_lookup():
    rows = list(papers.trace_source("results/main_results.csv#L17"))
    assert len(rows) == 7 and {r["dataset"] for r in rows} == {"cora"}
    assert len({r["evidence"] for r in rows}) == 7
    with pytest.raises(ValueError, match="No indexed"):
        list(papers.trace_source("results/main_results.csv#L1"))
    single = list(papers.trace_source("results/benchmarks/benchmark_results.json#/adult/tvae_p2_mean"))
    assert len(single) == 1 and single[0]["metric"] == "p2/tvae"
