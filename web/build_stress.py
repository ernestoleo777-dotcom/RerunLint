# SPDX-License-Identifier: Apache-2.0
import json
import sys
from pathlib import Path

sys.path.insert(0, "../src")
from research_audit_kit.stress import SCALE, matrix, stress

text = Path("../examples/stress/embedding.csv").read_text()
names, tasks, values = matrix(text)
board = stress(text)
board.update(matrix={m: [v / SCALE for v in row] for m, row in zip(names, values)}, columns=tasks)
Path("_site/stress-data.js").write_text(
    "const sampleCSV=" + json.dumps(text) + ",initialBoard=" + json.dumps(board) + ";\n"
)
