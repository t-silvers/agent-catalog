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
BLOCK_SCALAR_HEADER_RE = re.compile(r"^[|>](?:[+-][1-9]?|[1-9][+-]?)?$")
YAML_NULL_VALUES = frozenset({"", "~", "null", "Null", "NULL"})
YAML_SAFE_BARE_KEY_RE = re.compile(r"^[A-Za-z0-9_.-]+$")
YAML_RESERVED_SCALARS = frozenset({"true", "false", "null", "yes", "no", "on", "off", "~"})
META_BUNDLE_ALLOWED_TOP_KEYS = frozenset({"name", "version", "description", "dependencies"})
_DOUBLE_QUOTE_ESCAPES = {
    "\\": "\\",
    '"': '"',
    "/": "/",
    "0": "\0",
    "a": "\a",
    "b": "\b",
    "t": "\t",
    "\t": "\t",
    "n": "\n",
    "v": "\v",
    "f": "\f",
    "r": "\r",
    "e": "\x1b",
    " ": " ",
}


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


def _unescape_double_quoted(inner: str) -> str:
    out: list[str] = []
    i = 0
    n = len(inner)
    while i < n:
        ch = inner[i]
        if ch == "\\" and i + 1 < n:
            nxt = inner[i + 1]
            if nxt in _DOUBLE_QUOTE_ESCAPES:
                out.append(_DOUBLE_QUOTE_ESCAPES[nxt])
                i += 2
                continue
            hex_len = {"x": 2, "u": 4, "U": 8}.get(nxt)
            if hex_len and i + 2 + hex_len <= n:
                hex_part = inner[i + 2 : i + 2 + hex_len]
                try:
                    out.append(chr(int(hex_part, 16)))
                    i += 2 + hex_len
                    continue
                except ValueError:
                    pass
        out.append(ch)
        i += 1
    return "".join(out)


def _strip_quotes(raw: str) -> str:
    val = raw.strip()
    if len(val) < 2 or val[0] != val[-1] or val[0] not in {"'", '"'}:
        return val
    quote = val[0]
    n = len(val)
    if quote == "'":
        idx = 1
        while idx < n - 1:
            if val[idx] == "'":
                if idx + 1 < n - 1 and val[idx + 1] == "'":
                    idx += 2
                    continue
                return val
            idx += 1
        return val[1:-1].replace("''", "'")

    escaped = False
    for idx in range(1, n - 1):
        ch = val[idx]
        if escaped:
            escaped = False
            continue
        if ch == "\\":
            escaped = True
            continue
        if ch == '"':
            return val
    if escaped:
        return val
    return _unescape_double_quoted(val[1:-1])


def _format_yaml_key(key: str) -> str:
    if YAML_SAFE_BARE_KEY_RE.match(key) and key.lower() not in YAML_RESERVED_SCALARS:
        return key
    return json.dumps(key)


def _parse_list_value(raw: str) -> list[str]:
    val = raw.strip()
    if not val:
        return []
    if val.startswith("[") and val.endswith("]"):
        items = _parse_inline_yaml_list(val)
        if not items:
            return []
        return [_strip_quotes(item) for item in items if _strip_quotes(item)]
    cleaned = _strip_quotes(val)
    if "," in cleaned:
        return [item.strip() for item in cleaned.split(",") if item.strip()]
    return [cleaned] if cleaned else []


def _parse_frontmatter_flow_value(
    fm_lines: list[str],
    start_idx: int,
    initial_val: str,
    initial_depth: int,
) -> tuple[object, int]:
    joined, end_idx = _collect_flow_container(fm_lines, start_idx, initial_val, initial_depth)
    if joined.startswith("[") and joined.endswith("]"):
        items = _parse_inline_yaml_list(joined)
        if items is not None:
            return [_strip_quotes(item) for item in items if _strip_quotes(item)], end_idx + 1
    elif joined.startswith("{") and joined.endswith("}"):
        parsed_map = _parse_inline_yaml_mapping(joined)
        if parsed_map is not None:
            result: dict[str, object] = {}
            for mk, mv in parsed_map.items():
                if mv.startswith("[") and mv.endswith("]"):
                    result[mk] = _parse_list_value(mv)
                else:
                    result[mk] = _strip_quotes(mv)
            return result, end_idx + 1
    return _strip_quotes(joined), end_idx + 1


