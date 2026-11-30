#!/usr/bin/env python3
"""Deterministic reference solution for mise-config-and-ci-hygiene."""

from __future__ import annotations

import sys
from pathlib import Path


def main() -> int:
    worktree = Path(sys.argv[1]).resolve()

    (worktree / "mise.toml").write_text(
        'min_version = "2026.10.4"\n'
        "\n"
        "[settings]\n"
        "experimental = true\n"
        'python.uv_venv_auto = "create|source"\n'
        "\n"
        "[env]\n"
        'APP_MODE = "development"\n'
        "\n"
        "[secrets.fnox]\n"
        "\n"
        "[deps.uv]\n"
        "auto = true\n"
        "\n"
        "[tools]\n"
        'python = "3.14"\n'
        'uv = "latest"\n'
        'task = "latest"\n'
        'gh = "latest"\n'
        '"github:Fission-AI/OpenSpec" = "2"\n'
        '"pypi:httpie" = "latest"\n'
        '"github:acme/widget" = "latest"\n'
        "\n"
        "[tasks.sync-remote]\n"
        'secrets = ["OPENAI_API_KEY"]\n'
        "run = 'echo \"syncing\"'\n",
        encoding="utf-8",
    )

    (worktree / "fnox.toml").write_text(
        "[providers.keychain]\n"
        'type = "keychain"\n'
        'service = "demo-project"\n'
        "\n"
        "[secrets]\n"
        'OPENAI_API_KEY = { provider = "keychain", value = "openai-api-key", env = "exec" }\n',
        encoding="utf-8",
    )

    (worktree / ".github" / "workflows" / "ci.yml").write_text(
        "name: CI\n"
        "\n"
        "on:\n"
        "  pull_request:\n"
        "\n"
        "jobs:\n"
        "  test:\n"
        "    runs-on: ubuntu-latest\n"
        "    env:\n"
        "      MISE_DISABLE_TOOLS: gh,github:Fission-AI/OpenSpec\n"
        "    steps:\n"
        "      - uses: actions/checkout@v7\n"
        "      - uses: jdx/mise-action@v5\n"
        "      - run: uv sync --locked\n"
        "      - run: uv run --no-sync task test\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
