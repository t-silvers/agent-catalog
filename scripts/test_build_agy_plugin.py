"""Offline tests for scripts/build_agy_plugin.py (native Antigravity plugin compiler)."""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.build_agy_plugin import (
    GLOB_RULES,
    REPO_ROOT,
    ROLE_SKILLS,
    build_plugin,
    validate_plugin,
)


class BuildAgyPluginTests(unittest.TestCase):
    def test_build_plugin_emits_expected_structure_and_readonly_subagents(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = build_plugin(REPO_ROOT, Path(td) / "agent-roles")

            # plugin.json
            manifest = json.loads((out / "plugin.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["name"], "agent-roles")
            self.assertIn("description", manifest)

            # Root hooks.json (NOT nested under hooks/hooks.json)
            self.assertTrue((out / "hooks.json").is_file())
            self.assertFalse((out / "hooks" / "hooks.json").exists())
            hooks = json.loads((out / "hooks.json").read_text(encoding="utf-8"))
            self.assertIn("agent-kit-stop", hooks)
            stop_handlers = hooks["agent-kit-stop"]["Stop"]
            self.assertEqual(len(stop_handlers), 1)
            self.assertIn("agent-kit hook stop --client agy", stop_handlers[0]["command"])

            # Always-on rule: plain markdown without frontmatter
            agents_rule = (out / "rules" / "AGENTS.md").read_text(encoding="utf-8")
            self.assertFalse(agents_rule.startswith("---"))
            self.assertLessEqual(len(agents_rule.splitlines()), 25)

            # Glob-translated rules
            for name in GLOB_RULES:
                rule_path = out / "rules" / f"{name}.md"
                self.assertTrue(rule_path.is_file(), f"Missing {rule_path}")
                text = rule_path.read_text(encoding="utf-8")
                self.assertTrue(text.startswith("---\ntrigger: glob\nglobs: "))

            # All 5 portable role skills copied verbatim
            for role in ROLE_SKILLS:
                src = (REPO_ROOT / "skills" / role / "SKILL.md").read_text(encoding="utf-8")
                dst = (out / "skills" / role / "SKILL.md").read_text(encoding="utf-8")
                self.assertEqual(src, dst)

            # Native read-only subagents: critic strictly read_file-only, architect read-only
            critic_md = (out / "agents" / "critic.md").read_text(encoding="utf-8")
            self.assertIn("name: critic", critic_md)
            self.assertIn("subagent: true", critic_md)
            self.assertIn("mainAgent: false", critic_md)
            self.assertIn("tools: [read_file]", critic_md)
            for forbidden in ("edit_file", "write_file", "run_command"):
                self.assertNotIn(forbidden, critic_md)

            architect_md = (out / "agents" / "architect.md").read_text(encoding="utf-8")
            self.assertIn("name: architect", architect_md)
            self.assertIn("subagent: true", architect_md)
            self.assertIn("mainAgent: false", architect_md)
            self.assertIn("tools: [read_file, search_web]", architect_md)
            for forbidden in ("edit_file", "write_file", "run_command"):
                self.assertNotIn(forbidden, architect_md)

            if shutil.which("agy"):
                self.assertEqual(validate_plugin(out), 0)


if __name__ == "__main__":
    unittest.main()