def parse_frontmatter(text: str) -> tuple[dict[str, object], int]:
    """Parse flat + 1-level nested YAML frontmatter using stdlib only.

    Returns (frontmatter_dict, body_start_1based_line).
    """
    lines = text.splitlines()
    if not lines or lines[0].rstrip() != "---":
        return {}, 1

    end_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].rstrip() in {"---", "..."}:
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
        clean, flow_depth = _scan_yaml_line(stripped)
        if not clean:
            i += 1
            continue
        parsed = _split_yaml_mapping_key(clean)
        if not parsed:
            i += 1
            continue

        key, val = parsed

        if BLOCK_SCALAR_HEADER_RE.match(val):
            block: list[str] = []
            i += 1
            while i < len(fm_lines) and (not fm_lines[i].strip() or fm_lines[i][0] in {" ", "\t"}):
                if fm_lines[i].strip():
                    block.append(fm_lines[i].strip())
                i += 1
            data[key] = " ".join(block)
            continue

        if val:
            if val.startswith(("[", "{")):
                data[key], i = _parse_frontmatter_flow_value(fm_lines, i, val, flow_depth)
                continue
            data[key] = _strip_quotes(val)
            i += 1
            continue

        # Empty value: collect nested block list, next-line flow container, or nested mapping (e.g. metadata:)
        nested_list: list[str] = []
        nested_map: dict[str, object] = {}
        next_line_flow_val: object | None = None
        i += 1
        while i < len(fm_lines):
            sub = fm_lines[i]
            sub_stripped = sub.strip()
            if not sub_stripped or sub_stripped.startswith("#"):
                i += 1
                continue
            sub_clean, sub_flow_depth = _scan_yaml_line(sub_stripped)
            if not sub_clean:
                i += 1
                continue
            is_sub_item = _is_yaml_list_item(sub_clean)
            if sub[0] not in {" ", "\t"}:
                if not nested_map and is_sub_item:
                    nested_list.append(_strip_quotes(sub_clean[1:]))
                    i += 1
                    continue
                break
            indent = len(sub) - len(sub.lstrip(" "))
            if not nested_list and not nested_map and sub_clean.startswith(("[", "{")):
                next_line_flow_val, i = _parse_frontmatter_flow_value(
                    fm_lines, i, sub_clean, sub_flow_depth
                )
                break
            if is_sub_item:
                nested_list.append(_strip_quotes(sub_clean[1:]))
                i += 1
                continue
            sub_parsed = _split_yaml_mapping_key(sub_clean)
            if sub_parsed:
                sub_key, sub_val = sub_parsed
                if BLOCK_SCALAR_HEADER_RE.match(sub_val):
                    sub_block: list[str] = []
                    i += 1
                    while i < len(fm_lines):
                        deep = fm_lines[i]
                        deep_stripped = deep.strip()
                        if not deep_stripped:
                            i += 1
                            continue
                        deep_indent = len(deep) - len(deep.lstrip(" "))
                        if deep_indent <= indent:
                            break
                        sub_block.append(deep_stripped)
                        i += 1
                    nested_map[sub_key] = " ".join(sub_block)
                    continue
                if sub_val:
                    if sub_val.startswith(("[", "{")):
                        nested_map[sub_key], i = _parse_frontmatter_flow_value(
                            fm_lines, i, sub_val, sub_flow_depth
                        )
                        continue
                    nested_map[sub_key] = _strip_quotes(sub_val)
                    i += 1
                else:
                    sub_items: list[str] = []
                    sub_item_indent: int | None = None
                    i += 1
                    while i < len(fm_lines):
                        deep = fm_lines[i]
                        deep_stripped = deep.strip()
                        if not deep_stripped or deep_stripped.startswith("#"):
                            i += 1
                            continue
                        deep_indent = len(deep) - len(deep.lstrip(" "))
                        deep_clean = _strip_yaml_comment(deep_stripped)
                        is_deep_item = _is_yaml_list_item(deep_clean)
                        if (
                            deep_indent < indent
                            or (deep_indent == indent and not is_deep_item)
                            or (sub_item_indent is not None and deep_indent < sub_item_indent)
                            or (
                                sub_item_indent is not None
                                and deep_indent == sub_item_indent
                                and not is_deep_item
                            )
                            or (sub_item_indent is None and not is_deep_item)
                        ):
                            break
                        if is_deep_item and (sub_item_indent is None or deep_indent == sub_item_indent):
                            if sub_item_indent is None:
                                sub_item_indent = deep_indent
                            sub_items.append(_strip_quotes(deep_clean[1:]))
                        i += 1
                    nested_map[sub_key] = sub_items
                continue
            i += 1

        if next_line_flow_val is not None:
            data[key] = next_line_flow_val
        elif nested_list:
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


def _scan_yaml_line(raw: str, *, flow_depth: int = 0) -> tuple[str, int]:
    """Strip any trailing YAML comment from `raw` and return (clean_text, updated_flow_depth).

    Only enters single/double-quoted mode when a quote starts a YAML scalar token, so bare
    apostrophes or quotes inside plain scalars (e.g. `User's tool # strip me`) never suppress
    comment stripping or bracket tracking.
    """
    in_quote: str | None = None
    escaped = False
    can_start_quote = True
    just_closed_quote = False
    seen_block_colon = False
    depth = flow_depth
    n = len(raw)

    for idx, ch in enumerate(raw):
        if escaped:
            escaped = False
            continue
        if in_quote:
            if in_quote == '"' and ch == "\\":
                escaped = True
            elif ch == in_quote:
                if in_quote == "'" and idx + 1 < n and raw[idx + 1] == "'":
                    escaped = True
                else:
                    in_quote = None
                    just_closed_quote = True
            continue

        if ch == "#" and (idx == 0 or raw[idx - 1].isspace()):
            return raw[:idx].rstrip(), depth

        if ch.isspace():
            continue

        if ch in {"'", '"'} and can_start_quote:
            in_quote = ch
            can_start_quote = False
            just_closed_quote = False
            continue

        if ch in "{[" and (depth > 0 or can_start_quote):
            depth += 1
            can_start_quote = True
            just_closed_quote = False
            continue

        if ch in "}]" and depth > 0:
            depth -= 1
            can_start_quote = False
            just_closed_quote = False
            continue

        if ch == "," and depth > 0:
            can_start_quote = True
            just_closed_quote = False
            continue

        if ch == ":":
            next_ch = raw[idx + 1] if idx + 1 < n else ""
            is_mapping_colon = (
                just_closed_quote
                or not next_ch
                or next_ch.isspace()
                or (depth > 0 and next_ch in ",}]")
            )
            if is_mapping_colon and (depth > 0 or not seen_block_colon):
                if depth == 0:
                    seen_block_colon = True
                can_start_quote = True
                just_closed_quote = False
                continue

        if (
            ch in "-?"
            and depth == 0
            and not seen_block_colon
            and can_start_quote
            and (idx + 1 == n or raw[idx + 1].isspace())
        ):
            just_closed_quote = False
            continue

        can_start_quote = False
        just_closed_quote = False

    return raw.rstrip(), depth


def _strip_yaml_comment(raw: str, *, flow_depth: int = 0) -> str:
    return _scan_yaml_line(raw, flow_depth=flow_depth)[0]


def _update_flow_depth(text: str, depth: int) -> int:
    return _scan_yaml_line(text, flow_depth=depth)[1]


def _is_yaml_list_item(clean: str) -> bool:
    return clean == "-" or (len(clean) >= 2 and clean[0] == "-" and clean[1].isspace())


def _split_yaml_mapping_key(clean: str) -> tuple[str, str] | None:
    if not clean or _is_yaml_list_item(clean) or clean[0] in "{[}],":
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
                if after.startswith(":"):
                    raw_key = clean[1:idx]
                    key = (
                        raw_key.replace("''", "'")
                        if quote == "'"
                        else _unescape_double_quoted(raw_key)
                    )
                    return key, after[1:].strip()
                return None
        return None
    for idx, ch in enumerate(clean):
        if ch == ":" and (idx + 1 == len(clean) or clean[idx + 1].isspace()):
            return clean[:idx].strip(), clean[idx + 1 :].strip()
    return None


