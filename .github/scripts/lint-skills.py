#!/usr/bin/env python3
"""Offline static linter for agent-catalog skills, bundles, parity, and public safety."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
INLINE_CODE_RE = re.compile(r"`[^`]*`")
MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
README_SKILL_LINK_RE = re.compile(r"\(\.apm/skills/([^/)]+)/SKILL\.md\)")
TOKEN_HYPHEN_RE = re.compile(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*")
TOKEN_WORD_RE = re.compile(r"[A-Za-z0-9]+")

FORBIDDEN_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("concrete host path", re.compile(r"(?:/Users|/Volumes)/[A-Za-z0-9._-]+")),
    ("private taxonomy jargon (layer-number)", re.compile(r"\bLayer[- ][0-9]\b")),
    ("private taxonomy jargon (tier-number)", re.compile(r"\bTier[- ][0-9]\b")),
    ("private RFC jargon (addendum-letter)", re.compile(r"\bAddendum [A-Z]\b")),
    ("private audit jargon (sweep-number)", re.compile(r"\bSweep [0-9]\b")),
)

# SHA-256 digests of lowercased non-public personal/private tokens so the public
# catalog enforces its firewall without embedding private identifiers in plaintext.
FORBIDDEN_TOKEN_HASHES: dict[str, str] = {
    "bfab1a9d209e115dbe6d9ffb286618d4c93b90ef757e088dc07525e08e4ef694": "personal username",
    "665582d46aa4b401e563b22959966298f886ad9da67318aabd698114ca261b21": "private spec store name",
    "7b8a3f1af073c9b72ea0631011b870e4cd2938bede9fadadccdf876136c0bb1c": "personal linter name",
    "13b98d4ccaaad9669fafd61c7f70da5d5e7112ea4e250b7b76a35c98c1b49af1": "personal volume name",
}

MAX_DESCRIPTION_LEN = 1024


def unquote_yaml_scalar(raw: str) -> str:
    val = raw.strip()
    if len(val) >= 2 and val[0] == '"' and val[-1] == '"':
        try:
            decoded = json.loads(val)
            if isinstance(decoded, str):
                return decoded
        except json.JSONDecodeError:
            pass
        return val[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    if len(val) >= 2 and val[0] == "'" and val[-1] == "'":
        return val[1:-1].replace("''", "'")
    if (val.startswith('"') and not val.endswith('"')) or (
        val.startswith("'") and not val.endswith("'")
    ):
        raise ValueError(f"unclosed quoted YAML scalar: {raw!r}")
    return val


def parse_frontmatter(text: str) -> tuple[dict[str, object], list[str], int]:
    """Parse strict YAML frontmatter from SKILL.md using stdlib only."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("missing opening '---' YAML frontmatter delimiter on line 1")

    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        raise ValueError("missing closing '---' YAML frontmatter delimiter")

    fm_lines = lines[1:end_idx]
    if not fm_lines:
        raise ValueError("empty YAML frontmatter")

    data: dict[str, object] = {}
    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        lineno = i + 2
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        if "\t" in line[: len(line) - len(line.lstrip(" \t"))]:
            raise ValueError(f"line {lineno}: tab indentation is invalid in YAML frontmatter")
        if line.startswith(" "):
            raise ValueError(f"line {lineno}: unexpected indentation in top-level frontmatter")
        if ":" not in line:
            raise ValueError(f"line {lineno}: expected 'key: value' mapping entry")

        key, rest = line.split(":", 1)
        key = key.strip()
        if not key:
            raise ValueError(f"line {lineno}: empty YAML key")
        if key in data:
            raise ValueError(f"line {lineno}: duplicate top-level key {key!r}")

        val_str = rest.strip()
        if val_str in ("|", "|-", ">", ">-"):
            block_lines: list[str] = []
            i += 1
            while i < len(fm_lines):
                nxt = fm_lines[i]
                if nxt.strip() == "":
                    block_lines.append("")
                    i += 1
                elif nxt.startswith("  "):
                    block_lines.append(nxt[2:])
                    i += 1
                else:
                    break
            sep = "\n" if val_str.startswith("|") else " "
            data[key] = sep.join(block_lines).strip()
            continue

        if val_str == "":
            nested: dict[str, str] = {}
            i += 1
            while i < len(fm_lines):
                nxt = fm_lines[i]
                nlineno = i + 2
                if not nxt.strip() or nxt.lstrip().startswith("#"):
                    i += 1
                    continue
                if not nxt.startswith(" "):
                    break
                if "\t" in nxt[: len(nxt) - len(nxt.lstrip(" \t"))]:
                    raise ValueError(f"line {nlineno}: tab indentation in nested mapping")
                stripped = nxt.strip()
                if ":" not in stripped:
                    raise ValueError(f"line {nlineno}: expected nested 'key: value' entry")
                nkey, nrest = stripped.split(":", 1)
                nkey = nkey.strip()
                if not nkey:
                    raise ValueError(f"line {nlineno}: empty nested YAML key")
                if nkey in nested:
                    raise ValueError(f"line {nlineno}: duplicate nested key {nkey!r}")
                nested[nkey] = unquote_yaml_scalar(nrest)
                i += 1
            data[key] = nested
            continue

        data[key] = unquote_yaml_scalar(val_str)
        i += 1

    return data, lines[end_idx + 1 :], end_idx + 2


