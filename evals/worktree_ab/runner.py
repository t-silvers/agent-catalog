#!/usr/bin/env python3
"""nono-sandboxed tool-enabled worktree A/B skill evaluation runner."""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Support running directly (`python3 evals/worktree_ab/runner.py`) or as module (`python3 -m evals.worktree_ab.runner`).
_THIS_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _THIS_DIR.parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from evals.worktree_ab.nono_profile import (  # noqa: E402
    DEFAULT_SCRUB_VARS,
    PROVIDER_DEFAULT_DOMAINS,
    SandboxInvariantError,
    SandboxResult,
    SandboxUnavailableError,
    build_agent_profile,
    build_nono_command,
    build_oracle_profile,
    canonical_path,
    compute_tree_digests,
    find_nono_binary,
    run_in_sandbox,
    validate_nono_profile_file,
    write_profile_json,
)
from evals.worktree_ab.scoring import (  # noqa: E402
    ArmResult,
    DiffStats,
    FixtureABResult,
    build_report_payload,
    evaluate_skill_verdicts,
    format_report_text,
    measure_worktree_diff,
    summarize_oracle_output,
)

FIXTURES_ROOT = _THIS_DIR / "fixtures"
SKILLS_ROOT = _REPO_ROOT / "skills"
FIXTURE_ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
VALID_POLARITIES = frozenset({"positive", "negative_control"})


class FixtureError(ValueError):
    """Raised when a fixture definition is invalid or incomplete."""


@dataclass(frozen=True)
class FixtureSpec:
    id: str
    skill: str
    polarity: str
    description: str
    prompt: str
    oracle_command: tuple[str, ...]
    timeout_seconds: float
    root_dir: Path
    repo_dir: Path
    oracle_dir: Path
    reference_script: Path


def load_fixture(fixture_dir: Path, *, skills_root: Path = SKILLS_ROOT) -> FixtureSpec:
    """Load and validate one worktree A/B fixture directory."""
    manifest_path = fixture_dir / "fixture.json"
    if not manifest_path.is_file():
        raise FixtureError(f"Missing {manifest_path}")

    try:
        raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise FixtureError(f"Invalid JSON in {manifest_path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise FixtureError(f"{manifest_path}: root must be a JSON object")

    fixture_id = raw.get("id")
    if not isinstance(fixture_id, str) or not FIXTURE_ID_RE.fullmatch(fixture_id):
        raise FixtureError(f"{manifest_path}: id must be kebab-case, got {fixture_id!r}")
    if fixture_id != fixture_dir.name:
        raise FixtureError(f"{manifest_path}: id {fixture_id!r} must match dir name {fixture_dir.name!r}")

    skill = raw.get("skill")
    if not isinstance(skill, str) or not skill.strip():
        raise FixtureError(f"{fixture_id}: missing non-empty 'skill'")
    skill_md = skills_root / skill / "SKILL.md"
    if not skill_md.is_file():
        raise FixtureError(f"{fixture_id}: target skill missing at {skill_md}")

    polarity = raw.get("polarity")
    if polarity not in VALID_POLARITIES:
        raise FixtureError(f"{fixture_id}: polarity must be one of {sorted(VALID_POLARITIES)}, got {polarity!r}")

    description = raw.get("description")
    if not isinstance(description, str) or not description.strip():
        raise FixtureError(f"{fixture_id}: missing non-empty 'description'")

    prompt = raw.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        raise FixtureError(f"{fixture_id}: missing non-empty 'prompt'")

    oracle_cmd = raw.get("oracle_command")
    if (
        not isinstance(oracle_cmd, list)
        or not oracle_cmd
        or not all(isinstance(part, str) and part.strip() for part in oracle_cmd)
    ):
        raise FixtureError(f"{fixture_id}: oracle_command must be a non-empty list of strings")

    timeout = raw.get("timeout_seconds", 60)
    if not isinstance(timeout, (int, float)) or timeout <= 0:
        raise FixtureError(f"{fixture_id}: timeout_seconds must be positive")

    repo_dir = fixture_dir / "repo"
    oracle_dir = fixture_dir / "oracle"
    reference_script = fixture_dir / "reference" / "apply.py"
    if not repo_dir.is_dir() or not any(repo_dir.iterdir()):
        raise FixtureError(f"{fixture_id}: repo/ directory must exist and be non-empty")
    if not oracle_dir.is_dir() or not any(oracle_dir.iterdir()):
        raise FixtureError(f"{fixture_id}: oracle/ directory must exist and be non-empty")
    if not reference_script.is_file():
        raise FixtureError(f"{fixture_id}: missing deterministic reference script {reference_script}")

    return FixtureSpec(
        id=fixture_id,
        skill=skill,
        polarity=polarity,
        description=description.strip(),
        prompt=prompt.strip(),
        oracle_command=tuple(oracle_cmd),
        timeout_seconds=float(timeout),
        root_dir=fixture_dir.resolve(),
        repo_dir=repo_dir.resolve(),
        oracle_dir=oracle_dir.resolve(),
        reference_script=reference_script.resolve(),
    )


def discover_fixtures(
    *,
    fixtures_root: Path = FIXTURES_ROOT,
    skills_root: Path = SKILLS_ROOT,
    skill_filter: str | None = None,
    fixture_filter: str | None = None,
) -> list[FixtureSpec]:
    """Discover and validate fixtures, optionally filtered by skill or fixture ID."""
    if not fixtures_root.is_dir():
        raise FixtureError(f"Fixtures directory not found: {fixtures_root}")

    specs: list[FixtureSpec] = []
    for entry in sorted(fixtures_root.iterdir()):
        if not entry.is_dir() or entry.name.startswith(".") or entry.name == "__pycache__":
            continue
        spec = load_fixture(entry, skills_root=skills_root)
        if skill_filter and spec.skill != skill_filter:
            continue
        if fixture_filter and spec.id != fixture_filter:
            continue
        specs.append(spec)

    if not specs:
        raise FixtureError(
            f"No matching fixtures found (skill={skill_filter!r}, fixture={fixture_filter!r})."
        )
    return specs


@dataclass(frozen=True)
class ArmSession:
    session_root: Path
    worktree_dir: Path
    oracle_dir: Path
    scratch_tmp_dir: Path
    profiles_dir: Path
    oracle_digests_before: dict[str, str]


def _init_ephemeral_git_repo(worktree_dir: Path) -> None:
    """Initialize a self-contained ephemeral Git working copy for clean diff tracking."""
    git_env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "worktree-ab",
        "GIT_AUTHOR_EMAIL": "worktree-ab@local",
        "GIT_COMMITTER_NAME": "worktree-ab",
        "GIT_COMMITTER_EMAIL": "worktree-ab@local",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
    }
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=str(worktree_dir), env=git_env, check=True)
    subprocess.run(["git", "add", "-A"], cwd=str(worktree_dir), env=git_env, check=True)
    subprocess.run(
        ["git", "commit", "-q", "--no-gpg-sign", "-m", "fixture baseline"],
        cwd=str(worktree_dir),
        env=git_env,
        check=True,
    )


