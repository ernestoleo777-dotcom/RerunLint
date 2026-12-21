# RerunLint playground

[Open the live checker](https://ernestoleo777-dotcom.github.io/RerunLint/) · The example runs automatically. Your files stay in the browser.

[中文网页](https://ernestoleo777-dotcom.github.io/RerunLint/?lang=zh) · [English](https://ernestoleo777-dotcom.github.io/RerunLint/?lang=en)

Switch languages from the header without resetting your edits or results.
The URL language takes precedence over a saved preference and browser locale.
Only the language preference is saved. CSV keys, source values and JSON
status codes stay unchanged.

![Example check showing a stale accuracy value on TeX line 6](preview.png)

From this folder with a Git checkout, Node.js 20+ and Python 3.10+ installed, run

~~~sh
npm ci --ignore-scripts
node build.mjs
python3 -m http.server 8391 --bind 127.0.0.1 --directory _site
~~~

Open [the single-table editor](http://127.0.0.1:8391/checker.html). Change 83.0 on line 6 to
81.0 and run the check again. Select a result to select the TeX row or
use its CSV line button to inspect the reference. JSON includes all
cells even when the issues filter is on. The three starter examples use synthetic data.
[Open the PULLM example](https://ernestoleo777-dotcom.github.io/RerunLint/#pullm)
to recompute an adapted cell. Follow a seed link for the original CSV line.
Switching to the published summary changes only the reference. Any edited
seeds are hypothetical. Reset restores the published records. The #pullm
link shares the example only, never the current editor contents.

The build includes a skill ZIP, its SHA-256 digest, and a PR workflow pinned
to the Git checkout. Use a clean checkout of an available upstream commit
when distributing the workflow. A fork or local commit may not resolve in
the upstream repository.

The site serves its own Python runtime and a copy of the CLI checker.
The first load needs roughly 15 MiB before compression. A Web Worker
runs the comparison with a 15-second limit. The app sends no input to
a server. For sensitive files use a trusted local checkout and browser
profile. The web UI supports UTF-8 files up to 2 MB each. Use the CLI for
explicit ranking flags or automation.

With Chrome and Python Playwright installed, run
~~~sh
python3 smoke.py
~~~
This checks browser/CLI parity, source navigation, edit and error states,
mobile width and network activity after startup.

## Evidence explorer

[English](https://ernestoleo777-dotcom.github.io/RerunLint/?lang=en#evidence) · [中文](https://ernestoleo777-dotcom.github.io/RerunLint/?lang=zh#evidence)

The explorer reads a compact, static index of public comparisons. Node
expands it during the build. Filter locally and open an upstream link only
when you want to inspect the record. The table editor never contributes to
the index. See [replay and offline reverse lookup](../docs/validation.md).

After reviewing a change to the pinned corpus, generate a **candidate** from
the repository root in a fresh directory for the downloaded inputs. Review
the decompressed difference before replacing the bundled snapshot. Keep
the old outcome fingerprints until each change has been explained.

```sh
python3 - <<'PY'
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from tools import paired_papers as p
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    p.fetch(root)
    import contextlib, io
    stream = io.StringIO()
    with contextlib.redirect_stdout(stream):
        p.replay(root, True)
    reports = json.loads(stream.getvalue())
    p.verify_locations(root, reports)
    p.verify_precision(reports["pullm/runs"]["cells"])
    text = json.dumps(p.evidence_index(reports), ensure_ascii=False, separators=(",", ":"))
    with Path("candidate.json.gz").open("xb") as f:
        f.write(gzip.compress((text + "\n").encode(), mtime=0))
PY
```

CI compares the decoded snapshot to the full verified replay. Editing
only the generated file will fail that check.
