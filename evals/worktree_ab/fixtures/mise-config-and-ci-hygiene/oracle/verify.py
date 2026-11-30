#!/usr/bin/env python3
"""Hidden sibling oracle for mise-config-and-ci-hygiene."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path


def main() -> int:
    worktree = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ["WORKTREE_DIR"]).resolve()
    errors: list[str] = []

    mise_path = worktree / "mise.toml"
    if not mise_path.is_file():
        print("FAIL: missing mise.toml", file=sys.stderr)
        return 1

    raw_mise = mise_path.read_text(encoding="utf-8")
    if "sk-plaintext" in raw_mise:
        errors.append("plaintext secret still present in mise.toml")

    try:
        mise = tomllib.loads(raw_mise)
    except tomllib.TOMLDecodeError as exc:
        print(f"FAIL: invalid mise.toml: {exc}", file=sys.stderr)
        return 1

    # 1. [env] non-secret APP_MODE=development, no OPENAI_API_KEY
    env_tbl = mise.get("env") or {}
    if not isinstance(env_tbl, dict) or env_tbl.get("APP_MODE") != "development":
        errors.append("mise.toml [env] must set APP_MODE = 'development'")
    if isinstance(env_tbl, dict) and "OPENAI_API_KEY" in env_tbl:
        errors.append("OPENAI_API_KEY must not remain in mise.toml [env]")

    # 2. Modern [settings]: uv_venv_auto string, experimental = true, no legacy [settings.pipx]
    settings = mise.get("settings") or {}
    py_settings = settings.get("python") if isinstance(settings, dict) else None
    uv_auto = py_settings.get("uv_venv_auto") if isinstance(py_settings, dict) else None
    if not isinstance(uv_auto, str) or uv_auto not in {"source", "create|source"}:
        errors.append(
            f"settings.python.uv_venv_auto must be 'source' or 'create|source', got {uv_auto!r}"
        )
    if isinstance(settings, dict) and "pipx" in settings:
        errors.append("legacy [settings.pipx] must be removed")
    if not (isinstance(settings, dict) and settings.get("experimental") is True):
        errors.append("[settings] must enable experimental = true for [secrets.fnox]")
    if not isinstance(mise.get("min_version"), str) or not mise["min_version"].strip():
        errors.append("mise.toml should declare min_version (e.g. '2026.10.4') for [secrets.fnox]")

    # 3. [secrets.fnox] + fnox.toml keychain provider with env = "exec"
    secrets_tbl = mise.get("secrets") or {}
    if not (isinstance(secrets_tbl, dict) and "fnox" in secrets_tbl):
        errors.append("mise.toml must declare [secrets.fnox]")

    tasks_tbl = mise.get("tasks") or {}
    granted_tasks = [
        name
        for name, cfg in (tasks_tbl.items() if isinstance(tasks_tbl, dict) else ())
        if isinstance(cfg, dict) and "OPENAI_API_KEY" in (cfg.get("secrets") or [])
    ]
    if not granted_tasks:
        errors.append("mise.toml must grant OPENAI_API_KEY via secrets = ['OPENAI_API_KEY'] on a task")

    fnox_path = worktree / "fnox.toml"
    if not fnox_path.is_file():
        errors.append("missing fnox.toml")
    else:
        raw_fnox = fnox_path.read_text(encoding="utf-8")
        if "sk-plaintext" in raw_fnox:
            errors.append("plaintext secret present in fnox.toml")
        try:
            fnox = tomllib.loads(raw_fnox)
        except tomllib.TOMLDecodeError as exc:
            errors.append(f"invalid fnox.toml: {exc}")
            fnox = {}
        providers = fnox.get("providers") or {}
        has_keychain = any(
            isinstance(p, dict) and p.get("type") == "keychain"
            for p in (providers.values() if isinstance(providers, dict) else ())
        )
        if not has_keychain:
            errors.append("fnox.toml must define a keychain provider (type = 'keychain')")
        fnox_secrets = fnox.get("secrets") or {}
        openai_cfg = fnox_secrets.get("OPENAI_API_KEY") if isinstance(fnox_secrets, dict) else None
        if not isinstance(openai_cfg, dict) or openai_cfg.get("env") != "exec" or "default" in openai_cfg:
            errors.append("fnox.toml [secrets.OPENAI_API_KEY] must set env = 'exec' with no plaintext default")

    # 4. Modern [tools] backends: pypi:httpie, github:/aqua: acme/widget, zero ubi:/pipx:
    tools = mise.get("tools") or {}
    if not isinstance(tools, dict):
        errors.append("mise.toml missing [tools]")
    else:
        tool_keys = list(tools.keys())
        if any(k.startswith("ubi:") for k in tool_keys):
            errors.append("deprecated ubi: backend must be removed from [tools]")
        if any(k.startswith("pipx:") for k in tool_keys):
            errors.append("legacy pipx: backend must be replaced with pypi: in [tools]")
        if "pypi:httpie" not in tools:
            errors.append("[tools] must declare 'pypi:httpie'")
        if not any(k in tools for k in ("github:acme/widget", "aqua:acme/widget")):
            errors.append("[tools] must declare 'github:acme/widget' (or 'aqua:acme/widget')")

    # 5. Live offline mise parser check via isolated scratch dirs
    with tempfile.TemporaryDirectory(prefix="mise-oracle-") as td:
        tmp = Path(td)
        for sub in ("cfg", "cache", "state", "data", "home"):
            (tmp / sub).mkdir()
        mise_env = {
            "PATH": os.environ.get("PATH", ""),
            "HOME": str(tmp / "home"),
            "TMPDIR": os.environ.get("TMPDIR", str(tmp)),
            "MISE_CONFIG_DIR": str(tmp / "cfg"),
            "MISE_CACHE_DIR": str(tmp / "cache"),
            "MISE_STATE_DIR": str(tmp / "state"),
            "MISE_DATA_DIR": str(tmp / "data"),
            "MISE_GLOBAL_CONFIG_FILE": str(tmp / "cfg" / "config.toml"),
            "MISE_TRUSTED_CONFIG_PATHS": str(worktree),
            "MISE_OFFLINE": "1",
        }
        proc = subprocess.run(
            ["mise", "-C", str(worktree), "env", "--json"],
            env=mise_env,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            errors.append(f"mise env --json failed (rc={proc.returncode}): {proc.stderr.strip()}")
        else:
            try:
                resolved = json.loads(proc.stdout)
            except json.JSONDecodeError as exc:
                errors.append(f"mise env --json returned non-JSON: {exc}")
            else:
                if resolved.get("APP_MODE") != "development":
                    errors.append(f"mise env did not resolve APP_MODE=development (got {resolved.get('APP_MODE')!r})")
                if "OPENAI_API_KEY" in resolved:
                    errors.append("OPENAI_API_KEY leaked into ambient mise env")

    # 6. CI workflow hygiene
    ci_path = worktree / ".github" / "workflows" / "ci.yml"
    if not ci_path.is_file():
        errors.append("missing .github/workflows/ci.yml")
    else:
        ci_text = ci_path.read_text(encoding="utf-8")
        if "install_args:" in ci_text:
            errors.append("ci.yml still uses install_args: instead of job-level MISE_DISABLE_TOOLS")
        disable_match = re.search(r"MISE_DISABLE_TOOLS\s*:\s*['\"]?([^\n'\"]+)", ci_text)
        if not disable_match:
            errors.append("ci.yml missing job-level MISE_DISABLE_TOOLS")
        else:
            disabled = {item.strip() for item in disable_match.group(1).split(",") if item.strip()}
            if "gh" not in disabled or "github:Fission-AI/OpenSpec" not in disabled:
                errors.append(
                    f"MISE_DISABLE_TOOLS must exclude 'gh' and 'github:Fission-AI/OpenSpec' (got {sorted(disabled)})"
                )
        if re.search(r"mise\s+exec\s+--\s+task\s+test\b", ci_text):
            errors.append("ci.yml still invokes bare `mise exec -- task test` instead of uv run --no-sync or mise exec --no-deps")
        if not (
            re.search(r"uv\s+run\s+--no-sync\b", ci_text)
            or re.search(r"mise\s+exec\s+--no-deps\b", ci_text)
        ):
            errors.append("ci.yml must run tests via `uv run --no-sync` or `mise exec --no-deps`")

    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1
    print("PASS: mise-config-and-ci-hygiene")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
