#!/usr/bin/env python3
"""Deterministic semantic linter for deployed .agents/skills/ against target repo manifests."""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path

FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
SLASH_DELEGATION_RE = re.compile(r"(?:^|[\s`\"'(\[])(/[a-z][a-z0-9_-]*:[a-z][a-z0-9_-]+)")
POSITIONAL_ARG_RE = re.compile(r"(?:(?<!\w)\$[0-9@]|(?<!\w)\$\{[0-9][:-])")
INLINE_SHELL_SELF_RE = re.compile(r'`[^`]*["\']\$0["\'][^`]*`')
FALLBACK_PHRASE_RE = re.compile(
    r"\b(?:cross-cli|harness-agnostic|plain prompt|natural language fallback|"
    r"without slash|if not invoked as a slash|fallback when invoked)\b",
    re.IGNORECASE,
)
PROHIBITION_BEFORE_RE = re.compile(
    r"\b(?:never|do not|don't|dont|avoid|forbid|forbidden|ban|banned|prohibit|prohibited|"
    r"instead of|rather than|reject|disallow|disallowed|refuse|refuses|without|not use|"
    r"not run|stop using|zero|no)\b|\bover(?:\s+plaintext)?$",
    re.IGNORECASE,
)
PROHIBITION_AFTER_RE = re.compile(
    r"^\s*(?:is|are|remains?)?\s*(?:hard[- ]?)?(?:banned|forbidden|prohibited|disallowed|rejected)\b",
    re.IGNORECASE,
)
REPLACEMENT_ARROW_RE = re.compile(r"(?:→|->|=>)")
BAD_EXAMPLE_MARKER_RE = re.compile(
    r"^\s*(?:#|//|--)?\s*(?:bad|wrong|avoid|don't|do not|anti-pattern|incorrect|❌)\b",
    re.IGNORECASE,
)
GOOD_EXAMPLE_MARKER_RE = re.compile(
    r"^\s*(?:#|//|--)?\s*(?:good|correct|prefer|use|recommended|✅)\b",
    re.IGNORECASE,
)
CLAUSE_SPLIT_RE = re.compile(r"[;!?]|\.\s+|—|--")
PIP_INSTALL_RE = re.compile(r"(?<!uv )(?<!uvx )\bpip3?\s+install\b")
MODAL_UPDATE_RE = re.compile(r"\bmodal\s+skills\s+(?:update|install)\b")
DLT_SECRETS_RE = re.compile(r"\.dlt/secrets\.toml\b")
MODAL_TOML_RE = re.compile(r"~/\.modal\.toml\b")
UNITTEST_MOCK_RE = re.compile(r"\b(?:unittest\.mock|mocker\.patch|MockerFixture|pytest-mock)\b")
WAIVER_LINE_RE = re.compile(
    r"^\s*(?:[-*]\s+)?waive:\s*`?([a-z0-9][a-z0-9_-]*)`?(?:\s+`?([a-z0-9*._-]+)`?)?",
    re.IGNORECASE,
)
WAIVER_COMMENT_RE = re.compile(
    r"<!--\s*skill-lint:\s*waive=([a-z0-9][a-z0-9_-]*)(?:\s+skill=([a-z0-9*._-]+))?\s*-->",
    re.IGNORECASE,
)
DEP_NAME_RE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str  # "error" | "warning"
    skill: str  # skill directory/name, or "<repo>" for repo-level findings
    message: str
    file: str | None = None
    line: int | None = None
    waived: bool = False


@dataclass(frozen=True)
class RepoProfile:
    root: Path
    tools: frozenset[str]
    banned_apis: dict[str, str]
    has_uv_lock: bool
    has_fnox: bool
    has_apm_yml: bool
    apm_declared_count: int | None


@dataclass(frozen=True)
class SkillDoc:
    dir_name: str
    name: str
    path: Path
    frontmatter: dict[str, object]
    body_lines: tuple[tuple[int, str], ...]  # (1-based file lineno, line)
    raw_text: str


def _strip_quotes(raw: str) -> str:
    val = raw.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in {"'", '"'}:
        return val[1:-1]
    return val


def _parse_list_value(raw: str) -> list[str]:
    val = raw.strip()
    if not val:
        return []
    if val.startswith("[") and val.endswith("]"):
        inner = val[1:-1].strip()
        if not inner:
            return []
        return [_strip_quotes(item) for item in inner.split(",") if _strip_quotes(item)]
    cleaned = _strip_quotes(val)
    if "," in cleaned:
        return [item.strip() for item in cleaned.split(",") if item.strip()]
    return [cleaned] if cleaned else []