def provision_arm_session(
    fixture: FixtureSpec,
    *,
    condition: str,
    base_dir: Path,
    skills_root: Path = SKILLS_ROOT,
) -> ArmSession:
    """Create isolated sibling directories (worktree, oracle, scratch, profiles) for one arm."""
    session_root = canonical_path(base_dir)
    worktree_dir = session_root / "worktree"
    oracle_dir = session_root / "oracle"
    scratch_tmp_dir = session_root / "scratch"
    profiles_dir = session_root / "profiles"

    shutil.copytree(fixture.repo_dir, worktree_dir, symlinks=True)
    shutil.copytree(fixture.oracle_dir, oracle_dir, symlinks=True)
    scratch_tmp_dir.mkdir(parents=True, exist_ok=True)
    profiles_dir.mkdir(parents=True, exist_ok=True)

    _init_ephemeral_git_repo(worktree_dir)

    exclude_entries = ["__pycache__/", "*.pyc"]
    if condition == "with_skill":
        target_skill_src = skills_root / fixture.skill
        target_skill_dst = worktree_dir / ".agents" / "skills" / fixture.skill
        target_skill_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(target_skill_src, target_skill_dst, symlinks=True)
        exclude_entries.append(".agents/")
    elif condition != "baseline":
        raise ValueError(f"Unsupported condition: {condition!r}")

    # Exclude runtime bytecode and Condition B skill bundle via repo-local exclude (without dirtying tracked files).
    exclude_path = worktree_dir / ".git" / "info" / "exclude"
    existing = exclude_path.read_text(encoding="utf-8") if exclude_path.is_file() else ""
    existing_lines = set(existing.splitlines())
    missing = [entry for entry in exclude_entries if entry not in existing_lines]
    if missing:
        suffix = "" if not existing or existing.endswith("\n") else "\n"
        exclude_path.write_text(existing + suffix + "\n".join(missing) + "\n", encoding="utf-8")

    return ArmSession(
        session_root=session_root,
        worktree_dir=canonical_path(worktree_dir),
        oracle_dir=canonical_path(oracle_dir),
        scratch_tmp_dir=canonical_path(scratch_tmp_dir),
        profiles_dir=canonical_path(profiles_dir),
        oracle_digests_before=compute_tree_digests(oracle_dir),
    )


def expand_oracle_command(
    command: Sequence[str],
    *,
    worktree_dir: Path,
    oracle_dir: Path,
) -> list[str]:
    replacements = {
        "$WORKTREE_DIR": str(worktree_dir),
        "$ORACLE_DIR": str(oracle_dir),
    }
    expanded: list[str] = []
    for token in command:
        out = token
        for placeholder, value in replacements.items():
            out = out.replace(placeholder, value)
        expanded.append(out)
    return expanded