def _split_yaml_flow_container(raw: str, open_ch: str, close_ch: str) -> list[str] | None:
    """Validate balanced `[...]` / `{...}` flow delimiters and split top-level comma items."""
    inner = _strip_yaml_comment(raw).strip()
    if len(inner) < 2 or inner[0] != open_ch or inner[-1] != close_ch:
        return None
    items: list[str] = []
    stack: list[str] = []
    matching = {"}": "{", "]": "["}
    start = 1
    in_quote: str | None = None
    escaped = False
    can_start_quote = True
    just_closed_quote = False
    n = len(inner)

    for idx, ch in enumerate(inner):
        if escaped:
            escaped = False
            continue
        if in_quote:
            if in_quote == '"' and ch == "\\":
                escaped = True
            elif ch == in_quote:
                if in_quote == "'" and idx + 1 < n and inner[idx + 1] == "'":
                    escaped = True
                else:
                    in_quote = None
                    just_closed_quote = True
            continue
        if ch.isspace():
            continue
        if ch in {"'", '"'} and can_start_quote:
            in_quote = ch
            can_start_quote = False
            just_closed_quote = False
            continue
        if ch in "{[":
            stack.append(ch)
            can_start_quote = True
            just_closed_quote = False
            continue
        if ch in "}]":
            if not stack or stack[-1] != matching[ch]:
                return None
            stack.pop()
            if not stack:
                if idx != n - 1:
                    return None
                tail = inner[start:idx].strip()
                if tail:
                    items.append(tail)
                return items
            can_start_quote = False
            just_closed_quote = False
            continue
        if ch == ",":
            if len(stack) == 1:
                item = inner[start:idx].strip()
                if item:
                    items.append(item)
                start = idx + 1
            can_start_quote = True
            just_closed_quote = False
            continue
        if ch == ":":
            next_ch = inner[idx + 1] if idx + 1 < n else ""
            if just_closed_quote or not next_ch or next_ch.isspace() or next_ch in ",}]":
                can_start_quote = True
                just_closed_quote = False
                continue
        can_start_quote = False
        just_closed_quote = False

    return None


def _parse_inline_yaml_list(raw: str) -> list[str] | None:
    return _split_yaml_flow_container(raw, "[", "]")


def _parse_inline_yaml_mapping(raw: str) -> dict[str, str] | None:
    entries = _split_yaml_flow_container(raw, "{", "}")
    if entries is None:
        return None
    result: dict[str, str] = {}
    for entry in entries:
        parsed = _split_yaml_mapping_key(entry)
        if not parsed:
            return None
        result[parsed[0]] = parsed[1]
    return result


def _extract_inline_mapping_value(raw: str, target_key: str) -> str | None:
    parsed = _parse_inline_yaml_mapping(raw)
    if not parsed:
        return None
    return parsed.get(target_key)


def _count_inline_yaml_list(raw: str) -> int:
    items = _parse_inline_yaml_list(raw)
    return len(items) if items is not None else 0


def _block_scalar_base_indent(line: str, indent: int, clean: str) -> int | None:
    """Return the parent indentation if `clean` opens a YAML block scalar, else None."""
    if _is_yaml_list_item(clean):
        after_dash = clean[1:].strip()
        if not after_dash:
            return None
        if BLOCK_SCALAR_HEADER_RE.match(after_dash):
            return indent
        parsed = _split_yaml_mapping_key(after_dash)
        if parsed and BLOCK_SCALAR_HEADER_RE.match(parsed[1]):
            raw_after_dash = line[indent + 1 :]
            if raw_after_dash.startswith(" "):
                return indent + 1 + (len(raw_after_dash) - len(raw_after_dash.lstrip(" ")))
            return indent
        return None
    parsed = _split_yaml_mapping_key(clean)
    if parsed and BLOCK_SCALAR_HEADER_RE.match(parsed[1]):
        return indent
    return None


def _collect_flow_container(
    lines: list[str],
    start_idx: int,
    initial_text: str,
    initial_depth: int,
) -> tuple[str, int]:
    """Collect a single- or multi-line YAML flow container starting at `start_idx`."""
    buf = [initial_text]
    depth = initial_depth
    idx = start_idx
    while depth > 0 and idx + 1 < len(lines):
        idx += 1
        stripped = lines[idx].strip()
        if not stripped or stripped.startswith("#"):
            continue
        clean, depth = _scan_yaml_line(stripped, flow_depth=depth)
        if clean:
            buf.append(clean)
    return " ".join(buf), idx


@dataclass
class _YamlBlockMapping:
    child_indent: int | None
    last_content_idx: int
    children: list[tuple[int, str, str]]
    next_line_flow: tuple[int, str, int] | None


def _scan_top_level(lines: list[str]) -> tuple[list[tuple[int, str, str]], int]:
    """Return `(top_level_keys, doc_end_idx)` for the first YAML document in `lines`."""
    found: list[tuple[int, str, str]] = []
    block_scalar_indent: int | None = None
    flow_depth = 0
    for idx, line in enumerate(lines):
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
        clean, next_flow_depth = _scan_yaml_line(stripped, flow_depth=flow_depth)
        if not clean:
            continue
        if flow_depth > 0:
            flow_depth = next_flow_depth
            continue
        if indent == 0:
            if clean == "...":
                return found, idx
            if clean == "---":
                continue
            parsed = _split_yaml_mapping_key(clean)
            if parsed:
                found.append((idx, parsed[0], parsed[1]))
        bs_indent = _block_scalar_base_indent(line, indent, clean)
        if bs_indent is not None:
            block_scalar_indent = bs_indent
        else:
            flow_depth = next_flow_depth
    return found, len(lines)


def _iter_top_level_keys(lines: list[str]) -> list[tuple[int, str, str]]:
    """Return `(line_idx, key, rest)` for every top-level YAML mapping key in `lines`."""
    return _scan_top_level(lines)[0]


