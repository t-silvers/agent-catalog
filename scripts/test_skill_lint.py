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
            (
                "multiline_flow_outside_deps_top_level_ignored",
                "notes: {\ndependencies:\n  apm: [fake1, fake2]\n}\ndependencies:\n  apm:\n    - real\n",
                1,
            ),
            (
                "multiline_flow_not_in_deps_nested_ignored",
                "metadata:\n  tags: [\ndependencies:\n    fake\n  ]\ndependencies:\n  apm:\n    - real\n",
                1,
            ),
            (
                "multiline_flow_under_sibling_mcp_ignored",
                "dependencies:\n  mcp: [\n    {\n  apm: [fake1, fake2]\n    }\n  ]\n  apm:\n    - real\n",
                1,
            ),
            (
                "multiline_flow_under_nested_mcp_env_ignored",
                "dependencies:\n  mcp:\n    env: {\n  apm: [fake1, fake2]\n    }\n  apm:\n    - real\n",
                1,
            ),
            (
                "apostrophe_inside_inline_flow_list",
                "dependencies:\n  apm: [User's skill, Bob's skill] # comment\n",
                2,
            ),
            (
                "apostrophe_inside_multiline_flow_mapping_item",
                "dependencies:\n  apm:\n    - {\n        name: foo,\n        note: User's tool\n      }\n    - name: bar\n",
                2,
            ),
            (
                "block_scalar_indent_indicator_and_following_key",
                "dependencies:\n  apm:\n    - note: |2-\n        - fake\n      name: real\n    - name: second\n",
                2,
            ),
            (
                "next_line_flow_deps_and_apm",
                "dependencies:\n  { apm: [a, b] }\ndevDependencies:\n  apm:\n    [c, d,]\n",
                4,
            ),
            (
                "plain_scalar_colon_bracket_does_not_leak_flow_depth",
                "name: demo\ndescription: uses foo:[bar and https://example.com:{port\ndependencies:\n  apm:\n    - real\n",
                1,
            ),
            (
                "bare_dash_followed_by_flow_mapping",
                "dependencies:\n  apm:\n    -\n      { name: foo, marketplace: agent-skills }\n    -\n      {\n        marketplace: agent-skills,\n        name: bar\n      }\n",
                2,
            ),
            (
                "document_markers_start_and_end",
                "---\nname: demo\ndependencies:\n  apm:\n    - real\n...\n",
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

    def test_strip_yaml_comment_and_parse_frontmatter_hardening(self) -> None:
        if str(SCRIPTS_DIR) not in sys.path:
            sys.path.insert(0, str(SCRIPTS_DIR))
        from skill_lint import _strip_yaml_comment, parse_frontmatter

        # Bare apostrophes, quotes, and `:[` / `:{` inside plain scalars must NOT suppress comment stripping.
        self.assertEqual(
            _strip_yaml_comment("description: User's tool # strip me"),
            "description: User's tool",
        )
        self.assertEqual(
            _strip_yaml_comment('description: Don\'t break "quoted" # strip me'),
            'description: Don\'t break "quoted"',
        )
        self.assertEqual(
            _strip_yaml_comment("description: Use [x # strip me"),
            "description: Use [x",
        )
        self.assertEqual(
            _strip_yaml_comment("description: foo:['bar # strip me"),
            "description: foo:['bar",
        )
        self.assertEqual(
            _strip_yaml_comment("description: Keep#hash # strip me"),
            "description: Keep#hash",
        )
        # Actual quoted scalars (including YAML escaped '' and \") preserve internal `#`.
        self.assertEqual(
            _strip_yaml_comment("description: 'User''s # tool' # outer"),
            "description: 'User''s # tool'",
        )
        self.assertEqual(
            _strip_yaml_comment('description: "Say \\"hi\\" # keep" # outer'),
            'description: "Say \\"hi\\" # keep"',
        )
        self.assertEqual(
            _strip_yaml_comment('{"name":"a # b","marketplace":"agent-skills"} # tail'),
            '{"name":"a # b","marketplace":"agent-skills"}',
        )

        # Frontmatter must strip comments, unescape quotes, and handle compact/flow/indented-`---` forms.
        fm_apostrophe, _ = parse_frontmatter(
            "---\n"
            "name: apostrophe-skill\n"
            "description: User's tool # strip me\n"
            "summary: 'User''s # quoted' # outer\n"
            'quoted: "Say \\"hi\\" # keep" # outer\n'
            'trailing_bs: "trailing\\\\" # outer\n'
            "plain_colon_bracket: foo:['bar # strip me\n"
            "---\n\n# Body\n"
        )
        self.assertEqual(fm_apostrophe["description"], "User's tool")
        self.assertEqual(fm_apostrophe["summary"], "User's # quoted")
        self.assertEqual(fm_apostrophe["quoted"], 'Say "hi" # keep')
        self.assertEqual(fm_apostrophe["trailing_bs"], "trailing\\")
        self.assertEqual(fm_apostrophe["plain_colon_bracket"], "foo:['bar")

        fm_compact_and_flow, _ = parse_frontmatter(
            "---\n"
            "name: compact-skill\n"
            "requires_tools:\n"
            "- cargo\n"
            "- rust\n"
            "metadata:\n"
            "  requires_tools:\n"
            "  - python\n"
            "  - uv\n"
            "  author: me\n"
            "extra: {\n"
            "  k: v,\n"
            "  name: wrong\n"
            "}\n"
            "---\n\n# Body\n"
        )
        self.assertEqual(fm_compact_and_flow["name"], "compact-skill")
        self.assertEqual(fm_compact_and_flow["requires_tools"], ["cargo", "rust"])
        self.assertEqual(
            fm_compact_and_flow["metadata"],
            {"requires_tools": ["python", "uv"], "author": "me"},
        )
        self.assertEqual(fm_compact_and_flow["extra"], {"k": "v", "name": "wrong"})

        fm_flow_meta, _ = parse_frontmatter(
            "---\n"
            "name: flow-meta\n"
            "description: |\n"
            "  line 1\n"
            "  ---\n"
            "  line 2\n"
            "metadata: { requires_tools: [python, uv] }\n"
            "---\n\n# Body\n"
        )
        self.assertEqual(fm_flow_meta["description"], "line 1 --- line 2")
        self.assertEqual(fm_flow_meta["metadata"], {"requires_tools": ["python", "uv"]})

        for header in ("|2-", "|+", ">2+", ">-2", "|", ">", "|-", ">-"):
            with self.subTest(header=header):
                fm_block, _ = parse_frontmatter(
                    "---\n"
                    "name: block-skill\n"
                    f"description: {header} # comment\n"
                    "  Line one with # literal.\n"
                    "  Line two.\n"
                    "metadata:\n"
                    "  notes: |2-\n"
                    "    Nested note one.\n"
                    "    Nested note two.\n"
                    "---\n\n# Body\n"
                )
                self.assertEqual(fm_block["description"], "Line one with # literal. Line two.")
                self.assertEqual(
                    fm_block["metadata"],
                    {"notes": "Nested note one. Nested note two."},
                )

    def test_ensure_apm_catalog_entry_regression_cases(self) -> None:
        if str(SCRIPTS_DIR) not in sys.path:
            sys.path.insert(0, str(SCRIPTS_DIR))
        from skill_lint import _count_apm_dependencies, ensure_apm_catalog_entry

        def assert_idempotent_count(updated: str, name: str, expected_count: int) -> None:
            again, changed_again = ensure_apm_catalog_entry(updated, name)
            self.assertFalse(changed_again, msg=f"Second call was not idempotent:\n{updated}")
            self.assertEqual(again, updated)
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp) / "apm.yml"
                p.write_text(updated, encoding="utf-8")
                self.assertEqual(_count_apm_dependencies(p), expected_count, msg=updated)

        # 1. Compact YAML (list items at indent == apm_indent) must NOT insert indent-4 above indent-2.
        compact_src = (
            "name: demo\n"
            "marketplaces:\n"
            "- name: other\n"
            "  source: org/other\n"
            "dependencies:\n"
            "  apm:\n"
            "  - name: astral\n"
            "    marketplace: agent-skills\n"
            "  mcp:\n"
            "  - name: unrelated-mcp\n"
        )
        updated, changed = ensure_apm_catalog_entry(compact_src, "dbt")
        self.assertTrue(changed)
        self.assertEqual(
            updated,
            "name: demo\n"
            "marketplaces:\n"
            "- name: other\n"
            "  source: org/other\n"
            "- name: agent-skills\n"
            "  source: t-silvers/agent-skills\n"
            "dependencies:\n"
            "  apm:\n"
            "  - name: astral\n"
            "    marketplace: agent-skills\n"
            "  - name: dbt\n"
            "    marketplace: agent-skills\n"
            "  mcp:\n"
            "  - name: unrelated-mcp\n",
        )
        assert_idempotent_count(updated, "dbt", 2)

        # 2. Non-empty inline flow `apm: [...]` must expand cleanly without duplicating `apm:`.
        inline_flow_src = (
            "name: demo\n"
            "marketplaces: [{ name: other, source: org/other }]\n"
            "dependencies:\n"
            "  apm: [owner/repo/skill, { name: astral, marketplace: agent-skills }] # inline\n"
        )
        updated, changed = ensure_apm_catalog_entry(inline_flow_src, "dbt")
        self.assertTrue(changed)
        self.assertEqual(updated.count("marketplaces:"), 1, msg=updated)
        self.assertEqual(updated.count("apm:"), 1, msg=updated)
        self.assertIn("- { name: other, source: org/other }", updated)
        self.assertIn("- owner/repo/skill", updated)
        self.assertIn("- { name: astral, marketplace: agent-skills }", updated)
        self.assertIn("- name: dbt\n      marketplace: agent-skills", updated)
        assert_idempotent_count(updated, "dbt", 3)

        # 2b. Multiline flow `apm: [...]` and inline `dependencies: { ... }`.
        multiline_flow_src = (
            "name: demo\n"
            "marketplaces:\n"
            "  - name: agent-skills\n"
            "    source: t-silvers/agent-skills\n"
            "dependencies:\n"
            "  apm: [\n"
            "    owner/repo/skill,\n"
            "  ]\n"
        )
        updated, changed = ensure_apm_catalog_entry(multiline_flow_src, "dbt")
        self.assertTrue(changed)
        self.assertEqual(updated.count("apm:"), 1, msg=updated)
        self.assertIn("    - owner/repo/skill\n    - name: dbt\n      marketplace: agent-skills", updated)
        assert_idempotent_count(updated, "dbt", 2)

        inline_deps_map_src = (
            "name: demo\n"
            "marketplaces:\n"
            "  - name: agent-skills\n"
            "    source: t-silvers/agent-skills\n"
            "dependencies: { mcp: [my-mcp], apm: [owner/repo/skill] }\n"
        )
        updated, changed = ensure_apm_catalog_entry(inline_deps_map_src, "dbt")
        self.assertTrue(changed)
        self.assertEqual(updated.count("dependencies:"), 1, msg=updated)
        self.assertEqual(updated.count("apm:"), 1, msg=updated)
        self.assertIn("  mcp: [my-mcp]\n", updated)
        assert_idempotent_count(updated, "dbt", 2)

        # 3. Nested sibling `dependencies.mcp.env.apm: []` must NEVER be matched ahead of `dependencies.apm:`.
        nested_sibling_before_real = (
            "name: demo\n"
            "marketplaces:\n"
            "  - name: agent-skills\n"
            "    source: t-silvers/agent-skills\n"
            "dependencies:\n"
            "  mcp:\n"
            "    env:\n"
            "      apm: []\n"
            "  apm:\n"
            "    - name: astral\n"
            "      marketplace: agent-skills\n"
        )
        updated, changed = ensure_apm_catalog_entry(nested_sibling_before_real, "dbt")
        self.assertTrue(changed)
        self.assertIn("      apm: []\n", updated)
        self.assertEqual(
            updated,
            nested_sibling_before_real + "    - name: dbt\n      marketplace: agent-skills\n",
        )
        assert_idempotent_count(updated, "dbt", 2)

        # 3b. Nested `dependencies.mcp.env.apm: []` with NO direct `dependencies.apm:` adds sibling at deps_child_indent.
        nested_sibling_only_4sp = (
            "name: demo\n"
            "marketplaces:\n"
            "  - name: agent-skills\n"
            "    source: t-silvers/agent-skills\n"
            "dependencies:\n"
            "    mcp:\n"
            "        env:\n"
            "            apm: []\n"
        )
        updated, changed = ensure_apm_catalog_entry(nested_sibling_only_4sp, "dbt")
        self.assertTrue(changed)
        self.assertEqual(
            updated,
            nested_sibling_only_4sp
            + "    apm:\n      - name: dbt\n        marketplace: agent-skills\n",
        )
        assert_idempotent_count(updated, "dbt", 1)

        # 3c. Multiline flow under sibling `mcp:` containing `  apm: []` at indent 2 is skipped.
        multiline_mcp_flow = (
            "name: demo\n"
            "marketplaces:\n"
            "  - name: agent-skills\n"
            "    source: t-silvers/agent-skills\n"
            "dependencies:\n"
            "  mcp: [\n"
            "    {\n"
            "  apm: []\n"
            "    }\n"
            "  ]\n"
            "  apm:\n"
            "    - name: astral\n"
            "      marketplace: agent-skills\n"
        )
        updated, changed = ensure_apm_catalog_entry(multiline_mcp_flow, "dbt")
        self.assertTrue(changed)
        self.assertEqual(
            updated,
            multiline_mcp_flow + "    - name: dbt\n      marketplace: agent-skills\n",
        )
        assert_idempotent_count(updated, "dbt", 2)

        # 4. Duplicate detection: reversed-key flow/block entries, inline comments, bare `-`, quoted keys/values.
        duplicate_cases = [
            (
                "reversed_key_flow_item",
                "name: demo\n"
                "marketplaces:\n"
                "  - name: agent-skills # personal catalog\n"
                "    source: t-silvers/agent-skills\n"
                "dependencies:\n"
                "  apm:\n"
                "    - { marketplace: agent-skills, name: dbt } # reversed\n",
            ),
            (
                "reversed_key_inline_flow_list",
                "name: demo\n"
                "marketplaces: [{ source: t-silvers/agent-skills, name: agent-skills }]\n"
                "dependencies:\n"
                "  apm: [{ marketplace: 'agent-skills', name: \"dbt\" }]\n",
            ),
            (
                "reversed_key_block_with_inline_comments",
                "name: demo\n"
                "marketplaces:\n"
                "  - source: t-silvers/agent-skills\n"
                "    name: agent-skills # catalog alias\n"
                "dependencies:\n"
                "  apm:\n"
                "    - marketplace: agent-skills # alias\n"
                "      name: dbt # bundle\n",
            ),
            (
                "bare_dash_and_extra_key_block",
                "name: demo\n"
                "marketplaces:\n"
                "  -\n"
                "    name: agent-skills # comment\n"
                "    source: t-silvers/agent-skills\n"
                "dependencies:\n"
                "  apm:\n"
                "    -\n"
                "      name: dbt # skill\n"
                "      ref: main\n"
                "      marketplace: agent-skills # catalog\n",
            ),
            (
                "multiline_flow_mapping_item",
                "name: demo\n"
                "marketplaces:\n"
                "  - name: agent-skills\n"
                "    source: t-silvers/agent-skills\n"
                "dependencies:\n"
                "  apm:\n"
                "    - {\n"
                "        marketplace: agent-skills,\n"
                "        name: dbt # comment\n"
                "      }\n",
            ),
            (
                "inline_deps_flow_map_already_present",
                "name: demo\n"
                "marketplaces:\n"
                "  - name: agent-skills\n"
                "    source: t-silvers/agent-skills\n"
                "dependencies: { apm: [{ marketplace: agent-skills, name: dbt }] }\n",
            ),
            (
                "bare_dash_followed_by_single_line_flow_map",
                "name: demo\n"
                "marketplaces:\n"
                "  - name: agent-skills\n"
                "    source: t-silvers/agent-skills\n"
                "dependencies:\n"
                "  apm:\n"
                "    -\n"
                "      { marketplace: agent-skills, name: dbt }\n",
            ),
            (
                "bare_dash_followed_by_multiline_flow_map",
                "name: demo\n"
                "marketplaces:\n"
                "  - name: agent-skills\n"
                "    source: t-silvers/agent-skills\n"
                "dependencies:\n"
                "  apm:\n"
                "    -\n"
                "      {\n"
                "        marketplace: agent-skills,\n"
                "        name: dbt\n"
                "      }\n",
            ),
        ]
        for label, src in duplicate_cases:
            with self.subTest(duplicate=label):
                updated, changed = ensure_apm_catalog_entry(src, "dbt")
                self.assertFalse(changed, msg=f"False duplicate miss for {label}:\n{updated}")
                self.assertEqual(updated, src)

        # 4b. Plain scalar `:[` above sections, YAML `...` doc-end marker, and quoted keys in flow `dependencies`.
        colon_bracket_src = (
            "name: demo\n"
            "description: uses foo:[bar syntax\n"
            "marketplaces:\n"
            "  - name: agent-skills\n"
            "    source: t-silvers/agent-skills\n"
            "dependencies:\n"
            "  apm:\n"
            "    - name: astral\n"
            "      marketplace: agent-skills\n"
        )
        updated, changed = ensure_apm_catalog_entry(colon_bracket_src, "dbt")
        self.assertTrue(changed)
        self.assertEqual(updated.count("marketplaces:"), 1, msg=updated)
        self.assertEqual(updated.count("dependencies:"), 1, msg=updated)
        assert_idempotent_count(updated, "dbt", 2)

        doc_end_src = "---\nname: demo\n...\n"
        updated, changed = ensure_apm_catalog_entry(doc_end_src, "dbt")
        self.assertTrue(changed)
        self.assertTrue(updated.endswith("...\n"), msg=updated)
        self.assertLess(updated.index("dependencies:"), updated.index("..."), msg=updated)
        assert_idempotent_count(updated, "dbt", 1)

        quoted_flow_deps_src = (
            "name: demo\n"
            "marketplaces:\n"
            "  - name: agent-skills\n"
            "    source: t-silvers/agent-skills\n"
            'dependencies: { "my: mcp": [x], "a # b": [y], apm: [owner/repo] }\n'
        )
        updated, changed = ensure_apm_catalog_entry(quoted_flow_deps_src, "dbt")
        self.assertTrue(changed)
        self.assertIn('  "my: mcp": [x]\n', updated)
        self.assertIn('  "a # b": [y]\n', updated)
        assert_idempotent_count(updated, "dbt", 2)

        # 4c. Malformed or unclosed flow containers and unsupported scalar sections fail closed.
        for bad_label, bad_src in (
            (
                "unclosed_flow_apm",
                "name: demo\nmarketplaces:\n  - name: agent-skills\n    source: t-silvers/agent-skills\n"
                "dependencies:\n  apm: [\n    owner/repo/skill\n",
            ),
            (
                "unbalanced_flow_apm",
                "name: demo\nmarketplaces:\n  - name: agent-skills\n    source: t-silvers/agent-skills\n"
                "dependencies:\n  apm: [a], [b]\n",
            ),
            (
                "unclosed_flow_deps",
                "name: demo\nmarketplaces:\n  - name: agent-skills\n    source: t-silvers/agent-skills\n"
                "dependencies: {\n  apm: [owner/repo]\n",
            ),
            (
                "scalar_deps",
                "name: demo\nmarketplaces:\n  - name: agent-skills\n    source: t-silvers/agent-skills\n"
                "dependencies: invalid\n",
            ),
        ):
            with self.subTest(malformed=bad_label):
                with self.assertRaises(ValueError):
                    ensure_apm_catalog_entry(bad_src, "dbt")

        # 5. Fake matches in block scalars, devDependencies, or nested item mappings must NOT block insertion.
        fake_match_src = (
            "name: demo\n"
            "description: |2-\n"
            "  marketplaces:\n"
            "    - name: agent-skills\n"
            "      source: t-silvers/agent-skills\n"
            "  dependencies:\n"
            "    apm:\n"
            "      - name: dbt\n"
            "        marketplace: agent-skills\n"
            "devDependencies:\n"
            "  apm:\n"
            "    - name: dbt\n"
            "      marketplace: agent-skills\n"
        )
        updated, changed = ensure_apm_catalog_entry(fake_match_src, "dbt")
        self.assertTrue(changed)
        self.assertTrue(
            updated.endswith(
                "marketplaces:\n"
                "  - name: agent-skills\n"
                "    source: t-silvers/agent-skills\n"
                "dependencies:\n"
                "  apm:\n"
                "    - name: dbt\n"
                "      marketplace: agent-skills\n"
            ),
            msg=updated,
        )
        assert_idempotent_count(updated, "dbt", 2)  # 1 in devDependencies + 1 in dependencies

    def test_parse_meta_bundle_manifest(self) -> None:
        if str(SCRIPTS_DIR) not in sys.path:
            sys.path.insert(0, str(SCRIPTS_DIR))
        from skill_lint import parse_meta_bundle_manifest

        valid_compact = (
            "name: demo # bundle name\n"
            "version: 0.1.0\n"
            "description: |2-\n"
            "  User's bundle description.\n"
            "dependencies:\n"
            "  apm:\n"
            "  - name: astral-uv # uv\n"
            "    marketplace: agent-skills\n"
            "  - { marketplace: agent-skills, name: astral-ty }\n"
        )
        top_keys, deps, errors = parse_meta_bundle_manifest(valid_compact, label="demo/apm.yml")
        self.assertEqual(errors, [])
        self.assertEqual(top_keys["name"], "demo")
        self.assertEqual(top_keys["description"], "User's bundle description.")
        self.assertEqual(
            deps,
            [
                {"name": "astral-uv", "marketplace": "agent-skills"},
                {"marketplace": "agent-skills", "name": "astral-ty"},
            ],
        )

        valid_inline = (
            "name: demo\n"
            "version: 0.1.0\n"
            "description: Inline bundle.\n"
            "dependencies:\n"
            "  apm: [{ name: astral-uv, marketplace: agent-skills }]\n"
        )
        _, inline_deps, inline_errors = parse_meta_bundle_manifest(valid_inline)
        self.assertEqual(inline_errors, [])
        self.assertEqual(inline_deps, [{"name": "astral-uv", "marketplace": "agent-skills"}])

        invalid = (
            "name: bad\n"
            "targets: [codex]\n"
            "dependencies:\n"
            "  mcp:\n"
            "    - foo\n"
            "  apm:\n"
            "    - astral-uv\n"
            "    - { broken }\n"
        )
        _, _, bad_errors = parse_meta_bundle_manifest(invalid, label="bad/apm.yml")
        joined = "\n".join(bad_errors)
        self.assertIn("disallowed top-level key 'targets'", joined)
        self.assertIn("disallowed dependencies key 'mcp:'", joined)
        self.assertIn("non-mapping dependency '- astral-uv'", joined)
        self.assertIn("malformed inline entry '- { broken }'", joined)

        # Bare `-` + flow mapping, next-line flow `dependencies:`, `---`/`...`, and `:[` plain scalars are valid.
        valid_extended = (
            "---\n"
            "name: demo\n"
            "version: 0.1.0\n"
            "description: uses foo:[bar syntax\n"
            "dependencies:\n"
            "  apm:\n"
            "    -\n"
            "      { marketplace: agent-skills, name: astral-uv }\n"
            "    -\n"
            "      {\n"
            "        name: astral-ty,\n"
            "        marketplace: agent-skills\n"
            "      }\n"
            "...\n"
        )
        _, ext_deps, ext_errors = parse_meta_bundle_manifest(valid_extended)
        self.assertEqual(ext_errors, [])
        self.assertEqual(
            ext_deps,
            [
                {"marketplace": "agent-skills", "name": "astral-uv"},
                {"name": "astral-ty", "marketplace": "agent-skills"},
            ],
        )

        valid_next_line_flow_deps = (
            "name: demo\n"
            "version: 0.1.0\n"
            "description: Next-line flow deps.\n"
            "dependencies:\n"
            "  { apm: [{ name: astral-uv, marketplace: agent-skills }] }\n"
        )
        _, nlf_deps, nlf_errors = parse_meta_bundle_manifest(valid_next_line_flow_deps)
        self.assertEqual(nlf_errors, [])
        self.assertEqual(nlf_deps, [{"name": "astral-uv", "marketplace": "agent-skills"}])

        # Unclosed flow containers, unbalanced flow lists, and indented lines after inline `apm:` must fail closed.
        for bad_label, bad_src in (
            (
                "unclosed_flow_item",
                "name: bad\nversion: 0.1.0\ndescription: x\ndependencies:\n  apm:\n"
                "    - name: astral-uv\n      marketplace: agent-skills\n    - { name: broken\n",
            ),
            (
                "unclosed_flow_apm",
                "name: bad\nversion: 0.1.0\ndescription: x\ndependencies:\n  apm: [\n"
                "    { name: astral-uv, marketplace: agent-skills }\n",
            ),
            (
                "unbalanced_flow_apm",
                "name: bad\nversion: 0.1.0\ndescription: x\ndependencies:\n"
                "  apm: [{ name: astral-uv, marketplace: agent-skills }], [{ name: astral-ty, marketplace: agent-skills }]\n",
            ),
            (
                "indented_after_inline_apm",
                "name: bad\nversion: 0.1.0\ndescription: x\ndependencies:\n"
                "  apm: [{ name: astral-uv, marketplace: agent-skills }]\n    evil: true\n",
            ),
        ):
            with self.subTest(bad_meta_bundle=bad_label):
                _, _, errs = parse_meta_bundle_manifest(bad_src, label=f"{bad_label}/apm.yml")
                self.assertTrue(errs, msg=f"Expected parse errors for {bad_label}")

        # Compact disallowed sibling emits one error while still parsing subsequent `apm:`.
        _, cs_deps, cs_errors = parse_meta_bundle_manifest(
            "name: bad\nversion: 0.1.0\ndescription: x\ndependencies:\n"
            "  mcp:\n  - foo\n  - bar\n  apm:\n  - name: astral-uv\n    marketplace: agent-skills\n",
            label="cs/apm.yml",
        )
        self.assertEqual(len(cs_errors), 1, msg=cs_errors)
        self.assertIn("disallowed dependencies key 'mcp:'", cs_errors[0])
        self.assertEqual(cs_deps, [{"name": "astral-uv", "marketplace": "agent-skills"}])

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
