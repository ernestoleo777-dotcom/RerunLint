# SPDX-License-Identifier: Apache-2.0
"""Recompute saved public runs. Read data only, never import code from the projects."""

import argparse
import csv
import gzip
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
    "crc": ("Amaanullakhan/CRC_GAD", "95e52ef24b0dfb38bcdd8e77dbc8e8e72b057677"),
    "copula": ("JordanEckert/Copula-Comparisons", "ad3a4ec97c8e19b6990281d21fc556d8d9c46b58"),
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
    if len(entries) != 30:
        raise ValueError("Expected 30 inputs")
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
        # These adapters use one physical line per data row and no body spans.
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
                ref = trace[cell["row"], cell["metric"]]
                cell["reference"] = ref
                cell["dataset"] = dataset
                field = ref["field"]
                if reference == "summary":
                    field = f"{field}_mean,{field}_std"
                cell["evidence"] = dict(operation="sample" if reference == "runs" else "summary",
                                        inputs=[(ref["file"], line, field) for line in ref["lines"]])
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
    cells = check(table, rows, 21, tex.count("\n", 0, start), "Planned comparisons", trials)
    traces = {}
    for name, a, b, sense, test, field in comparisons:
        refs = []
        for regime in (a, b):
            for i, record in enumerate(data[regime]):
                index = len(record["senses"][sense][regime]) - 1
                refs.append((f"results/{regime}/seed{i}/metrics.json", None,
                             f"/senses/{sense}/{regime}/{index}/{test}/{field}"))
        traces[name] = (sense, refs)
    traces[groups[-1][0]] = ("tracking", [
        (f"results/grown/seed{i}/metrics.json", None, f"/fusion/12/occluded_tracking/{model}/x_r2")
        for model in ("fused", "vision_memory") for i in range(5)])
    for c in cells:
        c["dataset"], refs = traces[c["row"]]
        c["evidence"] = dict(operation={"hedges' g": "hedges", "p (welch)": "welch", "n": "count"}[c["metric"]],
                             inputs=refs)
    yield "world-models/runs", cells


def embeddings(root, trials=None):
    """Project rank/type out of the table and aggregate the 37 saved task scores."""
    aliases = json.loads(Path(__file__).with_name("embedding_models.json").read_text())
    categories = {"Classification": 8, "Clustering": 9, "STS": 10,
                  "PairClassification": 4, "Retrieval": 6}
    locations = defaultdict(list)
    scores = defaultdict(dict)
    with (root / "data/scores.csv").open(encoding="utf8") as stream:
        reader = csv.DictReader(stream)
        for record in reader:
            runs = scores[record["model"]]
            task = record["task"]
            if task in runs:
                raise ValueError("Duplicate model/task")
            locations[record["model"]].append((record["task_category"], reader.line_num, task))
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
    by_label = {label: locations[m] for m, label in aliases.items()}
    names = dict(zip(("cls (8)", "clust (9)", "sts (10)", "paircls (4)", "retr (6)"), categories))
    for c in cells:
        group = names.get(c["metric"])
        if not group and c["metric"] != "overall":
            raise ValueError("Unknown task category")
        c["dataset"] = group or "Overall"
        c["evidence"] = dict(operation="percent" if group else "macro",
                             inputs=[("data/scores.csv", line, f"score · {cat} · {task}")
                                     for cat, line, task in by_label[c["row"]] if not group or cat == group])
    yield "embedders-dilemma/tasks", cells


def crc(root, trials=None):
    path = "results/main_results.csv"
    datasets = ["cora", "citeseer", "pubmed", "acm", "blogcatalog", "flickr"]
    runs = defaultdict(dict)
    with (root / path).open(encoding="utf8") as stream:
        reader = csv.DictReader(stream)
        for r in reader:
            key, seed = r["dataset"], r["seed"]
            if seed in runs[key]:
                raise ValueError("Duplicate CRC seed")
            runs[key][seed] = (reader.line_num, r)
    if set(runs) != set(datasets) or any(set(v) != set("01234") for v in runs.values()):
        raise ValueError("Expected five CRC seeds in six datasets")
    fields = {
        "CoLA raw AUC": ["raw_auc_all"], "CRC-GAD conf. AUC": ["conformal_auc"],
        "FPR@0.05": ["fpr@0.05"], "TPR@0.05": ["tpr@0.05"],
        "Flagged@0.05": ["flagged@0.05"], "Theory flagged@0.05": ["theory_max_flagged@0.05"],
        "Max ID gap": ["identity_gap@" + a for a in ("0.01", "0.02", "0.05", "0.1")],
    }
    rows = [["Metric", *datasets]]
    for label, keys in fields.items():
        row = [label]
        for dataset in datasets:
            values = [Decimal(r[k]) for _, r in runs[dataset].values() for k in keys]
            row.append(f"{stats.mean(values):.16f}±{stats.pstdev(values):.16f}"
                       if len(keys) == 1 else f"{max(map(abs, values)):.16e}")
        rows.append(row)
    tex = (root / "paper/generated/main_results.tex").read_text().replace(r"conf.\ ", "conf. ")
    cells = check(tex, rows, 42, 0, "CRC-GAD", trials)
    for c in cells:
        keys = fields[c["row"]]
        c["dataset"] = c["metric"]
        c["evidence"] = dict(operation="population" if len(keys) == 1 else "max_abs",
                             inputs=[(path, line, ",".join(keys)) for line, _ in runs[c["metric"]].values()])
    yield "crc/seeds", cells