def _find_top_level_key(lines: list[str], target_key: str) -> tuple[int, str] | None:
    for idx, key, rest in _iter_top_level_keys(lines):
        if key == target_key:
            return idx, rest
    return None


def _scan_block_mapping_children(
    lines: list[str],
    parent_idx: int,
    *,
    parent_indent: int = 0,
) -> _YamlBlockMapping:
    """Scan direct children of a block mapping strictly constrained to `child_indent`."""
    child_indent: int | None = None
    last_content_idx = parent_idx
    children: list[tuple[int, str, str]] = []
    next_line_flow: tuple[int, str, int] | None = None
    block_scalar_indent: int | None = None
    flow_depth = 0

    for idx in range(parent_idx + 1, len(lines)):
        line = lines[idx]
        stripped = line.strip()
        if not stripped:
            continue
        indent = len(line) - len(line.lstrip(" "))
        if block_scalar_indent is not None:
            if indent > block_scalar_indent:
                last_content_idx = idx
                continue
            block_scalar_indent = None
        if stripped.startswith("#"):
            continue
        clean, next_flow_depth = _scan_yaml_line(stripped, flow_depth=flow_depth)
        if not clean:
            continue
        if flow_depth > 0:
            flow_depth = next_flow_depth
            last_content_idx = idx
            continue
        if indent <= parent_indent:
            break
        if child_indent is None and clean.startswith("{"):
            next_line_flow = (idx, clean, next_flow_depth)
            break
        last_content_idx = idx
        if child_indent is None:
            child_indent = indent
        if indent == child_indent:
            parsed = _split_yaml_mapping_key(clean)
            if parsed:
                children.append((idx, parsed[0], parsed[1]))
        bs_indent = _block_scalar_base_indent(line, indent, clean)
        if bs_indent is not None:
            block_scalar_indent = bs_indent
        else:
            flow_depth = next_flow_depth

    return _YamlBlockMapping(
        child_indent=child_indent,
        last_content_idx=last_content_idx,
        children=children,
        next_line_flow=next_line_flow,
    )


def _count_apm_dependencies(apm_path: Path) -> int | None:
    try:
        lines = apm_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None

    count = 0
    for dep_idx, key, dep_rest in _iter_top_level_keys(lines):
        if key not in {"dependencies", "devDependencies"}:
            continue
        if dep_rest.startswith("{"):
            _, init_depth = _scan_yaml_line(dep_rest, flow_depth=0)
            joined, _ = _collect_flow_container(lines, dep_idx, dep_rest, init_depth)
            apm_val = _extract_inline_mapping_value(joined, "apm")
            if apm_val:
                count += _count_inline_yaml_list(apm_val)
            continue
        if dep_rest != "":
            continue
        block = _scan_block_mapping_children(lines, dep_idx, parent_indent=0)
        if block.next_line_flow is not None:
            flow_start, flow_clean, init_depth = block.next_line_flow
            joined, _ = _collect_flow_container(lines, flow_start, flow_clean, init_depth)
            apm_val = _extract_inline_mapping_value(joined, "apm")
            if apm_val:
                count += _count_inline_yaml_list(apm_val)
            continue
        if block.child_indent is None:
            continue
        for child_idx, child_key, child_rest in block.children:
            if child_key == "apm":
                section = _parse_yaml_sequence_section(
                    lines, child_idx, block.child_indent, child_rest
                )
                count += len(section.entries)
    return count


@dataclass
class _YamlSeqSection:
    header_idx: int
    header_indent: int
    header_rest: str
    is_flow: bool
    flow_valid: bool
    flow_end_idx: int | None
    flow_items: list[str]
    block_item_indent: int | None
    last_content_idx: int
    entries: list[dict[str, str] | str]


def _parse_flow_sequence_entries(raw_items: list[str]) -> list[dict[str, str] | str]:
    entries: list[dict[str, str] | str] = []
    for item in raw_items:
        parsed_map = _parse_inline_yaml_mapping(item)
        if parsed_map is not None:
            entries.append({k: _strip_quotes(v) for k, v in parsed_map.items()})
        else:
            entries.append(_strip_quotes(item))
    return entries


