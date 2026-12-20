# SPDX-License-Identifier: Apache-2.0
"""Recompute saved public runs. Read data only, never import code from the projects."""

import argparse
import csv
import hashlib
import io
import json
import re
import statistics as stats
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from research_audit_kit.paper import compare  # noqa: E402

SOURCES = {
    "embedders-dilemma": (
        "embeddings-benchmark/embedders-dilemma", "12205e1582f7522efc9e3e55487cba3fee83d36f"
    ),
    "pullm": ("kapacc/pullm", "ed2955844ab744742c1c73bafa6f39c263a76263"),
    "developmental-world-models": (
        "pikulsomesh/developmental-world-models",
        "f198977cdceb3fecdb490e0074272e6dddef589d",
    ),
}


def manifest():
    entries = {}
    for line in Path(__file__).with_suffix(".sha256").read_text().splitlines():
        digest, name = line.split("  ")
        path = Path(name)
        if (
            not re.fullmatch("[a-f0-9]{64}", digest)
            or path.is_absolute()
            or ".." in path.parts
            or len(path.parts) < 2
            or path.parts[0] not in SOURCES
            or path in entries
        ):
            raise ValueError(f"Invalid input manifest entry {name}")
        entries[path] = digest
    if len(entries) != 26:
        raise ValueError("Expected 26 inputs")
    return entries


def fetch(root):
    def download(item):
        path, digest = item
        repo, commit = SOURCES[path.parts[0]]
        relative = path.relative_to(path.parts[0]).as_posix()
        url = f"https://raw.githubusercontent.com/{repo}/{commit}/{relative}"
        for attempt in range(3):
            try:
                with urlopen(url, timeout=30) as response:
                    data = response.read(1_000_000)
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"SHA-256 mismatch for {path}")
        dest = root / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as stream:
            stream.write(data)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(download, manifest().items()))


def challenge(source, data, cells):
    """Perturb a single last-place digit per matched cell in these literal layouts."""
    lines = source.splitlines(keepends=True)
    tested = 0
    for idx, cell in enumerate(cells):
        if cell["status"] != "MATCH":
            continue
        line = cell["line"] - 1
        # These three adapters use one physical line per data row and no body spans.
        fields = lines[line].split("&")
        column = 1 + sum(c["line"] == cell["line"] for c in cells[:idx])
        if column >= len(fields) or cell["printed"] not in fields[column]:
            raise ValueError("Mutation target differs from the extracted cell")
        match = re.search(r"\d+(?:\.\d+)?", cell["printed"])
        if not match:
            raise ValueError("Expected a numeric display")
        digit = match.end() - 1
        printed = cell["printed"]
        old = int(printed[digit])
        altered = printed[:digit] + str(old + 1 if old < 9 else 8) + printed[digit + 1:]
        fields[column] = fields[column].replace(printed, altered, 1)
        changed = "".join([*lines[:line], "&".join(fields), *lines[line + 1:]])
        expected = cells.copy()
        expected[idx] = dict(cell, printed=altered, status="MISMATCH")
        if compare(changed, data) != expected:
            raise ValueError(f"Mutation did not isolate {cell['row']} / {cell['metric']}")
        tested += 1
    return tested


def check(source, rows, expected, offset, label, trials=None):
    out = io.StringIO()
    csv.writer(out).writerows(rows)
    cells = compare(source, out.getvalue())
    if len(cells) != expected:
        raise ValueError("Unexpected number of table cells")
    if trials is not None:
        trials[label] = challenge(source, out.getvalue(), cells)
    for cell in cells:
        cell["line"] += offset
        cell["table"] = label
        del cell["csv_line"]  # Synthetic reference rows have no direct CSV line.
    return cells


