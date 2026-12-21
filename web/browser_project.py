# SPDX-License-Identifier: Apache-2.0
"""Build the scanner demo and handle local browser input with identical code."""

import base64
import io
import json
import sys
import zipfile
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, "../src/research_audit_kit")
import project


def members(items):
    for name, encoded in items:
        raw = base64.b64decode(encoded)
        if name.lower().endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                for entry in archive.infolist():
                    if not entry.is_dir():
                        yield (
                            entry.filename,
                            entry.file_size,
                            lambda entry=entry, archive=archive: archive.read(entry),
                        )
        else:
            yield name, len(raw), lambda raw=raw: raw


def run(payload):
    params = json.loads(payload)
    files = project.collect(members(params["items"]))
    files.update(params["preview"])
    report, copies = project.analyze(files, params["results"])
    return json.dumps(
        {
            "report": report,
            "copies": copies,
            "sources": sorted(n for n in files if n.lower().endswith(".csv")),
            "en": project.render(report, "html"),
            "zh": project.render(report, "html", True),
            "markdown": project.render(report, "markdown"),
            "cn": project.render(report, "markdown", True),
        }
    )


if __name__ == "__main__":
    items = [
        [p.name, base64.b64encode(p.read_bytes()).decode()]
        for p in sorted(Path("../examples/scan").glob("*"))
        if p.suffix in (".tex", ".csv")
    ]
    demo = run(json.dumps({"items": items, "results": "", "preview": {}}))
    Path("_site/project-data.js").write_text(
        f"const sample={json.dumps(items)}, demoReport={demo};\n"
    )
