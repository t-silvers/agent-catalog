#!/usr/bin/env python3
"""Check, inventory, or refresh downstream APM consumer repositories for this catalog."""

from __future__ import annotations

import argparse
import json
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


def default_catalog_identity(catalog_root: Path = ROOT) -> tuple[str, str]:
    """Read ('<owner>/<name>', '<name>') from root apm.yml without third-party YAML deps."""
    text = (catalog_root / "apm.yml").read_text(encoding="utf-8")
    name_match = re.search(r"^name:\s*['\"]?([^\s'\"]+)['\"]?", text, re.MULTILINE)
    owner_match = re.search(
        r"^marketplace:\s*\n(?:[ \t]+.*\n)*?[ \t]+owner:\s*\n[ \t]+name:\s*['\"]?([^\s'\"]+)['\"]?",
        text,
        re.MULTILINE,
    )
    if not name_match or not owner_match:
        raise ValueError(f"Could not determine catalog owner/name from {catalog_root / 'apm.yml'}")
    name = name_match.group(1)
    return f"{owner_match.group(1)}/{name}", name


def default_catalog_source(catalog_root: Path = ROOT) -> str:
    """Return '<owner>/<name>' from root apm.yml."""
    source, _ = default_catalog_identity(catalog_root)
    return source


def is_consumer_manifest(
    manifest: Path,
    catalog_source: str,
    catalog_root: Path,
    *,
    catalog_alias: str | None = None,
) -> bool:
    """Return True when manifest belongs to a downstream repo consuming this catalog."""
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
    if source_re.search(text):
        return True

    alias = catalog_alias or catalog_source.rsplit("/", 1)[-1]
    alias_re = re.compile(
        rf"(?:^|[{{,\s])marketplace:\s*['\"]?{re.escape(alias)}['\"]?(?:\s|[}},#]|$)",
        re.MULTILINE,
    )
    return bool(alias_re.search(text))


def discover_consumers(
    roots: list[Path],
    catalog_source: str,
    *,
    catalog_root: Path = ROOT,
    catalog_alias: str | None = None,
    max_depth: int = 4,
) -> list[Path]:
    """Find downstream repos under roots whose apm.yml references this catalog."""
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
                if is_consumer_manifest(
                    manifest,
                    catalog_source,
                    catalog_root,
                    catalog_alias=catalog_alias,
                ):
                    found.add(current.resolve())
                # Do not recurse inside a matched APM repo looking for nested bundles.
                if current.resolve() == catalog_root.resolve() or current.resolve() in found:
                    dirnames.clear()
                    continue
            if depth >= max_depth:
                dirnames.clear()
    return sorted(found)


def discover_github_consumers(
    owner: str,
    query: str,
    *,
    gh_bin: str = "gh",
    catalog_source: str | None = None,
) -> list[str]:
    """Return '<repo>:<path>' matches from GitHub code search over apm.yml files."""
    cmd = [
        gh_bin,
        "search",
        "code",
        "--owner",
        owner,
        "--filename",
        "apm.yml",
        "--json",
        "repository,path",
        query,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        msg = proc.stderr.strip() or proc.stdout.strip() or f"{gh_bin} exited {proc.returncode}"
        raise RuntimeError(msg)
    rows = json.loads(proc.stdout or "[]")
    matches: list[str] = []
    for row in rows:
        repo = (row.get("repository") or {}).get("nameWithOwner", "")
        path = row.get("path", "")
        if not repo or not path:
            continue
        if catalog_source and repo == catalog_source and path == "apm.yml":
            continue
        matches.append(f"{repo}:{path}")
    return sorted(set(matches))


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
    """Run check/outdated/update in one consumer repo and return outcome status."""
    extras = extra_args or []
    print(f"==> {repo_dir}")

    if mode == "check":
        if not (repo_dir / "apm.lock.yaml").is_file():
            print("  [NEEDS BOOTSTRAP] apm.lock.yaml missing (run `apm install` first)")
            return "needs_bootstrap"
        proc = subprocess.run(
            [apm_bin, "update", "--dry-run", *extras],
            cwd=repo_dir,
            check=False,
        )
        return "ok" if proc.returncode == 0 else "failed"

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
    parser.add_argument("mode", choices=("check", "outdated", "update", "inventory"))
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
        "--catalog-alias",
        default="",
        help="Catalog marketplace alias to match in consumer apm.yml files (default: catalog name).",
    )
    parser.add_argument(
        "--github-owner",
        default="",
        help="Inventory mode only: GitHub user/org to query via `gh search code` over apm.yml files.",
    )
    parser.add_argument(
        "--query",
        default="",
        help="Inventory mode only: search term for `gh search code` (default: catalog alias).",
    )
    parser.add_argument(
        "--apm-bin",
        default="apm",
        help="APM executable name or path (default: apm).",
    )
    parser.add_argument(
        "--gh-bin",
        default="gh",
        help="GitHub CLI executable name or path for --github-owner inventory (default: gh).",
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


def run_inventory(
    args: argparse.Namespace,
    catalog_source: str,
    catalog_alias: str,
) -> int:
    raw_roots = args.roots or os.environ.get("APM_CONSUMER_ROOTS", "")
    root_paths = [Path(item) for item in raw_roots.split(os.pathsep) if item.strip()]
    github_owner = args.github_owner.strip()

    if not root_paths and not github_owner:
        print(
            "No inventory scope configured. Pass --roots <dir1:dir2>, set APM_CONSUMER_ROOTS, "
            "or pass --github-owner <owner>.",
            file=sys.stderr,
        )
        return 2

    if root_paths:
        local = discover_consumers(
            root_paths,
            catalog_source,
            catalog_alias=catalog_alias,
            max_depth=args.max_depth,
        )
        print(f"Local consumers ({len(local)}):")
        for repo in local:
            print(f"  {repo}")

    if github_owner:
        query = args.query.strip() or catalog_alias
        try:
            remote = discover_github_consumers(
                github_owner,
                query,
                gh_bin=args.gh_bin,
                catalog_source=catalog_source,
            )
        except RuntimeError as exc:
            print(f"GitHub inventory failed: {exc}", file=sys.stderr)
            return 1
        print(f"GitHub apm.yml matches for owner={github_owner} query={query!r} ({len(remote)}):")
        for item in remote:
            print(f"  {item}")

    return 0


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    default_source, default_name = default_catalog_identity()
    catalog_source = args.catalog_source or default_source
    catalog_alias = args.catalog_alias or (
        args.catalog_source.rsplit("/", 1)[-1] if args.catalog_source else default_name
    )

    if args.mode == "inventory":
        return run_inventory(args, catalog_source, catalog_alias)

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
        targets = discover_consumers(
            root_paths,
            catalog_source,
            catalog_alias=catalog_alias,
            max_depth=args.max_depth,
        )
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