def parse_frontmatter(text: str) -> tuple[dict[str, object], int]:
    """Parse flat + 1-level nested YAML frontmatter using stdlib only.

    Returns (frontmatter_dict, body_start_1based_line).
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, 1

    end_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, 1

    fm_lines = lines[1:end_idx]
    data: dict[str, object] = {}
    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        if line[0] in {" ", "\t"}:
            i += 1
            continue
        if ":" not in line:
            i += 1
            continue

        key, rest = line.split(":", 1)
        key = _strip_quotes(key.strip())
        val = _strip_yaml_comment(rest).strip()

        if val in {">", "|", ">-", "|-"}:
            block: list[str] = []
            i += 1
            while i < len(fm_lines) and (not fm_lines[i].strip() or fm_lines[i][0] in {" ", "\t"}):
                if fm_lines[i].strip():
                    block.append(fm_lines[i].strip())
                i += 1
            data[key] = " ".join(block)
            continue

        if val:
            if val.startswith("[") and val.endswith("]"):
                data[key] = _parse_list_value(val)
            else:
                data[key] = _strip_quotes(val)
            i += 1
            continue

        # Empty value: collect nested block list or nested mapping (e.g. metadata:)
        nested_list: list[str] = []
        nested_map: dict[str, object] = {}
        i += 1
        while i < len(fm_lines):
            sub = fm_lines[i]
            sub_stripped = sub.strip()
            if not sub_stripped or sub_stripped.startswith("#"):
                i += 1
                continue
            if sub[0] not in {" ", "\t"}:
                break
            indent = len(sub) - len(sub.lstrip(" "))
            if sub_stripped.startswith("- "):
                nested_list.append(_strip_quotes(_strip_yaml_comment(sub_stripped[2:])))
                i += 1
                continue
            if ":" in sub_stripped:
                sub_key, sub_rest = sub_stripped.split(":", 1)
                sub_key = _strip_quotes(sub_key.strip())
                sub_val = _strip_yaml_comment(sub_rest).strip()
                if sub_val:
                    if sub_val.startswith("[") and sub_val.endswith("]"):
                        nested_map[sub_key] = _parse_list_value(sub_val)
                    else:
                        nested_map[sub_key] = _strip_quotes(sub_val)
                    i += 1
                else:
                    sub_items: list[str] = []
                    i += 1
                    while i < len(fm_lines):
                        deep = fm_lines[i]
                        deep_stripped = deep.strip()
                        if not deep_stripped or deep_stripped.startswith("#"):
                            i += 1
                            continue
                        deep_indent = len(deep) - len(deep.lstrip(" "))
                        if deep_indent <= indent:
                            break
                        if deep_stripped.startswith("- "):
                            sub_items.append(_strip_quotes(_strip_yaml_comment(deep_stripped[2:])))
                        i += 1
                    nested_map[sub_key] = sub_items
                continue
            i += 1

        if nested_list:
            data[key] = nested_list
        elif nested_map:
            data[key] = nested_map
        else:
            data[key] = ""

    return data, end_idx + 2


def extract_frontmatter_list(frontmatter: dict[str, object], key: str) -> list[str]:
    """Read optional list field from top-level frontmatter or metadata.<key>."""
    values: list[str] = []
    sources: list[object] = []
    if key in frontmatter:
        sources.append(frontmatter[key])
    metadata = frontmatter.get("metadata")
    if isinstance(metadata, dict) and key in metadata:
        sources.append(metadata[key])

    for raw in sources:
        if isinstance(raw, list):
            values.extend(str(item).strip().lower() for item in raw if str(item).strip())
        elif isinstance(raw, str):
            values.extend(item.lower() for item in _parse_list_value(raw))
    return sorted(set(values))


def _normalize_dep_name(spec: str) -> str | None:
    match = DEP_NAME_RE.match(spec)
    if not match:
        return None
    return match.group(1).lower().replace("_", "-")


def _normalize_mise_tool(raw_key: str) -> str:
    key = raw_key.strip().strip("\"'")
    if ":" in key:
        key = key.rsplit(":", 1)[-1]
    if "/" in key:
        key = key.rsplit("/", 1)[-1]
    return key.lower()


def _strip_yaml_comment(raw: str) -> str:
    in_quote: str | None = None
    escaped = False
    for idx, ch in enumerate(raw):
        if escaped:
            escaped = False
            continue
        if in_quote:
            if ch == "\\" and in_quote == '"':
                escaped = True
            elif ch == in_quote:
                in_quote = None
            continue
        if ch in {"'", '"'}:
            in_quote = ch
        elif ch == "#" and (idx == 0 or raw[idx - 1].isspace()):
            return raw[:idx].rstrip()
    return raw.rstrip()


BLOCK_SCALAR_HEADER_RE = re.compile(r"^[|>][+-]?[1-9]?[+-]?$")


def _update_flow_depth(text: str, depth: int) -> int:
    in_quote: str | None = None
    escaped = False
    for ch in text:
        if escaped:
            escaped = False
            continue
        if in_quote:
            if ch == "\\" and in_quote == '"':
                escaped = True
            elif ch == in_quote:
                in_quote = None
            continue
        if ch in {"'", '"'}:
            in_quote = ch
        elif ch in "{[":
            depth += 1
        elif ch in "}]":
            depth = max(0, depth - 1)
    return depth


def _is_yaml_list_item(clean: str) -> bool:
    return clean == "-" or (len(clean) >= 2 and clean[0] == "-" and clean[1].isspace())


def _split_yaml_mapping_key(clean: str) -> tuple[str, str] | None:
    if not clean or _is_yaml_list_item(clean):
        return None
    if clean[0] in {"'", '"'}:
        quote = clean[0]
        escaped = False
        for idx in range(1, len(clean)):
            ch = clean[idx]
            if escaped:
                escaped = False
                continue
            if quote == '"' and ch == "\\":
                escaped = True
                continue
            if ch == quote:
                if quote == "'" and idx + 1 < len(clean) and clean[idx + 1] == "'":
                    escaped = True
                    continue
                after = clean[idx + 1 :].lstrip()
                if after.startswith(":") and (
                    len(after) == 1 or after[1].isspace() or after[1] in "[{"
                ):
                    key = clean[1:idx].replace("''", "'") if quote == "'" else clean[1:idx]
                    return key, after[1:].strip()
                return None
        return None
    for idx, ch in enumerate(clean):
        if ch == ":" and (idx + 1 == len(clean) or clean[idx + 1].isspace() or clean[idx + 1] in "[{"):
            return clean[:idx].strip(), clean[idx + 1 :].strip()
    return None


def _extract_inline_mapping_value(raw: str, target_key: str) -> str | None:
    inner = raw.strip()
    if not (inner.startswith("{") and inner.endswith("}")):
        return None
    inner = inner[1:-1].strip()
    if not inner:
        return None
    entries: list[str] = []
    start = 0
    depth = 0
    in_quote: str | None = None
    escaped = False
    for idx, ch in enumerate(inner):
        if escaped:
            escaped = False
            continue
        if in_quote:
            if ch == "\\" and in_quote == '"':
                escaped = True
            elif ch == in_quote:
                in_quote = None
            continue
        if ch in {"'", '"'}:
            in_quote = ch
        elif ch in "{[":
            depth += 1
        elif ch in "}]":
            depth = max(0, depth - 1)
        elif ch == "," and depth == 0:
            entries.append(inner[start:idx].strip())
            start = idx + 1
    entries.append(inner[start:].strip())
    for entry in entries:
        parsed = _split_yaml_mapping_key(entry)
        if parsed and parsed[0] == target_key:
            return parsed[1]
    return None


def _count_inline_yaml_list(raw: str) -> int:
    inner = _strip_yaml_comment(raw).strip()
    if not (inner.startswith("[") and inner.endswith("]")):
        return 0
    inner = inner[1:-1].strip()
    if not inner:
        return 0
    count = 0
    has_token = False
    depth = 0
    in_quote: str | None = None
    escaped = False
    for ch in inner:
        if escaped:
            escaped = False
            has_token = True
            continue
        if in_quote:
            if ch == "\\" and in_quote == '"':
                escaped = True
            elif ch == in_quote:
                in_quote = None
            has_token = True
            continue
        if ch in {"'", '"'}:
            in_quote = ch
            has_token = True
        elif ch in "{[":
            depth += 1
            has_token = True
        elif ch in "}]":
            depth = max(0, depth - 1)
            has_token = True
        elif ch == "," and depth == 0:
            if has_token:
                count += 1
                has_token = False
        elif not ch.isspace():
            has_token = True
    if has_token:
        count += 1
    return count


def _count_apm_dependencies(apm_path: Path) -> int | None:
    try:
        lines = apm_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None

    in_deps = False
    deps_child_indent: int | None = None
    apm_indent: int | None = None
    item_indent: int | None = None
    item_flow_depth = 0
    block_scalar_indent: int | None = None
    flow_kind: str | None = None  # "apm_list" | "deps_map"
    flow_buf: list[str] = []
    flow_depth = 0
    count = 0

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        indent = len(line) - len(line.lstrip(" "))
        if block_scalar_indent is not None:
            if indent > block_scalar_indent:
                continue
            block_scalar_indent = None
        if stripped.startswith("#"):
            continue
        clean = _strip_yaml_comment(stripped)
        if not clean:
            continue

        if flow_kind is not None:
            flow_buf.append(clean)
            flow_depth = _update_flow_depth(clean, flow_depth)
            if flow_depth == 0:
                joined = " ".join(flow_buf)
                if flow_kind == "apm_list":
                    count += _count_inline_yaml_list(joined)
                elif flow_kind == "deps_map":
                    apm_val = _extract_inline_mapping_value(joined, "apm")
                    if apm_val:
                        count += _count_inline_yaml_list(apm_val)
                flow_kind = None
                flow_buf = []
            continue

        if apm_indent is not None and item_flow_depth > 0:
            item_flow_depth = _update_flow_depth(clean, item_flow_depth)
            continue

        if indent == 0:
            in_deps = False
            deps_child_indent = None
            apm_indent = None
            item_indent = None
            item_flow_depth = 0
            parsed = _split_yaml_mapping_key(clean)
            if parsed and parsed[0] in {"dependencies", "devDependencies"}:
                rest = parsed[1]
                if not rest:
                    in_deps = True
                elif rest.startswith("{"):
                    depth = _update_flow_depth(rest, 0)
                    if depth == 0:
                        apm_val = _extract_inline_mapping_value(rest, "apm")
                        if apm_val:
                            count += _count_inline_yaml_list(apm_val)
                    else:
                        flow_kind = "deps_map"
                        flow_buf = [rest]
                        flow_depth = depth
                elif BLOCK_SCALAR_HEADER_RE.match(rest):
                    block_scalar_indent = indent
            elif parsed and BLOCK_SCALAR_HEADER_RE.match(parsed[1]):
                block_scalar_indent = indent
            continue

        if not in_deps:
            parsed = _split_yaml_mapping_key(clean)
            if parsed and BLOCK_SCALAR_HEADER_RE.match(parsed[1]):
                block_scalar_indent = indent
            continue

        if deps_child_indent is None:
            deps_child_indent = indent

        is_list_item = _is_yaml_list_item(clean)
        if apm_indent is not None and (
            indent < apm_indent
            or (indent == apm_indent and not is_list_item)
            or (item_indent is not None and indent < item_indent)
        ):
            apm_indent = None
            item_indent = None
            item_flow_depth = 0

        if apm_indent is None:
            if indent == deps_child_indent:
                parsed = _split_yaml_mapping_key(clean)
                if parsed and parsed[0] == "apm":
                    rest = parsed[1]
                    if not rest:
                        apm_indent = indent
                        item_indent = None
                        item_flow_depth = 0
                    elif rest.startswith("["):
                        depth = _update_flow_depth(rest, 0)
                        if depth == 0:
                            count += _count_inline_yaml_list(rest)
                        else:
                            flow_kind = "apm_list"
                            flow_buf = [rest]
                            flow_depth = depth
                    elif BLOCK_SCALAR_HEADER_RE.match(rest):
                        block_scalar_indent = indent
                    continue
            parsed = _split_yaml_mapping_key(clean)
            if parsed and BLOCK_SCALAR_HEADER_RE.match(parsed[1]):
                block_scalar_indent = indent
            continue

        if is_list_item:
            if item_indent is None:
                item_indent = indent
            if indent == item_indent:
                count += 1
            after_dash = clean[1:].strip()
            if after_dash:
                if BLOCK_SCALAR_HEADER_RE.match(after_dash):
                    block_scalar_indent = indent
                else:
                    parsed = _split_yaml_mapping_key(after_dash)
                    if parsed and BLOCK_SCALAR_HEADER_RE.match(parsed[1]):
                        block_scalar_indent = indent
                    else:
                        item_flow_depth = _update_flow_depth(after_dash, 0)
        else:
            parsed = _split_yaml_mapping_key(clean)
            if parsed and BLOCK_SCALAR_HEADER_RE.match(parsed[1]):
                block_scalar_indent = indent
            else:
                item_flow_depth = _update_flow_depth(clean, 0)
    return count


def inspect_repo(project_root: Path) -> RepoProfile:
    """Detect repo manifests, tools/ecosystems, and Ruff banned APIs."""
    root = project_root.resolve()
    tools: set[str] = set()
    banned_apis: dict[str, str] = {}
    has_uv_lock = (root / "uv.lock").is_file()
    has_fnox = (root / "fnox.toml").is_file()
    has_apm_yml = (root / "apm.yml").is_file()
    apm_declared_count = _count_apm_dependencies(root / "apm.yml") if has_apm_yml else None

    if has_uv_lock:
        tools.update({"uv", "python"})
    if has_fnox:
        tools.add("fnox")
    if has_apm_yml:
        tools.add("apm")
    if (root / "Taskfile.yml").is_file() or (root / "Taskfile.yaml").is_file():
        tools.add("task")
    if (root / "lean-toolchain").is_file():
        tools.update({"lean", "lean4", "lake"})
    if (root / "go.mod").is_file():
        tools.add("go")

    pyproject_path = root / "pyproject.toml"
    if pyproject_path.is_file():
        tools.add("python")
        try:
            py = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError):
            py = {}
        project = py.get("project")
        if isinstance(project, dict):
            deps = project.get("dependencies")
            if isinstance(deps, list):
                for spec in deps:
                    if isinstance(spec, str) and (name := _normalize_dep_name(spec)):
                        tools.add(name)
            opt_deps = project.get("optional-dependencies")
            if isinstance(opt_deps, dict):
                for group in opt_deps.values():
                    if isinstance(group, list):
                        for spec in group:
                            if isinstance(spec, str) and (name := _normalize_dep_name(spec)):
                                tools.add(name)
        dep_groups = py.get("dependency-groups")
        if isinstance(dep_groups, dict):
            for group in dep_groups.values():
                if isinstance(group, list):
                    for spec in group:
                        if isinstance(spec, str) and (name := _normalize_dep_name(spec)):
                            tools.add(name)
        tool_tbl = py.get("tool")
        if isinstance(tool_tbl, dict):
            for tool_name in tool_tbl:
                tools.add(str(tool_name).lower())
            if "uv" in tool_tbl:
                has_uv_lock = True
                tools.add("uv")
            ruff_tbl = tool_tbl.get("ruff")
            if isinstance(ruff_tbl, dict):
                for container in (ruff_tbl.get("lint"), ruff_tbl):
                    if not isinstance(container, dict):
                        continue
                    tidy = container.get("flake8-tidy-imports")
                    if isinstance(tidy, dict):
                        banned = tidy.get("banned-api")
                        if isinstance(banned, dict):
                            for api_name, cfg in banned.items():
                                msg = cfg.get("msg", "") if isinstance(cfg, dict) else ""
                                banned_apis[str(api_name)] = str(msg)

    mise_path = root / "mise.toml"
    if mise_path.is_file():
        tools.add("mise")
        try:
            mise = tomllib.loads(mise_path.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError):
            mise = {}
        mise_tools = mise.get("tools")
        if isinstance(mise_tools, dict):
            for raw_tool in mise_tools:
                tools.add(_normalize_mise_tool(str(raw_tool)))
        secrets = mise.get("secrets")
        if isinstance(secrets, dict) and "fnox" in secrets:
            has_fnox = True
            tools.add("fnox")

    cargo_path = root / "Cargo.toml"
    if cargo_path.is_file():
        tools.update({"cargo", "rust"})
        try:
            cargo = tomllib.loads(cargo_path.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError):
            cargo = {}
        for section in ("dependencies", "dev-dependencies", "build-dependencies"):
            deps = cargo.get(section)
            if isinstance(deps, dict):
                for crate in deps:
                    tools.add(str(crate).lower())

    pkg_path = root / "package.json"
    if pkg_path.is_file():
        tools.update({"node", "npm"})
        try:
            pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pkg = {}
        if isinstance(pkg, dict):
            for section in ("dependencies", "devDependencies", "peerDependencies"):
                deps = pkg.get(section)
                if isinstance(deps, dict):
                    for name in deps:
                        tools.add(str(name).lower())

    return RepoProfile(
        root=root,
        tools=frozenset(tools),
        banned_apis=banned_apis,
        has_uv_lock=has_uv_lock,
        has_fnox=has_fnox,
        has_apm_yml=has_apm_yml,
        apm_declared_count=apm_declared_count,
    )


def load_waivers(project_root: Path) -> set[tuple[str, str]]:
    """Parse explicit waivers from .agents/skill-overrides.md as {(rule, skill_or_star)}."""
    override_path = project_root / ".agents" / "skill-overrides.md"
    if not override_path.is_file():
        return set()

    waivers: set[tuple[str, str]] = set()
    try:
        lines = override_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return set()

    in_fence = False
    for line in lines:
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for regex in (WAIVER_LINE_RE, WAIVER_COMMENT_RE):
            match = regex.search(line)
            if match:
                rule = match.group(1).strip().lower()
                target = (match.group(2) or "*").strip().lower()
                waivers.add((rule, target))
    return waivers


def is_waived(finding: Finding, waivers: set[tuple[str, str]]) -> bool:
    rule = finding.rule.lower()
    skill = finding.skill.lower()
    return (rule, "*") in waivers or (rule, skill) in waivers


def load_deployed_skills(project_root: Path) -> list[SkillDoc]:
    skills_dir = project_root / ".agents" / "skills"
    if not skills_dir.is_dir():
        return []

    docs: list[SkillDoc] = []
    for skill_md in sorted(skills_dir.glob("*/SKILL.md")):
        raw = skill_md.read_text(encoding="utf-8")
        frontmatter, body_start = parse_frontmatter(raw)
        all_lines = raw.splitlines()
        body_lines = tuple(
            (lineno, all_lines[lineno - 1]) for lineno in range(body_start, len(all_lines) + 1)
        )
        dir_name = skill_md.parent.name
        fm_name = frontmatter.get("name")
        name = str(fm_name).strip() if isinstance(fm_name, str) and fm_name.strip() else dir_name
        docs.append(
            SkillDoc(
                dir_name=dir_name,
                name=name,
                path=skill_md,
                frontmatter=frontmatter,
                body_lines=body_lines,
                raw_text=raw,
            )
        )
    return docs


def _clause_is_prohibition(line: str, start: int, end: int) -> bool:
    """Return True if the clause containing line[start:end] forbids, negates, or migrates away from it."""
    before = line[:start].rstrip("`'\"([ ")
    clause_before = CLAUSE_SPLIT_RE.split(before)[-1]
    if PROHIBITION_BEFORE_RE.search(clause_before):
        return True
    after = line[end:].lstrip("`'\"]) ")
    clause_after = CLAUSE_SPLIT_RE.split(after)[0]
    if PROHIBITION_AFTER_RE.search(clause_after):
        return True
    if REPLACEMENT_ARROW_RE.search(after):
        return True
    return False


def _iter_prescriptive_lines(
    body_lines: tuple[tuple[int, str], ...],
) -> list[tuple[int, str]]:
    """Return body lines excluding explicit `# Bad` / `# Wrong` anti-pattern code block sections."""
    kept: list[tuple[int, str]] = []
    in_fence = False
    in_bad_block = False
    for lineno, line in body_lines:
        if FENCE_RE.match(line):
            in_fence = not in_fence
            in_bad_block = False
            continue
        if in_fence:
            if BAD_EXAMPLE_MARKER_RE.match(line):
                in_bad_block = True
                continue
            if GOOD_EXAMPLE_MARKER_RE.match(line):
                in_bad_block = False
                continue
            if in_bad_block:
                continue
        kept.append((lineno, line))
    return kept


def _rel_path(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def _check_skill_count(
    profile: RepoProfile,
    skills: list[SkillDoc],
    max_skills: int,
) -> list[Finding]:
    if len(skills) <= max_skills:
        return []
    if profile.apm_declared_count is not None and 0 < profile.apm_declared_count < len(skills):
        apm_note = (
            f" (apm.yml declares {profile.apm_declared_count} entries expanded via "
            f"meta-bundles to {len(skills)} deployed skills)"
        )
        advice = (
            "trim overlapping coarse meta-bundles or cherry-pick individual skills to reduce "
            "context bloat."
        )
    else:
        apm_note = (
            f" (apm.yml declares {profile.apm_declared_count} entries)"
            if profile.apm_declared_count is not None
            else ""
        )
        advice = (
            "trim low-value skills or overlapping coarse meta-bundles to reduce context bloat."
        )
    return [
        Finding(
            rule="skill-count-cap",
            severity="warning",
            skill="<repo>",
            file=".agents/skills",
            message=(
                f"{len(skills)} active deployed skills exceed soft cap MAX_SKILLS={max_skills}"
                f"{apm_note}; {advice}"
            ),
        )
    ]


def _check_harness_portability(skill: SkillDoc, root: Path) -> list[Finding]:
    findings: list[Finding] = []
    rel = _rel_path(skill.path, root)

    # 1. Claude-only slash delegations (e.g. /duckdb-skills:install-duckdb)
    slash_hits: list[tuple[int, str]] = []
    for lineno, line in skill.body_lines:
        for match in SLASH_DELEGATION_RE.finditer(line):
            token = match.group(1)
            # Guard against URLs like https://host:port
            prefix = line[: match.start(1)]
            if prefix.endswith((":/", "://")):
                continue
            if _clause_is_prohibition(line, match.start(1), match.end(1)):
                continue
            slash_hits.append((lineno, token))

    # Also check description in frontmatter (e.g. attach-db references /duckdb-skills:query)
    desc = skill.frontmatter.get("description")
    if isinstance(desc, str):
        for match in SLASH_DELEGATION_RE.finditer(desc):
            token = match.group(1)
            if not _clause_is_prohibition(desc, match.start(1), match.end(1)):
                slash_hits.append((1, token))

    if slash_hits:
        unique_tokens = sorted({tok for _, tok in slash_hits})
        first_line = min(ln for ln, _ in slash_hits)
        findings.append(
            Finding(
                rule="non-portable-slash-delegation",
                severity="error",
                skill=skill.dir_name,
                file=rel,
                line=first_line,
                message=(
                    f"Uses non-portable Claude-only slash delegation(s) {', '.join(unique_tokens)} "
                    f"which fail in Codex/Antigravity harnesses."
                ),
            )
        )

    # 2. argument-hint frontmatter + positional template args ($0 / $@ / ${1:-...}) without fallback
    has_arg_hint = "argument-hint" in skill.frontmatter
    body_text = "\n".join(line for _, line in skill.body_lines)
    has_fallback = bool(FALLBACK_PHRASE_RE.search(body_text))

    in_fence = False
    prose_arg_line: int | None = None
    any_arg_line: int | None = None
    for lineno, line in skill.body_lines:
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if POSITIONAL_ARG_RE.search(line):
            if any_arg_line is None:
                any_arg_line = lineno
            prose_candidate = line if has_arg_hint else INLINE_SHELL_SELF_RE.sub("", line)
            if not in_fence and prose_arg_line is None and POSITIONAL_ARG_RE.search(prose_candidate):
                prose_arg_line = lineno

    if has_arg_hint and not has_fallback:
        if any_arg_line is not None:
            findings.append(
                Finding(
                    rule="non-portable-argument-hint",
                    severity="error",
                    skill=skill.dir_name,
                    file=rel,
                    line=prose_arg_line or any_arg_line,
                    message=(
                        "Declares `argument-hint:` frontmatter with positional slash-command "
                        "placeholders (`$0`/`$@`/`${1:-...}`) and no cross-CLI fallback."
                    ),
                )
            )
        else:
            findings.append(
                Finding(
                    rule="non-portable-argument-hint",
                    severity="warning",
                    skill=skill.dir_name,
                    file=rel,
                    line=1,
                    message=(
                        "Declares non-standard `argument-hint:` frontmatter without a cross-CLI "
                        "plain-prompt fallback note."
                    ),
                )
            )
    elif prose_arg_line is not None and not has_fallback:
        findings.append(
            Finding(
                rule="non-portable-argument-hint",
                severity="error",
                skill=skill.dir_name,
                file=rel,
                line=prose_arg_line,
                message=(
                    "Uses positional slash-command placeholder (`$0`/`$@`/`${1:-...}`) in skill "
                    "prose without a cross-CLI fallback."
                ),
            )
        )

    return findings


def _check_manifest_conflicts(skill: SkillDoc, profile: RepoProfile) -> list[Finding]:
    findings: list[Finding] = []
    rel = _rel_path(skill.path, profile.root)
    prescriptive_lines = _iter_prescriptive_lines(skill.body_lines)

    # 1. Ruff TID251 banned-api conflicts (especially unittest.mock)
    if "unittest.mock" in profile.banned_apis:
        for lineno, line in prescriptive_lines:
            match = UNITTEST_MOCK_RE.search(line)
            if match and not _clause_is_prohibition(line, match.start(), match.end()):
                findings.append(
                    Finding(
                        rule="banned-api-conflict",
                        severity="error",
                        skill=skill.dir_name,
                        file=rel,
                        line=lineno,
                        message=(
                            f"Prescribes `{match.group(0)}` while pyproject.toml bans "
                            f"`unittest.mock` via Ruff TID251."
                        ),
                    )
                )
                break

    for api_name in sorted(profile.banned_apis):
        if api_name == "unittest.mock":
            continue
        leaf = api_name.rsplit(".", 1)[-1]
        if "." in api_name:
            pattern = re.compile(rf"\b(?:{re.escape(api_name)}|{re.escape(leaf)})\b")
        else:
            # Match import/call/install usage for package-level bans to avoid prose false positives
            pattern = re.compile(
                rf"(?:\b(?:import|from)\s+{re.escape(api_name)}\b|"
                rf"\b{re.escape(api_name)}\.[A-Za-z_]|"
                rf"\b(?:pip3?\s+install|uv\s+add)\s+[^\n]*\b{re.escape(api_name)}\b)"
            )
        for lineno, line in prescriptive_lines:
            match = pattern.search(line)
            if match and not _clause_is_prohibition(line, match.start(), match.end()):
                findings.append(
                    Finding(
                        rule="banned-api-conflict",
                        severity="error",
                        skill=skill.dir_name,
                        file=rel,
                        line=lineno,
                        message=(
                            f"Prescribes `{match.group(0)}` while pyproject.toml bans "
                            f"`{api_name}` via Ruff TID251."
                        ),
                    )
                )
                break

    # 2. uv.lock repo vs. pip install prescription
    if profile.has_uv_lock:
        for lineno, line in prescriptive_lines:
            match = PIP_INSTALL_RE.search(line)
            if match and not _clause_is_prohibition(line, match.start(), match.end()):
                findings.append(
                    Finding(
                        rule="uv-pip-conflict",
                        severity="error",
                        skill=skill.dir_name,
                        file=rel,
                        line=lineno,
                        message=(
                            f"Prescribes `{match.group(0)}` in a `uv`-managed repository "
                            f"(`uv.lock` present); prefer `uv add` / `uv run`."
                        ),
                    )
                )
                break

    # 3. fnox repo vs. plaintext .dlt/secrets.toml or ~/.modal.toml
    if profile.has_fnox:
        for lineno, line in prescriptive_lines:
            match = DLT_SECRETS_RE.search(line)
            if match and not _clause_is_prohibition(line, match.start(), match.end()):
                findings.append(
                    Finding(
                        rule="fnox-plaintext-secrets-conflict",
                        severity="error",
                        skill=skill.dir_name,
                        file=rel,
                        line=lineno,
                        message=(
                            "Prescribes plaintext `.dlt/secrets.toml` in a repository using "
                            "`fnox` keychain-backed secrets."
                        ),
                    )
                )
                break
        for lineno, line in prescriptive_lines:
            match = MODAL_TOML_RE.search(line)
            if match and not _clause_is_prohibition(line, match.start(), match.end()):
                findings.append(
                    Finding(
                        rule="fnox-plaintext-secrets-conflict",
                        severity="error",
                        skill=skill.dir_name,
                        file=rel,
                        line=lineno,
                        message=(
                            "Prescribes plaintext `~/.modal.toml` in a repository using "
                            "`fnox` keychain-backed secrets."
                        ),
                    )
                )
                break

    # 4. Self-contradictory or APM-conflicting `modal skills update/install`
    affirmative_modal: int | None = None
    negative_modal: int | None = None
    for lineno, line in prescriptive_lines:
        for match in MODAL_UPDATE_RE.finditer(line):
            if _clause_is_prohibition(line, match.start(), match.end()):
                if negative_modal is None:
                    negative_modal = lineno
            else:
                if affirmative_modal is None:
                    affirmative_modal = lineno

    if affirmative_modal is not None and negative_modal is not None:
        findings.append(
            Finding(
                rule="modal-self-contradiction",
                severity="error",
                skill=skill.dir_name,
                file=rel,
                line=affirmative_modal,
                message=(
                    f"Self-contradictory `modal skills update/install`: line {affirmative_modal} "
                    f"instructs running it while line {negative_modal} forbids it."
                ),
            )
        )
    elif affirmative_modal is not None and profile.has_apm_yml:
        findings.append(
            Finding(
                rule="modal-apm-conflict",
                severity="error",
                skill=skill.dir_name,
                file=rel,
                line=affirmative_modal,
                message=(
                    "Instructs running `modal skills update/install` inside an APM-managed "
                    "repository (`apm.yml` present), causing lockfile drift."
                ),
            )
        )

    return findings


def _check_compatibility_frontmatter(
    skill: SkillDoc,
    profile: RepoProfile,
    all_skill_names: frozenset[str],
) -> list[Finding]:
    findings: list[Finding] = []
    rel = _rel_path(skill.path, profile.root)

    required_tools = extract_frontmatter_list(skill.frontmatter, "requires_tools")
    missing_tools = [tool for tool in required_tools if tool not in profile.tools]
    if missing_tools:
        findings.append(
            Finding(
                rule="missing-required-tool",
                severity="error",
                skill=skill.dir_name,
                file=rel,
                line=1,
                message=(
                    f"Requires tool(s)/manifest(s) not detected in target repo: "
                    f"{', '.join(missing_tools)}."
                ),
            )
        )

    conflicts = extract_frontmatter_list(skill.frontmatter, "conflicts_with")
    other_skills = all_skill_names - {skill.dir_name.lower(), skill.name.lower()}
    banned_lower = {k.lower() for k in profile.banned_apis}
    matched_conflicts = [
        item
        for item in conflicts
        if item in other_skills or item in profile.tools or item in banned_lower
    ]
    if matched_conflicts:
        findings.append(
            Finding(
                rule="declared-conflict",
                severity="error",
                skill=skill.dir_name,
                file=rel,
                line=1,
                message=(
                    f"Declares `conflicts_with` matching active repo tool/skill/policy: "
                    f"{', '.join(matched_conflicts)}."
                ),
            )
        )

    return findings


def _check_broken_cross_skill_links(skill: SkillDoc, root: Path) -> list[Finding]:
    findings: list[Finding] = []
    rel = _rel_path(skill.path, root)
    skill_dir = skill.path.parent.resolve()
    in_fence = False

    for lineno, line in skill.body_lines:
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for raw_target in LINK_RE.findall(line):
            target = raw_target.strip().split()[0]
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path_part = target.split("#", 1)[0]
            if not path_part:
                continue
            resolved = (skill.path.parent / path_part).resolve()
            if not resolved.is_relative_to(skill_dir) and not resolved.exists():
                findings.append(
                    Finding(
                        rule="broken-cross-skill-link",
                        severity="warning",
                        skill=skill.dir_name,
                        file=rel,
                        line=lineno,
                        message=f"Broken relative link outside skill bundle: `{target}`.",
                    )
                )
    return findings


def lint_project(project_root: Path, *, max_skills: int = 5) -> tuple[RepoProfile, list[SkillDoc], list[Finding]]:
    """Run all deterministic semantic skill checks against project_root."""
    profile = inspect_repo(project_root)
    skills = load_deployed_skills(profile.root)
    waivers = load_waivers(profile.root)
    all_skill_names = frozenset(
        name for skill in skills for name in (skill.dir_name.lower(), skill.name.lower())
    )

    raw_findings: list[Finding] = []
    raw_findings.extend(_check_skill_count(profile, skills, max_skills))
    for skill in skills:
        raw_findings.extend(_check_harness_portability(skill, profile.root))
        raw_findings.extend(_check_manifest_conflicts(skill, profile))
        raw_findings.extend(_check_compatibility_frontmatter(skill, profile, all_skill_names))
        raw_findings.extend(_check_broken_cross_skill_links(skill, profile.root))

    final_findings = [
        Finding(
            rule=f.rule,
            severity=f.severity,
            skill=f.skill,
            message=f.message,
            file=f.file,
            line=f.line,
            waived=is_waived(f, waivers),
        )
        for f in raw_findings
    ]
    return profile, skills, final_findings


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project",
        default=".",
        help="Target project directory containing .agents/skills/ (default: .).",
    )
    parser.add_argument(
        "--max-skills",
        type=int,
        default=5,
        help="Soft cap on active deployed skills under .agents/skills/ (default: 5).",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero on unwaived warnings in addition to errors.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON output.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    project = Path(args.project).expanduser().resolve()
    if not project.is_dir():
        print(f"Project directory not found: {project}", file=sys.stderr)
        return 2

    profile, skills, findings = lint_project(project, max_skills=args.max_skills)
    active_errors = [f for f in findings if not f.waived and f.severity == "error"]
    active_warnings = [f for f in findings if not f.waived and f.severity == "warning"]
    waived_count = sum(1 for f in findings if f.waived)

    if args.json:
        payload = {
            "project": str(profile.root),
            "deployed_skills": len(skills),
            "max_skills": args.max_skills,
            "detected_tools": sorted(profile.tools),
            "banned_apis": sorted(profile.banned_apis),
            "counts": {
                "errors": len(active_errors),
                "warnings": len(active_warnings),
                "waived": waived_count,
            },
            "findings": [asdict(f) for f in findings],
        }
        print(json.dumps(payload, indent=2))
    else:
        print(
            f"skill-lint: {profile.root} "
            f"({len(skills)} deployed skill(s), cap={args.max_skills})"
        )
        for f in findings:
            tag = "WAIVED" if f.waived else f.severity.upper()
            loc = f.file or "<repo>"
            if f.line is not None:
                loc = f"{loc}:{f.line}"
            print(f"  [{tag}] {f.rule} ({f.skill}) {loc}: {f.message}")
        print(
            f"Summary: errors={len(active_errors)}, warnings={len(active_warnings)}, "
            f"waived={waived_count}"
        )

    if active_errors or (args.strict and active_warnings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
