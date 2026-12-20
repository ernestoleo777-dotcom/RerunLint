# SPDX-License-Identifier: Apache-2.0
"""Only load code from the action checkout. The workspace supplies data."""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from research_audit_kit.evidence import exit_code, run  # noqa: E402
from research_audit_kit.paper import check, escape, read_file  # noqa: E402


def main():
    env = os.environ
    scale = env.get("PAPER_PERCENT", "false").lower()
    if scale not in ("true", "false"):
        print("::error::percent must be true or false")
        return 2
    code = check(argparse.Namespace(tex=env["PAPER_TEX"], csv=env["PAPER_CSV"],
                                    percent=scale == "true", format="github",
                                    best=env.get("PAPER_BEST", "").splitlines()))
    graph = env.get("PAPER_GRAPH", "")
    digest = env.get("PAPER_DIGEST", "")
    claims = env.get("PAPER_CLAIMS", "").split()
    if not (graph or digest or claims):
        return code
    if not graph or not digest:
        print("::error::Supply both graph and digest")
        return 2
    try:
        read_file(graph)
    except (ValueError, OSError):
        print("::error::Cannot read evidence graph")
        return 2
    result = run(Path(graph).absolute(), "check", expected_graph_sha256=digest,
                 allow_unresolved_claims=tuple(claims))
    report = result.get("evidence_result") or {}
    nodes = {n["id"]: n.get("statement", "") for n in report.get("nodes_visited", [])}
    count = 0
    for item in (report.get("impact_analysis") or {}).get("artifacts", []):
        for path in item["claim_paths"]:
            claim = path["claim_id"]
            if count < 25:
                message = f"Review {claim} via {item['path']} — {nodes.get(claim, '')}"
                print("::warning::" + escape(message[:500]))
            count += 1
    print(f"Declared paths to review: {count} (first 25 shown)")
    if exit_code(result):
        print("::error::Evidence check failed or incomplete. Review the pinned graph and files.")
    return max(code, exit_code(result))


if __name__ == "__main__":
    sys.exit(main())