def copula(root, trials=None):
    path = "results/benchmarks/benchmark_results.json"
    raw = (root / path).read_text()
    data = json.loads(raw, parse_float=Decimal, parse_constant=lambda _: None)
    # Map the pretty-printed JSON scalar back to a physical line, including NaNs.
    lines = {}
    for i, line in enumerate(raw.splitlines(), 1):
        if m := re.match(r'^  "([^"]+)": \{', line):
            key = m[1]
        elif m := re.match(r'^    "([^"]+)": ', line):
            lines[key, m[1]] = i
    models = dict(Real="real", DDPM="tabddpm", CTAB="ctabgan", TVAE="tvae",
                  Vine="vine_copula", Gauss="gaussian_copula", Chkb="checkerboard_copula",
                  Beta="beta_copula")
    models["CTAB+"] = "ctabgan_plus"
    tex = (root / "results/paper/table_p2_corr.tex").read_text().splitlines()
    headers = [v.strip() for v in tex[6].rstrip("\\").split("&")]
    if headers[:3] != ["Dataset", "Task", "Real"] or headers[3:11] != headers[11:] or len(headers) != 19:
        raise ValueError("Unexpected Copula table header")
    labels = [("p2" if i < 9 else "corr_l2") + "/" + name for i, name in enumerate(headers[2:])]
    rows = [["Dataset", *labels]]
    refs = {}
    # Flatten the two header groups and remove the categorical Task column only.
    table = [r"\begin{tabular}{l" + "r" * 17 + "}", " & ".join(rows[0]) + r" \\"]
    for line in tex[8:23]:
        name, _, *values = map(str.strip, line.split("&"))
        table.append(" & ".join([name, *values]))
        row = [name]
        for label in labels:
            metric, model = label.split("/")
            field = models[model] + "_" + metric + "_mean"
            v = data[name].get(field)
            row.append("" if v is None else f"{v:.16f}")
            refs[name, label.casefold()] = (path, lines.get((name, field)), f"/{name}/{field}")
        rows.append(row)
    if set(data) != {r[0] for r in rows[1:]} or len(data) != 15:
        raise ValueError("Unexpected Copula datasets")
    cells = check("\n".join(table + [r"\end{tabular}"]), rows, 255, 6, "P2 and CorrL2", trials)
    for c in cells:
        ref = refs[c["row"], c["metric"]]
        c["dataset"] = c["row"]
        c["evidence"] = dict(operation="summary" if c["result"] else "unavailable", inputs=[ref])
    yield "copula/summary", cells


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


def evidence_index(reports):
    """Compact public index of source locations. No uploaded data or per-seed arrays."""
    digests = manifest()
    files, refs, cases = {}, {}, {}
    for name, report in reports.items():
        folder, tex = report["source"].split("/", 1)
        repo, commit = SOURCES[folder]
        files[name] = dict(repo=repo, commit=commit, tex=tex, sha256={
            path.relative_to(folder).as_posix(): digest for path, digest in digests.items()
            if path.parts[0] == folder
        })
        for cell in report["cells"]:
            evidence = cell["evidence"]
            indexes = []
            for path, line, field in evidence["inputs"]:
                if path not in files[name]["sha256"] or (line is not None and line < 1) or not field:
                    raise ValueError("Invalid evidence source")
                key = (name, path, line, field)
                indexes.append(refs.setdefault(key, len(refs)))
            if not indexes or len(set(indexes)) != len(indexes):
                raise ValueError("Missing or duplicate input")
            # The same printed cell may have several independent reference routes.
            location = [repo, commit, tex, cell["table"], cell["line"], cell["row"], cell["metric"]]
            anchor = hashlib.sha256(json.dumps(location).encode()).hexdigest()[:16]
            uid = name + "/" + anchor
            if uid in cases:
                raise ValueError("Duplicate evidence route")
            value = cell["result"]
            if name == "world-models/runs" and cell["metric"] != "n":
                value = format(float(value), ".12g")
            cases[uid] = [cell["dataset"], cell["table"], cell["line"], cell["row"], cell["metric"],
                          cell["printed"], value, cell["status"], evidence["operation"], indexes,
                          cell.get("precision", {}).get("status")]
    return dict(files=files, refs=list(refs), cases=cases)


