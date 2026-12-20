# SPDX-License-Identifier: Apache-2.0
"""Show which paper statements share a changed result, using only this checkout."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from research_audit_kit.evidence import run  # noqa: E402
from research_audit_kit.evidence.initialize import initialize  # noqa: E402


def demo(root):
    scores = root / "scores.csv"
    scores.write_bytes(b"model,accuracy\nbaseline,0.80\nours,0.83\n")
    (root / "timing.csv").write_bytes(b"model,latency_ms\nours,12\n")
    claims = [
        {"name": "abstract", "statement": "Abstract: We gain 3 percentage points.",
         "supports": ["scores"]},
        {"name": "table2", "statement": "Table 2: Our accuracy is 83%.",
         "supports": ["scores"]},
        {"name": "table3", "statement": "Table 3: Latency is 12 ms.",
         "supports": ["timing"]},
    ]
    manifest = root / "assets.json"
    manifest.write_text(json.dumps({
        "schema": "researchauditkit.asset-list/v1",
        "assets": [{"name": name, "path": name + ".csv"} for name in ("scores", "timing")],
        "claims": claims,
    }), encoding="utf-8")
    receipt = initialize(manifest, output="graph.json")
    if not receipt["output_created"]:
        raise RuntimeError(receipt["findings"])

    def check():
        return run(root / "graph.json", "check",
                   expected_graph_sha256=receipt["graph_content_sha256"],
                   allow_unresolved_claims=tuple(
                       f"urn:rak:project:claim:{c['name']}@1" for c in claims))

    before = check()
    scores.write_bytes(b"model,accuracy\nbaseline,0.80\nours,0.81\n")
    after = check()
    print(f"Baseline: {before['mechanical_gate']}  |  After rerun: {after['mechanical_gate']}")
    report = after["evidence_result"]
    for row in report["artifact_observations"]:
        print(f"{row['path']}  {row['status']}")
    statements = {n["id"]: n.get("statement") for n in report["nodes_visited"]}
    for artifact in report["impact_analysis"]["artifacts"]:
        for path in artifact["claim_paths"]:
            print(f"REVIEW  {statements[path['claim_id']]}")
    if (before["mechanical_gate"], after["mechanical_gate"]) != ("PASS", "FAIL"):
        raise RuntimeError("Unexpected mechanical check results")


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        demo(Path(directory).resolve())
