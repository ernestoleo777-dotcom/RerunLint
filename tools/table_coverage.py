# SPDX-License-Identifier: Apache-2.0
"""Count structural acceptance only. Takes a local parquet file, requires pyarrow."""
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from research_audit_kit.paper import compare  # noqa: E402


def coverage(path):
    counts = defaultdict(Counter)
    with path.open("rb") as stream:
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    for batch in pq.ParquetFile(path).iter_batches(batch_size=256, columns=["tabular", "complexity"]):
        for row in batch.to_pylist():
            count = counts[row["complexity"]]
            count["total"] += 1
            source = row["tabular"]
            if not source or len(source.encode()) > 2_000_000:
                count["empty_or_oversize"] += 1
                continue
            try:
                cells = compare(source, "id,placeholder\n")
            except ValueError:
                count["rejected"] += 1
            else:
                if any(c["status"] != "UNRESOLVED" for c in cells):
                    raise RuntimeError("No reference results are supplied")
                count["parsed"] += 1
    return {"sha256": digest.hexdigest(), "by_complexity": counts}


if __name__ == "__main__":
    print(json.dumps(coverage(Path(sys.argv[1])), sort_keys=True))