def verify_locations(root, reports):
    """Resolve the source locators independently against the pinned raw bytes."""
    cache = {}
    for report in reports.values():
        folder = root / report["source"].split("/")[0]
        tex = (root / report["source"]).read_text().splitlines()
        for c in report["cells"]:
            if c["printed"] not in tex[c["line"] - 1]:
                raise ValueError("Wrong TeX locator")
            for path, line, field in c["evidence"]["inputs"]:
                source = folder / path
                if source not in cache:
                    raw = source.read_text()
                    if path.endswith(".csv"):
                        reader = csv.DictReader(io.StringIO(raw))
                        cache[source] = {reader.line_num: row for row in reader}
                    else:
                        cache[source] = (json.loads(raw), raw.splitlines())
                if path.endswith(".csv"):
                    row = cache[source][line]
                    keys, *task = field.split(" · ")
                    if task and task != [row["task_category"], row["task"]]:
                        raise ValueError("Wrong task locator")
                    if not all(Decimal(row[k]).is_finite() for k in keys.split(",")):
                        raise ValueError("Invalid CSV value")
                else:
                    value, lines = cache[source]
                    parts = field.split("/")[1:]
                    for key in parts[:-1]:
                        value = value[int(key)] if isinstance(value, list) else value[key]
                    if line and f'"{parts[-1]}":' not in lines[line - 1]:
                        raise ValueError("Wrong JSON line")
                    if c["evidence"]["operation"] == "unavailable":
                        if parts[-1] in value and Decimal(str(value[parts[-1]])).is_finite():
                            raise ValueError("Available value incorrectly omitted")
                    elif not Decimal(str(value[parts[-1]])).is_finite():
                        raise ValueError("Invalid JSON locator")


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


SNAPSHOT = Path(__file__).parents[1] / "web/evidence.json.gz"


def trace_source(locator):
    """Find dependent claims without downloading the corpus or running SciPy."""
    index = json.loads(gzip.decompress(SNAPSHOT.read_bytes()))
    target, _, fragment = locator.partition("#")
    matches = set()
    for i, (name, path, line, field) in enumerate(index["refs"]):
        repo = index["files"][name]["repo"]
        if target not in (path, f"{repo}/{path}"):
            continue
        if not fragment or (line and fragment == f"L{line}") or (field.startswith("/") and fragment == field):
            matches.add(i)
    if not matches:
        raise ValueError("No indexed evidence for this path, line or JSON pointer")
    for uid, case in index["cases"].items():
        dataset, table, line, row, metric, printed, _, status, _, ids, _ = case
        if matches.isdisjoint(ids):
            continue
        source = index["files"][uid.rsplit("/", 1)[0]]
        tex = source["tex"]
        base = f"https://github.com/{source['repo']}/blob/{source['commit']}"
        yield dict(dataset=dataset, table=table, row=row, metric=metric, printed=printed,
                   status=status, tex=f"{base}/{tex}#L{line}", sha256=source["sha256"][tex],
                   evidence=f"https://ernestoleo777-dotcom.github.io/RerunLint/#evidence/{uid}")


def replay(root, as_json, verify=False):
    reports = {}
    trials = {}
    for reader, folder, tex in [
        (pullm, "pullm", "paper/supplement.tex"),
        (world, "developmental-world-models", "papers/world-models/arxiv/main.tex"),
        (embeddings, "embedders-dilemma", "tables/full_results_by_category.tex"),
        (crc, "crc", "paper/generated/main_results.tex"),
        (copula, "copula", "results/paper/table_p2_corr.tex"),
    ]:
        if reader in (embeddings, crc, copula) and not (root / folder).exists():
            print(f"Skipping optional {folder} checkout", file=sys.stderr)
            continue
        for name, cells in reader(root / folder, **({"trials": trials} if verify else {})):
            reports[name] = {
                "source": f"{folder}/{tex}",
                "counts": Counter(cell["status"] for cell in cells),
                "cells": cells,
            }
    if verify:
        verify_reports(reports)
        verify_locations(root, reports)
        verify_precision(reports["pullm/runs"]["cells"])
        encoded = json.dumps(evidence_index(reports), ensure_ascii=False, separators=(",", ":"))
        if encoded != gzip.decompress(SNAPSHOT.read_bytes()).decode().strip():
            raise ValueError("Browser evidence index differs from replay")
        if sum(trials.values()) != 1163:
            raise ValueError("Incomplete single-cell challenge")
        print("Verified six comparison reports and isolated 1163/1163 single-cell edits.",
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
    inputs.add_argument("--trace", help="Offline reverse lookup of file, file#L17 or file#/JSON/path")
    args = parser.parse_args()
    if args.verify and not args.fetch:
        parser.error("--verify requires --fetch")
    try:
        if args.trace is not None:
            claims = list(trace_source(args.trace))
            if args.json:
                print(json.dumps(claims, ensure_ascii=False, indent=2))
            else:
                for claim in claims:
                    print(claim["row"], claim["metric"], claim["status"], claim["evidence"], sep="\t")
        elif args.fetch:
            with TemporaryDirectory() as tmp:
                fetch(Path(tmp))
                replay(Path(tmp), args.json, args.verify)
        else:
            replay(args.root, args.json)
    except (ValueError, OSError, ImportError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
