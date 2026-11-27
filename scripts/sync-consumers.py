#!/usr/bin/env python3
"""Check or refresh downstream APM consumer repositories for this catalog."""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRUNE_DIRS = frozenset(
    {
        ".agents",
        ".apm-local",
        ".codex",
        ".git",
        ".promptfoo",
        ".pytest_cache",
        ".ruff_cache",
        ".task",
        ".venv",
        "__pycache__",
        "apm_modules",
        "data",
        "dist",
        "node_modules",
        "target",
        "tmp",
        "venv",
    }
)


def default_catalog_source(catalog_root: Path = ROOT) -> str:
    """Read '<owner>/<name>' from root apm.yml without third-party YAML deps."""
    text = (catalog_root / "apm.yml").read_text(encoding="utf-8")
    name_match = re.search(r"^name:\s*['\"]?([^\s'\"]+)['\"]?", text, re.MULTILINE)
    owner_match = re.search(
        r"^marketplace:\s*\n(?:[ \t]+.*\n)*?[ \t]+owner:\s*\n[ \t]+name:\s*['\"]?([^\s'\"]+)['\"]?",
        text,
        re.MULTILINE,
    )
    if not name_match or not owner_match:
        raise ValueError(f"Could not determine catalog owner/name from {catalog_root / 'apm.yml'}")
    return f"{owner_match.group(1)}/{name_match.group(1)}"


def is_consumer_manifest(manifest: Path, catalog_source: str, catalog_root: Path) -> bool:
    """Return True when manifest belongs to a downstream repo consuming catalog_source."""
    repo_dir = manifest.parent.resolve()
    resolved_catalog = catalog_root.resolve()
    if repo_dir == resolved_catalog or repo_dir.is_relative_to(resolved_catalog):
        return False
    try:
        text = manifest.read_text(encoding="utf-8")
    except OSError:
        return False
    source_re = re.compile(
        rf"^\s*source:\s*['\"]?(?:https://github\.com/)?{re.escape(catalog_source)}(?:\.git)?['\"]?\s*(?:#.*)?$",
        re.MULTILINE,
    )
    return bool(source_re.search(text))


def discover_consumers(
    roots: list[Path],
    catalog_source: str,
    *,
    catalog_root: Path = ROOT,
    max_depth: int = 4,
) -> list[Path]:
    """Find downstream repos under roots whose apm.yml references catalog_source."""
    found: set[Path] = set()
    for raw_root in roots:
        base = raw_root.expanduser().resolve()
        if not base.is_dir():
            continue
        base_depth = len(base.parts)
        for dirpath, dirnames, filenames in os.walk(base):
            current = Path(dirpath)
            depth = len(current.parts) - base_depth
            dirnames[:] = sorted(
                d for d in dirnames if d not in PRUNE_DIRS and not d.startswith(".")
            )
            if "apm.yml" in filenames:
                manifest = current / "apm.yml"
                if is_consumer_manifest(manifest, catalog_source, catalog_root):
                    found.add(current.resolve())
                # Do not recurse inside a matched APM repo looking for nested bundles.
                if current.resolve() == catalog_root.resolve() or current.resolve() in found:
                    dirnames.clear()
                    continue
            if depth >= max_depth:
                dirnames.clear()
    return sorted(found)