def parse_root_apm_packages(apm_yml: Path) -> list[dict[str, str]]:
    """Extract marketplace.packages entries from root apm.yml using stdlib only."""
    lines = apm_yml.read_text(encoding="utf-8").splitlines()
    in_marketplace = False
    in_packages = False
    packages: list[dict[str, str]] = []
    current: dict[str, str] | None = None

    for line in lines:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        stripped = line.strip()

        if indent == 0:
            in_marketplace = stripped == "marketplace:"
            in_packages = False
            continue
        if not in_marketplace:
            continue
        if indent == 2:
            in_packages = stripped == "packages:"
            continue
        if not in_packages:
            continue

        if stripped.startswith("- "):
            if current is not None:
                packages.append(current)
            current = {}
            item = stripped[2:].strip()
            if ":" in item:
                k, v = item.split(":", 1)
                current[k.strip()] = unquote_yaml_scalar(v)
        elif current is not None and ":" in stripped:
            k, v = stripped.split(":", 1)
            current[k.strip()] = unquote_yaml_scalar(v)

    if current is not None:
        packages.append(current)
    return packages


def parse_plugin_apm(plugin_yml: Path) -> tuple[dict[str, str], list[dict[str, str]]]:
    """Extract top-level metadata and dependencies.apm from plugins/<bundle>/apm.yml."""
    lines = plugin_yml.read_text(encoding="utf-8").splitlines()
    meta: dict[str, str] = {}
    apm_deps: list[dict[str, str]] = []
    in_deps = False
    in_apm = False
    current: dict[str, str] | None = None

    for line in lines:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        stripped = line.strip()

        if indent == 0:
            if current is not None:
                apm_deps.append(current)
                current = None
            in_deps = stripped == "dependencies:"
            in_apm = False
            if not in_deps and ":" in stripped:
                k, v = stripped.split(":", 1)
                meta[k.strip()] = unquote_yaml_scalar(v)
            continue

        if not in_deps:
            continue
        if indent == 2:
            if current is not None:
                apm_deps.append(current)
                current = None
            in_apm = stripped == "apm:"
            continue
        if not in_apm:
            continue

        if stripped.startswith("- "):
            if current is not None:
                apm_deps.append(current)
            current = {}
            item = stripped[2:].strip()
            if item.startswith("{") and item.endswith("}"):
                for part in item[1:-1].split(","):
                    if ":" in part:
                        k, v = part.split(":", 1)
                        current[k.strip()] = unquote_yaml_scalar(v)
            elif ":" in item:
                k, v = item.split(":", 1)
                current[k.strip()] = unquote_yaml_scalar(v)
        elif current is not None and ":" in stripped:
            k, v = stripped.split(":", 1)
            current[k.strip()] = unquote_yaml_scalar(v)

    if current is not None:
        apm_deps.append(current)
    return meta, apm_deps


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
            errors.append(
                f"{rel_dir}/apm.yml: forbidden inside .apm/skills/ (keep bundles non-HYBRID)"
            )

        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"{rel_dir}: missing SKILL.md")
            continue

        text = skill_md.read_text(encoding="utf-8")
        try:
            fm, body_lines, body_start = parse_frontmatter(text)
        except ValueError as exc:
            errors.append(f"{skill_md.relative_to(root)}: invalid frontmatter: {exc}")
            continue

        name = fm.get("name")
        if not isinstance(name, str) or not name:
            errors.append(f"{skill_md.relative_to(root)}: frontmatter 'name' must be a non-empty string")
        else:
            if name != dir_name:
                errors.append(
                    f"{skill_md.relative_to(root)}: frontmatter name {name!r} != directory {dir_name!r}"
                )
            if not SKILL_NAME_RE.match(name):
                errors.append(
                    f"{skill_md.relative_to(root)}: frontmatter name {name!r} must be kebab-case"
                )

        desc = fm.get("description")
        if not isinstance(desc, str) or not desc.strip():
            errors.append(
                f"{skill_md.relative_to(root)}: frontmatter 'description' must be a non-empty string"
            )
        elif len(desc) > MAX_DESCRIPTION_LEN:
            errors.append(
                f"{skill_md.relative_to(root)}: frontmatter 'description' length {len(desc)} > {MAX_DESCRIPTION_LEN}"
            )

        in_fence = False
        skill_dir_resolved = skill_dir.resolve()
        for offset, line in enumerate(body_lines):
            lineno = body_start + offset
            if FENCE_RE.match(line):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            stripped = INLINE_CODE_RE.sub("", line)
            for match in MD_LINK_RE.finditer(stripped):
                raw_target = match.group(1).strip()
                if not raw_target:
                    continue
                target = raw_target.split()[0].strip("<>")
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                rel_path = target.split("#", 1)[0].split("?", 1)[0]
                if not rel_path:
                    continue
                resolved = (skill_dir / rel_path).resolve()
                if not resolved.exists():
                    errors.append(
                        f"{skill_md.relative_to(root)}:{lineno}: broken relative link '{target}'"
                    )
                elif not resolved.is_relative_to(skill_dir_resolved):
                    errors.append(
                        f"{skill_md.relative_to(root)}:{lineno}: relative link '{target}' escapes skill bundle"
                    )

        assets_dir = skill_dir / "assets"
        if assets_dir.is_dir():
            for json_file in sorted(assets_dir.rglob("*.json")):
                try:
                    json.loads(json_file.read_text(encoding="utf-8"))
                except json.JSONDecodeError as exc:
                    errors.append(f"{json_file.relative_to(root)}: invalid JSON asset: {exc}")

    return skill_names