def pullm(root, trials=None):
    methods = {
        "naive": "Naive",
        "clust": "Clust",
        "strict-lassclust": "S-LassClust",
        "non-strict-lassclust": "NS-LassClust",
        "lassojoint": "LassoJoint",
        "spy": "Spy",
    }
    metrics = {"auc": "AUC", "pr_auc": "PR-AUC", "f1": "F1"}
    rates = ["0.2", "0.5", "0.8"]
    runs = defaultdict(dict)
    summaries = {}
    for kind in ("runs", "summary"):
        with (root / f"outputs/benchmark_{kind}.csv").open(encoding="utf8") as stream:
            reader = csv.DictReader(stream)
            for row in reader:
                row["_line"] = reader.line_num
                key = (
                    row["labelling_strategy"],
                    row["dataset"],
                    row["method"],
                    Decimal(row["c_calc"]),
                )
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
    tables = [
        (m[1], m[2], m[3], tex.count("\n", 0, m.start(3)))
        for m in re.finditer(pattern, tex, re.DOTALL)
    ]
    if len(tables) != 12 or len({(s, d) for s, d, _, _ in tables}) != 12:
        raise ValueError("Expected twelve unique result tables")
    for reference in ("runs", "summary"):
        cells = []
        for strategy, dataset, table, offset in tables:
            rows = [["model"] + [f"{m}/{r}" for m in metrics.values() for r in rates]]
            trace = {}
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
                        sources = ([runs[k][str(i)] for i in range(1, 11)]
                                   if reference == "runs" else [summaries[k]])
                        trace[label, f"{metrics[metric]}/{rate}".casefold()] = {
                            "file": f"outputs/benchmark_{reference}.csv",
                            "lines": [r["_line"] for r in sources],
                            "field": metric,
                            "values": ([r[metric] for r in sources] if reference == "runs"
                                       else [str(mean), str(sd)]),
                        }
                        # Supplement omits SD when the published three-digit SD is zero.
                        values.append(
                            f"{mean:.16f}"
                            + (f"±{sd:.16f}" if sd >= Decimal("0.0005") else "")
                        )
                rows.append(values)
            batch = check(table, rows, 54, offset, f"tab:details_{strategy}_{dataset}",
                          trials if reference == "summary" else None)
            for cell in batch:
                cell["reference"] = trace[cell["row"], cell["metric"]]
            cells.extend(batch)
        yield "pullm/" + reference, cells


def world(root, trials=None):
    from scipy.stats import ttest_ind

    data = {}
    for regime in ("curriculum_only", "grown", "adult_scratch", "growth_only"):
        data[regime] = [
            json.loads((root / f"results/{regime}/seed{i}/metrics.json").read_text())
            for i in range(5)
        ]

    def probe(regime, sense, test, metric):
        return [d["senses"][sense][regime][-1][test][metric] for d in data[regime]]

    def tracking(model):
        return [
            d["fusion"]["12"]["occluded_tracking"][model]["x_r2"] for d in data["grown"]
        ]

    tex = (root / "papers/world-models/arxiv/main.tex").read_text(encoding="utf8")
    start = tex.rindex(
        r"\begin{longtable}", 0, tex.index(r"\caption{Planned comparisons.}")
    )
    table = tex[start : tex.index(r"\end{longtable}", start) + len(r"\end{longtable}")]
    comparisons = [
        (
            "Vision clean, immature vs adult input",
            "curriculum_only",
            "adult_scratch",
            "vision",
            "probe_adult",
            "pos_r2",
        ),
        (
            "Vision clean, grown vs immature",
            "grown",
            "curriculum_only",
            "vision",
            "probe_adult",
            "pos_r2",
        ),
        (
            "Vision identity, grown vs immature",
            "grown",
            "curriculum_only",
            "vision",
            "probe_adult",
            "type_acc",
        ),
        (
            "Vision on newborn input, immature vs adult",
            "curriculum_only",
            "adult_scratch",
            "vision",
            "probe_newborn",
            "pos_r2",
        ),
        (
            "Hearing clean, immature vs adult",
            "curriculum_only",
            "adult_scratch",
            "audio",
            "probe_adult",
            "pos_r2",
        ),
        (
            "Hearing clean, grown vs growth only",
            "grown",
            "growth_only",
            "audio",
            "probe_adult",
            "pos_r2",
        ),
    ]
    groups = [
        (name, probe(a, *args), probe(b, *args)) for name, a, b, *args in comparisons
    ]
    groups.append(
        (
            "Hidden toy, fused vs vision memory",
            tracking("fused"),
            tracking("vision_memory"),
        )
    )
    rows = [["comparison", "Hedges' g", "p (Welch)", "n"]]
    for name, a, b in groups:
        pooled = ((stats.variance(a) + stats.variance(b)) / 2) ** 0.5
        g = (stats.mean(a) - stats.mean(b)) / pooled * (1 - 3 / 31)
        p = ttest_ind(a, b, equal_var=False).pvalue
        rows.append([name, f"{g:.16f}", f"{p:.16f}", f"{len(a)}/{len(b)}"])
    yield (
        "world-models/runs",
        check(table, rows, 21, tex.count("\n", 0, start), "Planned comparisons", trials),
    )


