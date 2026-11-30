#!/usr/bin/env python3
"""Deterministic reference solution for taskfile-cli-var-and-dir-safety."""

from __future__ import annotations

import sys
from pathlib import Path


def main() -> int:
    worktree = Path(sys.argv[1]).resolve()
    (worktree / "Taskfile.yml").write_text(
        "version: '3'\n"
        "\n"
        "tasks:\n"
        "  deploy:\n"
        "    desc: Run release deployment script\n"
        "    vars:\n"
        "      ENV: '{{.ENV | default \"dev\"}}'\n"
        "    requires:\n"
        "      vars: [RELEASE_NOTE]\n"
        "    cmds:\n"
        "      - sh ./scripts/deploy.sh {{.ENV | shellQuote}} {{.RELEASE_NOTE | shellQuote}}\n"
        "\n"
        "  inspect:\n"
        "    desc: List files inside caller-supplied TARGET_DIR\n"
        "    requires:\n"
        "      vars: [TARGET_DIR]\n"
        "    preconditions:\n"
        "      - sh: test -d {{.TARGET_DIR | shellQuote}}\n"
        "        msg: 'Missing directory: {{.TARGET_DIR}}'\n"
        "    cmds:\n"
        "      - sh -c 'cd -- \"$1\" && ls -1' _ {{.TARGET_DIR | shellQuote}}\n"
        "\n"
        "  build:\n"
        "    desc: Produce build artifact\n"
        "    cmds:\n"
        "      - sleep 0.2\n"
        "      - mkdir -p build\n"
        "      - printf 'ready\\n' > build/artifact.txt\n"
        "\n"
        "  test:\n"
        "    desc: Verify build artifact exists\n"
        "    cmds:\n"
        "      - test -f build/artifact.txt\n"
        "\n"
        "  check:\n"
        "    desc: Build and verify artifact\n"
        "    cmds:\n"
        "      - task: build\n"
        "      - task: test\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
