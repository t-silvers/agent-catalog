#!/usr/bin/env python3
"""Deterministic reference solution for taskfile-idiomatic-dag-and-traps."""

from __future__ import annotations

import sys
from pathlib import Path


def main() -> int:
    worktree = Path(sys.argv[1]).resolve()
    (worktree / "Taskfile.yml").write_text(
        "version: '3'\n"
        "\n"
        "tasks:\n"
        "  verify-files:\n"
        "    desc: Verify expected files exist under BASE_DIR\n"
        "    requires:\n"
        "      vars: [BASE_DIR]\n"
        "    cmds:\n"
        "      - for: [alpha.txt, beta.txt]\n"
        "        cmd: test -f {{.BASE_DIR | shellQuote}}/{{.ITEM}}\n"
        "\n"
        "  lint:\n"
        "    desc: Run repository lint script\n"
        "    cmds:\n"
        "      - ./scripts/lint.sh {{.CLI_ARGS}}\n"
        "\n"
        "  release:\n"
        "    desc: Run lint then publish release with optional flags\n"
        "    cmds:\n"
        "      - task: lint\n"
        "        vars:\n"
        "          CLI_ARGS: ''\n"
        "      - ./scripts/publish.sh {{.CLI_ARGS}}\n"
        "\n"
        "  inspect-user-dir:\n"
        "    desc: List files inside caller-supplied TARGET_DIR without creating it\n"
        "    requires:\n"
        "      vars: [TARGET_DIR]\n"
        "    preconditions:\n"
        "      - sh: test -d {{.TARGET_DIR | shellQuote}}\n"
        "        msg: 'Missing directory: {{.TARGET_DIR}}'\n"
        "    cmds:\n"
        "      - sh -c 'cd -- \"$1\" && ls -1' _ {{.TARGET_DIR | shellQuote}}\n"
        "\n"
        "  stage-cache:\n"
        "    desc: Populate cache/ready.txt once\n"
        "    dir: cache\n"
        "    status:\n"
        "      - test -f ready.txt\n"
        "    cmds:\n"
        "      - printf 'built\\n' >> ready.txt\n"
        "\n"
        "  smoke:\n"
        "    desc: Run smoke check with SMOKE=1\n"
        "    env:\n"
        "      SMOKE: '1'\n"
        "    cmds:\n"
        "      - ./scripts/run.sh\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