def embeddings(root, trials=None):
    """Project rank/type out of the table and aggregate the 37 saved task scores."""
    aliases = json.loads(Path(__file__).with_name("embedding_models.json").read_text())
    categories = {"Classification": 8, "Clustering": 9, "STS": 10,
                  "PairClassification": 4, "Retrieval": 6}
    scores = defaultdict(dict)
    with (root / "data/scores.csv").open(encoding="utf8") as stream:
        for record in csv.DictReader(stream):
            runs = scores[record["model"]]
            task = record["task"]
            if task in runs:
                raise ValueError("Duplicate model/task")
            runs[task] = (record["task_category"], Decimal(record["score"]))
    if {m for m in scores if len(scores[m]) >= 37} != set(aliases):
        raise ValueError("Unexpected complete model set")
    rows = [["model", "Cls (8)", "Clust (9)", "STS (10)", "PairCls (4)", "Retr (6)", "Overall"]]
    tasks = None
    for model, label in aliases.items():
        runs = scores[model]
        schema = {task: cat for task, (cat, _) in runs.items()}
        if Counter(schema.values()) != categories or (tasks is not None and tasks != schema):
            raise ValueError("Unexpected task or category assignment")
        tasks = schema
        means = [stats.mean(v for c, v in runs.values() if c == category)
                 for category in categories]
        rows.append([label] + [f"{v * 100:.16f}" for v in [*means, stats.mean(means)]])
    tex = (root / "tables/full_results_by_category.tex").read_text(encoding="utf8")
    lines = tex.replace(r"\begin{tabular}{rlccccccc}", r"\begin{tabular}{lcccccc}").splitlines()
    for i, line in enumerate(lines):
        if "&" in line:
            parts = line.split("&")
            if len(parts) != 9:
                raise ValueError("Unexpected embedding table layout")
            lines[i] = "&".join([parts[1], *parts[3:]])
    cells = check("\n".join(lines), rows, 216, 0, "tab:full_results_by_category", trials)
    if {cell["row"] for cell in cells} != set(aliases.values()):
        raise ValueError("Unexpected model labels")
    yield "embedders-dilemma/tasks", cells


def fingerprint(cells):
    # Ignore platform-specific last digits of floating-point reference values.
    keys = ("table", "line", "row", "metric", "printed", "status")
    records = [[cell[k] for k in keys] for cell in cells]
    return hashlib.sha256(json.dumps(records, separators=(",", ":")).encode()).hexdigest()


