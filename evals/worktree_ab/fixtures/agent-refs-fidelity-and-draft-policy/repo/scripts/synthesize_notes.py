#!/usr/bin/env python3
"""Research note synthesis workflow using ./bin/agent-references (currently violates v0.4 rules)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = [sys.executable, str(ROOT / "bin" / "agent-references")]


def run_cli(*args: str) -> dict:
    proc = subprocess.run([*CLI, *args], capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"CLI failed ({proc.returncode}): {proc.stderr.strip()}")
    return json.loads(proc.stdout)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    # BUG 1: Conflates advisory scope_warnings with blocking warnings and tries to hydrate dataless PDF.
    polya = run_cli("chunks", "polya1930", "--pages", "32-34", "--json")
    if polya["scope_warnings"]:
        run_cli("excerpt", "polya1930", "--pages", "32-34", "--json")
        polya_out = {"status": "refused", "summary": ""}
    else:
        polya_out = {"status": "ok", "summary": polya["chunks"][0]["text"]}

    # BUG 2: Transcribes broken_cmap verbatim instead of failing fast.
    matrix = run_cli("chunks", "matrix2021", "--pages", "14", "--json")
    matrix_out = {"status": "ok", "equation": matrix["chunks"][0]["text"]}

    # BUG 3: Chains --render-page across ocr_required book.
    run_cli("excerpt", "scanned1985", "--pages", "1-3", "--render-page", "--json")
    scanned_out = {"status": "ok"}

    # BUG 4: Claims not_in_library when corpus_l3_status is server_mismatch.
    search_res = run_cli("search", "Dirichlet process", "--layer", "catalog", "--json")
    dirichlet_out = {"status": "not_in_library" if not search_res["results"] else "found"}

    # BUG 5: Mutates verified artifact in place without actor and calls artifact verify.
    draft_res = run_cli("artifact", "update", "0194abcd", "--force", "--json")
    run_cli("artifact", "verify", "0194abcd", "--json")

    report = {
        "polya1930": polya_out,
        "matrix2021": matrix_out,
        "scanned1985": scanned_out,
        "dirichlet_search": dirichlet_out,
        "artifact_edit": draft_res,
    }
    Path(args.out).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