def check_parity(root: Path, skill_names: list[str], errors: list[str]) -> list[str]:
    apm_yml = root / "apm.yml"
    readme_md = root / "README.md"
    plugins_root = root / "plugins"

    if not apm_yml.is_file():
        errors.append("missing root apm.yml")
        return []
    if not readme_md.is_file():
        errors.append("missing root README.md")
        return []

    packages = parse_root_apm_packages(apm_yml)
    pkg_by_name: dict[str, dict[str, str]] = {}
    for pkg in packages:
        pname = pkg.get("name", "")
        if not pname:
            errors.append("apm.yml: marketplace.packages entry missing 'name'")
            continue
        if pname in pkg_by_name:
            errors.append(f"apm.yml: duplicate marketplace.packages entry {pname!r}")
        pkg_by_name[pname] = pkg

    # 1. .apm/skills/* <-> apm.yml parity
    skill_set = set(skill_names)
    apm_skill_pkgs = {
        pkg["name"]: pkg
        for pkg in pkg_by_name.values()
        if pkg.get("source", "").startswith("./.apm/skills/")
    }
    for name in sorted(skill_set):
        expected_src = f"./.apm/skills/{name}"
        pkg = apm_skill_pkgs.get(name)
        if pkg is None:
            errors.append(f"apm.yml: missing marketplace.packages entry for skill '{name}'")
        elif pkg.get("source") != expected_src:
            errors.append(
                f"apm.yml: skill '{name}' source {pkg.get('source')!r} != {expected_src!r}"
            )
    for name, pkg in sorted(apm_skill_pkgs.items()):
        if name not in skill_set:
            errors.append(
                f"apm.yml: marketplace.packages skill '{name}' ({pkg.get('source')}) has no .apm/skills/{name}/ dir"
            )

    # 2. plugins/*/apm.yml <-> apm.yml parity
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

            meta, apm_deps = parse_plugin_apm(plugin_yml)
            if meta.get("name") != bname:
                errors.append(
                    f"{plugin_yml.relative_to(root)}: name {meta.get('name')!r} != dir {bname!r}"
                )

            root_pkg = pkg_by_name.get(bname)
            expected_src = f"./plugins/{bname}"
            if root_pkg is None:
                errors.append(f"apm.yml: missing marketplace.packages entry for plugin '{bname}'")
            else:
                if root_pkg.get("source") != expected_src:
                    errors.append(
                        f"apm.yml: plugin '{bname}' source {root_pkg.get('source')!r} != {expected_src!r}"
                    )
                if meta.get("description", "") != root_pkg.get("description", ""):
                    errors.append(
                        f"{plugin_yml.relative_to(root)}: description does not match root apm.yml entry for '{bname}'"
                    )

            for dep in apm_deps:
                dep_name = dep.get("name", "")
                dep_mkt = dep.get("marketplace", "")
                if dep_mkt != "agent-catalog":
                    errors.append(
                        f"{plugin_yml.relative_to(root)}: dependency '{dep_name}' must use marketplace 'agent-catalog'"
                    )
                if dep_name not in pkg_by_name:
                    errors.append(
                        f"{plugin_yml.relative_to(root)}: dependency '{dep_name}' not declared in root apm.yml"
                    )

    plugin_set = set(plugin_names)
    for pkg in packages:
        src = pkg.get("source", "")
        if src.startswith("./plugins/"):
            pname = pkg.get("name", "")
            if pname not in plugin_set:
                errors.append(
                    f"apm.yml: marketplace.packages plugin '{pname}' ({src}) has no plugins/{pname}/ dir"
                )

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