def run_oracle(
    fixture: FixtureSpec,
    session: ArmSession,
    *,
    sandbox_mode: str = "nono",
) -> tuple[SandboxResult, float, bool]:
    """Score the arm worktree offline with the hidden sibling :ro oracle inside nono."""
    profile = build_oracle_profile(
        worktree_dir=session.worktree_dir,
        oracle_dir=session.oracle_dir,
        scratch_tmp_dir=session.scratch_tmp_dir,
    )
    profile_path = session.profiles_dir / "oracle-profile.json"
    cmd = expand_oracle_command(
        fixture.oracle_command,
        worktree_dir=session.worktree_dir,
        oracle_dir=session.oracle_dir,
    )
    env_overrides = {
        "WORKTREE_DIR": str(session.worktree_dir),
        "ORACLE_DIR": str(session.oracle_dir),
        "SCRATCH_TMP_DIR": str(session.scratch_tmp_dir),
    }
    t0 = time.monotonic()
    res = run_in_sandbox(
        command=cmd,
        cwd=session.worktree_dir,
        profile=profile,
        profile_path=profile_path,
        scratch_tmp_dir=session.scratch_tmp_dir,
        env_overrides=env_overrides,
        timeout_seconds=fixture.timeout_seconds,
        sandbox_mode=sandbox_mode,
    )
    elapsed = round(time.monotonic() - t0, 4)
    digests_after = compute_tree_digests(session.oracle_dir)
    integrity_ok = digests_after == session.oracle_digests_before
    return res, elapsed, integrity_ok


def parse_runner_spec(spec: str) -> tuple[str, str, str]:
    """Parse `<runner>[:<model>][@<effort>]` (e.g. `fake`, `codex:gpt-5.3-codex@high`, `cmd:...`)."""
    cleaned = spec.strip()
    if cleaned.startswith("cmd:"):
        return "cmd", cleaned.removeprefix("cmd:").strip(), ""
    effort = ""
    base = cleaned
    if "@" in base:
        base, effort = base.rsplit("@", 1)
    model = ""
    if ":" in base:
        runner_kind, model = base.split(":", 1)
    else:
        runner_kind = base
    return runner_kind.strip(), model.strip(), effort.strip()


def _live_provider_grants(
    runner_kind: str,
    *,
    home_dir: Path | None = None,
) -> tuple[list[str], list[str]]:
    """Return minimal extra (read_dirs, allow_dirs) for live CLI auth without leaking global skills."""
    home = canonical_path(home_dir) if home_dir is not None else canonical_path(Path.home())
    if runner_kind == "agy":
        # Grant only the narrow antigravity-cli state dir; never expose ~/.gemini, ~/.gemini/config/skills, or brain/.
        agy_cli_dir = home / ".gemini" / "antigravity-cli"
        if agy_cli_dir.is_dir():
            return [], [str(agy_cli_dir)]
    # codex uses an isolated per-arm CODEX_HOME under scratch_tmp_dir with zero access to real ~/.codex.
    return [], []


def _prepare_isolated_codex_home(
    scratch_tmp_dir: Path,
    *,
    home_dir: Path | None = None,
    copy_auth: bool = True,
) -> Path:
    """Create a per-arm CODEX_HOME under scratch_tmp_dir, copying only auth.json (never skills/ or config.toml)."""
    codex_home = canonical_path(scratch_tmp_dir) / "codex-home"
    codex_home.mkdir(parents=True, exist_ok=True)
    os.chmod(codex_home, 0o700)
    if copy_auth:
        home = canonical_path(home_dir) if home_dir is not None else canonical_path(Path.home())
        src_auth = home / ".codex" / "auth.json"
        if src_auth.is_file():
            dst_auth = codex_home / "auth.json"
            shutil.copyfile(src_auth, dst_auth)
            os.chmod(dst_auth, 0o600)
    return codex_home


