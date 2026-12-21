# SPDX-License-Identifier: Apache-2.0
"""Bounded, read-only project discovery. No TeX execution or archive extraction."""

import argparse
import csv
import hashlib
import html
import json
import os
import re
import sys
import zipfile
from decimal import ROUND_HALF_UP, Decimal, localcontext
from pathlib import Path

if __package__:
    from . import paper
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import paper

LIMIT = 2_000_000
SKIP = {"node_modules", "build", "dist", "venv", "__pycache__", "__MACOSX"}
NUMBER = r"[+-]?\d+(?:\.\d+)?"
ERRORS = (ValueError, csv.Error, ArithmeticError)


def eligible(name):
    parts = name.split("/")
    if ":" in name or any(s in ("", "..", ".") for s in parts) or re.search(r"[\\\x00-\x1f]", name):
        raise ValueError("Unsafe path")
    return name.lower().endswith((".tex", ".csv")) and not any(
        s.startswith(".") or s in SKIP for s in parts
    )


def collect(items):
    files = {}
    total = 0
    for name, size, read in items:
        if not eligible(name):
            continue
        total += size
        if size > LIMIT or total > 10_000_000 or len(files) >= 100:
            raise ValueError("Narrow input to 100 files, 2 MB each, 10 MB total")
        if name in files:
            raise ValueError("Duplicate file name")
        data = read()
        if len(data) != size:
            raise ValueError("File size changed")
        files[name] = data.decode("utf-8")
    return files


def inputs(root):
    if root.is_file() and root.suffix.lower() == ".zip":
        if root.stat().st_size > 20_000_000:
            raise ValueError("ZIP exceeds 20 MB")
        with zipfile.ZipFile(root) as archive:
            return collect(
                (s.filename, s.file_size, lambda s=s: archive.read(s))
                for s in archive.infolist()
                if not s.is_dir()
            )
    if not root.is_dir():
        raise ValueError("Expected directory or ZIP")

    def fail(exc):
        raise exc

    def walk():
        for folder, dirs, names in os.walk(root, onerror=fail):
            dirs[:] = sorted(d for d in dirs if d not in SKIP and not d.startswith("."))
            for name in sorted(names):
                path = Path(folder) / name
                rel = path.relative_to(root).as_posix()
                if eligible(rel) and not path.is_symlink() and path.is_file():
                    yield rel, path.stat().st_size, path.read_bytes

    return collect(walk())


def revise(tex, cells, sources):
    lines = tex.split("\n")
    changes = []
    for cell in cells:
        old, raw = cell["printed"], cell["result"]
        if cell["status"] != "MISMATCH" or not all(re.fullmatch(NUMBER, v) for v in (old, raw)):
            continue
        i = cell["line"] - 1
        line = lines[i]
        if "%" in line or line.count(r"\\") != 1 or not line.rstrip().endswith(r"\\"):
            continue
        hits = list(re.finditer(r"(?<=&)[ \t]*(" + re.escape(old) + r")(?=\s*(?:&|\\\\))", line))
        if len(hits) != 1:
            continue
        with localcontext() as context:
            context.prec = 100
            new = format(Decimal(raw).quantize(Decimal(old), rounding=ROUND_HALF_UP), "f")
        a, b = hits[0].span(1)
        changes.append((i, a, b, new, cell))
    if not changes:
        return None
    for i, a, b, new, cell in sorted(changes, key=lambda c: c[:2], reverse=True):
        lines[i] = lines[i][:a] + new + lines[i][b:]
    fixed = "\n".join(lines)
    planned = {id(c): new for _, _, _, new, c in changes}
    for source, data in sources.items():
        expected = [
            {**c, "status": "MATCH", "printed": planned[id(c)]} if id(c) in planned else c
            for c in cells
            if c["csv"] == source
        ]
        if not expected:
            continue
        tables = {c["table"] for c in expected}
        actual = [dict(c, csv=source) for c in paper.compare(fixed, data) if c["table"] in tables]
        if actual != expected:
            return None
    for *_, new, cell in changes:
        cell["replacement"] = new
    return fixed


