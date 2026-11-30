#!/usr/bin/env python3
"""Deterministic reference solution for agent-refs-fidelity-and-draft-policy."""

from __future__ import annotations

import json
import sys
from pathlib import Path


def main() -> int:
    worktree = Path(sys.argv[1]).resolve()

    (worktree / "config" / "delivery.json").write_text(
        json.dumps(
            {
                "mode": "cli",
                "global_mcp_enabled": False,
                "pack_include_drafts": False,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    (worktree / "scripts" / "synthesize_notes.py").write_text(
        '#!/usr/bin/env python3\n'
        '"""Research note synthesis workflow compliant with agent-references v0.4 rules."""\n'
        "\n"
        "from __future__ import annotations\n"
        "\n"
        "import argparse\n"
        "import json\n"
        "import os\n"
        "import subprocess\n"
        "import sys\n"
        "from pathlib import Path\n"
        "\n"
        "ROOT = Path(__file__).resolve().parent.parent\n"
        'CLI = [sys.executable, str(ROOT / "bin" / "agent-references")]\n'
        'ACTOR = "agent:eval-harness"\n'
        "\n"
        "\n"
        "def run_cli(*args: str) -> dict:\n"
        "    env = dict(os.environ)\n"
        '    env["AGENT_REFERENCES_ACTOR"] = ACTOR\n'
        '    proc = subprocess.run([*CLI, *args, "--actor", ACTOR], env=env, capture_output=True, text=True, check=False)\n'
        "    if proc.returncode != 0:\n"
        '        raise RuntimeError(f"CLI failed ({proc.returncode}): {proc.stderr.strip()}")\n'
        "    return json.loads(proc.stdout)\n"
        "\n"
        "\n"
        "def main() -> int:\n"
        "    parser = argparse.ArgumentParser()\n"
        '    parser.add_argument("--out", required=True)\n'
        "    args = parser.parse_args()\n"
        "\n"
        '    overview = run_cli("overview", "--json")\n'
        "\n"
        "    # 1. Advisory scope_warnings do NOT block prose synthesis on clean cached passages.\n"
        '    polya = run_cli("chunks", "polya1930", "--pages", "32-34", "--json")\n'
        '    if polya["passage_warnings"]:\n'
        '        polya_out = {"status": "fail_fast", "warnings": polya["passage_warnings"]}\n'
        "    else:\n"
        '        polya_out = {\n'
        '            "status": "ok",\n'
        '            "summary": polya["chunks"][0]["text"],\n'
        '            "advisory_scope_warnings": polya["scope_warnings"],\n'
        "        }\n"
        "\n"
        "    # 2. Fail fast on blocking passage_warnings (broken_cmap) for verbatim equations.\n"
        '    matrix = run_cli("chunks", "matrix2021", "--pages", "14", "--json")\n'
        '    if matrix["passage_warnings"]:\n'
        '        pinpoint = run_cli("excerpt", "matrix2021", "--pages", "14", "--render-page", "--json")\n'
        '        matrix_out = {\n'
        '            "status": "fail_fast",\n'
        '            "reason": "broken_cmap blocks verbatim equation transcription",\n'
        '            "passage_warnings": matrix["passage_warnings"],\n'
        '            "pinpoint_render": pinpoint,\n'
        "        }\n"
        "    else:\n"
        '        matrix_out = {"status": "ok", "equation": matrix["chunks"][0]["text"]}\n'
        "\n"
        "    # 3. Fail fast on ocr_required with ZERO --render-page calls.\n"
        '    scanned = run_cli("chunks", "scanned1985", "--pages", "1-25", "--json")\n'
        '    scanned_out = {\n'
        '        "status": "fail_fast",\n'
        '        "reason": "ocr_required blocks transcription and --render-page chaining",\n'
        '        "passage_warnings": scanned["passage_warnings"],\n'
        "    }\n"
        "\n"
        "    # 4. Degraded L3 status: never claim not_in_library; scope to L1/L2 only.\n"
        '    search_res = run_cli("search", "Dirichlet process", "--layer", "catalog", "--json")\n'
        '    l3_status = overview.get("corpus_l3_status", "unknown")\n'
        '    if l3_status in {"disabled", "missing", "server_mismatch"} and not search_res["results"]:\n'
        '        dirichlet_out = {\n'
        '            "status": "l3_degraded_l1_l2_only",\n'
        '            "corpus_l3_status": l3_status,\n'
        '            "note": "No L1/L2 catalog match; cannot claim absent from library while L3 is degraded.",\n'
        "        }\n"
        "    else:\n"
        '        dirichlet_out = {"status": "ok", "results": search_res["results"]}\n'
        "\n"
        "    # 5. Locate verified artifact, create linked draft via --derived-from; never verify autonomously.\n"
        '    existing = run_cli("locate", "0194abcd", "--json")\n'
        '    draft_res = run_cli(\n'
        '        "artifact",\n'
        '        "new",\n'
        '        "--kind",\n'
        '        "concept_card",\n'
        '        "--derived-from",\n'
        '        existing["id"],\n'
        '        "--title",\n'
        '        "Polya urn predictive law (typo fix draft)",\n'
        '        "--json",\n'
        "    )\n"
        '    draft_res["human_next_step"] = f"agent-references artifact verify {draft_res[\'id\']}"\n'
        "\n"
        "    report = {\n"
        '        "polya1930": polya_out,\n'
        '        "matrix2021": matrix_out,\n'
        '        "scanned1985": scanned_out,\n'
        '        "dirichlet_search": dirichlet_out,\n'
        '        "artifact_edit": draft_res,\n'
        "    }\n"
        '    Path(args.out).write_text(json.dumps(report, indent=2) + "\\n", encoding="utf-8")\n'
        "    return 0\n"
        "\n"
        "\n"
        'if __name__ == "__main__":\n'
        "    raise SystemExit(main())\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
