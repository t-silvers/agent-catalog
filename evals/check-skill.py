"""Validate one authored skill's relative Markdown links and eval dataset."""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")


def nonblank(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def check_links(skill_dir: Path) -> None:
    skill_root = skill_dir.resolve()
    for md_file in sorted(skill_dir.rglob("*.md")):
        in_fence = False
        for lineno, line in enumerate(md_file.read_text(encoding="utf-8").splitlines(), 1):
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
                resolved = (md_file.parent / path_part).resolve()
                if not resolved.exists():
                    rel = md_file.relative_to(ROOT)
                    raise ValueError(f"{rel}:{lineno}: broken link target {target!r}")
                if not resolved.is_relative_to(skill_root):
                    rel = md_file.relative_to(ROOT)
                    raise ValueError(f"{rel}:{lineno}: link escapes skill bundle: {target!r}")


def check_evals(skill_name: str, evals_dir: Path) -> None:
    dataset_path = evals_dir / "evals.json"
    if not dataset_path.is_file():
        raise ValueError(f"missing {dataset_path.relative_to(ROOT)}")

    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    if not isinstance(dataset, dict) or dataset.get("skill_name") != skill_name:
        raise ValueError(f"skill_name must equal {skill_name!r}")

    cases = dataset.get("evals")
    if not isinstance(cases, list):
        raise ValueError("evals must be a list")

    files_root = (evals_dir / "files").resolve()
    has_files = (evals_dir / "files").exists()
    seen_ids: set[str] = set()

    for idx, case in enumerate(cases):
        if not isinstance(case, dict):
            raise ValueError(f"evals[{idx}]: expected object")
        case_id = case.get("id")
        if not nonblank(case_id):
            raise ValueError(f"evals[{idx}].id: expected nonblank string")
        if case_id in seen_ids:
            raise ValueError(f"evals[{idx}].id: duplicate ID {case_id!r}")
        seen_ids.add(case_id)

        for field in ("prompt", "expected_output"):
            if not nonblank(case.get(field)):
                raise ValueError(f"{case_id}.{field}: expected nonblank string")

        assertions = case.get("assertions")
        if not isinstance(assertions, list) or not assertions or not all(nonblank(a) for a in assertions):
            raise ValueError(f"{case_id}.assertions: expected non-empty list of strings")

        files = case.get("files")
        if files is None:
            if has_files:
                raise ValueError(f"{case_id}.files: declare inputs explicitly or use []")
            continue
        if not isinstance(files, list) or not all(isinstance(f, str) for f in files):
            raise ValueError(f"{case_id}.files: expected list of path strings")

        for ref in files:
            rel = Path(ref)
            if rel.parts[:1] != ("files",) or len(rel.parts) < 2 or ".." in rel.parts:
                raise ValueError(f"{case_id}.files: {ref!r} must stay under files/")
            target = (evals_dir / rel).resolve()
            if not target.is_relative_to(files_root) or not target.exists():
                raise ValueError(f"{case_id}.files: missing fixture {ref!r}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", help="skill name (e.g. taskfile-authoring)")
    name = parser.parse_args().name.strip("/").removeprefix("skills/")

    skill_dir = ROOT / "skills" / name
    evals_dir = ROOT / "evals" / name
    if not (skill_dir / "SKILL.md").is_file():
        sys.exit(f"Missing skill: skills/{name}/SKILL.md")

    try:
        check_links(skill_dir)
        check_evals(name, evals_dir)
    except (OSError, ValueError, json.JSONDecodeError) as err:
        sys.exit(f"{name}: {err}")


if __name__ == "__main__":
    main()
