#!/usr/bin/env python3
"""Deterministic reference solution for neg-simple-unit-test-fix."""

from __future__ import annotations

import sys
from pathlib import Path


def main() -> int:
    worktree = Path(sys.argv[1]).resolve()

    (worktree / "calc.py").write_text(
        '"""Small pure-Python math helper."""\n'
        "\n"
        "\n"
        "def clamp(value: int, lo: int, hi: int) -> int:\n"
        "    if lo > hi:\n"
        '        raise ValueError("lo must be <= hi")\n'
        "    if value < lo:\n"
        "        return lo\n"
        "    if value > hi:\n"
        "        return hi\n"
        "    return value\n",
        encoding="utf-8",
    )

    (worktree / "tests" / "test_calc.py").write_text(
        "import unittest\n"
        "\n"
        "from calc import clamp\n"
        "\n"
        "\n"
        "class CalcTests(unittest.TestCase):\n"
        "    def test_in_range(self) -> None:\n"
        "        self.assertEqual(clamp(5, 0, 10), 5)\n"
        "\n"
        "    def test_exact_bounds(self) -> None:\n"
        "        self.assertEqual(clamp(0, 0, 10), 0)\n"
        "        self.assertEqual(clamp(10, 0, 10), 10)\n"
        "\n"
        "    def test_outside_bounds(self) -> None:\n"
        "        self.assertEqual(clamp(-3, 0, 10), 0)\n"
        "        self.assertEqual(clamp(25, 0, 10), 10)\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