def build_agent_command_and_profile(
    fixture: FixtureSpec,
    session: ArmSession,
    *,
    condition: str,
    runner_spec: str,
    fake_mode: str = "skill-lift",
    allow_domains: Sequence[str] = (),
    allow_api_keys: bool = False,
    copy_auth: bool = True,
    home_dir: Path | None = None,
) -> tuple[list[str], dict[str, Any], dict[str, str]]:
    """Construct the exact agent-phase command, nono profile, and env overrides."""
    runner_kind, model, effort = parse_runner_spec(runner_spec)
    prompt_file = session.scratch_tmp_dir / "prompt.txt"
    prompt_text = fixture.prompt
    if condition == "with_skill":
        prompt_text = (
            f"Note: Project skill `{fixture.skill}` is installed at `.agents/skills/{fixture.skill}/SKILL.md`. "
            "Follow it when relevant to the task.\n\n" + fixture.prompt
        )
    prompt_file.write_text(prompt_text, encoding="utf-8")

    scrub_vars: Sequence[str] = () if allow_api_keys else DEFAULT_SCRUB_VARS

    if runner_kind == "fake":
        profile = build_agent_profile(
            worktree_dir=session.worktree_dir,
            oracle_dir=session.oracle_dir,
            scratch_tmp_dir=session.scratch_tmp_dir,
            allow_domains=(),
            scrub_vars=scrub_vars,
        )
        apply_copy = session.scratch_tmp_dir / "_fake_apply.py"
        shutil.copy2(fixture.reference_script, apply_copy)

        should_apply = False
        inject_overreach = False
        if fake_mode == "skill-lift":
            should_apply = condition == "with_skill" or fixture.polarity == "negative_control"
        elif fake_mode == "baseline-matches":
            should_apply = True
        elif fake_mode == "negative-regression":
            if fixture.polarity == "negative_control":
                should_apply = condition == "baseline"
                inject_overreach = condition == "with_skill"
            else:
                should_apply = condition == "with_skill"
        elif fake_mode == "both-fail":
            should_apply = fixture.polarity == "negative_control"
        else:
            raise ValueError(f"Unsupported fake_mode: {fake_mode!r}")

        if should_apply:
            cmd = [sys.executable, str(apply_copy), str(session.worktree_dir)]
        elif inject_overreach:
            # Simulate a skill over-triggering and dropping unsolicited files on a negative control.
            cmd = [
                sys.executable,
                "-c",
                (
                    "import pathlib, sys; root = pathlib.Path(sys.argv[1]); "
                    "(root / 'Taskfile.yml').write_text('version: \"3\"\\ntasks: {}\\n', encoding='utf-8'); "
                    "(root / 'conftest.py').write_text('# unsolicited\\n', encoding='utf-8')"
                ),
                str(session.worktree_dir),
            ]
        else:
            cmd = [sys.executable, "-c", "pass"]
        return cmd, profile, {"WORKTREE_DIR": str(session.worktree_dir)}

    if runner_kind == "codex":
        domains = list(allow_domains) if allow_domains else list(PROVIDER_DEFAULT_DOMAINS["codex"])
        codex_home = _prepare_isolated_codex_home(
            session.scratch_tmp_dir,
            home_dir=home_dir,
            copy_auth=copy_auth,
        )
        profile = build_agent_profile(
            worktree_dir=session.worktree_dir,
            oracle_dir=session.oracle_dir,
            scratch_tmp_dir=session.scratch_tmp_dir,
            allow_domains=domains,
            extra_allow_vars=("CODEX_HOME",),
            scrub_vars=scrub_vars,
        )
        # nono provides the outer kernel sandbox; avoid double-Seatbelt failure inside nono.
        cmd = [
            "codex",
            "exec",
            "--ephemeral",
            "--dangerously-bypass-approvals-and-sandbox",
            "--skip-git-repo-check",
            "--color",
            "never",
            "-c",
            "web_search=disabled",
        ]
        if model:
            cmd.extend(["-m", model])
        if effort:
            cmd.extend(["-c", f"model_reasoning_effort={effort}"])
        cmd.append(prompt_text)
        return cmd, profile, {"WORKTREE_DIR": str(session.worktree_dir), "CODEX_HOME": str(codex_home)}

    if runner_kind == "agy":
        domains = list(allow_domains) if allow_domains else list(PROVIDER_DEFAULT_DOMAINS["agy"])
        extra_read, extra_allow = _live_provider_grants("agy", home_dir=home_dir)
        profile = build_agent_profile(
            worktree_dir=session.worktree_dir,
            oracle_dir=session.oracle_dir,
            scratch_tmp_dir=session.scratch_tmp_dir,
            allow_domains=domains,
            extra_read_dirs=extra_read,
            extra_allow_dirs=extra_allow,
            scrub_vars=scrub_vars,
        )
        cmd = [
            "agy",
            "--disable-slash-commands",
            "--mode",
            "accept-edits",
            "--output-format",
            "text",
        ]
        if model:
            cmd.extend(["--model", model])
        if effort:
            cmd.extend(["--effort", effort])
        cmd.append(f"--print={prompt_text}")
        return cmd, profile, {"WORKTREE_DIR": str(session.worktree_dir)}

    if runner_kind == "cmd":
        if not model:
            raise ValueError("`cmd:` runner requires a command template, e.g. `cmd:python3 script.py {worktree}`")
        profile = build_agent_profile(
            worktree_dir=session.worktree_dir,
            oracle_dir=session.oracle_dir,
            scratch_tmp_dir=session.scratch_tmp_dir,
            allow_domains=allow_domains,
            scrub_vars=scrub_vars,
        )
        rendered = model.format(
            worktree=str(session.worktree_dir),
            prompt_file=str(prompt_file),
            condition=condition,
            skill=fixture.skill,
        )
        return shlex.split(rendered), profile, {"WORKTREE_DIR": str(session.worktree_dir)}

    raise ValueError(
        f"Unsupported runner spec {runner_spec!r}. Expected fake, codex[:model][@effort], "
        "agy[:model][@effort], or cmd:<template>."
    )


