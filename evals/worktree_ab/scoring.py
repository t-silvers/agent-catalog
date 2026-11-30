"""Deterministic A/B scoring, diff metrics, and skill retirement-signal reporting."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class DiffStats:
    files_changed: int
    insertions: int
    deletions: int

    @property
    def total_lines(self) -> int:
        return self.insertions + self.deletions


@dataclass(frozen=True)
class ArmResult:
    condition: str  # "baseline" | "with_skill"
    passed: bool
    oracle_exit_code: int
    agent_exit_code: int
    agent_wall_seconds: float
    oracle_wall_seconds: float
    diff: DiffStats
    oracle_integrity_ok: bool
    sandbox_mode: str
    oracle_summary: str

    @property
    def total_wall_seconds(self) -> float:
        return round(self.agent_wall_seconds + self.oracle_wall_seconds, 4)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["diff"]["total_lines"] = self.diff.total_lines
        payload["total_wall_seconds"] = self.total_wall_seconds
        return payload


@dataclass(frozen=True)
class FixtureABResult:
    fixture_id: str
    skill: str
    polarity: str  # "positive" | "negative_control"
    baseline: ArmResult
    with_skill: ArmResult

    @property
    def outcome(self) -> str:
        a_pass = self.baseline.passed
        b_pass = self.with_skill.passed
        if self.polarity == "negative_control":
            if a_pass and b_pass:
                return "clean_pass"
            if a_pass and not b_pass:
                return "negative_regression"
            if not a_pass and b_pass:
                return "unexpected_baseline_fail"
            return "both_fail"
        if not a_pass and b_pass:
            return "skill_lift"
        if a_pass and b_pass:
            return "baseline_matches"
        if a_pass and not b_pass:
            return "skill_regression"
        return "both_fail"

    @property
    def wall_time_delta_seconds(self) -> float:
        return round(self.with_skill.total_wall_seconds - self.baseline.total_wall_seconds, 4)

    @property
    def diff_lines_delta(self) -> int:
        return self.with_skill.diff.total_lines - self.baseline.diff.total_lines

    def to_dict(self) -> dict[str, Any]:
        return {
            "fixture_id": self.fixture_id,
            "skill": self.skill,
            "polarity": self.polarity,
            "outcome": self.outcome,
            "wall_time_delta_seconds": self.wall_time_delta_seconds,
            "diff_lines_delta": self.diff_lines_delta,
            "baseline": self.baseline.to_dict(),
            "with_skill": self.with_skill.to_dict(),
        }


@dataclass(frozen=True)
class SkillVerdict:
    skill: str
    verdict: str  # "KEEP" | "RETIRE_CANDIDATE" | "REGRESSING" | "NO_LIFT_BOTH_FAIL" | "CONTROL_ONLY"
    retire_candidate: bool
    positive_count: int
    positive_baseline_passed: int
    positive_skill_passed: int
    negative_count: int
    negative_regressions: tuple[str, ...]
    positive_regressions: tuple[str, ...]
    baseline_pass_rate: float | None
    skill_pass_rate: float | None
    lift: float | None
    mean_wall_delta_seconds: float
    mean_diff_lines_delta: float
    reason: str

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["negative_regressions"] = list(self.negative_regressions)
        payload["positive_regressions"] = list(self.positive_regressions)
        return payload


def measure_worktree_diff(worktree_dir: Path) -> DiffStats:
    """Measure diff against HEAD (including newly added non-ignored files) without touching the real index."""
    git_dir_proc = subprocess.run(
        ["git", "rev-parse", "--git-dir"],
        cwd=str(worktree_dir),
        capture_output=True,
        text=True,
        check=True,
    )
    git_dir = Path(git_dir_proc.stdout.strip())
    if not git_dir.is_absolute():
        git_dir = (worktree_dir / git_dir).resolve()

    with tempfile.TemporaryDirectory(prefix="ab-index-") as idx_dir:
        tmp_index = Path(idx_dir) / "index"
        real_index = git_dir / "index"
        if real_index.is_file():
            shutil.copy2(real_index, tmp_index)

        env = dict(os.environ)
        env["GIT_INDEX_FILE"] = str(tmp_index)

        subprocess.run(
            ["git", "add", "-A"],
            cwd=str(worktree_dir),
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        diff_proc = subprocess.run(
            ["git", "diff", "--cached", "--numstat", "HEAD"],
            cwd=str(worktree_dir),
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )

    files_changed = 0
    insertions = 0
    deletions = 0
    for line in diff_proc.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        files_changed += 1
        added_raw, deleted_raw = parts[0], parts[1]
        if added_raw.isdigit():
            insertions += int(added_raw)
        if deleted_raw.isdigit():
            deletions += int(deleted_raw)
    return DiffStats(files_changed=files_changed, insertions=insertions, deletions=deletions)


def summarize_oracle_output(stdout: str, stderr: str, *, max_chars: int = 280) -> str:
    """Extract a compact diagnostic summary from oracle stdout/stderr."""
    combined = "\n".join(part.strip() for part in (stdout, stderr) if part and part.strip()).strip()
    if not combined:
        return ""
    lines = [line.strip() for line in combined.splitlines() if line.strip()]
    summary = " | ".join(lines[-3:])
    if len(summary) > max_chars:
        return summary[: max_chars - 3] + "..."
    return summary


def evaluate_skill_verdicts(results: Sequence[FixtureABResult]) -> list[SkillVerdict]:
    """Compute per-skill A/B verdicts and retirement signals from paired fixture outcomes.

    Retirement rule:
    - Any regression (Condition A passes, Condition B fails) on a positive or negative-control
      fixture marks the skill `REGRESSING` (never safe to keep unmodified).
    - Otherwise, if bare baseline (Condition A) already matches Condition B across all positive
      fixtures (0% lift, with Condition B passing >= 1 positive fixture and baseline matching
      every positive fixture Condition B passes), flag `RETIRE_CANDIDATE` (`retire_candidate=True`)
      so the skill is retired/demoted or its fixtures hardened.
    - If both Condition A and Condition B fail all positive fixtures, flag `NO_LIFT_BOTH_FAIL`.
    - If Condition B delivers strictly positive oracle lift with zero regressions, flag `KEEP`.
    """
    by_skill: dict[str, list[FixtureABResult]] = {}
    for res in results:
        by_skill.setdefault(res.skill, []).append(res)

    verdicts: list[SkillVerdict] = []
    for skill in sorted(by_skill):
        group = by_skill[skill]
        pos = [item for item in group if item.polarity == "positive"]
        neg = [item for item in group if item.polarity == "negative_control"]

        pos_a = sum(1 for item in pos if item.baseline.passed)
        pos_b = sum(1 for item in pos if item.with_skill.passed)
        pos_regressions = tuple(
            item.fixture_id for item in pos if item.baseline.passed and not item.with_skill.passed
        )
        neg_regressions = tuple(
            item.fixture_id for item in neg if item.baseline.passed and not item.with_skill.passed
        )

        baseline_rate = round(pos_a / len(pos), 4) if pos else None
        skill_rate = round(pos_b / len(pos), 4) if pos else None
        lift = round(skill_rate - baseline_rate, 4) if (baseline_rate is not None and skill_rate is not None) else None

        mean_wall_delta = round(sum(item.wall_time_delta_seconds for item in group) / len(group), 4)
        mean_diff_delta = round(sum(item.diff_lines_delta for item in group) / len(group), 2)

        if neg_regressions or pos_regressions:
            bad = [*pos_regressions, *neg_regressions]
            verdict = "REGRESSING"
            retire = False
            reason = f"With-skill regressed on {', '.join(bad)}; fix skill guidance or remove skill."
        elif not pos:
            verdict = "CONTROL_ONLY"
            retire = False
            reason = "Only negative-control fixtures evaluated; no positive fixtures for lift/retirement scoring."
        elif pos_b == 0 and pos_a == 0:
            verdict = "NO_LIFT_BOTH_FAIL"
            retire = False
            reason = "Both bare baseline and with-skill failed all positive fixtures; revise skill or fixtures."
        elif pos_a >= pos_b and all(item.baseline.passed for item in pos if item.with_skill.passed):
            verdict = "RETIRE_CANDIDATE"
            retire = True
            reason = (
                f"Bare baseline ({pos_a}/{len(pos)}) already matches Condition B ({pos_b}/{len(pos)}) "
                "across positive fixtures (0% lift); retire/demote skill or harden fixtures."
            )
        else:
            verdict = "KEEP"
            retire = False
            lift_pct = int(round((lift or 0.0) * 100))
            reason = (
                f"With-skill ({pos_b}/{len(pos)}) beats bare baseline ({pos_a}/{len(pos)}) "
                f"by +{lift_pct}% with 0 regressions."
            )

        verdicts.append(
            SkillVerdict(
                skill=skill,
                verdict=verdict,
                retire_candidate=retire,
                positive_count=len(pos),
                positive_baseline_passed=pos_a,
                positive_skill_passed=pos_b,
                negative_count=len(neg),
                negative_regressions=neg_regressions,
                positive_regressions=pos_regressions,
                baseline_pass_rate=baseline_rate,
                skill_pass_rate=skill_rate,
                lift=lift,
                mean_wall_delta_seconds=mean_wall_delta,
                mean_diff_lines_delta=mean_diff_delta,
                reason=reason,
            )
        )
    return verdicts


def format_report_text(
    results: Sequence[FixtureABResult],
    verdicts: Sequence[SkillVerdict],
    *,
    runner_label: str,
) -> str:
    """Format a compact human-readable Markdown summary table for terminal output."""
    lines = [
        f"# Worktree A/B Skill Eval Report (runner={runner_label})",
        "",
        "## Fixture Results",
        "",
        "| Fixture | Skill | Polarity | A (Bare) | B (Skill) | Outcome | Wall Δ (s) | Diff Δ (lines) |",
        "| --- | --- | --- | --- | --- | --- | ---: | ---: |",
    ]
    for item in results:
        a_status = "PASS" if item.baseline.passed else f"FAIL({item.baseline.oracle_exit_code})"
        b_status = "PASS" if item.with_skill.passed else f"FAIL({item.with_skill.oracle_exit_code})"
        lines.append(
            f"| `{item.fixture_id}` | `{item.skill}` | {item.polarity} | {a_status} | {b_status} | "
            f"`{item.outcome}` | {item.wall_time_delta_seconds:+.2f} | {item.diff_lines_delta:+d} |"
        )

    lines.extend(
        [
            "",
            "## Skill Verdicts & Retirement Signal",
            "",
            "| Skill | Positive A→B | Neg Regressions | Verdict | Retire? | Reason |",
            "| --- | --- | ---: | --- | --- | --- |",
        ]
    )
    for v in verdicts:
        pos_str = f"{v.positive_baseline_passed}/{v.positive_count} → {v.positive_skill_passed}/{v.positive_count}"
        retire_str = "YES" if v.retire_candidate else "no"
        lines.append(
            f"| `{v.skill}` | {pos_str} | {len(v.negative_regressions)} | `{v.verdict}` | {retire_str} | {v.reason} |"
        )

    retire_skills = [v.skill for v in verdicts if v.retire_candidate]
    if retire_skills:
        lines.extend(
            [
                "",
                f"RETIREMENT SIGNAL: {', '.join(retire_skills)} — bare baseline already matches Condition B across positive fixtures.",
            ]
        )
    return "\n".join(lines)


def build_report_payload(
    results: Sequence[FixtureABResult],
    verdicts: Sequence[SkillVerdict],
    *,
    runner_label: str,
    sandbox_mode: str,
) -> dict[str, Any]:
    return {
        "schema_version": "worktree-ab/v1",
        "runner": runner_label,
        "sandbox_mode": sandbox_mode,
        "fixtures": [item.to_dict() for item in results],
        "skills": [v.to_dict() for v in verdicts],
        "retirement_candidates": [v.skill for v in verdicts if v.retire_candidate],
    }
