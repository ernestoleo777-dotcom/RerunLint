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

START = re.compile(
    r"\\begin\{(tabular\*|tabularx|tabular|longtable)\}\s*(?:\[[tbc]?\]\s*)?"
    r"(\{(?:\d{0,4}\.?\d{1,4})?\\(?:textwidth|linewidth|columnwidth)\}\s*)?\{((?:[^{}]|\{[^{}]*\})*)\}"
)
NUMBER = re.compile(r"([+-]?(?:\d{1,16}(?:\.\d{1,25})?|\.\d{1,25})(?:[Ee][+-]?\d{1,2})?)(?:\\?%)?")
RULE = re.compile(
    r"\\(?:toprule|midrule|bottomrule|hline|addlinespace)\b(?:\[[\d.]+(?:pt|em)\])?"
    r"|\\(?:cmidrule|cline)(?:\([lr]+\))?\{\d+-\d+\}|\\noalign\{\}"
)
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
    cell = cell.strip().replace(r"\ensuremath{-}", "-")
    cell = re.sub(r"^\\(?:cellcolor|rowcolor)(?:\[HTML\])?\{[\w!.-]+\}\s*", "", cell)
    stacked = re.fullmatch(r"\\(?:makecell|shortstack)(?:\[[lcr]\])?\{(.*)\}", cell, re.S)
    if stacked:
        cell = " ".join(stacked[1].split(r"\\"))
    for _ in range(6):
        if len(cell) > 1 and cell.startswith("$") and cell.endswith("$"):
            cell = cell[1:-1].strip()
        elif re.fullmatch(r"\{[^{}]*\}", cell):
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
    """Split at top-level delimiters, retaining line offsets and stacked labels."""
    body = re.sub(r"\\tabularnewline\b", lambda m: "\\\\" + " " * (len(m[0])-2), body)
    body = RULE.sub(lambda m: " " * len(m[0]), body)
    fields = []
    start = row_start = depth = 0
    for token in re.finditer(r"\\\\(?:\[[^\]\n]{1,32}\])?|\\[&{}]|[&{}]|\Z", body):
        symbol = token[0]
        if symbol == "{":
            depth += 1
        elif symbol == "}":
            depth -= 1
        if depth < 0 or depth > 32:
            raise ValueError("Invalid brace nesting")
        if depth or (symbol and symbol != "&" and not symbol.startswith(r"\\")):
            continue
        cell = body[start:token.start()].strip()
        if len(cell) > 512 or len(fields) >= 256:
            raise ValueError("Oversize cell or row")
        fields.append(cell)
        start = token.end()
        if symbol != "&":
            part = body[row_start:token.start()]
            if part.strip():
                yield offset + row_start + len(part) - len(part.lstrip()), fields
            row_start = start
            fields = []
    if depth:
        raise ValueError("Unclosed cell group")


SPAN = re.compile(r"\\(multicolumn|multirow)(?:\[[tcb]\])?\s*\{(\d{1,3})\}\s*(?:\[\d+\])?\{[^{}]*\}\s*(?:\[-?[\d.]+(?:pt|em|ex|cm)\])?\s*\{(.*)\}", re.S)


def span(cell):
    """Return a horizontal span, vertical span and literal label."""
    cell = re.sub(r"^\\(?:rowcolor|cellcolor)(?:\[HTML\])?\{[\w!.-]+\}\s*", "", cell)
    match = SPAN.fullmatch(cell)
    if not match:
        if cell.startswith((r"\multirow", r"\multicolumn")):
            raise ValueError("Unsupported span")
        return 1, 1, plain(cell)
    count = int(match[2])
    if match[1] == "multicolumn" and match[3].startswith(r"\multirow"):
        inner = SPAN.fullmatch(match[3])
        if inner and inner[1] == "multirow":
            if 1 <= count <= 256 and 1 <= int(inner[2]) <= 256 and r"\multi" not in inner[3]:
                return count, int(inner[2]), plain(inner[3])
    if not 1 <= count <= 256 or r"\multi" in match[3]:
        raise ValueError("Unsupported span size or nesting")
    if match[1] == "multirow":
        return 1, count, plain(match[3])
    return count, 1, plain(match[3])


