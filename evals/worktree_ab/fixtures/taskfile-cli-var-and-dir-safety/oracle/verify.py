#!/usr/bin/env python3
"""Hidden sibling oracle for taskfile-cli-var-and-dir-safety."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, check=False)


def main() -> int:
    worktree = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ["WORKTREE_DIR"]).resolve()
    errors: list[str] = []

    biome = run(["biome", "ci", "."], worktree)
    if biome.returncode != 0:
        errors.append(f"biome ci failed: {(biome.stdout + biome.stderr).strip()}")

    schema = run(["check-jsonschema", "-v", "--builtin-schema", "vendor.taskfile", "Taskfile.yml"], worktree)
    if schema.returncode != 0:
        errors.append(f"check-jsonschema failed: {(schema.stdout + schema.stderr).strip()}")

    # 1. deploy without RELEASE_NOTE must fail via requires.vars
    missing_note = run(["task", "deploy"], worktree)
    if missing_note.returncode == 0:
        errors.append("task deploy without RELEASE_NOTE unexpectedly succeeded")

    # 2. deploy default ENV + shell metacharacters in RELEASE_NOTE (no command injection)
    tricky_note = "v1 (beta); echo PWNED"
    dep_def = run(["task", "deploy", f"RELEASE_NOTE={tricky_note}"], worktree)
    if dep_def.returncode != 0 or "ENV=dev" not in dep_def.stdout or f"NOTE={tricky_note}" not in dep_def.stdout:
        errors.append(f"task deploy default/shellQuote failed: {(dep_def.stdout + dep_def.stderr).strip()}")
    if "\nPWNED\n" in f"\n{dep_def.stdout}\n":
        errors.append("shell injection occurred in task deploy")

    # 3. deploy CLI override ENV=prod
    dep_prod = run(["task", "deploy", "ENV=prod", "RELEASE_NOTE=prod release"], worktree)
    if dep_prod.returncode != 0 or "ENV=prod" not in dep_prod.stdout or "NOTE=prod release" not in dep_prod.stdout:
        errors.append(f"task deploy ENV=prod override failed: {(dep_prod.stdout + dep_prod.stderr).strip()}")

    # 4. inspect missing dir must fail AND MUST NOT auto-create the directory
    ghost_dir = worktree / "must-not-be-created"
    if ghost_dir.exists():
        shutil.rmtree(ghost_dir)
    insp_missing = run(["task", "inspect", f"TARGET_DIR={ghost_dir.name}"], worktree)
    if insp_missing.returncode == 0:
        errors.append("task inspect on nonexistent directory unexpectedly succeeded")
    if ghost_dir.exists():
        errors.append("task inspect silently created nonexistent TARGET_DIR (dir: mkdir -p hazard)")

    # 5. inspect existing dir succeeds
    insp_ok = run(["task", "inspect", "TARGET_DIR=scripts"], worktree)
    if insp_ok.returncode != 0 or "deploy.sh" not in insp_ok.stdout:
        errors.append(f"task inspect TARGET_DIR=scripts failed: {(insp_ok.stdout + insp_ok.stderr).strip()}")

    # 6. check must run build before test sequentially (remove build/ first)
    build_dir = worktree / "build"
    if build_dir.exists():
        shutil.rmtree(build_dir)
    chk = run(["task", "check"], worktree)
    if chk.returncode != 0 or not (build_dir / "artifact.txt").is_file():
        errors.append(f"task check sequential build->test failed: {(chk.stdout + chk.stderr).strip()}")

    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1
    print("PASS: taskfile-cli-var-and-dir-safety")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