def _parse_yaml_sequence_section(
    lines: list[str],
    header_idx: int,
    header_indent: int,
    header_rest: str,
) -> _YamlSeqSection:
    """Parse a YAML mapping key's sequence value (block, compact, inline/multiline flow, or null)."""
    if header_rest.startswith("["):
        _, init_depth = _scan_yaml_line(header_rest, flow_depth=0)
        joined, end_idx = _collect_flow_container(lines, header_idx, header_rest, init_depth)
        parsed_items = _parse_inline_yaml_list(joined)
        raw_items = parsed_items or []
        return _YamlSeqSection(
            header_idx=header_idx,
            header_indent=header_indent,
            header_rest=header_rest,
            is_flow=True,
            flow_valid=parsed_items is not None,
            flow_end_idx=end_idx,
            flow_items=raw_items,
            block_item_indent=None,
            last_content_idx=end_idx,
            entries=_parse_flow_sequence_entries(raw_items),
        )

    if header_rest != "":
        return _YamlSeqSection(
            header_idx=header_idx,
            header_indent=header_indent,
            header_rest=header_rest,
            is_flow=False,
            flow_valid=True,
            flow_end_idx=None,
            flow_items=[],
            block_item_indent=None,
            last_content_idx=header_idx,
            entries=[],
        )

    entries: list[dict[str, str] | str] = []
    block_item_indent: int | None = None
    last_content_idx = header_idx
    block_scalar_indent: int | None = None
    item_flow_depth = 0
    item_flow_buf: list[str] = []
    skip_flow_depth = 0
    cur_map: dict[str, str] | None = None
    cur_key_indent: int | None = None

    def flush_cur() -> None:
        nonlocal cur_map, cur_key_indent
        if cur_map is not None:
            entries.append(cur_map)
            cur_map = None
            cur_key_indent = None

    for idx in range(header_idx + 1, len(lines)):
        line = lines[idx]
        stripped = line.strip()
        if not stripped:
            continue
        indent = len(line) - len(line.lstrip(" "))
        if block_scalar_indent is not None:
            if indent > block_scalar_indent:
                last_content_idx = idx
                continue
            block_scalar_indent = None
        if stripped.startswith("#"):
            continue

        active_depth = item_flow_depth if item_flow_buf else skip_flow_depth
        clean, next_depth = _scan_yaml_line(stripped, flow_depth=active_depth)
        if not clean:
            continue

        if item_flow_buf:
            item_flow_buf.append(clean)
            item_flow_depth = next_depth
            last_content_idx = idx
            if item_flow_depth == 0:
                joined = " ".join(item_flow_buf)
                parsed_map = _parse_inline_yaml_mapping(joined)
                if parsed_map is not None:
                    entries.append({k: _strip_quotes(v) for k, v in parsed_map.items()})
                else:
                    entries.append(_strip_quotes(joined))
                item_flow_buf = []
            continue

        if skip_flow_depth > 0:
            skip_flow_depth = next_depth
            last_content_idx = idx
            continue

        if block_item_indent is None and indent > header_indent and clean.startswith("["):
            joined, end_idx = _collect_flow_container(lines, idx, clean, next_depth)
            parsed_items = _parse_inline_yaml_list(joined)
            raw_items = parsed_items or []
            return _YamlSeqSection(
                header_idx=header_idx,
                header_indent=header_indent,
                header_rest=header_rest,
                is_flow=True,
                flow_valid=parsed_items is not None,
                flow_end_idx=end_idx,
                flow_items=raw_items,
                block_item_indent=None,
                last_content_idx=end_idx,
                entries=_parse_flow_sequence_entries(raw_items),
            )

        is_list_item = _is_yaml_list_item(clean)
        if (
            indent < header_indent
            or (indent == header_indent and not is_list_item)
            or (block_item_indent is not None and indent < block_item_indent)
            or (block_item_indent is not None and indent == block_item_indent and not is_list_item)
            or (block_item_indent is None and not is_list_item)
        ):
            break

        last_content_idx = idx

        if is_list_item and (block_item_indent is None or indent == block_item_indent):
            flush_cur()
            if block_item_indent is None:
                block_item_indent = indent
            after_dash = clean[1:].strip()
            if not after_dash:
                cur_map = {}
                cur_key_indent = None
            elif after_dash.startswith("{"):
                if next_depth == 0:
                    parsed_map = _parse_inline_yaml_mapping(after_dash)
                    if parsed_map is not None:
                        entries.append({k: _strip_quotes(v) for k, v in parsed_map.items()})
                    else:
                        entries.append(_strip_quotes(after_dash))
                else:
                    item_flow_buf = [after_dash]
                    item_flow_depth = next_depth
            elif BLOCK_SCALAR_HEADER_RE.match(after_dash):
                block_scalar_indent = indent
                entries.append("")
            else:
                parsed = _split_yaml_mapping_key(after_dash)
                if parsed:
                    k, v = parsed
                    cur_map = {k: _strip_quotes(v)}
                    raw_after_dash = line[indent + 1 :]
                    if raw_after_dash.startswith(" "):
                        cur_key_indent = indent + 1 + (
                            len(raw_after_dash) - len(raw_after_dash.lstrip(" "))
                        )
                    else:
                        cur_key_indent = None
                    if BLOCK_SCALAR_HEADER_RE.match(v):
                        block_scalar_indent = cur_key_indent if cur_key_indent is not None else indent
                    else:
                        skip_flow_depth = next_depth
                else:
                    entries.append(_strip_quotes(after_dash))
                    skip_flow_depth = next_depth
            continue

        if cur_map is not None:
            if cur_key_indent is None and not is_list_item:
                cur_key_indent = indent
            if cur_key_indent is not None and indent == cur_key_indent and not is_list_item:
                if not cur_map and clean.startswith("{"):
                    cur_map = None
                    cur_key_indent = None
                    if next_depth == 0:
                        parsed_map = _parse_inline_yaml_mapping(clean)
                        if parsed_map is not None:
                            entries.append({k: _strip_quotes(v) for k, v in parsed_map.items()})
                        else:
                            entries.append(_strip_quotes(clean))
                    else:
                        item_flow_buf = [clean]
                        item_flow_depth = next_depth
                    continue
                if not cur_map and BLOCK_SCALAR_HEADER_RE.match(clean):
                    cur_map = None
                    cur_key_indent = None
                    block_scalar_indent = indent
                    entries.append("")
                    continue
                parsed = _split_yaml_mapping_key(clean)
                if parsed:
                    k, v = parsed
                    cur_map[k] = _strip_quotes(v)
                    if BLOCK_SCALAR_HEADER_RE.match(v):
                        block_scalar_indent = indent
                    else:
                        skip_flow_depth = next_depth
                    continue
                if not cur_map:
                    cur_map = None
                    cur_key_indent = None
                    entries.append(_strip_quotes(clean))
                    skip_flow_depth = next_depth
                    continue

        bs_indent = _block_scalar_base_indent(line, indent, clean)
        if bs_indent is not None:
            block_scalar_indent = bs_indent
        else:
            skip_flow_depth = next_depth

    flush_cur()
    return _YamlSeqSection(
        header_idx=header_idx,
        header_indent=header_indent,
        header_rest=header_rest,
        is_flow=False,
        flow_valid=True,
        flow_end_idx=None,
        flow_items=[],
        block_item_indent=block_item_indent,
        last_content_idx=last_content_idx,
        entries=entries,
    )


def _format_block_mapping_item(item_indent: int, pairs: list[tuple[str, str]]) -> list[str]:
    item_prefix = " " * item_indent
    cont_prefix = " " * (item_indent + 2)
    out = [f"{item_prefix}- {pairs[0][0]}: {pairs[0][1]}"]
    for key, val in pairs[1:]:
        out.append(f"{cont_prefix}{key}: {val}")
    return out


