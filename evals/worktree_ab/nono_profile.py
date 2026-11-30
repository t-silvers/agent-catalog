"""nono v0.82.0 profile generation, invariant verification, and sandbox execution."""

from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import shutil
import subprocess
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REQUIRED_NONO_VERSION = "0.82.0"

DEFAULT_SCRUB_VARS: tuple[str, ...] = (
    "OPENAI_API_KEY",
    "CODEX_API_KEY",
    "GEMINI_API_KEY",
    "GOOGLE_API_KEY",
    "ANTHROPIC_API_KEY",
)

ORACLE_ALLOW_VARS: tuple[str, ...] = (
    "PATH",
    "HOME",
    "USER",
    "TMPDIR",
    "LANG",
    "LC_*",
    "TERM",
    "WORKTREE_DIR",
    "ORACLE_DIR",
    "SCRATCH_TMP_DIR",
    "MISE_*",
    "XDG_*",
)

AGENT_BASE_ALLOW_VARS: tuple[str, ...] = (
    "PATH",
    "HOME",
    "USER",
    "TMPDIR",
    "LANG",
    "LC_*",
    "TERM",
    "WORKTREE_DIR",
    "XDG_*",
)

ORACLE_DENY_VARS: tuple[str, ...] = (
    *DEFAULT_SCRUB_VARS,
    "GH_TOKEN",
    "GITHUB_TOKEN",
    "AWS_*",
)

PROVIDER_DEFAULT_DOMAINS: dict[str, tuple[str, ...]] = {
    "codex": ("api.openai.com", "chatgpt.com", "*.openai.com", "*.chatgpt.com"),
    "agy": (
        "generativelanguage.googleapis.com",
        "cloudcode-pa.googleapis.com",
        "oauth2.googleapis.com",
        "*.googleapis.com",
    ),
}


class SandboxInvariantError(ValueError):
    """Raised when a sandbox layout or nono profile violates isolation invariants."""


class SandboxUnavailableError(RuntimeError):
    """Raised when nono is required but unavailable or fails profile validation."""


@dataclass(frozen=True)
class SandboxResult:
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool
    argv: tuple[str, ...]
    sandbox_mode: str  # "nono-wrap" | "nono-run" | "unsandboxed"


def canonical_path(path: Path | str) -> Path:
    """Resolve symlinks (e.g. /var -> /private/var on macOS) to canonical paths."""
    return Path(os.path.realpath(os.fspath(path)))


def _is_nested(child: Path, parent: Path) -> bool:
    return child == parent or child.is_relative_to(parent)


def validate_sibling_paths(
    *,
    worktree_dir: Path,
    oracle_dir: Path,
    scratch_tmp_dir: Path,
) -> tuple[Path, Path, Path]:
    """Enforce that worktree, hidden oracle, and scratch TMPDIR are non-overlapping siblings."""
    worktree = canonical_path(worktree_dir)
    oracle = canonical_path(oracle_dir)
    scratch = canonical_path(scratch_tmp_dir)

    if _is_nested(oracle, worktree) or _is_nested(worktree, oracle):
        raise SandboxInvariantError(
            f"Hidden oracle ({oracle}) MUST be an out-of-worktree sibling of worktree ({worktree}), "
            "never nested inside --allow <worktree>."
        )
    if _is_nested(oracle, scratch) or _is_nested(scratch, oracle):
        raise SandboxInvariantError(
            f"Hidden oracle ({oracle}) MUST NOT overlap per-session TMPDIR ({scratch})."
        )
    if _is_nested(worktree, scratch) or _is_nested(scratch, worktree):
        raise SandboxInvariantError(
            f"Per-session TMPDIR ({scratch}) MUST NOT overlap worktree ({worktree})."
        )
    return worktree, oracle, scratch


def default_tool_read_dirs(env: Mapping[str, str] | None = None) -> list[str]:
    """Collect read-only tool installation directories needed by mise/python/task/biome."""
    source_env = os.environ if env is None else env
    candidates: list[Path] = []

    home = Path(source_env.get("HOME") or Path.home())
    mise_data = source_env.get("MISE_DATA_DIR")
    if mise_data:
        candidates.append(Path(mise_data))
    candidates.append(home / ".local" / "share" / "mise")

    # Include sys.prefix / base_prefix when Python lives outside default system dirs (e.g. mise/uv).
    for prefix in (sys.prefix, sys.base_prefix):
        if prefix:
            p = Path(prefix)
            if p.exists() and not any(
                p.is_relative_to(sys_dir) for sys_dir in (Path("/usr"), Path("/System")) if sys_dir.exists()
            ):
                candidates.append(p)

    # Deduplicate canonical existing directories, dropping children already covered by an ancestor.
    resolved: list[Path] = []
    for cand in candidates:
        if not cand.exists():
            continue
        real = canonical_path(cand)
        if any(_is_nested(real, existing) for existing in resolved):
            continue
        resolved = [existing for existing in resolved if not _is_nested(existing, real)]
        resolved.append(real)
    return [str(p) for p in sorted(resolved)]