def verify_precision(cells):
    """Keep discrepancies intact and independently replay exported decimal examples."""
    from decimal import ROUND_HALF_UP

    from research_audit_kit.paper import measurement
    from research_audit_kit.precision import audit

    def display(value):
        return value.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)

    counts = Counter()
    for cell in cells:
        printed = measurement(cell["printed"])
        if not printed or len(printed) != 2:
            counts["NO_PRINTED_SD"] += 1
            continue
        scores = cell["reference"]["values"]
        mu, sd = printed
        result = audit(scores, str(mu), str(sd))
        counts[result["status"]] += 1
        if "witness" in result:
            values = list(map(Decimal, result["witness"]))
            if (list(map(display, values)) != list(map(Decimal, scores))
                    or display(stats.mean(values)) != mu or display(stats.stdev(values)) != sd):
                raise ValueError("Failed to reproduce the published cell from exported values")
        cell["precision"] = result
        # Shift the displayed SD by two units away from the recomputed value.
        delta = Decimal("0.002")
        recomputed = stats.stdev(list(map(Decimal, scores)))
        altered = sd + delta if sd >= recomputed or sd < delta else sd - delta
        if audit(scores, str(mu), str(altered))["status"] != "EXCLUDED":
            raise ValueError("Expected the shifted SD outside the rounding envelope")
    if counts != {"DIRECT": 496, "COMPATIBLE": 86, "NO_PRINTED_SD": 66}:
        raise ValueError(f"Precision regression: {counts}")
    print("Precision: 496 direct, 86 compatible, 66 without printed SD. "
          "Excluded 582/582 shifted SD controls.", file=sys.stderr)


def verify_reports(reports):
    baseline = json.loads(Path(__file__).with_name("paired_baseline.json").read_text())
    observed = {name: fingerprint(report["cells"]) for name, report in reports.items()}
    changed = [k for k in sorted(observed.keys() | baseline.keys())
               if observed.get(k) != baseline.get(k)]
    if changed:
        raise ValueError("Missing or changed cell reports: " + ", ".join(changed))


    demo = json.loads(Path(__file__).with_name("pullm_case.json").read_text())
    for source in ("runs", "summary"):
        row = reports["pullm/" + source]["cells"][0]
        if (demo["commit"] != SOURCES["pullm"][1] or demo[source] != row["reference"]
                or demo["printed"] != row["printed"] or demo["line"] != row["line"]):
            raise ValueError("Browser example differs from pinned inputs")


def replay(root, as_json, verify=False):
    reports = {}
    trials = {}
    for reader, folder, tex in [
        (pullm, "pullm", "paper/supplement.tex"),
        (world, "developmental-world-models", "papers/world-models/arxiv/main.tex"),
        (embeddings, "embedders-dilemma", "tables/full_results_by_category.tex"),
    ]:
        if reader is embeddings and not (root / folder).exists():
            print("Skipping optional embedders-dilemma checkout", file=sys.stderr)
            continue
        for name, cells in reader(root / folder, **({"trials": trials} if verify else {})):
            reports[name] = {
                "source": f"{folder}/{tex}",
                "counts": Counter(cell["status"] for cell in cells),
                "cells": cells,
            }
    if verify:
        verify_reports(reports)
        verify_precision(reports["pullm/runs"]["cells"])
        if sum(trials.values()) != 878:
            raise ValueError("Incomplete single-cell challenge")
        print("Verified four comparison reports and isolated 878/878 single-cell edits.",
              file=sys.stderr)
    if as_json:
        print(json.dumps(reports, ensure_ascii=False, indent=2))
    else:
        for name, report in reports.items():
            print(name, dict(report["counts"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument(
        "root", nargs="?", type=Path, help="Parent of local checkouts"
    )
    inputs.add_argument(
        "--fetch", action="store_true", help="Download and verify pinned inputs"
    )
    parser.add_argument(
        "--json", action="store_true", help="Include every cell and TeX line"
    )
    parser.add_argument("--verify", action="store_true",
                        help="Require the pinned inputs and expected per-cell outcomes")
    args = parser.parse_args()
    if args.verify and not args.fetch:
        parser.error("--verify requires --fetch")
    try:
        if args.fetch:
            with TemporaryDirectory() as tmp:
                fetch(Path(tmp))
                replay(Path(tmp), args.json, args.verify)
        else:
            replay(args.root, args.json)
    except (ValueError, OSError, ImportError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