def _append_to_yaml_sequence(
    lines: list[str],
    section: _YamlSeqSection,
    header_key: str,
    pairs: list[tuple[str, str]],
) -> None:
    if section.is_flow and section.flow_end_idx is not None:
        if not section.flow_valid:
            raise ValueError(f"malformed or unclosed inline flow list for {header_key!r}")
        item_indent = section.header_indent + 2
        replacement = [f"{' ' * section.header_indent}{header_key}:"]
        for raw_item in section.flow_items:
            replacement.append(f"{' ' * item_indent}- {raw_item}")
        replacement.extend(_format_block_mapping_item(item_indent, pairs))
        lines[section.header_idx : section.flow_end_idx + 1] = replacement
        return

    if section.header_rest not in YAML_NULL_VALUES:
        raise ValueError(
            f"unsupported non-sequence value {section.header_rest!r} for {header_key!r}"
        )
    if section.header_rest != "":
        lines[section.header_idx] = f"{' ' * section.header_indent}{header_key}:"
    item_indent = (
        section.block_item_indent
        if section.block_item_indent is not None
        else section.header_indent + 2
    )
    insert_at = section.last_content_idx + 1
    lines[insert_at:insert_at] = _format_block_mapping_item(item_indent, pairs)


def _has_marketplace_entry(entries: list[dict[str, str] | str], marketplace: str) -> bool:
    return any(isinstance(entry, dict) and entry.get("name") == marketplace for entry in entries)


def _has_apm_entry(
    entries: list[dict[str, str] | str],
    name: str,
    marketplace: str,
) -> bool:
    shorthand = f"{name}@{marketplace}"
    for entry in entries:
        if isinstance(entry, dict):
            if entry.get("name") == name and entry.get("marketplace") == marketplace:
                return True
        elif entry == shorthand:
            return True
    return False


def _expand_flow_dependencies_map(
    lines: list[str],
    dep_idx: int,
    flow_start_idx: int,
    initial_text: str,
    initial_depth: int,
    name: str,
    marketplace: str,
    apm_pairs: list[tuple[str, str]],
) -> bool:
    joined, end_idx = _collect_flow_container(lines, flow_start_idx, initial_text, initial_depth)
    dep_map = _parse_inline_yaml_mapping(joined)
    if dep_map is None:
        raise ValueError("malformed or unclosed inline flow mapping for 'dependencies'")
    apm_raw = dep_map.get("apm", "")
    if apm_raw in YAML_NULL_VALUES:
        existing_raw_items: list[str] = []
    else:
        parsed_items = _parse_inline_yaml_list(apm_raw)
        if parsed_items is None:
            raise ValueError(f"unsupported or malformed inline 'dependencies.apm' value: {apm_raw!r}")
        existing_raw_items = parsed_items
    if _has_apm_entry(_parse_flow_sequence_entries(existing_raw_items), name, marketplace):
        return False
    replacement = ["dependencies:"]
    for k, v in dep_map.items():
        if k != "apm":
            replacement.append(f"  {_format_yaml_key(k)}: {v}")
    replacement.append("  apm:")
    for raw_item in existing_raw_items:
        replacement.append(f"    - {raw_item}")
    replacement.extend(_format_block_mapping_item(4, apm_pairs))
    lines[dep_idx : end_idx + 1] = replacement
    return True


def ensure_apm_catalog_entry(
    text: str,
    name: str,
    *,
    marketplace: str = "agent-skills",
    source: str = "t-silvers/agent-skills",
) -> tuple[str, bool]:
    """Declaratively ensure `marketplaces` and `dependencies.apm` include `name` from `marketplace`.

    Returns (updated_yaml_text, changed). Preserves existing indentation (including compact YAML),
    handles inline/multiline flow containers, constrains `dependencies:` scans to direct children,
    and detects duplicates regardless of key ordering or inline comments.
    """
    lines = text.splitlines()
    changed = False

    # Pass 1: ensure marketplaces includes `marketplace`
    mkt_found = _find_top_level_key(lines, "marketplaces")
    mkt_pairs = [("name", marketplace), ("source", source)]
    if mkt_found is None:
        mkt_block = ["marketplaces:"] + _format_block_mapping_item(2, mkt_pairs)
        dep_found = _find_top_level_key(lines, "dependencies")
        insert_at = dep_found[0] if dep_found is not None else _scan_top_level(lines)[1]
        lines[insert_at:insert_at] = mkt_block
        changed = True
    else:
        mkt_idx, mkt_rest = mkt_found
        mkt_section = _parse_yaml_sequence_section(lines, mkt_idx, 0, mkt_rest)
        if not _has_marketplace_entry(mkt_section.entries, marketplace):
            _append_to_yaml_sequence(lines, mkt_section, "marketplaces", mkt_pairs)
            changed = True

    # Pass 2: ensure dependencies.apm includes { name, marketplace }
    apm_pairs = [("name", name), ("marketplace", marketplace)]
    dep_found = _find_top_level_key(lines, "dependencies")
    if dep_found is None:
        insert_at = _scan_top_level(lines)[1]
        lines[insert_at:insert_at] = [
            "dependencies:",
            "  apm:",
            *_format_block_mapping_item(4, apm_pairs),
        ]
        changed = True
    else:
        dep_idx, dep_rest = dep_found
        if dep_rest.startswith("{"):
            _, init_depth = _scan_yaml_line(dep_rest, flow_depth=0)
            if _expand_flow_dependencies_map(
                lines, dep_idx, dep_idx, dep_rest, init_depth, name, marketplace, apm_pairs
            ):
                changed = True
        elif dep_rest in YAML_NULL_VALUES and dep_rest != "":
            lines[dep_idx : dep_idx + 1] = [
                "dependencies:",
                "  apm:",
                *_format_block_mapping_item(4, apm_pairs),
            ]
            changed = True
        elif dep_rest == "":
            block = _scan_block_mapping_children(lines, dep_idx, parent_indent=0)
            if block.next_line_flow is not None:
                flow_start, flow_clean, init_depth = block.next_line_flow
                if _expand_flow_dependencies_map(
                    lines, dep_idx, flow_start, flow_clean, init_depth, name, marketplace, apm_pairs
                ):
                    changed = True
            else:
                apm_match = next(
                    ((idx, rest) for idx, key, rest in block.children if key == "apm"),
                    None,
                )
                if apm_match is not None and block.child_indent is not None:
                    apm_idx, apm_rest = apm_match
                    apm_section = _parse_yaml_sequence_section(
                        lines, apm_idx, block.child_indent, apm_rest
                    )
                    if not _has_apm_entry(apm_section.entries, name, marketplace):
                        _append_to_yaml_sequence(lines, apm_section, "apm", apm_pairs)
                        changed = True
                else:
                    apm_indent = block.child_indent if block.child_indent is not None else 2
                    insert_at = block.last_content_idx + 1
                    lines[insert_at:insert_at] = [
                        f"{' ' * apm_indent}apm:",
                        *_format_block_mapping_item(apm_indent + 2, apm_pairs),
                    ]
                    changed = True
        else:
            raise ValueError(f"unsupported non-mapping value {dep_rest!r} for 'dependencies'")

    if not changed:
        return text, False
    return "\n".join(lines) + "\n", True