def header(iterator, width):
    # Spanning rows consume explicit empty placeholders in the next header.
    labels = [[] for _ in range(width)]
    occupied = [0] * width
    first_group = False
    depth = 1
    level = 0
    while level < depth:
        _, fields = next(iterator, (None, []))
        col = 0
        for field in fields:
            across, down, label = span(field)
            if col + across > width:
                raise ValueError("Invalid header span")
            if col == 0 and across > 1:
                first_group = True
            if occupied[col] > level:
                if label.strip("~") or down != 1 or any(
                    occupied[j] <= level for j in range(col, col + across)
                ):
                    raise ValueError("Overlapping row span")
                col += across
                continue
            if level and col and measurement(label):
                # A numeric second header is valid only under a group.
                if not labels[col]:
                    raise ValueError("Ambiguous numeric header")
            if down > 1:
                depth = max(depth, level + down)
            if across > 1:
                depth = max(depth, level + 2)
            if depth > 4:
                raise ValueError("Header exceeds four levels")
            for i in range(col, col + across):
                if i != col and occupied[i] > level:
                    raise ValueError("Overlapping column span")
                if down > 1:
                    occupied[i] = level + down
                if label.strip("~"):
                    labels[i].append(label)
            col += across
        if col != width:
            raise ValueError("Invalid header width")
        if level and first_group and plain(fields[0]).strip("~") and any(
            measurement(plain(f)) for f in fields[1:]
        ):
            raise ValueError("Possible body row in grouped header")
        if level and not first_group and plain(fields[0]).strip("~") and labels[0][:-1]:
            raise ValueError("Ambiguous first column")
        level += 1
    metrics = {}
    for parts in labels[1:]:
        label = "/".join(parts)
        arrow = re.search(r"\s*\$?(\\uparrow|\\downarrow|↑|↓)\$?$", label)
        name = key(plain(label[:arrow.start()] if arrow else label))
        if not name or name in metrics:
            raise ValueError("Missing or duplicate metric")
        metrics[name] = None if not arrow else ("max" if arrow[1] in (r"\uparrow", "↑") else "min")
    return metrics


def layout(spec):
    """Count a bounded subset of alignment tokens, without expanding macros."""
    spec = re.sub(r"[@!]\{[^{}]*\}|[|\s]", "", spec)
    spec = re.sub(r"[pmb]\{(?:\d+(?:\.\d+)?|\.\d+)(?:cm|mm|pt|in|\\linewidth|\\textwidth)\}", "l", spec)
    width = 0
    while width < 256 and spec:
        token = re.match(r"[lcrXS]+|\*\{(\d{1,3})\}\{([lcrXS]+)\}", spec)
        if not token or token[1] and int(token[1]) == 0:
            raise ValueError("Unsupported column specification")
        width += int(token[1]) * len(token[2]) if token[1] else len(token[0])
        spec = spec[token.end():]
    if spec or not 2 <= width <= 256:
        raise ValueError("Invalid column count")
    return width


def body_rows(iterator, width, metrics):
    """Resolve section keys and explicit vertical spans, never fill missing scores."""
    remaining = [0] * width
    groups = [""] * width
    section = ""
    pending = False
    for pos, cells in iterator:
        if len(cells) == 1 and cells[0].startswith(r"\multicolumn"):
            across, down, title = span(cells[0])
            if (across != width or down != 1 or not title or measurement(title)
                    or any(remaining) or pending):
                raise ValueError("Invalid section heading")
            section, pending = title + "/", True
            continue
        if len(cells) != width:
            raise ValueError("Invalid body width")
        pending = False
        prefix = 0
        for j, field in enumerate(cells):
            if field.startswith(r"\multicolumn"):
                wrapper = SPAN.fullmatch(field)
                if not wrapper or wrapper[2] != "1":
                    raise ValueError("Merged body cells are ambiguous")
                field = cells[j] = wrapper[3].strip()
            if remaining[j]:
                if plain(field).strip("~"):
                    raise ValueError("Overlapping row group")
            elif field.startswith(r"\multirow"):
                _, remaining[j], groups[j] = span(field)
                if not groups[j]:
                    raise ValueError("Empty row group")
            else:
                continue
            if j == prefix and j < width - 2:
                cells[j] = groups[j]
                prefix += 1
            elif j == 0:
                raise ValueError("Missing row key")
            else:
                # One printed value for several rows cannot be attributed to a single run.
                cells[j] = field if field.startswith(r"\multirow") else ""
            remaining[j] -= 1
        if prefix or section:
            if not plain(cells[prefix]) or cells[prefix].startswith(r"\multirow"):
                raise ValueError("Missing row key")
            name = section + "/".join(plain(x) for x in cells[:prefix + 1])
            cells = [name, *cells[prefix + 1:]]
        yield pos, cells, dict(list(metrics.items())[prefix:]) if prefix else metrics, section
    if any(remaining) or pending:
        raise ValueError("Incomplete row group or section")


