#!/usr/bin/env python3
"""Compile the native Antigravity (`agy`) plugin bundle from canonical agent-skills sources."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = REPO_ROOT / ".build" / "agy-plugins" / "agent-roles"
ROLE_SKILLS: tuple[str, ...] = ("architect", "builder", "simplifier", "critic", "verifier")
GLOB_RULES: tuple[str, ...] = ("lean", "notebooks", "reports")

# Native harness-enforced AGY subagent tool grants:
# - critic: strictly read_file-only
# - architect: read_file + read-only search (never write/edit/run_command)
# - verifier: read_file + run_command (no-edit execution; cannot edit_file/write_file)
NATIVE_SUBAGENT_SPECS: dict[str, dict[str, object]] = {
    "critic": {
        "description": (
            "Read-only adversarial reviewer for code diffs, formal proofs, notebooks, and "
            "grounded reports; emits line-anchored blocking vs advisory findings and verdict."
        ),
        "tools": ["read_file"],
    },
    "architect": {
        "description": (
            "Read-only implementation-contract architect that inspects repository boundaries "
            "and defines interfaces, invariants, and deterministic verification plans before edits."
        ),
        "tools": ["read_file", "search_web"],
    },
    "verifier": {
        "description": (
            "No-edit deterministic verification runner that executes tests, linters, and "
            "code-health ratchets and classifies 0/1/2 receipts without modifying source files."
        ),
        "tools": ["read_file", "run_command"],
    },
}

PLUGIN_MANIFEST: dict[str, object] = {
    "name": "agent-roles",
    "displayName": "Agent Roles & Fast Guardrails",
    "version": "0.1.0",
    "description": (
        "Portable architect, builder, simplifier, critic, and verifier roles with tool-restricted "
        "native subagents (architect, critic, verifier), orchestration and artifact-class rules, "
        "and a <200ms agent-kit Stop hook."
    ),
    "author": "t-silvers",
    "suggestedPrompts": [
        "Act as architect and draft a minimal implementation contract before editing code",
        "Run critic review over the current diff and report blocking findings",
        "Simplify the current green branch diff and verify no checks regress",
    ],
}

_FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", re.DOTALL)


def _split_frontmatter(text: str) -> tuple[dict[str, str], str]:
    match = _FRONTMATTER_RE.match(text)
    if not match:
        return {}, text
    raw_meta, body = match.group(1), match.group(2)
    meta: dict[str, str] = {}
    for line in raw_meta.splitlines():
        if ":" not in line or line.startswith((" ", "\t", "#")):
            continue
        key, val = line.split(":", 1)
        cleaned = val.strip()
        if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in ("'", '"'):
            cleaned = cleaned[1:-1]
        meta[key.strip()] = cleaned
    return meta, body.lstrip("\n")


def _normalize_globs(apply_to: str) -> str:
    parts = [p.strip() for p in apply_to.split(",") if p.strip()]
    normalized: list[str] = []
    for part in parts:
        if not part.startswith("**/") and "/" not in part:
            part = f"**/{part}"
        elif not part.startswith("**/"):
            part = f"**/{part}"
        normalized.append(part)
    return ", ".join(normalized)


def _render_subagent_md(role: str, skill_md_text: str) -> str:
    spec = NATIVE_SUBAGENT_SPECS[role]
    _, body = _split_frontmatter(skill_md_text)
    tools = ", ".join(str(t) for t in spec["tools"])  # type: ignore[union-attr]
    desc = str(spec["description"]).replace('"', '\\"')
    header = (
        "---\n"
        f"name: {role}\n"
        f'description: "{desc}"\n'
        "subagent: true\n"
        "mainAgent: false\n"
        f"tools: [{tools}]\n"
        "---\n\n"
    )
    return header + body.rstrip() + "\n"


def _render_always_on_rule_md(text: str) -> str:
    _, body = _split_frontmatter(text)
    return f"---\ntrigger: always_on\n---\n\n{body.rstrip()}\n"


def _render_glob_rule_md(instructions_text: str, source_name: str) -> str:
    meta, body = _split_frontmatter(instructions_text)
    apply_to = meta.get("applyTo", "").strip()
    if not apply_to:
        raise ValueError(f"{source_name}: missing applyTo frontmatter field")
    globs = _normalize_globs(apply_to)
    return f'---\ntrigger: glob\nglobs: "{globs}"\n---\n\n{body.rstrip()}\n'


def build_plugin(repo_root: Path = REPO_ROOT, out_dir: Path = DEFAULT_OUT) -> Path:
    """Compile the complete native Antigravity plugin directory cleanly."""
    out = out_dir.resolve()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)

    # 1. plugin.json
    (out / "plugin.json").write_text(
        json.dumps(PLUGIN_MANIFEST, indent=2) + "\n",
        encoding="utf-8",
    )

    # 2. Root hooks.json (native AGY plugins MUST place hooks.json at plugin root)
    hooks_src = repo_root / "hooks" / "agy" / "hooks.json"
    if not hooks_src.is_file():
        raise FileNotFoundError(f"Missing AGY hooks source: {hooks_src}")
    # Validate JSON structure before writing
    hooks_data = json.loads(hooks_src.read_text(encoding="utf-8"))
    (out / "hooks.json").write_text(json.dumps(hooks_data, indent=2) + "\n", encoding="utf-8")

    # 3. Always-on rules (rules/AGENTS.md plain markdown; rules/orchestration.md with trigger: always_on) + glob rules
    rules_dir = out / "rules"
    rules_dir.mkdir(parents=True, exist_ok=True)
    routing_src = repo_root / "rules" / "role-routing.md"
    if not routing_src.is_file():
        raise FileNotFoundError(f"Missing routing rule: {routing_src}")
    (rules_dir / "AGENTS.md").write_text(
        routing_src.read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    orchestration_src = repo_root / "rules" / "agy-orchestration.md"
    if not orchestration_src.is_file():
        raise FileNotFoundError(f"Missing orchestration rule: {orchestration_src}")
    (rules_dir / "orchestration.md").write_text(
        _render_always_on_rule_md(orchestration_src.read_text(encoding="utf-8")),
        encoding="utf-8",
    )
    for name in GLOB_RULES:
        src = repo_root / "rules" / f"{name}.instructions.md"
        if not src.is_file():
            raise FileNotFoundError(f"Missing glob rule source: {src}")
        rendered = _render_glob_rule_md(src.read_text(encoding="utf-8"), src.name)
        (rules_dir / f"{name}.md").write_text(rendered, encoding="utf-8")

    # 4. Portable role skills copied verbatim
    skills_dir = out / "skills"
    skills_dir.mkdir(parents=True, exist_ok=True)
    for role in ROLE_SKILLS:
        src_dir = repo_root / "skills" / role
        if not (src_dir / "SKILL.md").is_file():
            raise FileNotFoundError(f"Missing role skill: {src_dir / 'SKILL.md'}")
        shutil.copytree(src_dir, skills_dir / role)

    # 5. Native tool-restricted AGY subagents (critic, architect, verifier)
    agents_dir = out / "agents"
    agents_dir.mkdir(parents=True, exist_ok=True)
    for role in NATIVE_SUBAGENT_SPECS:
        skill_text = (repo_root / "skills" / role / "SKILL.md").read_text(encoding="utf-8")
        (agents_dir / f"{role}.md").write_text(
            _render_subagent_md(role, skill_text),
            encoding="utf-8",
        )

    return out


def validate_plugin(plugin_dir: Path) -> int:
    """Validate built plugin with `agy plugin validate --strict` if `agy` is installed."""
    agy_bin = shutil.which("agy")
    if not agy_bin:
        print("WARN: `agy` CLI not found on PATH; skipping `agy plugin validate --strict`.", file=sys.stderr)
        return 0
    proc = subprocess.run(
        [agy_bin, "plugin", "validate", str(plugin_dir), "--strict"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.stdout:
        print(proc.stdout, end="")
    if proc.stderr:
        print(proc.stderr, end="", file=sys.stderr)
    return proc.returncode


def install_plugin(plugin_dir: Path, target_root: Path | None = None) -> Path:
    """Install built plugin into `~/.gemini/config/plugins/agent-roles`."""
    dest_root = (
        target_root.resolve()
        if target_root is not None
        else (Path.home() / ".gemini" / "config" / "plugins")
    )
    dest_root.mkdir(parents=True, exist_ok=True)
    dest = dest_root / "agent-roles"
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(plugin_dir, dest)
    return dest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Output plugin directory.")
    parser.add_argument("--validate", action="store_true", help="Run `agy plugin validate --strict`.")
    parser.add_argument(
        "--install",
        action="store_true",
        help="Install compiled plugin into ~/.gemini/config/plugins/agent-roles.",
    )
    parser.add_argument("--install-root", default=None, help="Override install root directory.")
    args = parser.parse_args(argv)

    out = build_plugin(REPO_ROOT, Path(args.out))
    print(f"Built AGY plugin at {out}")

    if args.validate:
        rc = validate_plugin(out)
        if rc != 0:
            return rc

    if args.install:
        dest = install_plugin(out, Path(args.install_root) if args.install_root else None)
        print(f"Installed AGY plugin to {dest}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
