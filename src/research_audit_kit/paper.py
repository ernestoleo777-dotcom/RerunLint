# SPDX-License-Identifier: Apache-2.0
"""Read a small, literal subset of tabular without invoking a TeX engine."""
import argparse
import csv
import io
import json
import re
import stat
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

START = re.compile(r"\\begin\{tabular\}\s*\{[lcr| ]+\}")
END = r"\end{tabular}"
NUMBER = re.compile(r"([+-]?\d{1,16}(?:\.\d{1,10})?)(?:\\?%)?")
RULE = re.compile(r"\\(?:toprule|midrule|bottomrule|hline)\b")
STYLE = re.compile(r"\\(?:textbf|textit|underline|emph)\{([^{}]*)\}")


def read_file(name):
    path = Path(name)
    if path.is_absolute() or ".." in path.parts or any(
        p.is_symlink() for p in (path, *path.parents)
    ):
        raise ValueError("Use relative paths without symlinks or parent traversal")
    info = path.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > 2_000_000:
        raise ValueError("Expected a regular file up to 2 MB")
    return path.read_text(encoding="utf-8-sig")


def key(value):
    return " ".join(value.replace(r"\_", "_").split()).casefold()


def index_csv(text):
    reader = csv.reader(io.StringIO(text), strict=True)
    header = [key(h) for h in next(reader, [])]
    if any(len(field) > 512 for field in header):
        raise ValueError("CSV headers must fit within 512 characters")
    if not 2 <= len(header) <= 256 or not all(header) or len(set(header)) != len(header):
        raise ValueError("Expected a unique CSV header and at least one metric")
    records = {}
    for row in reader:
        if not row:
            continue
        name = key(row[0])
        if any(len(field) > 512 for field in row):
            raise ValueError("CSV fields must fit within 512 characters")
        if len(row) != len(header) or not name or name in records:
            raise ValueError(f"Ambiguous or malformed CSV row at line {reader.line_num}")
        records[name] = (reader.line_num, dict(zip(header[1:], row[1:])))
    return records


def rows(body, offset):
    start = 0
    for match in re.finditer(r"\\\\|\Z", body):
        part = RULE.sub(lambda m: " " * len(m[0]), body[start:match.start()])
        if part.strip():
            yield offset + start + len(part) - len(part.lstrip()), [
                STYLE.sub(r"\1", cell.strip()).strip() for cell in part.split("&")
            ]
        start = match.end()


def compare(tex, data, percent=False):
    records = index_csv(data)
    # Keep source locations intact when ignoring ordinary LaTeX comments.
    tex = re.sub(r"(?<!\\)%[^\n]*", lambda m: " " * len(m[0]), tex)
    tables = list(START.finditer(tex))
    if (not tables or len(tables) != tex.count(r"\begin{tabular}")
            or len(tables) != tex.count(END)
            or re.search(r"\\(?:begin\{(?:tabular\*|tabularx|longtable|verbatim)\}|verb\b)", tex)):
        raise ValueError("Expected literal tabular tables with l/c/r columns")
    entries = []
    previous = 0
    line = 1
    for number, table in enumerate(tables, 1):
        end = tex.find(END, table.end())
        if end < 0 or table.start() < previous:
            raise ValueError("Unbalanced or nested tables")
        body = tex[table.end():end]
        iterator = rows(body, table.end())
        _, header = next(iterator, (0, []))
        metrics = [key(h) for h in header[1:]]
        columns = sum(c in "lcr" for c in table.group().split("{")[-1])
        if columns > 256 or columns != len(header) or any(len(h) > 512 for h in header):
            raise ValueError(f"Invalid column count or header in table {number}")
        if not metrics or len(set(metrics)) != len(metrics) or not all(metrics):
            raise ValueError(f"Ambiguous header in table {number}")
        seen = set()
        for pos, cells in iterator:
            line += tex.count("\n", previous, pos)
            previous = pos
            name = key(cells[0])
            if any(len(cell) > 512 for cell in cells):
                raise ValueError(f"Cell too long at line {line}")
            if len(cells) != len(header) or not name or name in seen:
                raise ValueError(f"Unsupported or duplicate row at line {line}")
            seen.add(name)
            source, values = records.get(name, (None, {}))
            for metric, printed in zip(metrics, cells[1:]):
                raw = values.get(metric, "").strip()
                value = NUMBER.fullmatch(printed)
                actual = NUMBER.fullmatch(raw)
                status = "UNRESOLVED"
                if value and actual:
                    shown = Decimal(value[1])
                    expected = Decimal(actual[1])
                    if percent and not raw.endswith("%"):
                        expected *= 100
                    if abs(expected) < 10**16:
                        rounded = expected.quantize(Decimal(1).scaleb(shown.as_tuple().exponent),
                                                    rounding=ROUND_HALF_UP)
                        status = "MATCH" if shown == rounded else "MISMATCH"
                entries.append(dict(table=number, line=line, row=cells[0], metric=metric,
                                    printed=printed, csv_line=source, result=raw, status=status))
                if len(entries) > 10000:
                    raise ValueError("Too many table cells")
        if not seen:
            raise ValueError(f"Empty table {number}")
        line += tex.count("\n", previous, end)
        previous = end
    return entries


def configure(parser):
    parser.add_argument("tex", help="relative LaTeX source path")
    parser.add_argument("csv", help="relative results CSV path")
    parser.add_argument("--percent", action="store_true", help="scale CSV fractions by 100")
    parser.add_argument("--format", choices=["text", "json", "github"], default="text")


def escape(text):
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def check(args):
    try:
        entries = compare(read_file(args.tex), read_file(args.csv), args.percent)
    except (OSError, ValueError, csv.Error) as exc:
        print("Input error " + ascii(str(exc)), file=sys.stderr)
        return 2
    issues = [e for e in entries if e["status"] != "MATCH"]
    if args.format == "json":
        print(json.dumps(dict(tex=args.tex, csv=args.csv, cells=entries)))
    else:
        print(f"{len(entries)} cells checked, {len(issues)} to review")
        for e in issues[:50]:
            msg = (f"{e['status']} table {e['table']} {e['row']} / {e['metric']} "
                   f"prints {e['printed']}, {args.csv}:{e['csv_line'] or '?'} "
                   f"has {e['result'] or '?'}")
            msg = " ".join(msg.split())[:500]
            if args.format == "github":
                path = escape(args.tex).replace(":", "%3A").replace(",", "%2C")
                print(f"::error file={path},line={e['line']}::{escape(msg)}")
            else:
                print(f"{args.tex}:{e['line']}  {msg}")
        if len(issues) > 50:
            print("Showing first 50 findings. Use --format json for all cells.")
    return 2 if any(e["status"] == "UNRESOLVED" for e in issues) else int(bool(issues))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    configure(parser)
    sys.exit(check(parser.parse_args()))