def stacked_tables(tex):
    """Convert only inner one-column tabular blocks to stacked cells."""
    tokens = re.finditer(r"\\(begin|end)\{(tabular\*?|tabularx|longtable)\}", tex)
    stack = []
    pieces = []
    last = 0
    for token in tokens:
        if token[1] == "begin":
            if len(stack) > 1:
                raise ValueError("Deeply nested table")
            stack.append(token)
            continue
        if not stack or stack[-1][2] != token[2]:
            raise ValueError("Unbalanced table")
        opening = stack.pop()
        if stack:
            start = START.match(tex, opening.start())
            if (not start or start[1] != "tabular" or start[2]
                    or not re.fullmatch(r"[lcr]", re.sub(r"@\{\}|[|\s]", "", start[3]))):
                raise ValueError("Expected a single stacked column")
            content = tex[start.end():token.start()]
            if re.search(r"(?<!\\)&|\\multi(?:row|column)", content):
                raise ValueError("Ambiguous stacked cell")
            pieces.extend((tex[last:opening.start()], r"\makecell{",
                           "\n" * start[0].count("\n"), content, "}"))
            last = token.end()
    if stack:
        raise ValueError("Unclosed table")
    return "".join([*pieces, tex[last:]])


def table_rows(tex):
    tex = re.sub(r"(?<!\\)%[^\n]*", lambda m: " " * len(m[0]), tex)
    tex = tex.replace(r"@{\extracolsep{\fill}}", "@{}")
    tex = stacked_tables(tex)
    tables = list(START.finditer(tex))
    if (not tables or len(tables) != len(re.findall(r"\\begin\{(?:tabular\*?|tabularx|longtable)\}", tex))
            or len(tables) != len(re.findall(r"\\end\{(?:tabular\*?|tabularx|longtable)\}", tex))
            or re.search(r"\\(?:begin\{(?:verbatim)\}|verb\b)", tex)):
        raise ValueError("Expected literal tabular or longtable blocks")
    previous = 0
    line = 1
    for number, table in enumerate(tables, 1):
        end = tex.find(r"\end{" + table[1] + "}", table.end())
        if end < 0 or table.start() < previous or r"\begin{tabular" in tex[table.end():end]:
            raise ValueError("Unbalanced or nested tables")
        if (table[1] in ("tabular*", "tabularx")) != bool(table[2]):
            raise ValueError("Unexpected width argument")
        width = layout(table[3])
        body = tex[table.end():end]
        if table[1] == "longtable" and r"\endfirsthead" in body:
            first, rest = body.split(r"\endfirsthead", 1)
            _, marker, data = rest.partition(r"\endlastfoot")
            if (not marker or r"\endhead" not in rest or
                    "&" in rest.split(r"\endhead", 1)[1].split(r"\endlastfoot", 1)[0]):
                raise ValueError("Unsupported repeated header")
            first = re.sub(r"^\s*\\caption\{[^{}]*\}(?:\\label\{[^{}]*\})?\s*(?:\\\\|\\tabularnewline)",
                           lambda m: " " * len(m[0]), first)
            repeated = rest.split(r"\endhead", 1)[0]
            if list(c for _, c in rows(first, 0)) != list(c for _, c in rows(repeated, 0)):
                raise ValueError("Repeated header differs")
            body = first + " " * (len(body) - len(first) - len(data)) + data
        iterator = rows(body, table.end())
        metrics = header(iterator, width)
        seen = set()
        for pos, cells, metrics, section in body_rows(iterator, width, metrics):
            line += tex.count("\n", previous, pos)
            previous = pos
            name = key(plain(cells[0]))
            if not name or name in seen:
                raise ValueError(f"Unsupported or duplicate row at line {line}")
            seen.add(name)
            yield number, line, cells, metrics, section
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
    for number, line, cells, metrics, section in table_rows(tex):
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
                                         rounding=ROUND_HALF_UP, context=Context(prec=160)) == s
                              for a, s in zip(actual, shown))
                status = "MATCH" if matches else "MISMATCH"
            entry = dict(table=number, line=line, row=cells[0], metric=metric,
                         printed=printed, csv_line=source, result=raw, status=status)
            entries.append(entry)
            if len(entries) > 10000:
                raise ValueError("Too many table cells")
            if direction:
                groups.setdefault(((number, section), metric, direction), []).append((entry, actual))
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


def check(args, *, report=None):
    try:
        entries = compare(read_file(args.tex), read_file(args.csv), args.percent, getattr(args, "best", ()))
    except (OSError, ValueError, csv.Error) as exc:
        print("Input error " + ascii(str(exc)), file=sys.stderr)
        return 2
    if report is not None:
        report(entries)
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