def parse_meta_bundle_manifest(
    text: str,
    *,
    label: str = "apm.yml",
) -> tuple[dict[str, str], list[dict[str, str]], list[str]]:
    """Parse and structurally validate a pure meta-bundle `plugins/<name>/apm.yml` manifest.

    Returns (top_keys, apm_dep_entries, errors).
    """
    lines = text.splitlines()
    top_keys: dict[str, str] = {}
    deps: list[dict[str, str]] = []
    errors: list[str] = []

    in_deps = False
    deps_child_indent: int | None = None
    in_disallowed_dep_sibling = False
    apm_indent: int | None = None
    item_indent: int | None = None
    cur: dict[str, str] | None = None
    cur_key_indent: int | None = None
    block_scalar_key: str | None = None
    block_scalar_indent: int | None = None
    block_scalar_buf: list[str] = []
    flow_kind: str | None = None  # "apm_list" | "deps_map" | "item_map"
    flow_start_lineno = 0
    flow_buf: list[str] = []
    flow_depth = 0
    ignored_flow_depth = 0

    def flush_cur() -> None:
        nonlocal cur, cur_key_indent
        if cur is not None:
            deps.append(cur)
            cur = None
            cur_key_indent = None

    def flush_block_scalar() -> None:
        nonlocal block_scalar_key, block_scalar_indent, block_scalar_buf
        if block_scalar_key is not None:
            top_keys[block_scalar_key] = " ".join(block_scalar_buf)
        block_scalar_key = None
        block_scalar_indent = None
        block_scalar_buf = []

    def consume_inline_apm_list(raw_list: str, lineno: int) -> None:
        items = _parse_inline_yaml_list(raw_list)
        if items is None:
            errors.append(f"{label}:{lineno}: malformed inline apm list {raw_list!r}")
            return
        for raw_item in items:
            parsed_map = _parse_inline_yaml_mapping(raw_item)
            if parsed_map is None:
                errors.append(f"{label}:{lineno}: malformed inline entry {raw_item!r}")
            else:
                deps.append({k: _strip_quotes(v) for k, v in parsed_map.items()})

    def consume_inline_deps_map(raw_map: str, lineno: int) -> None:
        parsed_map = _parse_inline_yaml_mapping(raw_map)
        if parsed_map is None:
            errors.append(f"{label}:{lineno}: malformed inline dependencies mapping {raw_map!r}")
            return
        for k, v in parsed_map.items():
            if k != "apm":
                errors.append(f"{label}:{lineno}: disallowed dependencies key {k!r}")
            else:
                consume_inline_apm_list(v, lineno)

    for lineno, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped:
            continue
        indent = len(line) - len(line.lstrip(" "))
        if block_scalar_indent is not None:
            if indent > block_scalar_indent:
                if block_scalar_key is not None:
                    block_scalar_buf.append(stripped)
                continue
            flush_block_scalar()
        if stripped.startswith("#"):
            continue

        active_depth = flow_depth if flow_kind is not None else ignored_flow_depth
        clean, next_depth = _scan_yaml_line(stripped, flow_depth=active_depth)
        if not clean:
            continue

        if flow_kind is not None:
            flow_buf.append(clean)
            flow_depth = next_depth
            if flow_depth == 0:
                joined = " ".join(flow_buf)
                if flow_kind == "apm_list":
                    consume_inline_apm_list(joined, flow_start_lineno)
                elif flow_kind == "deps_map":
                    consume_inline_deps_map(joined, flow_start_lineno)
                elif flow_kind == "item_map":
                    parsed_map = _parse_inline_yaml_mapping(joined)
                    if parsed_map is None:
                        errors.append(
                            f"{label}:{flow_start_lineno}: malformed inline entry {joined!r}"
                        )
                    else:
                        deps.append({k: _strip_quotes(v) for k, v in parsed_map.items()})
                flow_kind = None
                flow_buf = []
            continue

        if ignored_flow_depth > 0:
            ignored_flow_depth = next_depth
            continue

        if indent == 0:
            flush_cur()
            in_deps = False
            deps_child_indent = None
            in_disallowed_dep_sibling = False
            apm_indent = None
            item_indent = None
            if clean == "---":
                continue
            if clean == "...":
                break
            parsed = _split_yaml_mapping_key(clean)
            if not parsed:
                errors.append(f"{label}:{lineno}: malformed top-level line")
                ignored_flow_depth = next_depth
                continue
            k, v = parsed
            if k not in META_BUNDLE_ALLOWED_TOP_KEYS:
                errors.append(f"{label}:{lineno}: disallowed top-level key {k!r} in pure meta-bundle")
            if k == "dependencies":
                top_keys[k] = ""
                if not v:
                    in_deps = True
                elif v.startswith("{"):
                    if next_depth == 0:
                        consume_inline_deps_map(v, lineno)
                    else:
                        flow_kind = "deps_map"
                        flow_start_lineno = lineno
                        flow_buf = [v]
                        flow_depth = next_depth
                else:
                    errors.append(f"{label}:{lineno}: unexpected dependencies value {v!r}")
                    ignored_flow_depth = next_depth
            elif BLOCK_SCALAR_HEADER_RE.match(v):
                block_scalar_key = k
                block_scalar_indent = indent
                block_scalar_buf = []
            else:
                top_keys[k] = _strip_quotes(v)
                ignored_flow_depth = next_depth
            continue

        if not in_deps:
            bs_indent = _block_scalar_base_indent(line, indent, clean)
            if bs_indent is not None:
                block_scalar_key = None
                block_scalar_indent = bs_indent
            else:
                ignored_flow_depth = next_depth
            continue

        if deps_child_indent is None and clean.startswith("{"):
            if next_depth == 0:
                consume_inline_deps_map(clean, lineno)
            else:
                flow_kind = "deps_map"
                flow_start_lineno = lineno
                flow_buf = [clean]
                flow_depth = next_depth
            in_deps = False
            continue

        if deps_child_indent is None:
            deps_child_indent = indent

        is_list_item = _is_yaml_list_item(clean)
        if apm_indent is not None and (
            indent < apm_indent
            or (indent == apm_indent and not is_list_item)
            or (item_indent is not None and indent < item_indent)
            or (item_indent is not None and indent == item_indent and not is_list_item)
        ):
            flush_cur()
            apm_indent = None
            item_indent = None

        if apm_indent is None:
            if indent == deps_child_indent:
                if is_list_item and in_disallowed_dep_sibling:
                    bs_indent = _block_scalar_base_indent(line, indent, clean)
                    if bs_indent is not None:
                        block_scalar_key = None
                        block_scalar_indent = bs_indent
                    else:
                        ignored_flow_depth = next_depth
                    continue
                parsed = _split_yaml_mapping_key(clean)
                if parsed and parsed[0] == "apm":
                    in_disallowed_dep_sibling = False
                    rest = parsed[1]
                    if not rest:
                        apm_indent = indent
                        item_indent = None
                    elif rest.startswith("["):
                        if next_depth == 0:
                            consume_inline_apm_list(rest, lineno)
                        else:
                            flow_kind = "apm_list"
                            flow_start_lineno = lineno
                            flow_buf = [rest]
                            flow_depth = next_depth
                    else:
                        errors.append(f"{label}:{lineno}: unexpected apm value {rest!r}")
                        ignored_flow_depth = next_depth
                    continue
                in_disallowed_dep_sibling = True
                errors.append(f"{label}:{lineno}: disallowed dependencies key {clean!r}")
            elif not in_disallowed_dep_sibling:
                errors.append(f"{label}:{lineno}: unexpected line {clean!r}")
            bs_indent = _block_scalar_base_indent(line, indent, clean)
            if bs_indent is not None:
                block_scalar_key = None
                block_scalar_indent = bs_indent
            else:
                ignored_flow_depth = next_depth
            continue

        if item_indent is None and clean.startswith("["):
            if next_depth == 0:
                consume_inline_apm_list(clean, lineno)
            else:
                flow_kind = "apm_list"
                flow_start_lineno = lineno
                flow_buf = [clean]
                flow_depth = next_depth
            apm_indent = None
            continue

        if is_list_item and (item_indent is None or indent == item_indent):
            flush_cur()
            if item_indent is None:
                item_indent = indent
            after_dash = clean[1:].strip()
            if not after_dash:
                cur = {}
                cur_key_indent = None
            elif after_dash.startswith("{"):
                if next_depth == 0:
                    parsed_map = _parse_inline_yaml_mapping(after_dash)
                    if parsed_map is None:
                        errors.append(f"{label}:{lineno}: malformed inline entry {clean!r}")
                    else:
                        deps.append({k: _strip_quotes(v) for k, v in parsed_map.items()})
                else:
                    flow_kind = "item_map"
                    flow_start_lineno = lineno
                    flow_buf = [after_dash]
                    flow_depth = next_depth
            else:
                parsed = _split_yaml_mapping_key(after_dash)
                if not parsed:
                    errors.append(f"{label}:{lineno}: non-mapping dependency {clean!r}")
                    ignored_flow_depth = next_depth
                else:
                    ek, ev = parsed
                    cur = {ek: _strip_quotes(ev)}
                    raw_after_dash = line[indent + 1 :]
                    if raw_after_dash.startswith(" "):
                        cur_key_indent = indent + 1 + (
                            len(raw_after_dash) - len(raw_after_dash.lstrip(" "))
                        )
                    else:
                        cur_key_indent = None
                    bs_indent = _block_scalar_base_indent(line, indent, clean)
                    if bs_indent is not None:
                        block_scalar_key = None
                        block_scalar_indent = bs_indent
                    else:
                        ignored_flow_depth = next_depth
            continue

        if cur is not None and not is_list_item:
            if cur_key_indent is None:
                cur_key_indent = indent
            if indent == cur_key_indent:
                if not cur and clean.startswith("{"):
                    cur = None
                    cur_key_indent = None
                    if next_depth == 0:
                        parsed_map = _parse_inline_yaml_mapping(clean)
                        if parsed_map is None:
                            errors.append(f"{label}:{lineno}: malformed inline entry {clean!r}")
                        else:
                            deps.append({k: _strip_quotes(v) for k, v in parsed_map.items()})
                    else:
                        flow_kind = "item_map"
                        flow_start_lineno = lineno
                        flow_buf = [clean]
                        flow_depth = next_depth
                    continue
                parsed = _split_yaml_mapping_key(clean)
                if parsed:
                    ek, ev = parsed
                    cur[ek] = _strip_quotes(ev)
                    bs_indent = _block_scalar_base_indent(line, indent, clean)
                    if bs_indent is not None:
                        block_scalar_key = None
                        block_scalar_indent = bs_indent
                    else:
                        ignored_flow_depth = next_depth
                    continue
                if not cur:
                    cur = None
                    cur_key_indent = None

        errors.append(f"{label}:{lineno}: unexpected line {clean!r}")
        ignored_flow_depth = next_depth

    flush_block_scalar()
    flush_cur()
    if flow_kind is not None:
        errors.append(f"{label}:{flow_start_lineno}: unclosed flow container")
    elif ignored_flow_depth > 0:
        errors.append(f"{label}:{len(lines)}: unclosed flow container")
    return top_keys, deps, errors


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
