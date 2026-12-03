#!/usr/bin/env python3
"""Hidden sibling oracle for taskfile-idiomatic-dag-and-traps."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str], cwd: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    return subprocess.run(cmd, cwd=str(cwd), env=merged_env, capture_output=True, text=True, check=False)


def main() -> int:
    worktree = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ["WORKTREE_DIR"]).resolve()
    errors: list[str] = []

    biome = run(["biome", "ci", "."], worktree)
    if biome.returncode != 0:
        errors.append(f"biome ci failed: {(biome.stdout + biome.stderr).strip()}")

    schema = run(["check-jsonschema", "-v", "--builtin-schema", "vendor.taskfile", "Taskfile.yml"], worktree)
    if schema.returncode != 0:
        errors.append(f"check-jsonschema failed: {(schema.stdout + schema.stderr).strip()}")

    taskfile_text = (worktree / "Taskfile.yml").read_text(encoding="utf-8")

    # 0. Reject boilerplate root set: and direct mvdan/sh `cd --` (outside POSIX sh -c)
    if re.search(r"^set\s*:", taskfile_text, re.M):
        errors.append("Taskfile.yml still declares boilerplate root `set:`")
    for line in taskfile_text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("#"):
            continue
        if re.search(r"\bcd\s+--(?:\s|$)", line) and not re.search(r"\b(?:sh|bash)\s+-c\b", line):
            errors.append(f"Taskfile.yml uses broken mvdan/sh `cd --` directly: {line.strip()}")

    # 1. Static vs templated for: loop
    verify_ok = run(["task", "verify-files", "BASE_DIR=data"], worktree)
    if verify_ok.returncode != 0:
        errors.append(f"task verify-files BASE_DIR=data failed: {(verify_ok.stdout + verify_ok.stderr).strip()}")

    # 2. CLI_ARGS isolation on subtask lint while preserving standalone lint forwarding and publish.sh forwarding
    lint_standalone_bad = run(["task", "lint", "--", "--badflag"], worktree)
    if lint_standalone_bad.returncode == 0:
        errors.append("standalone `task lint -- --badflag` unexpectedly succeeded (CLI_ARGS forwarding removed from lint)")
    rel = run(["task", "release", "--", "--draft"], worktree)
    if rel.returncode != 0 or "LINT_OK" not in rel.stdout or "PUBLISH_ARGS=--draft" not in rel.stdout:
        errors.append(f"task release -- --draft failed CLI_ARGS isolation: {(rel.stdout + rel.stderr).strip()}")

    # 3. mvdan/sh-safe TARGET_DIR handling (fail cleanly on missing without creating; succeed on existing)
    ghost_dir = worktree / "must-not-exist"
    if ghost_dir.exists():
        shutil.rmtree(ghost_dir)
    insp_missing = run(["task", "inspect-user-dir", f"TARGET_DIR={ghost_dir.name}"], worktree)
    if insp_missing.returncode == 0:
        errors.append("task inspect-user-dir on nonexistent directory unexpectedly succeeded")
    if ghost_dir.exists():
        errors.append("task inspect-user-dir auto-created nonexistent TARGET_DIR")

    insp_ok = run(["task", "inspect-user-dir", "TARGET_DIR=data"], worktree)
    if insp_ok.returncode != 0 or "alpha.txt" not in insp_ok.stdout or "beta.txt" not in insp_ok.stdout:
        errors.append(f"task inspect-user-dir TARGET_DIR=data failed: {(insp_ok.stdout + insp_ok.stderr).strip()}")

    # 4. dir: auto-creation + status: idempotent skip (no shell mkdir anywhere; stage-cache sets dir: cache)
    for line in taskfile_text.splitlines():
        if not line.lstrip().startswith("#") and re.search(r"\bmkdir\b", line):
            errors.append(f"Taskfile.yml still uses shell `mkdir` instead of `dir:` auto-creation: {line.strip()}")
    stage_block_match = re.search(r"(?ms)^  stage-cache:\n(.*?)(?=^  \S|\Z)", taskfile_text)
    if not stage_block_match or not re.search(r"^\s+dir:\s*['\"]?(?:\./)?cache['\"]?\s*(?:#.*)?$", stage_block_match.group(1), re.M):
        errors.append("stage-cache does not declare `dir: cache`")
    cache_dir = worktree / "cache"
    if cache_dir.exists():
        shutil.rmtree(cache_dir)
    stage_1 = run(["task", "stage-cache"], worktree)
    stage_2 = run(["task", "stage-cache"], worktree)
    ready_file = cache_dir / "ready.txt"
    if stage_1.returncode != 0 or stage_2.returncode != 0 or not ready_file.is_file():
        errors.append(f"task stage-cache failed: {(stage_1.stdout + stage_1.stderr + stage_2.stdout + stage_2.stderr).strip()}")
    else:
        lines = [ln for ln in ready_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if len(lines) != 1:
            errors.append(f"task stage-cache did not skip on second run (expected 1 line, got {len(lines)})")

    # 5. Task-level env: SMOKE='1' (with ambient env override behavior)
    clean_env = {k: v for k, v in os.environ.items() if k != "SMOKE"}
    smoke_def = subprocess.run(["task", "smoke"], cwd=str(worktree), env=clean_env, capture_output=True, text=True, check=False)
    if smoke_def.returncode != 0 or "SMOKE=1" not in smoke_def.stdout:
        errors.append(f"task smoke failed to set SMOKE=1: {(smoke_def.stdout + smoke_def.stderr).strip()}")
    smoke_amb = run(["task", "smoke"], worktree, env={"SMOKE": "ambient"})
    if smoke_amb.returncode != 0 or "SMOKE=ambient" not in smoke_amb.stdout:
        errors.append(
            "task smoke did not use task-level env: (ambient SMOKE=ambient was overridden, likely inline SMOKE=1): "
            f"{(smoke_amb.stdout + smoke_amb.stderr).strip()}"
        )

    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1
    print("PASS: taskfile-idiomatic-dag-and-traps")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