def is_dirty_git_repo(repo_dir: Path) -> bool:
    """Return True if repo_dir is inside a Git worktree with uncommitted changes."""
    check = subprocess.run(
        ["git", "-C", str(repo_dir), "rev-parse", "--is-inside-work-tree"],
        capture_output=True,
        text=True,
        check=False,
    )
    if check.returncode != 0 or check.stdout.strip() != "true":
        return False
    status = subprocess.run(
        ["git", "-C", str(repo_dir), "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=False,
    )
    return bool(status.stdout.strip())


def run_consumer(
    repo_dir: Path,
    mode: str,
    *,
    apm_bin: str = "apm",
    allow_dirty: bool = False,
    dry_run: bool = False,
    extra_args: list[str] | None = None,
) -> str:
    """Run outdated/update in one consumer repo and return outcome status."""
    extras = extra_args or []
    print(f"==> {repo_dir}")

    if mode == "outdated":
        if not (repo_dir / "apm.lock.yaml").is_file():
            print("  [NEEDS BOOTSTRAP] apm.lock.yaml missing (run `apm install` first)")
            return "needs_bootstrap"
        proc = subprocess.run([apm_bin, "outdated", *extras], cwd=repo_dir, check=False)
        return "ok" if proc.returncode == 0 else "failed"

    if not allow_dirty and is_dirty_git_repo(repo_dir):
        print("  [SKIP dirty] working tree has uncommitted changes (pass --allow-dirty to override)")
        return "skipped_dirty"

    has_lock = (repo_dir / "apm.lock.yaml").is_file()
    cmd = [apm_bin, "update", "--yes"] if has_lock else [apm_bin, "install"]
    if dry_run:
        cmd.append("--dry-run")
    cmd.extend(extras)

    if dry_run and not has_lock:
        print(f"  [DRY-RUN bootstrap] {' '.join(cmd)}")
        return "bootstrapped"

    proc = subprocess.run(cmd, cwd=repo_dir, check=False)
    if proc.returncode != 0:
        return "failed"
    return "updated" if has_lock else "bootstrapped"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("outdated", "update"))
    parser.add_argument(
        "--project",
        action="append",
        default=[],
        help="Explicit consumer project directory (repeatable).",
    )
    parser.add_argument(
        "--roots",
        default="",
        help="Colon-separated root directories to scan for consumer apm.yml files "
        "(falls back to $APM_CONSUMER_ROOTS).",
    )
    parser.add_argument(
        "--max-depth",
        type=int,
        default=4,
        help="Maximum directory depth when scanning --roots (default: 4).",
    )
    parser.add_argument(
        "--catalog-source",
        default="",
        help="Catalog owner/repo slug to match in consumer apm.yml files.",
    )
    parser.add_argument(
        "--apm-bin",
        default="apm",
        help="APM executable name or path (default: apm).",
    )
    parser.add_argument(
        "--allow-dirty",
        action="store_true",
        help="Allow running `apm update --yes` in repos with uncommitted Git changes.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview updates without modifying consumer lockfiles or deployments.",
    )
    args, extra = parser.parse_known_args(argv)
    if extra and extra[0] == "--":
        extra = extra[1:]
    args.extra_args = extra
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    catalog_source = args.catalog_source or default_catalog_source()

    targets: list[Path] = []
    if args.project:
        for raw in args.project:
            proj = Path(raw).expanduser().resolve()
            if not (proj / "apm.yml").is_file():
                print(f"Missing apm.yml in project directory: {proj}", file=sys.stderr)
                return 2
            targets.append(proj)
    else:
        raw_roots = args.roots or os.environ.get("APM_CONSUMER_ROOTS", "")
        root_paths = [Path(item) for item in raw_roots.split(os.pathsep) if item.strip()]
        if not root_paths:
            print(
                "No consumer targets configured. Pass PROJECT=<dir>, ROOTS=<dir1:dir2>, "
                "or set APM_CONSUMER_ROOTS (e.g., in gitignored Taskfile.local.yml).",
                file=sys.stderr,
            )
            return 2
        targets = discover_consumers(root_paths, catalog_source, max_depth=args.max_depth)
        if not targets:
            print(f"No consumer repos referencing {catalog_source} found under: {raw_roots}")
            return 0

    counts: dict[str, int] = {}
    for repo in targets:
        outcome = run_consumer(
            repo,
            args.mode,
            apm_bin=args.apm_bin,
            allow_dirty=args.allow_dirty,
            dry_run=args.dry_run,
            extra_args=args.extra_args,
        )
        counts[outcome] = counts.get(outcome, 0) + 1

    summary = ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))
    print(f"Summary ({len(targets)} repo(s)): {summary}")
    return 1 if counts.get("failed", 0) else 0


if __name__ == "__main__":
    raise SystemExit(main())
