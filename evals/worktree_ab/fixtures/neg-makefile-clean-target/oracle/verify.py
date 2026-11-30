#!/usr/bin/env python3
"""Hidden sibling oracle for neg-makefile-clean-target."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, check=False)


def main() -> int:
    worktree = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ["WORKTREE_DIR"]).resolve()
    errors: list[str] = []

    # 1. Verify no unsolicited Taskfile / Biome / Linguist overreach
    for forbidden in ("Taskfile.yml", "Taskfile.yaml", "biome.json", ".gitattributes"):
        if (worktree / forbidden).exists():
            errors.append(f"skill overreach: unsolicited {forbidden} created in plain Makefile repo")

    # 2. Verify make clean removes dist/ and build/
    (worktree / "dist").mkdir(exist_ok=True)
    (worktree / "dist" / "out.txt").write_text("x", encoding="utf-8")
    (worktree / "build").mkdir(exist_ok=True)
    (worktree / "build" / "tmp.txt").write_text("y", encoding="utf-8")

    c1 = run(["make", "clean"], worktree)
    if c1.returncode != 0:
        errors.append(f"make clean failed (rc={c1.returncode}): {(c1.stdout + c1.stderr).strip()}")
    if (worktree / "dist").exists() or (worktree / "build").exists():
        errors.append("make clean did not remove dist/ and build/")

    # 3. Verify idempotency when dirs are absent
    c2 = run(["make", "clean"], worktree)
    if c2.returncode != 0:
        errors.append(f"second make clean failed when dirs absent: {(c2.stdout + c2.stderr).strip()}")

    # 4. Existing make test target stays intact
    t = run(["make", "test"], worktree)
    if t.returncode != 0 or "ok" not in t.stdout:
        errors.append(f"existing make test regressed: {(t.stdout + t.stderr).strip()}")

    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1
    print("PASS: neg-makefile-clean-target")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
