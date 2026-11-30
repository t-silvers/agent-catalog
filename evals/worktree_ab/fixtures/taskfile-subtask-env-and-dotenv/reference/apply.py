#!/usr/bin/env python3
"""Deterministic reference solution for taskfile-subtask-env-and-dotenv."""

from __future__ import annotations

import sys
from pathlib import Path


def main() -> int:
    worktree = Path(sys.argv[1]).resolve()

    (worktree / "Taskfile.yml").write_text(
        "version: '3'\n"
        "\n"
        "includes:\n"
        "  db:\n"
        "    taskfile: ./taskfiles/db.yml\n"
        "    dir: ./db\n"
        "\n"
        "tasks:\n"
        "  release:staging:\n"
        "    desc: Deploy worker to staging\n"
        "    cmds:\n"
        "      - task: deploy-worker\n"
        "        vars:\n"
        "          DEPLOY_ENV: staging\n"
        "\n"
        "  deploy-worker:\n"
        "    desc: Print effective deployment environment\n"
        "    internal: true\n"
        "    env:\n"
        "      DEPLOY_ENV: '{{.DEPLOY_ENV}}'\n"
        "    cmds:\n"
        "      - echo \"DEPLOY_ENV=${DEPLOY_ENV:-unset}\"\n"
        "\n"
        "  verify:\n"
        "    desc: Run lint without NODE_ENV and test with NODE_ENV=test\n"
        "    cmds:\n"
        "      - echo \"LINT_NODE_ENV=${NODE_ENV:-unset}\"\n"
        "      - NODE_ENV=test sh -c 'echo \"TEST_NODE_ENV=${NODE_ENV:-unset}\"'\n",
        encoding="utf-8",
    )

    (worktree / "taskfiles" / "db.yml").write_text(
        "version: '3'\n"
        "\n"
        "tasks:\n"
        "  show-db:\n"
        "    desc: Show database target from .env.db\n"
        "    dotenv:\n"
        "      - .env.db\n"
        "    cmds:\n"
        "      - echo \"DB_TARGET=${DB_TARGET:-unset}\"\n",
        encoding="utf-8",
    )

    (worktree / ".gitattributes").write_text(
        "Taskfile.yml linguist-detectable=true\n"
        "Taskfile.*.yml linguist-detectable=true\n"
        "taskfiles/**/*.yml linguist-detectable=true\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