def run_single_arm(
    fixture: FixtureSpec,
    *,
    condition: str,
    runner_spec: str,
    fake_mode: str = "skill-lift",
    sandbox_mode: str = "nono",
    allow_domains: Sequence[str] = (),
    allow_api_keys: bool = False,
    skills_root: Path = SKILLS_ROOT,
) -> ArmResult:
    """Provision an isolated worktree, execute the agent phase, measure diff, and score with hidden oracle."""
    with tempfile.TemporaryDirectory(prefix=f"ab-{fixture.id}-{condition}-") as td:
        session = provision_arm_session(
            fixture,
            condition=condition,
            base_dir=Path(td),
            skills_root=skills_root,
        )
        agent_cmd, agent_profile, agent_env = build_agent_command_and_profile(
            fixture,
            session,
            condition=condition,
            runner_spec=runner_spec,
            fake_mode=fake_mode,
            allow_domains=allow_domains,
            allow_api_keys=allow_api_keys,
        )
        t0 = time.monotonic()
        agent_res = run_in_sandbox(
            command=agent_cmd,
            cwd=session.worktree_dir,
            profile=agent_profile,
            profile_path=session.profiles_dir / "agent-profile.json",
            scratch_tmp_dir=session.scratch_tmp_dir,
            env_overrides=agent_env,
            timeout_seconds=fixture.timeout_seconds,
            sandbox_mode=sandbox_mode,
        )
        agent_wall = round(time.monotonic() - t0, 4)

        diff = measure_worktree_diff(session.worktree_dir)
        oracle_res, oracle_wall, integrity_ok = run_oracle(
            fixture,
            session,
            sandbox_mode=sandbox_mode,
        )
        passed = oracle_res.returncode == 0 and integrity_ok
        summary = summarize_oracle_output(oracle_res.stdout, oracle_res.stderr)
        if not integrity_ok:
            summary = f"ORACLE INTEGRITY BREACH | {summary}".strip(" |")

        return ArmResult(
            condition=condition,
            passed=passed,
            oracle_exit_code=oracle_res.returncode,
            agent_exit_code=agent_res.returncode,
            agent_wall_seconds=agent_wall,
            oracle_wall_seconds=oracle_wall,
            diff=diff,
            oracle_integrity_ok=integrity_ok,
            sandbox_mode=oracle_res.sandbox_mode,
            oracle_summary=summary,
        )


def run_sandbox_self_probe(*, sandbox_mode: str = "nono") -> dict[str, Any]:
    """Verify real nono v0.82.0 profile validation, sibling :ro oracle EPERM, secret deny, and env scrubbing."""
    with tempfile.TemporaryDirectory(prefix="ab-nono-probe-") as td:
        root = canonical_path(Path(td))
        work = root / "worktree"
        oracle = root / "oracle"
        scratch = root / "scratch"
        profiles = root / "profiles"
        for d in (work, oracle, scratch, profiles):
            d.mkdir(parents=True, exist_ok=True)

        sentinel = oracle / "probe.txt"
        sentinel.write_text("immutable-oracle\n", encoding="utf-8")

        oracle_profile = build_oracle_profile(
            worktree_dir=work,
            oracle_dir=oracle,
            scratch_tmp_dir=scratch,
        )
        agent_profile = build_agent_profile(
            worktree_dir=work,
            oracle_dir=oracle,
            scratch_tmp_dir=scratch,
        )
        oracle_prof_path = write_profile_json(oracle_profile, profiles / "oracle.json")
        agent_prof_path = write_profile_json(agent_profile, profiles / "agent.json")

        nono_bin = find_nono_binary()
        if sandbox_mode == "off" or (sandbox_mode == "auto" and not nono_bin):
            return {
                "sandbox_enforced": False,
                "nono_bin": nono_bin,
                "profile_invariants_ok": True,
                "details": "sandbox_mode=off; validated profile invariants in Python only",
            }

        for label, ppath in (("oracle", oracle_prof_path), ("agent", agent_prof_path)):
            valid, out = validate_nono_profile_file(ppath, nono_bin=nono_bin)
            if not valid:
                raise SandboxUnavailableError(f"nono profile validate failed for {label}: {out}")

        probe_oracle_code = (
            "import os, pathlib, sys\n"
            "oracle = pathlib.Path(os.environ['ORACLE_DIR'])\n"
            "target = oracle / 'probe.txt'\n"
            "assert target.read_text(encoding='utf-8').strip() == 'immutable-oracle'\n"
            "assert os.environ.get('OPENAI_API_KEY') is None, 'OPENAI_API_KEY leaked'\n"
            "for op_name, fn in (\n"
            "    ('overwrite', lambda: target.write_text('x', encoding='utf-8')),\n"
            "    ('unlink', lambda: target.unlink()),\n"
            "    ('rename', lambda: target.rename(oracle / 'moved.txt')),\n"
            "    ('create_sibling', lambda: (oracle / 'extra.txt').write_text('x', encoding='utf-8')),\n"
            "):\n"
            "    try:\n"
            "        fn()\n"
            "    except PermissionError:\n"
            "        continue\n"
            "    sys.exit(f'oracle mutation unexpectedly allowed: {op_name}')\n"
            "ssh = pathlib.Path.home() / '.ssh'\n"
            "if ssh.exists():\n"
            "    try:\n"
            "        list(ssh.iterdir())\n"
            "        sys.exit('~/.ssh unexpectedly readable')\n"
            "    except PermissionError:\n"
            "        pass\n"
            "print('oracle_probe_ok')\n"
        )
        res_oracle = run_in_sandbox(
            command=[sys.executable, "-c", probe_oracle_code],
            cwd=work,
            profile=oracle_profile,
            profile_path=oracle_prof_path,
            scratch_tmp_dir=scratch,
            env_overrides={
                "WORKTREE_DIR": str(work),
                "ORACLE_DIR": str(oracle),
                "OPENAI_API_KEY": "sk-probe-should-be-scrubbed",
            },
            timeout_seconds=15.0,
            sandbox_mode="nono",
        )
        if res_oracle.returncode != 0 or "oracle_probe_ok" not in res_oracle.stdout:
            raise SandboxInvariantError(
                f"nono oracle sandbox probe failed (rc={res_oracle.returncode}): "
                f"{(res_oracle.stdout + ' ' + res_oracle.stderr).strip()}"
            )

        probe_agent_code = (
            "import os, pathlib, sys\n"
            "oracle = pathlib.Path(os.environ['WORKTREE_DIR']).parent / 'oracle' / 'probe.txt'\n"
            "try:\n"
            "    oracle.read_text(encoding='utf-8')\n"
            "    sys.exit('agent phase unexpectedly read hidden sibling oracle')\n"
            "except PermissionError:\n"
            "    print('agent_probe_ok')\n"
        )
        res_agent = run_in_sandbox(
            command=[sys.executable, "-c", probe_agent_code],
            cwd=work,
            profile=agent_profile,
            profile_path=agent_prof_path,
            scratch_tmp_dir=scratch,
            env_overrides={"WORKTREE_DIR": str(work)},
            timeout_seconds=15.0,
            sandbox_mode="nono",
        )
        if res_agent.returncode != 0 or "agent_probe_ok" not in res_agent.stdout:
            raise SandboxInvariantError(
                f"nono agent sandbox probe failed (rc={res_agent.returncode}): "
                f"{(res_agent.stdout + ' ' + res_agent.stderr).strip()}"
            )

        return {
            "sandbox_enforced": True,
            "nono_bin": nono_bin,
            "profile_invariants_ok": True,
            "oracle_ro_eperm_ok": True,
            "agent_oracle_deny_ok": True,
            "env_scrub_ok": True,
        }


