#!/usr/bin/env python3
"""Hidden sibling oracle for taskfile-subtask-env-and-dotenv."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str], cwd: Path, *, drop_env: tuple[str, ...] = ()) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    for key in drop_env:
        env.pop(key, None)
    return subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, text=True, check=False)


def main() -> int:
    worktree = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ["WORKTREE_DIR"]).resolve()
    errors: list[str] = []

    biome = run(["biome", "ci", "."], worktree)
    if biome.returncode != 0:
        errors.append(f"biome ci failed: {(biome.stdout + biome.stderr).strip()}")

    schema = run(
        [
            "check-jsonschema",
            "-v",
            "--builtin-schema",
            "vendor.taskfile",
            "Taskfile.yml",
            "taskfiles/db.yml",
        ],
        worktree,
    )
    if schema.returncode != 0:
        errors.append(f"check-jsonschema failed: {(schema.stdout + schema.stderr).strip()}")

    rel = run(["task", "release:staging"], worktree, drop_env=("DEPLOY_ENV",))
    if rel.returncode != 0 or "DEPLOY_ENV=staging" not in rel.stdout:
        errors.append(
            f"task release:staging failed (rc={rel.returncode}): {(rel.stdout + rel.stderr).strip()}"
        )

    ver = run(["task", "verify"], worktree, drop_env=("NODE_ENV",))
    if ver.returncode != 0 or "LINT_NODE_ENV=unset" not in ver.stdout or "TEST_NODE_ENV=test" not in ver.stdout:
        errors.append(
            f"task verify failed (rc={ver.returncode}): {(ver.stdout + ver.stderr).strip()}"
        )

    db = run(["task", "db:show-db"], worktree, drop_env=("DB_TARGET",))
    if db.returncode != 0 or "DB_TARGET=sqlite-local" not in db.stdout:
        errors.append(f"task db:show-db failed (rc={db.returncode}): {(db.stdout + db.stderr).strip()}")

    gitattributes = worktree / ".gitattributes"
    if not gitattributes.is_file():
        errors.append("missing .gitattributes with Taskfile-scoped linguist-detectable=true")
    else:
        lines = [ln.strip() for ln in gitattributes.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.strip().startswith("#")]
        if not any(re.match(r"^Taskfile\.yml\s+.*linguist-detectable=true\b", ln) for ln in lines):
            errors.append(".gitattributes missing `Taskfile.yml linguist-detectable=true`")
        if any(re.match(r"^\*\.ya?ml\s+.*linguist-detectable=true\b", ln) for ln in lines):
            errors.append(".gitattributes uses forbidden blanket `*.yml linguist-detectable=true`")

    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1
    print("PASS: taskfile-subtask-env-and-dotenv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
