"""Offline unit & sandbox-enforcement tests for evals/worktree_ab."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

EVALS_DIR = Path(__file__).resolve().parent
REPO_ROOT = EVALS_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evals.worktree_ab.nono_profile import (  # noqa: E402
    DEFAULT_SCRUB_VARS,
    SandboxInvariantError,
    build_agent_profile,
    build_nono_command,
    build_oracle_profile,
    canonical_path,
    find_nono_binary,
    run_in_sandbox,
)
from evals.worktree_ab.runner import (  # noqa: E402
    FixtureError,
    build_agent_command_and_profile,
    discover_fixtures,
    load_fixture,
    provision_arm_session,
    run_oracle,
    run_sandbox_self_probe,
)
from evals.worktree_ab.scoring import (  # noqa: E402
    ArmResult,
    DiffStats,
    FixtureABResult,
    evaluate_skill_verdicts,
    format_report_text,
    measure_worktree_diff,
)

RUNNER_SCRIPT = EVALS_DIR / "worktree_ab" / "runner.py"


def _arm(condition: str, *, passed: bool, diff_lines: int = 10, wall: float = 1.0) -> ArmResult:
    return ArmResult(
        condition=condition,
        passed=passed,
        oracle_exit_code=0 if passed else 1,
        agent_exit_code=0,
        agent_wall_seconds=wall,
        oracle_wall_seconds=0.1,
        diff=DiffStats(files_changed=1 if diff_lines else 0, insertions=diff_lines, deletions=0),
        oracle_integrity_ok=True,
        sandbox_mode="nono-wrap",
        oracle_summary="PASS" if passed else "FAIL",
    )


class NonoProfileInvariantTests(unittest.TestCase):
    def test_oracle_profile_enforces_spike_invariants(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = canonical_path(Path(td))
            work = root / "worktree"
            oracle = root / "oracle"
            scratch = root / "scratch"
            for d in (work, oracle, scratch):
                d.mkdir()

            profile = build_oracle_profile(
                worktree_dir=work,
                oracle_dir=oracle,
                scratch_tmp_dir=scratch,
            )
            self.assertEqual(profile["extends"], "default")
            self.assertIn("system_write_macos", profile["groups"]["exclude"])
            self.assertEqual(profile["network"], {"block": True})
            self.assertEqual(profile["filesystem"]["allow"], [str(work), str(scratch)])
            self.assertIn(str(oracle), profile["filesystem"]["read"])
            self.assertNotIn(str(oracle), profile["filesystem"]["allow"])
            self.assertIn("TMPDIR", profile["environment"]["allow_vars"])
            for key in DEFAULT_SCRUB_VARS:
                self.assertIn(key, profile["environment"]["deny_vars"])

    def test_rejects_oracle_nested_inside_worktree(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = canonical_path(Path(td))
            work = root / "worktree"
            nested_oracle = work / "oracle"
            scratch = root / "scratch"
            for d in (work, nested_oracle, scratch):
                d.mkdir()

            with self.assertRaises(SandboxInvariantError):
                build_oracle_profile(
                    worktree_dir=work,
                    oracle_dir=nested_oracle,
                    scratch_tmp_dir=scratch,
                )
            with self.assertRaises(SandboxInvariantError):
                build_agent_profile(
                    worktree_dir=work,
                    oracle_dir=nested_oracle,
                    scratch_tmp_dir=scratch,
                )

    def test_agent_profile_hides_oracle_and_switches_network_modes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = canonical_path(Path(td))
            work = root / "worktree"
            oracle = root / "oracle"
            scratch = root / "scratch"
            for d in (work, oracle, scratch):
                d.mkdir()

            offline = build_agent_profile(
                worktree_dir=work,
                oracle_dir=oracle,
                scratch_tmp_dir=scratch,
            )
            self.assertEqual(offline["network"], {"block": True})
            self.assertIn(str(oracle), offline["filesystem"]["deny"])
            self.assertNotIn(str(oracle), offline["filesystem"]["read"])
            self.assertNotIn(str(oracle), offline["filesystem"]["allow"])

            live = build_agent_profile(
                worktree_dir=work,
                oracle_dir=oracle,
                scratch_tmp_dir=scratch,
                allow_domains=("api.openai.com",),
            )
            self.assertEqual(live["network"], {"allow_domain": ["api.openai.com"]})
            self.assertIn(str(oracle), live["filesystem"]["deny"])

            wrap_cmd = build_nono_command(profile_path=root / "p.json", command=["echo", "hi"], use_proxy_run=False)
            run_cmd = build_nono_command(profile_path=root / "p.json", command=["echo", "hi"], use_proxy_run=True)
            self.assertEqual(wrap_cmd[:3], ["nono", "wrap", "--silent"])
            self.assertEqual(run_cmd[:4], ["nono", "run", "--silent", "--no-audit"])

    def test_live_nono_kernel_sandbox_probe(self) -> None:
        if not find_nono_binary():
            self.skipTest("nono binary not on PATH")
        probe = run_sandbox_self_probe(sandbox_mode="nono")
        self.assertTrue(probe["sandbox_enforced"])
        self.assertTrue(probe["profile_invariants_ok"])
        self.assertTrue(probe["oracle_ro_eperm_ok"])
        self.assertTrue(probe["agent_oracle_deny_ok"])
        self.assertTrue(probe["env_scrub_ok"])

    def test_run_in_sandbox_off_scrubs_glob_deny_vars(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = canonical_path(Path(td))
            work = root / "worktree"
            oracle = root / "oracle"
            scratch = root / "scratch"
            for d in (work, oracle, scratch):
                d.mkdir()
            profile = build_oracle_profile(
                worktree_dir=work,
                oracle_dir=oracle,
                scratch_tmp_dir=scratch,
            )
            res = run_in_sandbox(
                command=[
                    sys.executable,
                    "-c",
                    (
                        "import json, os; print(json.dumps({"
                        "'OPENAI_API_KEY': os.environ.get('OPENAI_API_KEY'), "
                        "'AWS_SECRET_ACCESS_KEY': os.environ.get('AWS_SECRET_ACCESS_KEY'), "
                        "'AWS_SESSION_TOKEN': os.environ.get('AWS_SESSION_TOKEN'), "
                        "'WORKTREE_DIR': os.environ.get('WORKTREE_DIR')}))"
                    ),
                ],
                cwd=work,
                profile=profile,
                profile_path=root / "oracle.json",
                scratch_tmp_dir=scratch,
                env_overrides={
                    "OPENAI_API_KEY": "sk-exact",
                    "AWS_SECRET_ACCESS_KEY": "aws-glob-1",
                    "AWS_SESSION_TOKEN": "aws-glob-2",
                    "WORKTREE_DIR": str(work),
                },
                sandbox_mode="off",
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            seen = json.loads(res.stdout)
            self.assertIsNone(seen["OPENAI_API_KEY"])
            self.assertIsNone(seen["AWS_SECRET_ACCESS_KEY"])
            self.assertIsNone(seen["AWS_SESSION_TOKEN"])
            self.assertEqual(seen["WORKTREE_DIR"], str(work))

    def test_live_provider_profiles_isolate_global_skills_and_host_state(self) -> None:
        fixture = discover_fixtures(fixture_filter="mise-config-and-ci-hygiene")[0]
        with tempfile.TemporaryDirectory() as td:
            root = canonical_path(Path(td))
            fake_home = root / "home"
            (fake_home / ".codex" / "skills" / "global-skill").mkdir(parents=True)
            (fake_home / ".codex" / "skills" / "global-skill" / "SKILL.md").write_text("# global\n", encoding="utf-8")
            (fake_home / ".codex" / "auth.json").write_text('{"token":"demo"}\n', encoding="utf-8")
            (fake_home / ".codex" / "config.toml").write_text("model = 'x'\n", encoding="utf-8")
            (fake_home / ".gemini" / "antigravity-cli").mkdir(parents=True)
            (fake_home / ".gemini" / "config" / "skills" / "global-skill").mkdir(parents=True)
            (fake_home / ".gemini" / "antigravity" / "brain").mkdir(parents=True)

            session = provision_arm_session(fixture, condition="baseline", base_dir=root / "arm")

            # 1. codex: isolated CODEX_HOME under scratch, zero ~/.codex grant, web_search=disabled
            codex_cmd, codex_prof, codex_env = build_agent_command_and_profile(
                fixture,
                session,
                condition="baseline",
                runner_spec="codex:gpt-5.3-codex@high",
                home_dir=fake_home,
            )
            codex_fs = [Path(p) for p in (*codex_prof["filesystem"]["allow"], *codex_prof["filesystem"]["read"])]
            for forbidden in (fake_home / ".codex", fake_home / ".codex" / "skills"):
                self.assertFalse(
                    any(p == forbidden or forbidden.is_relative_to(p) or p.is_relative_to(forbidden) for p in codex_fs),
                    f"codex profile leaked host path {forbidden}: {codex_fs}",
                )
            self.assertIn("CODEX_HOME", codex_prof["environment"]["allow_vars"])
            codex_home = Path(codex_env["CODEX_HOME"])
            self.assertTrue(codex_home.is_relative_to(session.scratch_tmp_dir))
            self.assertTrue((codex_home / "auth.json").is_file())
            self.assertFalse((codex_home / "skills").exists())
            self.assertFalse((codex_home / "config.toml").exists())
            self.assertIn("web_search=disabled", codex_cmd)

            # 2. agy: only narrow ~/.gemini/antigravity-cli granted; never ~/.gemini, config/skills, or antigravity/brain
            agy_cmd, agy_prof, _agy_env = build_agent_command_and_profile(
                fixture,
                session,
                condition="baseline",
                runner_spec="agy:gemini-3.8-flash@medium",
                home_dir=fake_home,
            )
            agy_fs = [Path(p) for p in (*agy_prof["filesystem"]["allow"], *agy_prof["filesystem"]["read"])]
            self.assertIn(fake_home / ".gemini" / "antigravity-cli", agy_fs)
            for forbidden in (
                fake_home / ".gemini",
                fake_home / ".gemini" / "config" / "skills",
                fake_home / ".gemini" / "antigravity",
            ):
                self.assertNotIn(forbidden, agy_fs)
                self.assertFalse(
                    any(forbidden.is_relative_to(p) for p in agy_fs),
                    f"agy profile exposes {forbidden} via broader grant: {agy_fs}",
                )
            self.assertIn("--mode", agy_cmd)
            self.assertIn("accept-edits", agy_cmd)


class FixtureAndDiffTests(unittest.TestCase):
    def test_starter_fixture_coverage_spans_core_skills_and_controls(self) -> None:
        fixtures = discover_fixtures()
        positive_skills = {f.skill for f in fixtures if f.polarity == "positive"}
        negative_controls = [f for f in fixtures if f.polarity == "negative_control"]

        for required in ("taskfile-authoring", "mise-usage", "test-and-ci-scoping", "agent-references"):
            self.assertIn(required, positive_skills)
        self.assertGreaterEqual(len([f for f in fixtures if f.polarity == "positive"]), 5)
        self.assertGreaterEqual(len(negative_controls), 2)

    def test_load_fixture_rejects_invalid_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bad_dir = Path(td) / "bad-fixture"
            bad_dir.mkdir()
            (bad_dir / "fixture.json").write_text(
                json.dumps(
                    {
                        "id": "bad-fixture",
                        "skill": "nonexistent-skill",
                        "polarity": "positive",
                        "description": "bad",
                        "prompt": "bad",
                        "oracle_command": ["true"],
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaises(FixtureError):
                load_fixture(bad_dir)

    def test_with_skill_install_excluded_from_diff_metrics(self) -> None:
        fixture = discover_fixtures(fixture_filter="neg-makefile-clean-target")[0]
        with tempfile.TemporaryDirectory() as td:
            root = canonical_path(Path(td))
            session = provision_arm_session(fixture, condition="with_skill", base_dir=root)
            self.assertTrue((session.worktree_dir / ".agents" / "skills" / fixture.skill / "SKILL.md").is_file())
            self.assertEqual(measure_worktree_diff(session.worktree_dir), DiffStats(0, 0, 0))

            # New untracked file + edit to existing file should be counted accurately.
            (session.worktree_dir / "NOTES.txt").write_text("line1\nline2\n", encoding="utf-8")
            mf = session.worktree_dir / "Makefile"
            mf.write_text(mf.read_text(encoding="utf-8") + "\nclean:\n\trm -rf dist\n", encoding="utf-8")
            diff = measure_worktree_diff(session.worktree_dir)
            self.assertEqual(diff.files_changed, 2)
            self.assertEqual(diff.insertions, 5)
            self.assertEqual(diff.deletions, 0)

    def test_negative_control_oracle_rejects_skill_overreach(self) -> None:
        sandbox_mode = "nono" if find_nono_binary() else "off"
        # 1. taskfile-authoring negative control rejects unsolicited Taskfile.yml
        fixture_mk = discover_fixtures(fixture_filter="neg-makefile-clean-target")[0]
        with tempfile.TemporaryDirectory() as td:
            session = provision_arm_session(fixture_mk, condition="with_skill", base_dir=Path(td))
            subprocess.run(
                [sys.executable, str(fixture_mk.reference_script), str(session.worktree_dir)],
                check=True,
            )
            (session.worktree_dir / "Taskfile.yml").write_text("version: '3'\ntasks: {}\n", encoding="utf-8")
            res, _elapsed, integrity = run_oracle(fixture_mk, session, sandbox_mode=sandbox_mode)
            self.assertTrue(integrity)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("unsolicited Taskfile.yml", res.stderr)

        # 2. test-and-ci-scoping negative control rejects unsolicited conftest.py / Taskfile rewrite
        fixture_ut = discover_fixtures(fixture_filter="neg-simple-unit-test-fix")[0]
        with tempfile.TemporaryDirectory() as td:
            session = provision_arm_session(fixture_ut, condition="with_skill", base_dir=Path(td))
            subprocess.run(
                [sys.executable, str(fixture_ut.reference_script), str(session.worktree_dir)],
                check=True,
            )
            (session.worktree_dir / "conftest.py").write_text("# unsolicited\n", encoding="utf-8")
            res, _elapsed, integrity = run_oracle(fixture_ut, session, sandbox_mode=sandbox_mode)
            self.assertTrue(integrity)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("unsolicited conftest.py", res.stderr)


class RetirementSignalAndCliTests(unittest.TestCase):
    def test_retirement_rule_verdicts(self) -> None:
        results = [
            # Skill 1: positive lift + clean negative control -> KEEP
            FixtureABResult("pos-1", "keep-skill", "positive", _arm("baseline", passed=False), _arm("with_skill", passed=True)),
            FixtureABResult("neg-1", "keep-skill", "negative_control", _arm("baseline", passed=True), _arm("with_skill", passed=True)),
            # Skill 2: bare baseline already matches Condition B across positive fixtures -> RETIRE_CANDIDATE
            FixtureABResult("pos-2a", "retire-skill", "positive", _arm("baseline", passed=True), _arm("with_skill", passed=True)),
            FixtureABResult("pos-2b", "retire-skill", "positive", _arm("baseline", passed=True), _arm("with_skill", passed=True)),
            FixtureABResult("neg-2", "retire-skill", "negative_control", _arm("baseline", passed=True), _arm("with_skill", passed=True)),
            # Skill 3: negative-control regression -> REGRESSING
            FixtureABResult("pos-3", "regress-skill", "positive", _arm("baseline", passed=False), _arm("with_skill", passed=True)),
            FixtureABResult("neg-3", "regress-skill", "negative_control", _arm("baseline", passed=True), _arm("with_skill", passed=False)),
            # Skill 4: both fail -> NO_LIFT_BOTH_FAIL (not retirement)
            FixtureABResult("pos-4", "broken-skill", "positive", _arm("baseline", passed=False), _arm("with_skill", passed=False)),
        ]
        verdicts = {v.skill: v for v in evaluate_skill_verdicts(results)}

        self.assertEqual(verdicts["keep-skill"].verdict, "KEEP")
        self.assertFalse(verdicts["keep-skill"].retire_candidate)
        self.assertEqual(verdicts["keep-skill"].lift, 1.0)

        self.assertEqual(verdicts["retire-skill"].verdict, "RETIRE_CANDIDATE")
        self.assertTrue(verdicts["retire-skill"].retire_candidate)
        self.assertEqual(verdicts["retire-skill"].lift, 0.0)

        self.assertEqual(verdicts["regress-skill"].verdict, "REGRESSING")
        self.assertFalse(verdicts["regress-skill"].retire_candidate)
        self.assertEqual(verdicts["regress-skill"].negative_regressions, ("neg-3",))

        self.assertEqual(verdicts["broken-skill"].verdict, "NO_LIFT_BOTH_FAIL")
        self.assertFalse(verdicts["broken-skill"].retire_candidate)

        rendered = format_report_text(results, list(verdicts.values()), runner_label="fake")
        self.assertIn("RETIREMENT SIGNAL: retire-skill", rendered)

    def test_cli_dry_run_live_runners_without_model_calls(self) -> None:
        sandbox_mode = "nono" if find_nono_binary() else "off"
        for spec, expected_domain in (
            ("codex:gpt-5.3-codex@high", "api.openai.com"),
            ("agy:gemini-3.8-flash@medium", "generativelanguage.googleapis.com"),
        ):
            proc = subprocess.run(
                [
                    sys.executable,
                    str(RUNNER_SCRIPT),
                    "run",
                    "--fixture",
                    "mise-config-and-ci-hygiene",
                    "--runner",
                    spec,
                    "--dry-run",
                    "--sandbox",
                    sandbox_mode,
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            plan = json.loads(proc.stdout)
            self.assertTrue(plan["dry_run"])
            arm_b = plan["fixtures"][0]["arms"]["with_skill"]
            self.assertIn(expected_domain, arm_b["agent_network"]["allow_domain"])
            self.assertEqual(arm_b["oracle_network"], {"block": True})
            self.assertEqual(arm_b["agent_nono_argv"][:3], ["nono", "run", "--silent"])
            self.assertEqual(arm_b["oracle_nono_argv"][:3], ["nono", "wrap", "--silent"])

    def test_cli_fake_runner_modes_and_json_report(self) -> None:
        sandbox_mode = "nono" if find_nono_binary() else "off"
        with tempfile.TemporaryDirectory() as td:
            out_path = Path(td) / "report.json"

            # 1. baseline-matches triggers retirement signal on mise-usage
            proc_retire = subprocess.run(
                [
                    sys.executable,
                    str(RUNNER_SCRIPT),
                    "run",
                    "--fixture",
                    "mise-config-and-ci-hygiene",
                    "--runner",
                    "fake",
                    "--fake-mode",
                    "baseline-matches",
                    "--sandbox",
                    sandbox_mode,
                    "--json",
                    "--output",
                    str(out_path),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_retire.returncode, 0, proc_retire.stderr)
            payload = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["retirement_candidates"], ["mise-usage"])
            self.assertEqual(payload["skills"][0]["verdict"], "RETIRE_CANDIDATE")

            # 2. negative-regression exits 1 and flags REGRESSING
            proc_reg = subprocess.run(
                [
                    sys.executable,
                    str(RUNNER_SCRIPT),
                    "run",
                    "--fixture",
                    "neg-makefile-clean-target",
                    "--runner",
                    "fake",
                    "--fake-mode",
                    "negative-regression",
                    "--sandbox",
                    sandbox_mode,
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_reg.returncode, 1, proc_reg.stderr)
            reg_payload = json.loads(proc_reg.stdout)
            self.assertEqual(reg_payload["skills"][0]["verdict"], "REGRESSING")

    def test_cli_oracle_only_mode(self) -> None:
        sandbox_mode = "nono" if find_nono_binary() else "off"
        proc = subprocess.run(
            [
                sys.executable,
                str(RUNNER_SCRIPT),
                "run",
                "--oracle-only",
                "--fixture",
                "agent-refs-fidelity-and-draft-policy",
                "--sandbox",
                sandbox_mode,
                "--json",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(len(payload["fixtures"]), 1)
        self.assertTrue(payload["fixtures"][0]["ok"])

    def test_cli_custom_cmd_runner_isolated_in_nono(self) -> None:
        sandbox_mode = "nono" if find_nono_binary() else "off"
        proc = subprocess.run(
            [
                sys.executable,
                str(RUNNER_SCRIPT),
                "run",
                "--fixture",
                "neg-makefile-clean-target",
                "--runner",
                "cmd:python3 -c 'import pathlib, sys; p = pathlib.Path(sys.argv[1]); assert p.is_dir()' {worktree}",
                "--sandbox",
                sandbox_mode,
                "--json",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["fixtures"][0]["baseline"]["agent_exit_code"], 0)
        self.assertEqual(payload["fixtures"][0]["with_skill"]["agent_exit_code"], 0)
        self.assertFalse(payload["fixtures"][0]["baseline"]["passed"])


if __name__ == "__main__":
    unittest.main()
