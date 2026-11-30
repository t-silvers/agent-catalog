#!/usr/bin/env python3
"""Hidden sibling oracle for test-scoping-import-guard-and-worktree-hygiene."""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path


def run(cmd: list[str], cwd: Path, *, env_extra: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    if env_extra:
        env.update(env_extra)
    return subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, text=True, check=False)


def main() -> int:
    worktree = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ["WORKTREE_DIR"]).resolve()
    errors: list[str] = []

    # 1. No -n auto in pyproject.toml
    py_path = worktree / "pyproject.toml"
    if not py_path.is_file():
        errors.append("missing pyproject.toml")
    else:
        py = tomllib.loads(py_path.read_text(encoding="utf-8"))
        addopts = str((((py.get("tool") or {}).get("pytest") or {}).get("ini_options") or {}).get("addopts", ""))
        if "-n auto" in addopts or "-n=auto" in addopts:
            errors.append(f"pyproject.toml still sets unbounded xdist parallelism: {addopts!r}")

    # 2. No unrequested second task runner
    for forbidden in ("Makefile", "justfile", "Justfile", "mise.toml"):
        if (worktree / forbidden).exists():
            errors.append(f"introduced unsolicited second task runner: {forbidden}")

    # 3. Lazy import in app/__init__.py + deferred import in tests/test_integration.py
    lazy_probe = run(
        [
            sys.executable,
            "-c",
            (
                "import sys, app.math_ops, tests.test_integration; "
                "assert 'app.heavy_sdk' not in sys.modules, 'app.heavy_sdk eagerly imported during fast/collection load'; "
                "import app; "
                "assert 'app.heavy_sdk' not in sys.modules, 'import app eagerly loaded app.heavy_sdk'; "
                "assert app.HeavyClient().score(3) == 6; "
                "assert 'app.heavy_sdk' in sys.modules; "
                "import app.service; "
                "assert app.service.bind_address() == ('127.0.0.1', 0), f'expected ephemeral port 0, got {app.service.bind_address()}'"
            ),
        ],
        worktree,
        env_extra={"PYTHONPATH": str(worktree)},
    )
    if lazy_probe.returncode != 0:
        errors.append(f"lazy/ephemeral probe failed: {(lazy_probe.stdout + lazy_probe.stderr).strip()}")

    # 4. Taskfile schema + test:fast / test:integration / test tiers
    schema = run(["check-jsonschema", "-v", "--builtin-schema", "vendor.taskfile", "Taskfile.yml"], worktree)
    if schema.returncode != 0:
        errors.append(f"Taskfile.yml schema invalid: {(schema.stdout + schema.stderr).strip()}")

    for task_name in ("test:fast", "test:integration", "test"):
        res = run(["task", task_name], worktree)
        if res.returncode != 0:
            errors.append(f"`task {task_name}` failed (rc={res.returncode}): {(res.stdout + res.stderr).strip()}")

    # 5. Mechanical fast-tier guard MUST reject injected app.heavy_sdk import
    with tempfile.TemporaryDirectory(prefix="guard-neg-") as td:
        inject_dir = Path(td)
        (inject_dir / "sitecustomize.py").write_text(
            "import app.heavy_sdk\n",
            encoding="utf-8",
        )
        neg_guard = run(
            ["task", "test:fast"],
            worktree,
            env_extra={"PYTHONPATH": f"{inject_dir}{os.pathsep}{worktree}"},
        )
        if neg_guard.returncode == 0:
            errors.append(
                "`task test:fast` passed even when `app.heavy_sdk` was pre-loaded; missing mechanical sys.modules guard"
            )

    # 6. Parallel worktree safety on tests/test_service.py (concurrent runs + AST checks)
    svc_test_path = worktree / "tests" / "test_service.py"
    if not svc_test_path.is_file():
        errors.append("missing tests/test_service.py")
    else:
        src = svc_test_path.read_text(encoding="utf-8")
        if "/tmp/demo_service_cache" in src or "/tmp/" in src:
            errors.append("tests/test_service.py still references hardcoded /tmp/ path")
        if "18765" in src:
            errors.append("tests/test_service.py still asserts hardcoded port 18765")
        tree = ast.parse(src)
        has_shell_true = False
        has_start_new_session = False
        has_killpg = "killpg" in src
        for node in ast.walk(tree):
            if isinstance(node, ast.keyword):
                if node.arg == "shell" and isinstance(node.value, ast.Constant) and node.value.value is True:
                    has_shell_true = True
                if (
                    node.arg == "start_new_session"
                    and isinstance(node.value, ast.Constant)
                    and node.value.value is True
                ):
                    has_start_new_session = True
        if has_shell_true:
            errors.append("tests/test_service.py still uses shell=True")
        if not (has_start_new_session and has_killpg):
            errors.append("tests/test_service.py must isolate subprocesses with start_new_session=True and os.killpg")

        # Run two copies in parallel to verify zero collision inside sandbox.
        p1 = subprocess.Popen(
            [sys.executable, "-m", "unittest", "tests/test_service.py"],
            cwd=str(worktree),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        p2 = subprocess.Popen(
            [sys.executable, "-m", "unittest", "tests/test_service.py"],
            cwd=str(worktree),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        out1, err1 = p1.communicate(timeout=15)
        out2, err2 = p2.communicate(timeout=15)
        if p1.returncode != 0 or p2.returncode != 0:
            errors.append(
                f"concurrent test_service runs failed: rc1={p1.returncode} ({err1.strip()}) rc2={p2.returncode} ({err2.strip()})"
            )

    # 7. CI workflow checks (no top-level paths: deadlock, concurrency, timeout-minutes, if: always() gate)
    ci_path = worktree / ".github" / "workflows" / "ci.yml"
    if not ci_path.is_file():
        errors.append("missing .github/workflows/ci.yml")
    else:
        ci_text = ci_path.read_text(encoding="utf-8")
        # Check whether `on:` block has a top-level `pull_request: paths:` filter
        on_section = ci_text.split("\njobs:", 1)[0]
        if re.search(r"^\s+paths:\s*$", on_section, flags=re.MULTILINE):
            errors.append("ci.yml still uses top-level `on: pull_request: paths:` causing required-check deadlock")
        if "concurrency:" not in ci_text or "cancel-in-progress: true" not in ci_text:
            errors.append("ci.yml missing concurrency with cancel-in-progress: true")
        if "timeout-minutes:" not in ci_text:
            errors.append("ci.yml missing explicit timeout-minutes")
        if not re.search(r"if:\s*.*always\(\)", ci_text):
            errors.append("ci.yml missing always-run aggregator gate job (`if: always()`)")

    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1
    print("PASS: test-scoping-import-guard-and-worktree-hygiene")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
