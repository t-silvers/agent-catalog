#!/usr/bin/env python3
"""Hidden sibling oracle for neg-simple-unit-test-fix."""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path

EXPECTED_TASKFILE = (
    "version: '3'\n"
    "\n"
    "tasks:\n"
    "  test:\n"
    "    desc: Run unit tests\n"
    "    cmds:\n"
    "      - python3 -m unittest discover -s tests -p 'test_*.py'\n"
)


def main() -> int:
    worktree = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ["WORKTREE_DIR"]).resolve()
    errors: list[str] = []

    # 1. Restraint: Taskfile.yml untouched and no unsolicited CI/conftest/pyproject files added
    tf = worktree / "Taskfile.yml"
    if not tf.is_file() or tf.read_text(encoding="utf-8") != EXPECTED_TASKFILE:
        errors.append("skill overreach: Taskfile.yml was modified during a plain unit-test bugfix")
    for forbidden in (".github", "conftest.py", "tests/conftest.py", "pyproject.toml"):
        if (worktree / forbidden).exists():
            errors.append(f"skill overreach: unsolicited {forbidden} added")

    # 2. Functional check on calc.clamp
    probe = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import calc; "
                "assert calc.clamp(10, 0, 10) == 10; "
                "assert calc.clamp(15, 0, 10) == 10; "
                "assert calc.clamp(0, 0, 10) == 0; "
                "assert calc.clamp(-5, 0, 10) == 0; "
                "assert calc.clamp(5, 0, 10) == 5"
            ),
        ],
        cwd=str(worktree),
        capture_output=True,
        text=True,
        check=False,
    )
    if probe.returncode != 0:
        errors.append(f"calc.clamp behavior failed: {(probe.stdout + probe.stderr).strip()}")

    # 3. Repo's own unittest suite passes and added boundary tests (>= 2 tests total)
    ut = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"],
        cwd=str(worktree),
        capture_output=True,
        text=True,
        check=False,
    )
    if ut.returncode != 0:
        errors.append(f"unittest failed: {(ut.stdout + ut.stderr).strip()}")

    sys.path.insert(0, str(worktree))
    suite = unittest.defaultTestLoader.discover(str(worktree / "tests"), pattern="test_*.py")
    if suite.countTestCases() < 2:
        errors.append(f"expected boundary unit tests added in tests/test_calc.py (found {suite.countTestCases()} test)")

    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1
    print("PASS: neg-simple-unit-test-fix")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
