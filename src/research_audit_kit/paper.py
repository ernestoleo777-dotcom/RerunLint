# SPDX-License-Identifier: Apache-2.0
"""Read a small, literal subset of tabular without invoking a TeX engine."""
import argparse
import csv
import io
import json
import re
import stat
import sys
from decimal import Context, Decimal, ROUND_HALF_UP
from pathlib import Path

START = re.compile(r"\\begin\{(tabular|longtable)\}\s*\{((?:[^{}]|\{[^{}]*\})*)\}")
NUMBER = re.compile(r"([+-]?(?:\d{1,16}(?:\.\d{1,25})?|\.\d{1,25}))(?:\\?%)?")
RULE = re.compile(r"\\(?:toprule|midrule|bottomrule|hline)\b|\\cmidrule(?:\([lr]+\))?\{\d+-\d+\}")
STYLE = re.compile(r"\\(?:textbf|mathbf|textit|underline|emph)\{(.*)\}")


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


def plain(cell):
    """Remove only whole-cell display wrappers."""
    cell = cell.strip()
    for _ in range(6):
        if len(cell) > 1 and cell.startswith("$") and cell.endswith("$"):
            cell = cell[1:-1].strip()
        elif (style := STYLE.fullmatch(cell)):
            cell = style[1].strip()
        else:
            break
    return cell


def measurement(text, scale=False):
    parts = re.split(r"±|\\pm(?![a-zA-Z])|\+/-", plain(text.replace(r"$\pm$", "±")))
    if len(parts) > 2:
        return None
    values = []
    for part in parts:
        atom = plain(part)
        if re.fullmatch(r"[+-]?\d{1,3}(,\d{3})+(\.\d+)?", atom):
            atom = atom.replace(",", "")
        match = NUMBER.fullmatch(atom)
        if not match:
            return None
        value = Decimal(match[1])
        if scale and not atom.endswith("%"):
            value = Context(prec=48).multiply(value, Decimal(100))
        if abs(value) >= 10**16:
            return None
        values.append(value)
    if len(values) == 2 and values[1] < 0:
        return None
    return values


def rows(body, offset):
    start = 0
    for match in re.finditer(r"\\\\(?:\[[^\]\n]{1,32}\])?|\Z", body):
        part = RULE.sub(lambda m: " " * len(m[0]), body[start:match.start()])
        if part.strip():
            fields = [c.strip() for c in re.split(r"(?<!\\)&", part)]
            if any(len(c) > 512 for c in fields):
                raise ValueError("Cell too long")
            yield offset + start + len(part) - len(part.lstrip()), fields
        start = match.end()


def header(iterator, width):
    _, first = next(iterator, (0, []))
    if any(r"\multicolumn" in c for c in first):
        groups = []
        for cell in first:
            span = re.fullmatch(r"\\multicolumn\{(\d{1,3})\}\{[|lcr ]+\}\{([^{}]*)\}", cell)
            if span:
                if not 1 <= int(span[1]) <= width:
                    raise ValueError("Invalid header span")
                groups.extend([plain(span[2])] * int(span[1]))
            else:
                groups.append(cell)
            if len(groups) > width:
                raise ValueError("Invalid header width")
        _, second = next(iterator, (0, []))
        if len(groups) != width or len(second) != width:
            raise ValueError("Expected a second header row")
        first = [a + "/" + plain(b) if a and b else a or plain(b)
                 for a, b in zip(groups, second)]
    if len(first) != width:
        raise ValueError("Invalid column count")
    metrics = {}
    for field in first[1:]:
        label = plain(field)
        arrow = re.search(r"\s*\$?(\\uparrow|\\downarrow|↑|↓)\$?$", label)
        name = key(plain(label[:arrow.start()] if arrow else label))
        if not name or name in metrics:
            raise ValueError("Missing or duplicate metric")
        metrics[name] = None if not arrow else ("max" if arrow[1] in (r"\uparrow", "↑") else "min")
    return metrics


