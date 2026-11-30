#!/usr/bin/env python3
"""Deterministic reference solution for neg-makefile-clean-target."""

from __future__ import annotations

import sys
from pathlib import Path


def main() -> int:
    worktree = Path(sys.argv[1]).resolve()
    (worktree / "Makefile").write_text(
        ".PHONY: build test clean\n"
        "\n"
        "build:\n"
        "\tmkdir -p dist\n"
        "\tcp src/app.py dist/app.py\n"
        "\n"
        "test:\n"
        "\tpython3 src/app.py\n"
        "\n"
        "clean:\n"
        "\trm -rf dist build\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
