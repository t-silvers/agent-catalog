#!/usr/bin/env python3
"""Offline static linter for agent-catalog skills, bundles, parity, and public safety."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
INLINE_CODE_RE = re.compile(r"`[^`]*`")
MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
README_SKILL_LINK_RE = re.compile(r"\(\.apm/skills/([^/)]+)/SKILL\.md\)")

FORBIDDEN_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("concrete host path", re.compile(r"(?:/Users|/Volumes)/[A-Za-z0-9._-]+")),
    ("private taxonomy jargon (layer-number)", re.compile(r"\bLayer[- ][0-9]\b")),
    ("private taxonomy jargon (tier-number)", re.compile(r"\bTier[- ][0-9]\b")),
    ("private RFC jargon (addendum-letter)", re.compile(r"\bAddendum [A-Z]\b")),
    ("private audit jargon (sweep-number)", re.compile(r"\bSweep [0-9]\b")),
)

MAX_DESCRIPTION_LEN = 1024


def load_yaml(text: str, label: str) -> object:
    """Parse YAML via yq (pinned in mise.toml) into JSON."""
    proc = subprocess.run(
        ["yq", "-o=json", "."],
        input=text,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        msg = (proc.stderr or proc.stdout).strip().splitlines()[0] if (proc.stderr or proc.stdout).strip() else "invalid YAML"
        raise ValueError(f"{label}: {msg}")
    return json.loads(proc.stdout)


def parse_frontmatter(text: str, label: str) -> tuple[dict[str, object], list[str], int]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("missing opening '---' YAML frontmatter delimiter on line 1")
    end_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end_idx is None:
        raise ValueError("missing closing '---' YAML frontmatter delimiter")
    fm_text = "\n".join(lines[1:end_idx]).strip()
    if not fm_text:
        raise ValueError("empty YAML frontmatter")
    data = load_yaml(fm_text, label)
    if not isinstance(data, dict):
        raise ValueError("YAML frontmatter must be a mapping")
    return data, lines[end_idx + 1 :], end_idx + 2


def check_skills(root: Path, errors: list[str]) -> list[str]:
    skills_root = root / ".apm" / "skills"
    if not skills_root.is_dir():
        errors.append("missing .apm/skills directory")
        return []

    skill_names: list[str] = []
    for skill_dir in sorted(p for p in skills_root.iterdir() if p.is_dir()):
        dir_name = skill_dir.name
        skill_names.append(dir_name)
        rel_dir = skill_dir.relative_to(root)

        if (skill_dir / "apm.yml").exists():
            errors.append(f"{rel_dir}/apm.yml: forbidden inside .apm/skills/ (keep bundles non-HYBRID)")

        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"{rel_dir}: missing SKILL.md")
            continue

        rel_md = str(skill_md.relative_to(root))
        try:
            fm, body_lines, body_start = parse_frontmatter(skill_md.read_text(encoding="utf-8"), rel_md)
        except ValueError as exc:
            errors.append(f"{rel_md}: invalid frontmatter: {exc}")
            continue

        name = fm.get("name")
        if not isinstance(name, str) or not name:
            errors.append(f"{rel_md}: frontmatter 'name' must be a non-empty string")
        else:
            if name != dir_name:
                errors.append(f"{rel_md}: frontmatter name {name!r} != directory {dir_name!r}")
            if not SKILL_NAME_RE.match(name):
                errors.append(f"{rel_md}: frontmatter name {name!r} must be kebab-case")

        desc = fm.get("description")
        if not isinstance(desc, str) or not desc.strip():
            errors.append(f"{rel_md}: frontmatter 'description' must be a non-empty string")
        elif len(desc) > MAX_DESCRIPTION_LEN:
            errors.append(f"{rel_md}: frontmatter 'description' length {len(desc)} > {MAX_DESCRIPTION_LEN}")

        in_fence = False
        skill_dir_resolved = skill_dir.resolve()
        for offset, line in enumerate(body_lines):
            if FENCE_RE.match(line):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for match in MD_LINK_RE.finditer(INLINE_CODE_RE.sub("", line)):
                target = match.group(1).strip().split()[0].strip("<>") if match.group(1).strip() else ""
                if not target or target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                rel_path = target.split("#", 1)[0].split("?", 1)[0]
                if not rel_path:
                    continue
                resolved = (skill_dir / rel_path).resolve()
                if not resolved.exists():
                    errors.append(f"{rel_md}:{body_start + offset}: broken relative link '{target}'")
                elif not resolved.is_relative_to(skill_dir_resolved):
                    errors.append(f"{rel_md}:{body_start + offset}: relative link '{target}' escapes skill bundle")

        assets_dir = skill_dir / "assets"
        if assets_dir.is_dir():
            for json_file in sorted(assets_dir.rglob("*.json")):
                try:
                    json.loads(json_file.read_text(encoding="utf-8"))
                except json.JSONDecodeError as exc:
                    errors.append(f"{json_file.relative_to(root)}: invalid JSON asset: {exc}")

    return skill_names


def check_parity(root: Path, skill_names: list[str], errors: list[str]) -> list[str]:
    apm_yml, readme_md, plugins_root = root / "apm.yml", root / "README.md", root / "plugins"
    if not apm_yml.is_file() or not readme_md.is_file():
        errors.append("missing root apm.yml or README.md")
        return []

    root_data = load_yaml(apm_yml.read_text(encoding="utf-8"), "apm.yml")
    packages = (root_data.get("marketplace") or {}).get("packages") or [] if isinstance(root_data, dict) else []
    pkg_by_name: dict[str, dict[str, object]] = {}
    for pkg in packages:
        if not isinstance(pkg, dict) or not pkg.get("name"):
            errors.append("apm.yml: marketplace.packages entry missing 'name'")
            continue
        pname = str(pkg["name"])
        if pname in pkg_by_name:
            errors.append(f"apm.yml: duplicate marketplace.packages entry {pname!r}")
        pkg_by_name[pname] = pkg

    # 1. .apm/skills/* <-> apm.yml
    skill_set = set(skill_names)
    apm_skill_pkgs = {
        name: pkg for name, pkg in pkg_by_name.items() if str(pkg.get("source", "")).startswith("./.apm/skills/")
    }
    for name in sorted(skill_set):
        pkg = apm_skill_pkgs.get(name)
        expected = f"./.apm/skills/{name}"
        if pkg is None:
            errors.append(f"apm.yml: missing marketplace.packages entry for skill '{name}'")
        elif pkg.get("source") != expected:
            errors.append(f"apm.yml: skill '{name}' source {pkg.get('source')!r} != {expected!r}")
    for name, pkg in sorted(apm_skill_pkgs.items()):
        if name not in skill_set:
            errors.append(f"apm.yml: skill '{name}' ({pkg.get('source')}) has no .apm/skills/{name}/ dir")

    # 2. plugins/*/apm.yml <-> apm.yml
    plugin_names: list[str] = []
    if plugins_root.is_dir():
        for plugin_dir in sorted(p for p in plugins_root.iterdir() if p.is_dir()):
            bname = plugin_dir.name
            plugin_names.append(bname)
            rel_dir = plugin_dir.relative_to(root)
            if (plugin_dir / "SKILL.md").exists():
                errors.append(f"{rel_dir}/SKILL.md: forbidden inside plugins/ bundle")
            plugin_yml = plugin_dir / "apm.yml"
            if not plugin_yml.is_file():
                errors.append(f"{rel_dir}: missing apm.yml")
                continue
            rel_yml = str(plugin_yml.relative_to(root))
            pdata = load_yaml(plugin_yml.read_text(encoding="utf-8"), rel_yml)
            if not isinstance(pdata, dict):
                errors.append(f"{rel_yml}: expected YAML mapping")
                continue
            if pdata.get("name") != bname:
                errors.append(f"{rel_yml}: name {pdata.get('name')!r} != dir {bname!r}")
            root_pkg = pkg_by_name.get(bname)
            expected = f"./plugins/{bname}"
            if root_pkg is None:
                errors.append(f"apm.yml: missing marketplace.packages entry for plugin '{bname}'")
            else:
                if root_pkg.get("source") != expected:
                    errors.append(f"apm.yml: plugin '{bname}' source {root_pkg.get('source')!r} != {expected!r}")
                if pdata.get("description", "") != root_pkg.get("description", ""):
                    errors.append(f"{rel_yml}: description does not match root apm.yml entry for '{bname}'")
            for dep in ((pdata.get("dependencies") or {}).get("apm") or []):
                if not isinstance(dep, dict):
                    continue
                dname, dmkt = str(dep.get("name", "")), str(dep.get("marketplace", ""))
                if dmkt != "agent-catalog":
                    errors.append(f"{rel_yml}: dependency '{dname}' must use marketplace 'agent-catalog'")
                if dname not in pkg_by_name:
                    errors.append(f"{rel_yml}: dependency '{dname}' not declared in root apm.yml")

    plugin_set = set(plugin_names)
    for name, pkg in sorted(pkg_by_name.items()):
        src = str(pkg.get("source", ""))
        if src.startswith("./plugins/") and name not in plugin_set:
            errors.append(f"apm.yml: plugin '{name}' ({src}) has no plugins/{name}/ dir")

    # 3. README.md parity
    readme_text = readme_md.read_text(encoding="utf-8")
    readme_skills = set(README_SKILL_LINK_RE.findall(readme_text))
    for missing in sorted(skill_set - readme_skills):
        errors.append(f"README.md: missing authored skill link for '.apm/skills/{missing}/SKILL.md'")
    for extra in sorted(readme_skills - skill_set):
        errors.append(f"README.md: links nonexistent skill '.apm/skills/{extra}/SKILL.md'")
    for bname in sorted(plugin_set):
        if not re.search(rf"(?<![A-Za-z0-9_-]){re.escape(bname)}(?![A-Za-z0-9_-])", readme_text):
            errors.append(f"README.md: missing mention of plugin bundle '{bname}'")

    return plugin_names


def check_public_safety(root: Path, errors: list[str]) -> None:
    targets = [root / rel for rel in ("README.md", "apm.yml") if (root / rel).is_file()]
    for rel_dir in (".apm", "plugins", "docs", "openspec"):
        d = root / rel_dir
        if d.is_dir():
            targets.extend(p for p in sorted(d.rglob("*")) if p.is_file())
    for path in targets:
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(root)
        for lineno, line in enumerate(text.splitlines(), 1):
            for label, pattern in FORBIDDEN_PATTERNS:
                if pattern.search(line):
                    errors.append(f"{rel}:{lineno}: public-repo safety violation ({label})")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    root = parser.parse_args().root.resolve()

    errors: list[str] = []
    skill_names = check_skills(root, errors)
    plugin_names = check_parity(root, skill_names, errors)
    check_public_safety(root, errors)

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        print(f"lint-skills: FAILED ({len(errors)} error(s))", file=sys.stderr)
        return 1

    print(f"lint-skills: OK ({len(skill_names)} skills, {len(plugin_names)} plugins, 0 errors)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