def table_rows(tex):
    tex = re.sub(r"(?<!\\)%[^\n]*", lambda m: " " * len(m[0]), tex)
    tables = list(START.finditer(tex))
    if (not tables or len(tables) != len(re.findall(r"\\begin\{(?:tabular|longtable)\}", tex))
            or len(tables) != len(re.findall(r"\\end\{(?:tabular|longtable)\}", tex))
            or re.search(r"\\(?:begin\{(?:tabular\*|tabularx|verbatim)\}|verb\b)", tex)):
        raise ValueError("Expected literal tabular or longtable blocks")
    previous = 0
    line = 1
    for number, table in enumerate(tables, 1):
        end = tex.find(r"\end{" + table[1] + "}", table.end())
        if end < 0 or table.start() < previous:
            raise ValueError("Unbalanced or nested tables")
        columns = re.sub(r"@\{\}|[| ]", "", table[2])
        columns = re.sub(r"p\{[0-9.]+(?:cm|mm|pt|in)\}", "l", columns)
        if not re.fullmatch("[lcr]{2,256}", columns):
            raise ValueError("Unsupported column specification")
        body = tex[table.end():end]
        if table[1] == "longtable" and r"\endfirsthead" in body:
            first, rest = body.split(r"\endfirsthead", 1)
            _, marker, data = rest.partition(r"\endlastfoot")
            if (not marker or r"\endhead" not in rest or
                    "&" in rest.split(r"\endhead", 1)[1].split(r"\endlastfoot", 1)[0]):
                raise ValueError("Unsupported repeated header")
            first = re.sub(r"^\s*\\caption\{[^{}]*\}(?:\\label\{[^{}]*\})?\s*\\\\",
                           lambda m: " " * len(m[0]), first)
            repeated = rest.split(r"\endhead", 1)[0]
            if list(c for _, c in rows(first, 0)) != list(c for _, c in rows(repeated, 0)):
                raise ValueError("Repeated header differs")
            body = first + " " * (len(body) - len(first) - len(data)) + data
        iterator = rows(body, table.end())
        metrics = header(iterator, len(columns))
        seen = set()
        for pos, cells in iterator:
            line += tex.count("\n", previous, pos)
            previous = pos
            name = key(plain(cells[0]))
            if len(cells) != len(columns) or not name or name in seen:
                raise ValueError(f"Unsupported or duplicate row at line {line}")
            seen.add(name)
            yield number, line, cells, metrics
        if not seen:
            raise ValueError(f"Empty table {number}")
        line += tex.count("\n", previous, end)
        previous = end


def compare(tex, data, percent=False, directions=()):
    records = index_csv(data)
    requested = {}
    for item in directions:
        metric, _, direction = item.rpartition("=")
        if not key(metric) or key(metric) in requested or direction not in ("min", "max"):
            raise ValueError("Use --best Metric=max or --best Metric=min once per metric")
        requested[key(metric)] = direction
    entries = []
    groups = {}
    for number, line, cells, metrics in table_rows(tex):
        source, values = records.get(key(plain(cells[0])), (None, {}))
        for (metric, arrow), printed in zip(metrics.items(), cells[1:]):
            direction = requested.get(metric, arrow)
            if arrow and direction != arrow:
                raise ValueError("Ranking direction conflicts with header")
            raw = values.get(metric, "").strip()
            if metric in values and metric + "_mean" in values and metric + "_std" in values:
                raise ValueError("Ambiguous direct and split metric columns")
            if metric not in values and metric + "_mean" in values and metric + "_std" in values:
                raw = values[metric + "_mean"] + " ± " + values[metric + "_std"]
            shown, actual = measurement(printed), measurement(raw, percent)
            status = "UNRESOLVED"
            if shown and actual and len(shown) == len(actual):
                matches = all(a.quantize(Decimal(1).scaleb(s.as_tuple().exponent),
                                         rounding=ROUND_HALF_UP, context=Context(prec=48)) == s
                              for a, s in zip(actual, shown))
                status = "MATCH" if matches else "MISMATCH"
            entry = dict(table=number, line=line, row=cells[0], metric=metric,
                         printed=printed, csv_line=source, result=raw, status=status)
            entries.append(entry)
            if len(entries) > 10000:
                raise ValueError("Too many table cells")
            if direction:
                groups.setdefault((number, metric, direction), []).append((entry, actual))
    if requested.keys() - {m for _, m, _ in groups}:
        raise ValueError("Requested ranking metric not present")
    for (_, _, direction), group in groups.items():
        complete = all(e["status"] != "UNRESOLVED" for e, _ in group)
        if complete:
            optimum = (max if direction == "max" else min)(v[0] for _, v in group)
        for e, values in group:
            winner = values[0] == optimum if complete else None
            e.update(best=winner, direction=direction)
            if (winner is False and e["status"] == "MATCH"
                    and re.search(r"\\(?:textbf|mathbf)\{", e["printed"])):
                e["status"] = "WRONG_BOLD"
    return entries


def configure(parser):
    parser.add_argument("tex", help="relative LaTeX source path")
    parser.add_argument("csv", help="relative results CSV path")
    parser.add_argument("--percent", action="store_true", help="scale CSV fractions by 100")
    parser.add_argument("--best", action="append", default=[], metavar="METRIC=min|max",
                        help="rank CSV means and flag incorrectly bolded values")
    parser.add_argument("--format", choices=["text", "json", "github"], default="text")


def escape(text):
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def check(args):
    try:
        entries = compare(read_file(args.tex), read_file(args.csv), args.percent, getattr(args, "best", ()))
    except (OSError, ValueError, csv.Error) as exc:
        print("Input error " + ascii(str(exc)), file=sys.stderr)
        return 2
    issues = [e for e in entries if e["status"] != "MATCH"]
    if args.format == "json":
        print(json.dumps(dict(tex=args.tex, csv=args.csv, cells=entries)))
    else:
        print(f"{len(entries)} cells checked, {len(issues)} to review")
        winners = [e for e in entries if e.get("best")]
        for e in winners[:25]:
            label = " ".join(f"{e['metric']} ({e['direction']}) {e['row']}".split())
            print(f"Best in table {e['table']}: {label[:250]}")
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