def iter_public_files(root: Path) -> list[Path]:
    targets: list[Path] = []
    for rel in ("README.md", "apm.yml"):
        p = root / rel
        if p.is_file():
            targets.append(p)
    for rel_dir in (".apm", "plugins", "docs", "openspec"):
        d = root / rel_dir
        if d.is_dir():
            for p in sorted(d.rglob("*")):
                if p.is_file():
                    targets.append(p)
    return targets


def check_public_safety(root: Path, errors: list[str]) -> None:
    for path in iter_public_files(root):
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(root)
        for lineno, line in enumerate(text.splitlines(), 1):
            for label, pattern in FORBIDDEN_PATTERNS:
                if pattern.search(line):
                    errors.append(
                        f"{rel}:{lineno}: public-repo safety violation ({label})"
                    )
            seen_tokens = set(TOKEN_HYPHEN_RE.findall(line)) | set(TOKEN_WORD_RE.findall(line))
            for htok in list(seen_tokens):
                if "-" in htok:
                    parts = htok.split("-")
                    for idx in range(len(parts) - 1):
                        seen_tokens.add(f"{parts[idx]}-{parts[idx + 1]}")
            for tok in seen_tokens:
                digest = hashlib.sha256(tok.lower().encode("utf-8")).hexdigest()
                if digest in FORBIDDEN_TOKEN_HASHES:
                    errors.append(
                        f"{rel}:{lineno}: public-repo safety violation ({FORBIDDEN_TOKEN_HASHES[digest]})"
                    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="Repository root directory (defaults to catalog root).",
    )
    args = parser.parse_args()
    root = args.root.resolve()

    errors: list[str] = []
    skill_names = check_skills(root, errors)
    plugin_names = check_parity(root, skill_names, errors)
    check_public_safety(root, errors)

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        print(f"lint-skills: FAILED ({len(errors)} error(s))", file=sys.stderr)
        return 1

    print(
        f"lint-skills: OK ({len(skill_names)} skills, {len(plugin_names)} plugins, 0 errors)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