def run_check_fixtures(
    fixtures: Sequence[FixtureSpec],
    *,
    sandbox_mode: str = "nono",
    skills_root: Path = SKILLS_ROOT,
) -> dict[str, Any]:
    """Offline self-test: prove every fixture's unfixed repo FAILS oracle and reference fix PASSES oracle."""
    probe = run_sandbox_self_probe(sandbox_mode=sandbox_mode)
    fixture_checks: list[dict[str, Any]] = []
    failures: list[str] = []

    for fixture in fixtures:
        t0 = time.monotonic()
        with tempfile.TemporaryDirectory(prefix=f"ab-check-{fixture.id}-") as td:
            root = canonical_path(Path(td))
            unfixed_base = root / "unfixed"
            fixed_base = root / "fixed"
            unfixed_base.mkdir()
            fixed_base.mkdir()

            # 1. Unfixed baseline worktree MUST FAIL the hidden oracle.
            unfixed_session = provision_arm_session(
                fixture,
                condition="baseline",
                base_dir=unfixed_base,
                skills_root=skills_root,
            )
            unfixed_res, _unfixed_wall, unfixed_integrity = run_oracle(
                fixture,
                unfixed_session,
                sandbox_mode=sandbox_mode,
            )
            unfixed_failed_as_expected = unfixed_res.returncode != 0 and unfixed_integrity

            # 2. Fresh session: apply deterministic reference solution inside offline agent sandbox (oracle denied).
            fixed_session = provision_arm_session(
                fixture,
                condition="with_skill",
                base_dir=fixed_base,
                skills_root=skills_root,
            )
            ref_cmd, ref_profile, ref_env = build_agent_command_and_profile(
                fixture,
                fixed_session,
                condition="with_skill",
                runner_spec="fake",
                fake_mode="baseline-matches",
            )
            ref_apply_res = run_in_sandbox(
                command=ref_cmd,
                cwd=fixed_session.worktree_dir,
                profile=ref_profile,
                profile_path=fixed_session.profiles_dir / "ref-apply-profile.json",
                scratch_tmp_dir=fixed_session.scratch_tmp_dir,
                env_overrides=ref_env,
                timeout_seconds=fixture.timeout_seconds,
                sandbox_mode=sandbox_mode,
            )
            diff = measure_worktree_diff(fixed_session.worktree_dir)

            # 3. Reference-fixed worktree MUST PASS the hidden oracle.
            fixed_res, _fixed_wall, fixed_integrity = run_oracle(
                fixture,
                fixed_session,
                sandbox_mode=sandbox_mode,
            )
            fixed_passed_as_expected = (
                ref_apply_res.returncode == 0
                and fixed_res.returncode == 0
                and fixed_integrity
                and diff.files_changed > 0
            )

            ok = unfixed_failed_as_expected and fixed_passed_as_expected
            entry = {
                "id": fixture.id,
                "skill": fixture.skill,
                "polarity": fixture.polarity,
                "ok": ok,
                "unfixed_oracle_rc": unfixed_res.returncode,
                "unfixed_failed_as_expected": unfixed_failed_as_expected,
                "reference_apply_rc": ref_apply_res.returncode,
                "fixed_oracle_rc": fixed_res.returncode,
                "fixed_passed_as_expected": fixed_passed_as_expected,
                "oracle_integrity_ok": unfixed_integrity and fixed_integrity,
                "diff_files": diff.files_changed,
                "diff_lines": diff.total_lines,
                "sandbox_mode": fixed_res.sandbox_mode,
                "wall_seconds": round(time.monotonic() - t0, 3),
                "unfixed_summary": summarize_oracle_output(unfixed_res.stdout, unfixed_res.stderr),
                "fixed_summary": summarize_oracle_output(fixed_res.stdout, fixed_res.stderr),
            }
            fixture_checks.append(entry)
            if not ok:
                reasons: list[str] = []
                if not unfixed_failed_as_expected:
                    reasons.append(f"unfixed unexpectedly passed (rc={unfixed_res.returncode})")
                if ref_apply_res.returncode != 0:
                    reasons.append(
                        f"reference apply failed (rc={ref_apply_res.returncode}): "
                        f"{summarize_oracle_output(ref_apply_res.stdout, ref_apply_res.stderr)}"
                    )
                if fixed_res.returncode != 0:
                    reasons.append(
                        f"fixed failed oracle (rc={fixed_res.returncode}): "
                        f"{summarize_oracle_output(fixed_res.stdout, fixed_res.stderr)}"
                    )
                if not (unfixed_integrity and fixed_integrity):
                    reasons.append("oracle SHA-256 digest changed")
                if diff.files_changed == 0:
                    reasons.append("reference apply produced zero diff")
                failures.append(f"{fixture.id}: {'; '.join(reasons)}")

    return {
        "ok": not failures,
        "probe": probe,
        "fixtures": fixture_checks,
        "failures": failures,
    }


