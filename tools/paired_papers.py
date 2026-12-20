# SPDX-License-Identifier: Apache-2.0
"""Recompute saved public runs. Read data only, never import code from the projects."""
import csv
import io
import json
import re
import statistics as stats
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from research_audit_kit.paper import compare  # noqa: E402


def check(source, rows, expected):
    out = io.StringIO()
    csv.writer(out).writerows(rows)
    cells = compare(source, out.getvalue())
    if len(cells) != expected:
        raise ValueError("Unexpected number of table cells")
    return cells


def pullm(root):
    methods = {"naive": "Naive", "clust": "Clust", "strict-lassclust": "S-LassClust",
               "non-strict-lassclust": "NS-LassClust", "lassojoint": "LassoJoint", "spy": "Spy"}
    metrics = {"auc": "AUC", "pr_auc": "PR-AUC", "f1": "F1"}
    rates = ["0.2", "0.5", "0.8"]
    runs = defaultdict(dict)
    summaries = {}
    for kind in ("runs", "summary"):
        with (root / f"outputs/benchmark_{kind}.csv").open(encoding="utf8") as stream:
            for row in csv.DictReader(stream):
                key = (row["labelling_strategy"], row["dataset"], row["method"], Decimal(row["c_calc"]))
                if kind == "runs":
                    if row["seed"] in runs[key]:
                        raise ValueError("Duplicate seed")
                    runs[key][row["seed"]] = row
                elif key in summaries:
                    raise ValueError("Duplicate summary")
                else:
                    summaries[key] = row
    if len(runs) != 216 or runs.keys() != summaries.keys():
        raise ValueError("Unexpected benchmark groups")
    tex = (root / "paper/supplement.tex").read_text(encoding="utf8")
    pattern = r"\\label\{tab:details_(mvc|classic)_([^}]+)\}.*?(\\begin\{tabular\}.*?\\end\{tabular\})"
    tables = re.findall(pattern, tex, re.S)
    if len(tables) != 12 or len({(s, d) for s, d, _ in tables}) != 12:
        raise ValueError("Expected twelve unique result tables")
    for reference in ("runs", "summary"):
        cells = []
        for strategy, dataset, table in tables:
            rows = [["model"] + [f"{m}/{r}" for m in metrics.values() for r in rates]]
            for method, label in methods.items():
                values = [label]
                for metric in metrics:
                    for rate in rates:
                        k = (strategy, dataset, method, Decimal(rate))
                        if set(runs[k]) != {str(i) for i in range(1, 11)}:
                            raise ValueError("Expected ten seeds")
                        if reference == "runs":
                            samples = [Decimal(v[metric]) for v in runs[k].values()]
                            mean, sd = stats.mean(samples), stats.stdev(samples)
                        else:
                            mean = Decimal(summaries[k][metric + "_mean"])
                            sd = Decimal(summaries[k][metric + "_std"])
                        # Supplement omits SD when the published three-digit SD is zero.
                        values.append(f"{mean:.16f}" + (f"±{sd:.16f}" if sd >= Decimal("0.0005") else ""))
                rows.append(values)
            cells.extend(check(table, rows, 54))
        yield "pullm/" + reference, cells


def world(root):
    from scipy.stats import ttest_ind
    data = {}
    for regime in ("curriculum_only", "grown", "adult_scratch", "growth_only"):
        data[regime] = [json.loads((root / f"results/{regime}/seed{i}/metrics.json").read_text())
                        for i in range(5)]

    def probe(regime, sense, test, metric):
        return [d["senses"][sense][regime][-1][test][metric] for d in data[regime]]

    def tracking(model):
        return [d["fusion"]["12"]["occluded_tracking"][model]["x_r2"] for d in data["grown"]]

    tex = (root / "papers/world-models/arxiv/main.tex").read_text(encoding="utf8")
    start = tex.rindex(r"\begin{longtable}", 0, tex.index(r"\caption{Planned comparisons.}"))
    table = tex[start:tex.index(r"\end{longtable}", start) + len(r"\end{longtable}")]
    comparisons = [
        ("Vision clean, immature vs adult input", "curriculum_only", "adult_scratch", "vision", "probe_adult", "pos_r2"),
        ("Vision clean, grown vs immature", "grown", "curriculum_only", "vision", "probe_adult", "pos_r2"),
        ("Vision identity, grown vs immature", "grown", "curriculum_only", "vision", "probe_adult", "type_acc"),
        ("Vision on newborn input, immature vs adult", "curriculum_only", "adult_scratch", "vision", "probe_newborn", "pos_r2"),
        ("Hearing clean, immature vs adult", "curriculum_only", "adult_scratch", "audio", "probe_adult", "pos_r2"),
        ("Hearing clean, grown vs growth only", "grown", "growth_only", "audio", "probe_adult", "pos_r2"),
    ]
    groups = [(name, probe(a, *args), probe(b, *args)) for name, a, b, *args in comparisons]
    groups.append(("Hidden toy, fused vs vision memory", tracking("fused"), tracking("vision_memory")))
    rows = [["comparison", "Hedges' g", "p (Welch)", "n"]]
    for name, a, b in groups:
        pooled = ((stats.variance(a) + stats.variance(b)) / 2) ** 0.5
        g = (stats.mean(a) - stats.mean(b)) / pooled * (1 - 3 / 31)
        p = ttest_ind(a, b, equal_var=False).pvalue
        rows.append([name, f"{g:.16f}", f"{p:.16f}", f"{len(a)}/{len(b)}"])
    yield "world-models/runs", check(table, rows, 21)


if __name__ == "__main__":
    for reader, folder in [(pullm, "pullm"), (world, "developmental-world-models")]:
        for name, results in reader(Path(sys.argv[1]) / folder):
            print(name, dict(Counter(c["status"] for c in results)))