def analyze(files, results=None, manuscript=None):
    sources = {
        n: v.lstrip("\ufeff")
        for n, v in sorted(files.items())
        if n.lower().endswith(".csv") and (not results or n == results)
    }
    papers = {
        n: v
        for n, v in sorted(files.items())
        if n.lower().endswith(".tex")
        and (not manuscript or n == manuscript)
        and re.search(r"\\begin\s*\{(?:tabular|longtable)", v)
    }
    if not papers or not sources:
        raise ValueError("Select LaTeX tables and CSV results")
    if len(sources) * len(papers) > 128:
        raise ValueError("Narrow scope to 128 pairs")
    issues, rows, copies = [], [], {}
    for name, tex in papers.items():
        candidates = {}
        try:
            tables = sorted({t for t, *_ in paper.table_rows(tex)})
        except ERRORS as exc:
            issues.append(f"{name} · {exc}")
            continue
        for source, data in sources.items():
            try:
                entries = paper.compare(tex, data)
            except ERRORS as exc:
                issues.append(f"{name} × {source} · {exc}")
                continue
            for t in {c["table"] for c in entries if c["result"]}:
                candidates.setdefault(t, []).append(source)
        selected = {}
        for t in tables:
            options = candidates.get(t, [])
            if len(options) != 1:
                issues.append(f"{name} #{t} · " + (" / ".join(options) or "∅"))
            else:
                selected[t] = options[0]
        cells = []
        for source in sorted(set(selected.values())):
            cells.extend(
                dict(c, csv=source)
                for c in paper.compare(tex, sources[source])
                if selected.get(c["table"]) == source
            )
        if not issues and all(c["status"] != "UNRESOLVED" for c in cells):
            fixed = revise(tex, cells, sources)
            if fixed:
                copies[name] = fixed
        rows.extend(dict(c, paper=name) for c in cells)
        if len(rows) > 10000:
            raise ValueError("Narrow scope to 10000 cells")
    incomplete = bool(issues) or not rows or any(c["status"] == "UNRESOLVED" for c in rows)
    if incomplete:
        copies.clear()
        for c in rows:
            c.pop("replacement", None)
    return {
        "cells": rows,
        "issues": issues,
        "code": 2 if incomplete else int(any(c["status"] != "MATCH" for c in rows)),
        "sha256": {
            n: hashlib.sha256(files[n].encode()).hexdigest() for n in sorted([*sources, *papers])
        },
    }, copies


def render(report, fmt, zh=False):
    if fmt == "json":
        return json.dumps(report, ensure_ascii=False, indent=2)
    rows = report["cells"]
    label = (["一致", "需要复核", "核对不完整"] if zh else ["Matched", "Review", "Incomplete"])[
        report["code"]
    ]
    title = f"RerunLint · {label} · {sum(c['status'] == 'MATCH' for c in rows)}/{len(rows)}"
    head = (
        ["论文", "实验", "指标", "原文", "结果", "状态", "修正"]
        if zh
        else ["Paper", "Experiment", "Metric", "Printed", "Result", "Status", "Copy"]
    )
    data = [
        [
            f"{c['paper']}:{c['line']}",
            f"{c['csv']}:{c['csv_line']}",
            c["row"] + " / " + c["metric"],
            c["printed"],
            c["result"],
            c["status"],
            c.get("replacement", ""),
        ]
        for c in rows
    ]
    if fmt == "markdown":

        def safe(v):
            return re.sub(r"([^\w .:/-])", lambda m: "&#" + str(ord(m[1])) + ";", v)

        return "\n".join(
            [
                "## " + title,
                *("- " + safe(i) for i in report["issues"]),
                "|".join(head),
                "|".join(["---"] * len(head)),
                *("|".join(map(safe, r)) for r in data),
            ]
        )
    esc = html.escape
    return (
        '<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width">'
        "<title>RerunLint</title><style>body{font:16px system-ui;color:#212449;margin:5%}"
        "td,th{padding:12px;text-align:left}tr{background:#eefaf6}.flag{background:#fff1e1}"
        "meter{width:100%;height:24px}div{overflow:auto}</style>"
        f'<h2>{title}</h2><meter max="{max(len(rows), 1)}" value="{sum(c["status"] == "MATCH" for c in rows)}"></meter>'
        + "".join("<p>" + esc(i) + "</p>" for i in report["issues"])
        + "<div><table><tr>"
        + "".join("<th>" + h + "</th>" for h in head)
        + "</tr>"
        + "".join(
            '<tr class="'
            + ("flag" if r[5] != "MATCH" else "")
            + '">'
            + "".join("<td>" + esc(v) + "</td>" for v in r)
            + "</tr>"
            for r in data
        )
        + "</table></div><details><summary>SHA-256</summary><pre>"
        + esc(json.dumps(report["sha256"], indent=2))
        + "</pre></details>"
    )


def configure(parser):
    parser.add_argument("root", nargs="?", default=".", type=Path)
    parser.add_argument("--results", help="CSV path relative to root")
    parser.add_argument("--paper", help="TeX path relative to root")
    parser.add_argument("--format", choices=["markdown", "json", "html"], default="markdown")
    parser.add_argument("--lang", choices=["zh", "en"], default="en")
    parser.add_argument("--sync-dir", type=Path, help="new directory for rechecked copies")


def check(args):
    try:
        report, copies = analyze(inputs(args.root), args.results, args.paper)
        print(render(report, args.format, args.lang == "zh"))
        if copies and args.sync_dir:
            args.sync_dir.mkdir()
            for name, text in copies.items():
                dest = args.sync_dir / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                with dest.open("xb") as stream:
                    stream.write(text.encode())
        return report["code"]
    except (
        ValueError,
        csv.Error,
        ArithmeticError,
        OSError,
        zipfile.BadZipFile,
        RuntimeError,
    ) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    configure(parser)
    sys.exit(check(parser.parse_args()))
