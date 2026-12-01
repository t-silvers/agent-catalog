"""Offline unit tests for scripts/skill_lint.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
LINT_SCRIPT = SCRIPTS_DIR / "skill_lint.py"


def _write_skill(repo: Path, name: str, content: str) -> Path:
    skill_dir = repo / ".agents" / "skills" / name
    skill_dir.mkdir(parents=True, exist_ok=True)
    path = skill_dir / "SKILL.md"
    path.write_text(content, encoding="utf-8")
    return path


def _run_lint(repo: Path, *extra: str) -> tuple[int, dict[str, object]]:
    proc = subprocess.run(
        [sys.executable, str(LINT_SCRIPT), "--project", str(repo), "--json", *extra],
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode, json.loads(proc.stdout)


class SkillLintTest(unittest.TestCase):
    def test_clean_repo_within_cap_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "pyproject.toml").write_text(
                '[project]\nname = "demo"\ndependencies = ["pydantic"]\n',
                encoding="utf-8",
            )
            (repo / "uv.lock").write_text("version = 1\n", encoding="utf-8")
            (repo / "apm.yml").write_text("name: demo\n", encoding="utf-8")
            _write_skill(
                repo,
                "clean-skill",
                "---\n"
                "name: clean-skill\n"
                "description: Use for demo workflows.\n"
                "metadata:\n"
                "  requires_tools: python, uv\n"
                "---\n\n"
                "# Clean Skill\n\n"
                "Run `uv add pydantic` instead of `pip install pydantic`.\n"
                "Never run `modal skills update` in an APM repo.\n"
                'In a setup script, have it `rm -- "$0"` on its last line.\n',
            )

            rc, data = _run_lint(repo, "--strict")
            self.assertEqual(rc, 0, msg=data)
            self.assertEqual(data["counts"], {"errors": 0, "warnings": 0, "waived": 0})

    def test_soft_cap_warning_and_strict_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            for idx in range(6):
                _write_skill(
                    repo,
                    f"skill-{idx}",
                    f"---\nname: skill-{idx}\ndescription: Skill {idx}.\n---\n\n# Body\n",
                )

            rc_default, data = _run_lint(repo, "--max-skills", "5")
            self.assertEqual(rc_default, 0)
            self.assertEqual(data["counts"]["warnings"], 1)
            self.assertEqual(data["findings"][0]["rule"], "skill-count-cap")

            rc_strict, _ = _run_lint(repo, "--max-skills", "5", "--strict")
            self.assertEqual(rc_strict, 1)

    def test_soft_cap_warning_notes_meta_bundle_expansion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "apm.yml").write_text(
                "name: demo\n"
                "dependencies:\n"
                "  apm:\n"
                "    - { name: dbt, marketplace: agent-skills }\n"
                "    - { name: dev-baseline, marketplace: agent-skills }\n",
                encoding="utf-8",
            )
            for idx in range(7):
                _write_skill(
                    repo,
                    f"bundle-skill-{idx}",
                    f"---\nname: bundle-skill-{idx}\ndescription: Skill {idx}.\n---\n\n# Body\n",
                )

            rc, data = _run_lint(repo)
            self.assertEqual(rc, 0)
            self.assertEqual(data["counts"]["warnings"], 1)
            msg = data["findings"][0]["message"]
            self.assertIn("MAX_SKILLS=5", msg)
            self.assertIn("2 entries expanded via meta-bundles to 7 deployed skills", msg)
            self.assertIn("cherry-pick", msg)

            # 4-space indented YAML and inline flow lists must also count entries accurately.
            (repo / "apm.yml").write_text(
                "name: demo\n"
                "dependencies:\n"
                "    apm:\n"
                "        - name: dbt\n"
                "          marketplace: agent-skills\n"
                "        - name: dev-baseline\n"
                "          marketplace: agent-skills\n",
                encoding="utf-8",
            )
            rc_4sp, data_4sp = _run_lint(repo)
            self.assertEqual(rc_4sp, 0)
            self.assertIn(
                "2 entries expanded via meta-bundles to 7 deployed skills",
                data_4sp["findings"][0]["message"],
            )

            (repo / "apm.yml").write_text(
                "name: demo\n"
                "dependencies:\n"
                "  apm: [{ name: dbt, marketplace: agent-skills }, { name: dev-baseline, marketplace: agent-skills }]\n",
                encoding="utf-8",
            )
            rc_inline, data_inline = _run_lint(repo)
            self.assertEqual(rc_inline, 0)
            self.assertIn(
                "2 entries expanded via meta-bundles to 7 deployed skills",
                data_inline["findings"][0]["message"],
            )

            # Compact YAML (list items at the same indent as `apm:`) with trailing sibling key
            # and bare `-` list items must also count entries accurately without overcounting.
            (repo / "apm.yml").write_text(
                "name: demo\n"
                "dependencies:\n"
                "  apm:\n"
                "  - name: dbt\n"
                "    marketplace: agent-skills\n"
                "    tags:\n"
                "    - nested-ignore\n"
                "  -\n"
                "    name: dev-baseline\n"
                "    marketplace: agent-skills\n"
                "  mcp:\n"
                "  - name: unrelated-mcp\n",
                encoding="utf-8",
            )
            rc_compact, data_compact = _run_lint(repo)
            self.assertEqual(rc_compact, 0)
            self.assertIn(
                "2 entries expanded via meta-bundles to 7 deployed skills",
                data_compact["findings"][0]["message"],
            )

    def test_soft_cap_warning_zero_declared_deps_no_false_bundle_expansion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            for idx in range(6):
                _write_skill(
                    repo,
                    f"local-skill-{idx}",
                    f"---\nname: local-skill-{idx}\ndescription: Skill {idx}.\n---\n\n# Body\n",
                )

            for apm_content in ("name: demo\n", "name: demo\ndependencies:\n  apm: []\n"):
                (repo / "apm.yml").write_text(apm_content, encoding="utf-8")
                rc, data = _run_lint(repo)
                self.assertEqual(rc, 0)
                self.assertEqual(data["counts"]["warnings"], 1)
                msg = data["findings"][0]["message"]
                self.assertIn("apm.yml declares 0 entries", msg)
                self.assertNotIn("expanded via meta-bundles", msg)

    def test_count_apm_dependencies_yaml_edge_cases(self) -> None:
        if str(SCRIPTS_DIR) not in sys.path:
            sys.path.insert(0, str(SCRIPTS_DIR))
        from skill_lint import _count_apm_dependencies, parse_frontmatter

        cases = [
            ("inline_trailing_comma", "dependencies:\n  apm: [foo, bar,]\n", 2),
            (
                "multiline_flow_seq",
                "dependencies:\n  apm: [ # comment\n    foo, # 1\n    bar, # 2\n  ]\n",
                2,
            ),
            (
                "nested_apm_under_mcp_ignored",
                "dependencies:\n  mcp:\n    - name: my-mcp\n      apm:\n        - fake\n",
                0,
            ),
            (
                "nested_inline_apm_under_mcp_ignored",
                "dependencies:\n  mcp:\n    env:\n      apm: [fake1, fake2]\n  apm:\n    - real\n",
                1,
            ),
            (
                "compact_multiline_flow_mapping",
                "dependencies:\n  apm:\n  - {\n    name: foo,\n    marketplace: agent-skills\n  }\n  - name: bar\n",
                2,
            ),
            (
                "quoted_keys_and_dash_tab",
                '"dependencies":\n  "apm":\n  -\tname: foo\n  -\tname: bar\n',
                2,
            ),
            (
                "inline_dependencies_flow_map",
                "dependencies: { apm: [foo, bar,], mcp: [baz] }\n",
                2,
            ),
            (
                "block_scalar_fake_deps_ignored",
                "description: |\n  dependencies:\n    apm:\n      - fake\ndependencies:\n  apm:\n  - name: real\n    desc: |\n      - not-an-item\n",
                1,
            ),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            apm_path = Path(tmp) / "apm.yml"
            for label, content, expected in cases:
                with self.subTest(label=label):
                    apm_path.write_text(content, encoding="utf-8")
                    self.assertEqual(_count_apm_dependencies(apm_path), expected)

        fm, _ = parse_frontmatter(
            '---\nname: comment-skill # inline comment\ndescription: "Keep # inside quotes" # outer\n'
            'metadata:\n  version: "0.4.2" # comment\n---\n\n# Body\n'
        )
        self.assertEqual(fm["name"], "comment-skill")
        self.assertEqual(fm["description"], "Keep # inside quotes")
        self.assertEqual(fm["metadata"], {"version": "0.4.2"})

    def test_detects_broken_harness_syntax_and_argument_hint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _write_skill(
                repo,
                "attach-db",
                "---\n"
                "name: attach-db\n"
                "description: Attach a database for /duckdb-skills:query.\n"
                "argument-hint: <path-to-database.duckdb>\n"
                "allowed-tools: Bash\n"
                "---\n\n"
                "Database path given: `$0`\n\n"
                "If missing, delegate to `/duckdb-skills:install-duckdb`.\n",
            )

            rc, data = _run_lint(repo)
            self.assertEqual(rc, 1)
            rules = {f["rule"] for f in data["findings"]}
            self.assertIn("non-portable-slash-delegation", rules)
            self.assertIn("non-portable-argument-hint", rules)

    def test_detects_manifest_semantic_conflicts_without_false_positives(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "pyproject.toml").write_text(
                "[tool.ruff.lint.flake8-tidy-imports.banned-api]\n"
                '"unittest.mock".msg = "Banned in repo"\n'
                '"pdf_inspector.process_pdf_with_ocr".msg = "Hard OCR ban"\n',
                encoding="utf-8",
            )
            (repo / "uv.lock").write_text("version = 1\n", encoding="utf-8")
            (repo / "fnox.toml").write_text("[providers.keychain]\ntype = 'keychain'\n", encoding="utf-8")
            (repo / "apm.yml").write_text("name: demo\n", encoding="utf-8")

            _write_skill(
                repo,
                "testing",
                "---\nname: testing\ndescription: Pytest mocking.\n---\n\n"
                "```python\n"
                "def test_x(mocker):\n"
                "    mocker.patch('app.send', autospec=True)\n"
                "```\n\n"
                "See [tooling](../tooling/rules/test-pytest.md).\n",
            )
            _write_skill(
                repo,
                "dlt-skill",
                "---\nname: dlt-skill\ndescription: dlt pipelines.\n---\n\n"
                "Manual: `pip install 'dlt[duckdb]'`\n"
                "Create or update `.dlt/secrets.toml` for credentials.\n",
            )
            _write_skill(
                repo,
                "modal",
                "---\nname: modal\ndescription: Modal skill.\n---\n\n"
                "If outdated, run `modal skills update` to refresh.\n\n"
                "- Never run `modal skills update` in an APM repo.\n",
            )
            _write_skill(
                repo,
                "safe-policy",
                "---\nname: safe-policy\ndescription: Safe negative phrasing.\n---\n\n"
                "- `process_pdf_with_ocr` is hard-banned.\n"
                "- Never use `unittest.mock` or `pip install` here.\n"
                "- Prefer `fnox` over plaintext `~/.modal.toml` and never store secrets in `.dlt/secrets.toml`.\n\n"
                "```bash\n"
                "pip install package -> uv pip install package\n"
                "# Bad\n"
                "pip install requests\n"
                "# Good\n"
                "uv add requests\n"
                "```\n",
            )

            rc, data = _run_lint(repo, "--max-skills", "10")
            self.assertEqual(rc, 1)
            by_skill = {(f["skill"], f["rule"]) for f in data["findings"]}
            self.assertIn(("testing", "banned-api-conflict"), by_skill)
            self.assertIn(("testing", "broken-cross-skill-link"), by_skill)
            self.assertIn(("dlt-skill", "uv-pip-conflict"), by_skill)
            self.assertIn(("dlt-skill", "fnox-plaintext-secrets-conflict"), by_skill)
            self.assertIn(("modal", "modal-self-contradiction"), by_skill)
            # Negative phrasing in safe-policy must produce zero findings
            self.assertFalse(any(f["skill"] == "safe-policy" for f in data["findings"]))

    def test_mise_fnox_and_apm_modal_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "mise.toml").write_text(
                '[tools]\npython = "3.14"\n\n[secrets.fnox]\nenabled = true\n',
                encoding="utf-8",
            )
            (repo / "apm.yml").write_text("name: demo\n", encoding="utf-8")
            _write_skill(
                repo,
                "dlt-skill",
                "---\nname: dlt-skill\ndescription: dlt.\n---\n\n"
                "Put API keys in `.dlt/secrets.toml`.\n",
            )
            _write_skill(
                repo,
                "modal",
                "---\nname: modal\ndescription: Modal.\n---\n\n"
                "Run `modal skills update` whenever the version differs.\n",
            )

            rc, data = _run_lint(repo, "--max-skills", "5")
            self.assertEqual(rc, 1)
            by_skill = {(f["skill"], f["rule"]) for f in data["findings"]}
            self.assertIn(("dlt-skill", "fnox-plaintext-secrets-conflict"), by_skill)
            self.assertIn(("modal", "modal-apm-conflict"), by_skill)

    def test_compatibility_frontmatter_and_waivers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "Cargo.toml").write_text('[package]\nname = "demo"\n', encoding="utf-8")
            (repo / "lean-toolchain").write_text("leanprover/lean4:v4.14.0\n", encoding="utf-8")
            (repo / "go.mod").write_text("module example.com/demo\n", encoding="utf-8")
            (repo / "package.json").write_text('{"devDependencies": {"vitest": "2.0.0"}}\n', encoding="utf-8")

            _write_skill(
                repo,
                "rust-and-missing-python",
                "---\n"
                "name: rust-and-missing-python\n"
                "description: Needs rust and uv.\n"
                "requires_tools:\n"
                "  - cargo\n"
                "  - lean\n"
                "  - go\n"
                "  - node\n"
                "  - uv\n"
                "conflicts_with:\n"
                "  - conflicting-peer\n"
                "---\n\n# Body\n",
            )
            _write_skill(
                repo,
                "conflicting-peer",
                "---\nname: conflicting-peer\ndescription: Peer.\n---\n\n# Body\n",
            )

            rc_unwaived, data_unwaived = _run_lint(repo, "--max-skills", "1")
            self.assertEqual(rc_unwaived, 1)
            rules = {(f["skill"], f["rule"]) for f in data_unwaived["findings"]}
            self.assertIn(("rust-and-missing-python", "missing-required-tool"), rules)
            self.assertIn(("rust-and-missing-python", "declared-conflict"), rules)
            self.assertIn(("<repo>", "skill-count-cap"), rules)
            # Only uv should be reported missing (cargo, lean, go, node are all detected)
            missing_msg = next(
                f["message"]
                for f in data_unwaived["findings"]
                if f["rule"] == "missing-required-tool"
            )
            self.assertIn("uv", missing_msg)
            self.assertNotIn("cargo", missing_msg)
            self.assertNotIn("lean", missing_msg)

            # Now add explicit waivers in .agents/skill-overrides.md
            (repo / ".agents" / "skill-overrides.md").write_text(
                "# Local Skill Lint Overrides\n\n"
                "- waive: missing-required-tool rust-and-missing-python — optional uv helper\n"
                "- waive: declared-conflict rust-and-missing-python — transitional overlap\n"
                "- waive: skill-count-cap * — intentionally keeping 2 skills\n",
                encoding="utf-8",
            )
            rc_waived, data_waived = _run_lint(repo, "--max-skills", "1", "--strict")
            self.assertEqual(rc_waived, 0, msg=data_waived)
            self.assertEqual(data_waived["counts"], {"errors": 0, "warnings": 0, "waived": 3})


if __name__ == "__main__":
    unittest.main()