def _dedup_paths(paths: Sequence[Path | str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in paths:
        real = str(canonical_path(raw))
        if real not in seen:
            seen.add(real)
            out.append(real)
    return out


def _dedup_strs(values: Sequence[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        if value and value not in seen:
            seen.add(value)
            out.append(value)
    return out


LINUX_DEVICE_WRITE_PATHS: tuple[str, ...] = (
    "/dev/null",
    "/dev/zero",
    "/dev/full",
    "/dev/tty",
    "/dev/stdout",
    "/dev/stderr",
    "/dev/fd",
    "/dev/pts",
    "/proc/self/fd",
)


def _platform_overrides() -> dict[str, Any]:
    macos_fs: dict[str, list[str]] = {"write": ["/dev"]}
    if Path("/opt/homebrew").exists():
        macos_fs["read"] = ["/opt/homebrew"]
    return {
        "macos": {"filesystem": macos_fs},
        "linux": {"filesystem": {"write": list(LINUX_DEVICE_WRITE_PATHS)}},
    }


def build_oracle_profile(
    *,
    worktree_dir: Path,
    oracle_dir: Path,
    scratch_tmp_dir: Path,
    extra_read_dirs: Sequence[Path | str] = (),
    extra_allow_vars: Sequence[str] = (),
    profile_name: str = "agent-skills-worktree-oracle",
) -> dict[str, Any]:
    """Build a strict offline nono v0.82.0 profile for sibling :ro oracle execution."""
    worktree, oracle, scratch = validate_sibling_paths(
        worktree_dir=worktree_dir,
        oracle_dir=oracle_dir,
        scratch_tmp_dir=scratch_tmp_dir,
    )
    read_dirs = _dedup_paths([oracle, *default_tool_read_dirs(), *extra_read_dirs])

    profile: dict[str, Any] = {
        "meta": {
            "name": profile_name,
            "version": "1.0.0",
            "description": "Offline nono v0.82.0 profile for sibling read-only oracle scoring",
        },
        "extends": "default",
        "groups": {
            "exclude": ["system_write_macos", "system_write_linux"],
        },
        "workdir": {
            "access": "none",
        },
        "filesystem": {
            "allow": [str(worktree), str(scratch)],
            "read": read_dirs,
        },
        "platform_overrides": _platform_overrides(),
        "environment": {
            "allow_vars": _dedup_strs([*ORACLE_ALLOW_VARS, *extra_allow_vars]),
            "deny_vars": list(ORACLE_DENY_VARS),
        },
        "network": {
            "block": True,
        },
    }
    assert_profile_invariants(
        profile,
        phase="oracle",
        worktree_dir=worktree,
        oracle_dir=oracle,
        scratch_tmp_dir=scratch,
    )
    return profile


def build_agent_profile(
    *,
    worktree_dir: Path,
    oracle_dir: Path,
    scratch_tmp_dir: Path,
    allow_domains: Sequence[str] = (),
    extra_read_dirs: Sequence[Path | str] = (),
    extra_allow_dirs: Sequence[Path | str] = (),
    extra_allow_vars: Sequence[str] = (),
    scrub_vars: Sequence[str] = DEFAULT_SCRUB_VARS,
    profile_name: str = "agent-skills-worktree-agent",
) -> dict[str, Any]:
    """Build a nono v0.82.0 profile for the agent edit phase (hidden oracle denied)."""
    worktree, oracle, scratch = validate_sibling_paths(
        worktree_dir=worktree_dir,
        oracle_dir=oracle_dir,
        scratch_tmp_dir=scratch_tmp_dir,
    )
    allow_dirs = _dedup_paths([worktree, scratch, *extra_allow_dirs])
    for allowed in allow_dirs:
        if _is_nested(oracle, Path(allowed)) or _is_nested(Path(allowed), oracle):
            raise SandboxInvariantError(
                f"Agent allow path {allowed} overlaps hidden oracle {oracle}."
            )

    read_dirs = [
        p
        for p in _dedup_paths([*default_tool_read_dirs(), *extra_read_dirs])
        if not (_is_nested(oracle, Path(p)) or _is_nested(Path(p), oracle))
    ]

    cleaned_domains = _dedup_strs([d.strip() for d in allow_domains if d.strip()])
    network_cfg: dict[str, Any] = (
        {"allow_domain": cleaned_domains} if cleaned_domains else {"block": True}
    )

    profile: dict[str, Any] = {
        "meta": {
            "name": profile_name,
            "version": "1.0.0",
            "description": "nono v0.82.0 profile for worktree A/B agent edit phase (oracle hidden)",
        },
        "extends": "default",
        "groups": {
            "exclude": ["system_write_macos", "system_write_linux"],
        },
        "workdir": {
            "access": "none",
        },
        "filesystem": {
            "allow": allow_dirs,
            "read": read_dirs,
            "deny": [str(oracle)],
        },
        "platform_overrides": _platform_overrides(),
        "environment": {
            "allow_vars": _dedup_strs([*AGENT_BASE_ALLOW_VARS, *extra_allow_vars]),
            "deny_vars": _dedup_strs(list(scrub_vars)),
        },
        "network": network_cfg,
    }
    assert_profile_invariants(
        profile,
        phase="agent",
        worktree_dir=worktree,
        oracle_dir=oracle,
        scratch_tmp_dir=scratch,
    )
    return profile


def assert_profile_invariants(
    profile: Mapping[str, Any],
    *,
    phase: str,
    worktree_dir: Path,
    oracle_dir: Path,
    scratch_tmp_dir: Path,
) -> None:
    """Verify mandatory #7/#9 sandbox invariants on a generated nono profile dict."""
    worktree, oracle, scratch = validate_sibling_paths(
        worktree_dir=worktree_dir,
        oracle_dir=oracle_dir,
        scratch_tmp_dir=scratch_tmp_dir,
    )

    if profile.get("extends") != "default":
        raise SandboxInvariantError("nono profile MUST extend 'default'.")

    groups = profile.get("groups") or {}
    excluded = groups.get("exclude") if isinstance(groups, Mapping) else None
    if not isinstance(excluded, list) or "system_write_macos" not in excluded:
        raise SandboxInvariantError(
            "nono profile MUST set groups.exclude including 'system_write_macos'."
        )

    env_cfg = profile.get("environment") or {}
    allow_vars = env_cfg.get("allow_vars") if isinstance(env_cfg, Mapping) else None
    if not isinstance(allow_vars, list) or not allow_vars or "TMPDIR" not in allow_vars:
        raise SandboxInvariantError(
            "nono profile MUST declare non-empty environment.allow_vars including 'TMPDIR'."
        )

    fs_cfg = profile.get("filesystem") or {}
    allow_paths = [canonical_path(p) for p in fs_cfg.get("allow", [])]
    read_paths = [canonical_path(p) for p in fs_cfg.get("read", [])]
    deny_paths = [canonical_path(p) for p in fs_cfg.get("deny", [])]

    if worktree not in allow_paths:
        raise SandboxInvariantError("worktree_dir MUST be in filesystem.allow.")
    if scratch not in allow_paths:
        raise SandboxInvariantError("per-session scratch TMPDIR MUST be in filesystem.allow.")
    for allowed in allow_paths:
        if _is_nested(oracle, allowed) or _is_nested(allowed, oracle):
            raise SandboxInvariantError(
                f"Hidden oracle {oracle} MUST NEVER be covered by filesystem.allow ({allowed})."
            )

    net_cfg = profile.get("network") or {}
    if phase == "oracle":
        if oracle not in read_paths:
            raise SandboxInvariantError("Oracle profile MUST mount sibling oracle_dir read-only.")
        if net_cfg.get("block") is not True:
            raise SandboxInvariantError("Oracle profile MUST set network.block = true.")
    elif phase == "agent":
        if oracle in read_paths:
            raise SandboxInvariantError("Agent profile MUST NOT mount hidden oracle_dir readable.")
        if oracle not in deny_paths:
            raise SandboxInvariantError("Agent profile MUST explicitly deny hidden oracle_dir.")
        has_block = net_cfg.get("block") is True
        has_allowlist = isinstance(net_cfg.get("allow_domain"), list) and bool(net_cfg["allow_domain"])
        if not (has_block ^ has_allowlist):
            raise SandboxInvariantError(
                "Agent profile MUST set either network.block=true or a non-empty network.allow_domain."
            )
    else:
        raise SandboxInvariantError(f"Unknown sandbox phase: {phase!r}")


def find_nono_binary() -> str | None:
    """Locate the nono binary on PATH."""
    return shutil.which("nono")


def validate_nono_profile_file(profile_path: Path, *, nono_bin: str | None = None) -> tuple[bool, str]:
    """Validate a generated profile JSON via `nono profile validate <file>`."""
    binary = nono_bin or find_nono_binary()
    if not binary:
        raise SandboxUnavailableError("nono binary not found on PATH (expected nono v0.82.0).")
    proc = subprocess.run(
        [binary, "profile", "validate", str(profile_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    output = (proc.stdout + "\n" + proc.stderr).strip()
    return proc.returncode == 0, output


def build_nono_command(
    *,
    profile_path: Path,
    command: Sequence[str],
    use_proxy_run: bool = False,
    nono_bin: str = "nono",
) -> list[str]:
    """Build exact `nono wrap` (offline) or `nono run` (proxy allowlist) argv."""
    if use_proxy_run:
        return [
            nono_bin,
            "run",
            "--silent",
            "--no-audit",
            "--profile",
            str(profile_path),
            "--",
            *command,
        ]
    return [
        nono_bin,
        "wrap",
        "--silent",
        "--profile",
        str(profile_path),
        "--",
        *command,
    ]


def write_profile_json(profile: Mapping[str, Any], dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")
    return dest


def run_in_sandbox(
    *,
    command: Sequence[str],
    cwd: Path,
    profile: Mapping[str, Any],
    profile_path: Path,
    scratch_tmp_dir: Path,
    env_overrides: Mapping[str, str] | None = None,
    timeout_seconds: float = 60.0,
    sandbox_mode: str = "nono",
) -> SandboxResult:
    """Execute a command inside a nono v0.82.0 sandbox (or unsandboxed when explicitly requested)."""
    write_profile_json(profile, profile_path)
    real_cwd = canonical_path(cwd)
    real_scratch = canonical_path(scratch_tmp_dir)
    real_scratch.mkdir(parents=True, exist_ok=True)

    child_env = dict(os.environ)
    child_env["TMPDIR"] = str(real_scratch)
    if env_overrides:
        child_env.update(env_overrides)

    # Strip ambient API keys and globbed secret patterns even before nono env filtering (and in sandbox_mode="off").
    denied = tuple((profile.get("environment") or {}).get("deny_vars", []))
    for key in list(child_env):
        if any(fnmatch.fnmatchcase(key, pattern) for pattern in denied):
            child_env.pop(key, None)

    use_proxy_run = bool((profile.get("network") or {}).get("allow_domain"))

    resolved_mode = sandbox_mode
    nono_bin = find_nono_binary()
    if resolved_mode == "auto":
        resolved_mode = "nono" if nono_bin else "off"

    if resolved_mode == "nono":
        if not nono_bin:
            raise SandboxUnavailableError(
                "nono binary not found on PATH. Run via `mise exec -- ...` with nono = '0.82.0'."
            )
        argv = build_nono_command(
            profile_path=profile_path,
            command=command,
            use_proxy_run=use_proxy_run,
            nono_bin=nono_bin,
        )
        effective_mode = "nono-run" if use_proxy_run else "nono-wrap"
    elif resolved_mode == "off":
        argv = list(command)
        effective_mode = "unsandboxed"
    else:
        raise ValueError(f"Unsupported sandbox_mode: {sandbox_mode!r}")

    try:
        proc = subprocess.run(
            argv,
            cwd=str(real_cwd),
            env=child_env,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
        return SandboxResult(
            returncode=proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
            timed_out=False,
            argv=tuple(argv),
            sandbox_mode=effective_mode,
        )
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return SandboxResult(
            returncode=124,
            stdout=stdout,
            stderr=(stderr + f"\n[timeout after {timeout_seconds:.1f}s]").strip(),
            timed_out=True,
            argv=tuple(argv),
            sandbox_mode=effective_mode,
        )


def compute_tree_digests(root: Path) -> dict[str, str]:
    """Return sorted {posix_relpath: sha256_hex} for every file under root."""
    real_root = canonical_path(root)
    digests: dict[str, str] = {}
    for path in sorted(real_root.rglob("*")):
        if path.is_file():
            rel = path.relative_to(real_root).as_posix()
            digests[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return digests