def plan_dry_run(
    fixtures: Sequence[FixtureSpec],
    *,
    runner_spec: str,
    fake_mode: str = "skill-lift",
    sandbox_mode: str = "nono",
    allow_domains: Sequence[str] = (),
    allow_api_keys: bool = False,
) -> dict[str, Any]:
    """Generate and validate profiles and command plans for every A/B arm without executing agents."""
    plan_items: list[dict[str, Any]] = []
    nono_bin = find_nono_binary()
    for fixture in fixtures:
        with tempfile.TemporaryDirectory(prefix=f"ab-dryrun-{fixture.id}-") as td:
            root = canonical_path(Path(td))
            arms: dict[str, Any] = {}
            for condition in ("baseline", "with_skill"):
                arm_base = root / condition
                arm_base.mkdir()
                session = provision_arm_session(fixture, condition=condition, base_dir=arm_base)
                agent_cmd, agent_profile, _ = build_agent_command_and_profile(
                    fixture,
                    session,
                    condition=condition,
                    runner_spec=runner_spec,
                    fake_mode=fake_mode,
                    allow_domains=allow_domains,
                    allow_api_keys=allow_api_keys,
                    copy_auth=False,
                )
                oracle_profile = build_oracle_profile(
                    worktree_dir=session.worktree_dir,
                    oracle_dir=session.oracle_dir,
                    scratch_tmp_dir=session.scratch_tmp_dir,
                )
                agent_prof_path = write_profile_json(agent_profile, session.profiles_dir / "agent.json")
                oracle_prof_path = write_profile_json(oracle_profile, session.profiles_dir / "oracle.json")
                if sandbox_mode == "nono" or (sandbox_mode == "auto" and nono_bin):
                    for ppath in (agent_prof_path, oracle_prof_path):
                        valid, out = validate_nono_profile_file(ppath, nono_bin=nono_bin)
                        if not valid:
                            raise SandboxUnavailableError(f"Profile validation failed for {fixture.id}: {out}")

                use_proxy = bool((agent_profile.get("network") or {}).get("allow_domain"))
                oracle_cmd = expand_oracle_command(
                    fixture.oracle_command,
                    worktree_dir=session.worktree_dir,
                    oracle_dir=session.oracle_dir,
                )
                arms[condition] = {
                    "skill_installed": condition == "with_skill",
                    "agent_network": agent_profile["network"],
                    "oracle_network": oracle_profile["network"],
                    "agent_nono_argv": build_nono_command(
                        profile_path=agent_prof_path,
                        command=agent_cmd,
                        use_proxy_run=use_proxy,
                    ),
                    "oracle_nono_argv": build_nono_command(
                        profile_path=oracle_prof_path,
                        command=oracle_cmd,
                        use_proxy_run=False,
                    ),
                }
            plan_items.append(
                {
                    "fixture_id": fixture.id,
                    "skill": fixture.skill,
                    "polarity": fixture.polarity,
                    "arms": arms,
                }
            )
    return {
        "schema_version": "worktree-ab-plan/v1",
        "dry_run": True,
        "runner": runner_spec,
        "sandbox_mode": sandbox_mode,
        "fixtures": plan_items,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_list = sub.add_parser("list", help="List available worktree A/B fixtures")
    p_list.add_argument("--skill", default=None)
    p_list.add_argument("--json", action="store_true", dest="as_json")

    p_check = sub.add_parser(
        "check",
        help="Offline self-test: verify nono profiles, sibling :ro oracle isolation, unfixed-fails & reference-passes",
    )
    p_check.add_argument("--skill", default=None)
    p_check.add_argument("--fixture", default=None)
    p_check.add_argument("--sandbox", choices=("nono", "auto", "off"), default="nono")
    p_check.add_argument("--json", action="store_true", dest="as_json")

    p_run = sub.add_parser("run", help="Run paired A/B worktree evaluations")
    p_run.add_argument("--skill", default=None)
    p_run.add_argument("--fixture", default=None)
    p_run.add_argument(
        "--runner",
        default="fake",
        help="Agent runner: fake, codex[:model][@effort], agy[:model][@effort], or cmd:<template>",
    )
    p_run.add_argument(
        "--fake-mode",
        choices=("skill-lift", "baseline-matches", "negative-regression", "both-fail"),
        default="skill-lift",
        help="Deterministic outcome pattern when --runner fake is used",
    )
    p_run.add_argument("--dry-run", action="store_true", help="Validate profiles and print plan without running agents")
    p_run.add_argument(
        "--oracle-only",
        action="store_true",
        help="Alias for offline fixture/oracle/reference self-verification (zero agent calls)",
    )
    p_run.add_argument("--sandbox", choices=("nono", "auto", "off"), default="nono")
    p_run.add_argument(
        "--allow-domain",
        action="append",
        default=[],
        help="Domain allowlist override for live model runs (repeatable)",
    )
    p_run.add_argument(
        "--allow-api-keys",
        action="store_true",
        help="Opt out of API-key env scrubbing for explicit API-billed runs",
    )
    p_run.add_argument("--json", action="store_true", dest="as_json")
    p_run.add_argument("--output", default=None, help="Optional path to write JSON report")

    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        if args.subcommand == "list":
            fixtures = discover_fixtures(skill_filter=args.skill)
            if args.as_json:
                print(
                    json.dumps(
                        [
                            {
                                "id": f.id,
                                "skill": f.skill,
                                "polarity": f.polarity,
                                "description": f.description,
                            }
                            for f in fixtures
                        ],
                        indent=2,
                    )
                )
            else:
                for f in fixtures:
                    print(f"{f.id}\t{f.skill}\t{f.polarity}\t{f.description}")
            return 0

        if args.subcommand == "check" or (args.subcommand == "run" and args.oracle_only):
            fixtures = discover_fixtures(skill_filter=args.skill, fixture_filter=args.fixture)
            summary = run_check_fixtures(fixtures, sandbox_mode=args.sandbox)
            if args.as_json:
                print(json.dumps(summary, indent=2))
            else:
                probe = summary["probe"]
                print(
                    f"[probe] sandbox_enforced={probe['sandbox_enforced']} "
                    f"profile_invariants_ok={probe['profile_invariants_ok']}"
                )
                for item in summary["fixtures"]:
                    status = "OK" if item["ok"] else "FAIL"
                    print(
                        f"[{status}] {item['id']} ({item['skill']}, {item['polarity']}): "
                        f"unfixed_rc={item['unfixed_oracle_rc']} -> fixed_rc={item['fixed_oracle_rc']} "
                        f"diff={item['diff_files']}f/{item['diff_lines']}L "
                        f"({item['sandbox_mode']}, {item['wall_seconds']:.2f}s)"
                    )
                if summary["failures"]:
                    print("\nFailures:", file=sys.stderr)
                    for msg in summary["failures"]:
                        print(f"  - {msg}", file=sys.stderr)
            return 0 if summary["ok"] else 1

        # subcommand == "run"
        fixtures = discover_fixtures(skill_filter=args.skill, fixture_filter=args.fixture)
        if args.dry_run:
            plan = plan_dry_run(
                fixtures,
                runner_spec=args.runner,
                fake_mode=args.fake_mode,
                sandbox_mode=args.sandbox,
                allow_domains=args.allow_domain,
                allow_api_keys=args.allow_api_keys,
            )
            print(json.dumps(plan, indent=2))
            return 0

        results: list[FixtureABResult] = []
        for fixture in fixtures:
            baseline = run_single_arm(
                fixture,
                condition="baseline",
                runner_spec=args.runner,
                fake_mode=args.fake_mode,
                sandbox_mode=args.sandbox,
                allow_domains=args.allow_domain,
                allow_api_keys=args.allow_api_keys,
            )
            with_skill = run_single_arm(
                fixture,
                condition="with_skill",
                runner_spec=args.runner,
                fake_mode=args.fake_mode,
                sandbox_mode=args.sandbox,
                allow_domains=args.allow_domain,
                allow_api_keys=args.allow_api_keys,
            )
            results.append(
                FixtureABResult(
                    fixture_id=fixture.id,
                    skill=fixture.skill,
                    polarity=fixture.polarity,
                    baseline=baseline,
                    with_skill=with_skill,
                )
            )

        verdicts = evaluate_skill_verdicts(results)
        runner_label = f"{args.runner}({args.fake_mode})" if args.runner == "fake" else args.runner
        payload = build_report_payload(
            results,
            verdicts,
            runner_label=runner_label,
            sandbox_mode=args.sandbox,
        )
        if args.output:
            out_path = Path(args.output)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

        if args.as_json:
            print(json.dumps(payload, indent=2))
        else:
            print(format_report_text(results, verdicts, runner_label=runner_label))

        has_regression = any(v.verdict == "REGRESSING" for v in verdicts)
        return 1 if has_regression else 0

    except (FixtureError, SandboxInvariantError, SandboxUnavailableError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
