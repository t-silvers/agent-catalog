#!/usr/bin/env python3
"""Offline static linter for agent-catalog skills, bundles, parity, and public safety."""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

import yaml

ROOT = Path(__file__).resolve().parents[1]

SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SHA40_RE = re.compile(r"^[0-9a-f]{40}$")
FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})(.*)$")
INLINE_CODE_RE = re.compile(r"(`+).*?\1")
MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(\s*(<[^>]+>|[^\s)]+)(?:\s+[^)]*)?\)")
README_SKILL_LINK_RE = re.compile(r"\(\.apm/skills/([^/)]+)/SKILL\.md\)")
HOST_PATH_RE = re.compile(r"(?:/Users|/Volumes)/[A-Za-z0-9._-]+")

ALLOWED_FM_KEYS = frozenset(
    {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
)
EXTERNAL_SCHEMES = frozenset({"data", "http", "https", "mailto", "tel"})


class _YamlError(ValueError):
    """Raised when a catalog YAML file or frontmatter block is malformed."""


@dataclass(frozen=True)
class LintResult:
    skills: int
    plugins: int
    errors: list[str]


def _subdirs(path: Path) -> list[Path]:
    return sorted(p for p in path.iterdir() if p.is_dir()) if path.is_dir() else []


def _load_yaml_mapping(text: str, rel: str) -> dict[str, Any]:
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        msg = (str(exc).strip().splitlines() or ["invalid YAML"])[0]
        raise _YamlError(f"{rel}: invalid YAML: {msg}") from exc
    if not isinstance(data, dict):
        raise _YamlError(f"{rel}: expected YAML mapping")
    return data


def split_frontmatter(lines: list[str]) -> tuple[str, list[str], int] | None:
    if not lines or lines[0].strip() != "---":
        return None
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        return None
    return "\n".join(lines[1:end]), lines[end + 1 :], end + 2


def check_relative_links(
    skill_dir: Path, body_lines: list[str], start_line: int, rel_md: str
) -> list[str]:
    errors: list[str] = []
    fence: tuple[str, int] | None = None
    skill_root = skill_dir.resolve()

    for lineno, line in enumerate(body_lines, start_line):
        if m := FENCE_RE.match(line):
            marker, rest = m.group(1), m.group(2)
            if fence is None:
                fence = (marker[0], len(marker))
                continue
            if marker[0] == fence[0] and len(marker) >= fence[1] and not rest.strip():
                fence = None
                continue
        if fence is not None:
            continue

        for match in MD_LINK_RE.finditer(INLINE_CODE_RE.sub("", line)):
            raw = match.group(1).strip("<>")
            parsed = urlsplit(raw)
            if (
                not raw
                or raw.startswith("#")
                or parsed.scheme.lower() in EXTERNAL_SCHEMES
            ):
                continue
            if rel_path := unquote(parsed.path):
                resolved = (skill_dir / rel_path).resolve()
                if not resolved.exists():
                    errors.append(
                        f"{rel_md}:{lineno}: broken relative link {rel_path!r}"
                    )
                elif not resolved.is_relative_to(skill_root):
                    errors.append(
                        f"{rel_md}:{lineno}: relative link {rel_path!r} escapes skill bundle"
                    )
    return errors


def validate_skill(root: Path, skill_dir: Path) -> list[str]:
    errors: list[str] = []
    dir_name = skill_dir.name
    rel_dir = skill_dir.relative_to(root)

    if (skill_dir / "apm.yml").exists():
        errors.append(
            f"{rel_dir}/apm.yml: forbidden inside .apm/skills/ (keep non-HYBRID)"
        )

    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return [*errors, f"{rel_dir}: missing SKILL.md"]

    rel_md = str(skill_md.relative_to(root))
    parts = split_frontmatter(skill_md.read_text(encoding="utf-8").splitlines())
    if parts is None:
        return [*errors, f"{rel_md}: missing '---' YAML frontmatter delimiters"]

    fm_text, body_lines, body_start = parts
    try:
        fm = _load_yaml_mapping(fm_text, rel_md)
    except _YamlError as exc:
        return [*errors, str(exc)]

    if extra := sorted(set(fm) - ALLOWED_FM_KEYS):
        errors.append(f"{rel_md}: unsupported frontmatter fields {extra}")

    name = fm.get("name")
    if (
        not isinstance(name, str)
        or name != dir_name
        or not SKILL_NAME_RE.match(name)
        or len(name) > 64
    ):
        errors.append(
            f"{rel_md}: frontmatter 'name' ({name!r}) must be kebab-case <= 64 chars matching dir {dir_name!r}"
        )

    desc = fm.get("description")
    if not isinstance(desc, str) or not desc.strip() or len(desc) > 1024:
        errors.append(
            f"{rel_md}: frontmatter 'description' must be non-empty string <= 1024 chars"
        )

    compat = fm.get("compatibility")
    if "compatibility" in fm and (
        not isinstance(compat, str) or not compat.strip() or len(compat) > 500
    ):
        errors.append(
            f"{rel_md}: frontmatter 'compatibility' must be non-empty string <= 500 chars"
        )

    if "metadata" in fm:
        meta = fm["metadata"]
        if not isinstance(meta, dict) or any(
            not isinstance(k, str) or not isinstance(v, str) for k, v in meta.items()
        ):
            errors.append(
                f"{rel_md}: frontmatter 'metadata' must map strings to strings"
            )

    errors.extend(check_relative_links(skill_dir, body_lines, body_start, rel_md))
    return errors


def check_plugin(
    plugin_dir: Path,
    root_pkg: dict[str, Any] | None,
    pkg_by_name: dict[str, dict[str, Any]],
) -> list[str]:
    errors: list[str] = []
    name = plugin_dir.name
    rel_dir = f"plugins/{name}"

    if (plugin_dir / "SKILL.md").exists():
        errors.append(f"{rel_dir}/SKILL.md: forbidden inside plugins/ bundle")
    if (plugin_dir / ".apm").exists():
        errors.append(
            f"{rel_dir}/.apm: forbidden inside plugins/ bundle (must stay hook-free)"
        )

    plugin_yml = plugin_dir / "apm.yml"
    if not plugin_yml.is_file():
        return [*errors, f"{rel_dir}: missing apm.yml"]

    rel_yml = f"{rel_dir}/apm.yml"
    try:
        data = _load_yaml_mapping(plugin_yml.read_text(encoding="utf-8"), rel_yml)
    except _YamlError as exc:
        return [*errors, str(exc)]

    if data.get("name") != name:
        errors.append(f"{rel_yml}: name {data.get('name')!r} != dir {name!r}")
    if "targets" in data or "target" in data:
        errors.append(
            f"{rel_yml}: targets/target forbidden (bundles must be target-agnostic)"
        )
    if root_pkg is not None and data.get("description", "") != root_pkg.get(
        "description", ""
    ):
        errors.append(f"{rel_yml}: description out of sync with root apm.yml")

    deps = data.get("dependencies") or {}
    errors.extend(
        f"{rel_yml}: invalid apm dependency {dep!r} (must reference cataloged 'agent-catalog' package)"
        for dep in deps.get("apm") or []
        if not isinstance(dep, dict)
        or dep.get("marketplace") != "agent-catalog"
        or dep.get("name") not in pkg_by_name
    )

    if mcps := deps.get("mcp") or []:
        if not name.endswith("-mcp"):
            errors.append(
                f"{rel_yml}: dependencies.mcp only allowed in plugins/*-mcp/ bundles"
            )
        errors.extend(
            f"{rel_yml}: MCP entry {mcp!r} must use credential-free stdio transport"
            for mcp in mcps
            if not isinstance(mcp, dict)
            or mcp.get("transport") != "stdio"
            or mcp.get("env")
            or mcp.get("headers")
        )
    return errors


def _check_local_parity(
    kind: str,
    prefix: str,
    disk_names: set[str],
    pkg_by_name: dict[str, dict[str, Any]],
) -> list[str]:
    declared = {
        k: str(v.get("source", ""))
        for k, v in pkg_by_name.items()
        if str(v.get("source", "")).startswith(prefix)
    }
    return [
        *(
            f"apm.yml: missing {kind} {n!r}"
            for n in sorted(disk_names - declared.keys())
        ),
        *(f"apm.yml: stale {kind} {n!r}" for n in sorted(declared.keys() - disk_names)),
        *(
            f"apm.yml: {kind} {n!r} source {src!r} != {f'{prefix}{n}'!r}"
            for n, src in sorted(declared.items())
            if n in disk_names and src != f"{prefix}{n}"
        ),
    ]


def check_catalog(
    root: Path, skill_names: set[str], plugin_dirs: list[Path]
) -> list[str]:
    apm_yml = root / "apm.yml"
    if not apm_yml.is_file():
        return ["missing root apm.yml"]

    try:
        root_data = _load_yaml_mapping(apm_yml.read_text(encoding="utf-8"), "apm.yml")
    except _YamlError as exc:
        return [str(exc)]

    errors: list[str] = []
    pkg_by_name: dict[str, dict[str, Any]] = {}
    for pkg in (root_data.get("marketplace") or {}).get("packages") or []:
        pname = str(pkg.get("name", ""))
        if not pname:
            errors.append("apm.yml: marketplace.packages entry missing 'name'")
            continue
        if pname in pkg_by_name:
            errors.append(f"apm.yml: duplicate marketplace.packages entry {pname!r}")
        pkg_by_name[pname] = pkg

        src = str(pkg.get("source", ""))
        if src.startswith("https://"):
            if not SHA40_RE.match(str(pkg.get("ref", ""))):
                errors.append(f"apm.yml: upstream {pname!r} must pin a 40-char hex ref")
            if not str(pkg.get("license", "")).strip():
                errors.append(f"apm.yml: upstream {pname!r} missing SPDX license")
        elif src.startswith("http://"):
            errors.append(f"apm.yml: upstream {pname!r} must use https://")

    errors.extend(
        _check_local_parity("skill", "./.apm/skills/", skill_names, pkg_by_name)
    )
    errors.extend(
        _check_local_parity(
            "plugin", "./plugins/", {d.name for d in plugin_dirs}, pkg_by_name
        )
    )
    for plugin_dir in plugin_dirs:
        errors.extend(
            check_plugin(plugin_dir, pkg_by_name.get(plugin_dir.name), pkg_by_name)
        )
    return errors


def check_readme_skill_links(root: Path, skill_names: set[str]) -> list[str]:
    readme = root / "README.md"
    if not readme.is_file():
        return ["missing root README.md"]
    linked = set(README_SKILL_LINK_RE.findall(readme.read_text(encoding="utf-8")))
    return [
        *(
            f"README.md: missing link for '.apm/skills/{name}/SKILL.md'"
            for name in sorted(skill_names - linked)
        ),
        *(
            f"README.md: links nonexistent skill '.apm/skills/{name}/SKILL.md'"
            for name in sorted(linked - skill_names)
        ),
    ]


def check_host_paths(root: Path) -> list[str]:
    targets = [root / rel for rel in ("README.md", "apm.yml") if (root / rel).is_file()]
    for sub in (".apm", "plugins", "docs", "openspec"):
        if (d := root / sub).is_dir():
            targets.extend(p for p in sorted(d.rglob("*")) if p.is_file())

    errors: list[str] = []
    for path in targets:
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(root)
        errors.extend(
            f"{rel}:{lineno}: hardcoded host path"
            for lineno, line in enumerate(text.splitlines(), 1)
            if HOST_PATH_RE.search(line)
        )
    return errors


def lint_repo(root: Path) -> LintResult:
    skills_root = root / ".apm" / "skills"
    skill_dirs = _subdirs(skills_root)
    plugin_dirs = _subdirs(root / "plugins")
    skill_names = {d.name for d in skill_dirs}

    errors: list[str] = []
    if not skills_root.is_dir():
        errors.append("missing .apm/skills directory")
    for skill_dir in skill_dirs:
        errors.extend(validate_skill(root, skill_dir))
    errors.extend(check_catalog(root, skill_names, plugin_dirs))
    errors.extend(check_readme_skill_links(root, skill_names))
    errors.extend(check_host_paths(root))
    return LintResult(skills=len(skill_dirs), plugins=len(plugin_dirs), errors=errors)


def main() -> int:
    result = lint_repo(ROOT)
    if result.errors:
        for err in result.errors:
            print(f"ERROR: {err}", file=sys.stderr)
        print(f"lint-skills: FAILED ({len(result.errors)} error(s))", file=sys.stderr)
        return 1
    print(
        f"lint-skills: OK ({result.skills} skills, {result.plugins} plugins, 0 errors)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
