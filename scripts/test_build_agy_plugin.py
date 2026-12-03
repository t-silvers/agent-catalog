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
    _split_frontmatter,
    build_plugin,
    validate_plugin,
)

ROLE_LINE_CAPS: dict[str, int] = {
    "critic": 60,
    "architect": 55,
    "simplifier": 55,
    "builder": 40,
    "verifier": 40,
}

FORBIDDEN_PORTABLE_TOKENS: tuple[str, ...] = (
    "/boost",
    "/swarm",
    "/teamwork",
    "TimerCondition",
    "Model=",
    "invoke_subagent",
    "TypeName=",
)


class BuildAgyPluginTests(unittest.TestCase):
    def test_build_plugin_emits_expected_structure_and_readonly_subagents(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = build_plugin(REPO_ROOT, Path(td) / "agent-roles")

            # plugin.json
            manifest = json.loads((out / "plugin.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["name"], "agent-roles")
            self.assertEqual(manifest["version"], "0.2.0")
            self.assertIn("description", manifest)

            # Root hooks.json (NOT nested under hooks/hooks.json)
            self.assertTrue((out / "hooks.json").is_file())
            self.assertFalse((out / "hooks" / "hooks.json").exists())
            hooks = json.loads((out / "hooks.json").read_text(encoding="utf-8"))
            self.assertIn("agent-kit-stop", hooks)
            stop_handlers = hooks["agent-kit-stop"]["Stop"]
            self.assertEqual(len(stop_handlers), 1)
            self.assertIn("agent-kit hook stop --client agy", stop_handlers[0]["command"])

            # Always-on routing rule: plain markdown without frontmatter, verbatim, bounded & portable
            routing_src = (REPO_ROOT / "rules" / "role-routing.md").read_text(encoding="utf-8")
            agents_rule = (out / "rules" / "AGENTS.md").read_text(encoding="utf-8")
            self.assertFalse(agents_rule.startswith("---"))
            self.assertEqual(agents_rule, routing_src)
            self.assertLessEqual(len(agents_rule.splitlines()), 25)
            for agy_only in FORBIDDEN_PORTABLE_TOKENS:
                self.assertNotIn(agy_only, routing_src)

            # Always-on AGY orchestration rule: plain markdown source compiled with trigger: always_on
            orch_src = (REPO_ROOT / "rules" / "agy-orchestration.md").read_text(encoding="utf-8")
            self.assertFalse(orch_src.startswith("---"))
            self.assertLessEqual(len(orch_src.splitlines()), 25)
            orch_rule = (out / "rules" / "orchestration.md").read_text(encoding="utf-8")
            expected_prefix = "---\ntrigger: always_on\n---\n\n"
            self.assertTrue(orch_rule.startswith(expected_prefix))
            self.assertEqual(orch_rule[len(expected_prefix) :], orch_src.rstrip() + "\n")
            self.assertIn("Swarm (`/swarm`)", orch_rule)
            self.assertNotIn("Swarm (`/teamwork`)", orch_rule)
            self.assertNotIn("Hybrid `/teamwork`", orch_rule)
            self.assertIn('Model="pro"', orch_rule)
            self.assertIn('Model="inherit"', orch_rule)
            self.assertIn("Escalation:", orch_rule)

            # Glob-translated rules
            for name in GLOB_RULES:
                rule_path = out / "rules" / f"{name}.md"
                self.assertTrue(rule_path.is_file(), f"Missing {rule_path}")
                text = rule_path.read_text(encoding="utf-8")
                self.assertTrue(text.startswith("---\ntrigger: glob\nglobs: "))

            # All 5 portable role skills copied verbatim, bounded by line caps, and harness-neutral
            for role in ROLE_SKILLS:
                src = (REPO_ROOT / "skills" / role / "SKILL.md").read_text(encoding="utf-8")
                dst = (out / "skills" / role / "SKILL.md").read_text(encoding="utf-8")
                self.assertEqual(src, dst)
                self.assertLessEqual(
                    len(src.splitlines()),
                    ROLE_LINE_CAPS[role],
                    f"skills/{role}/SKILL.md exceeds {ROLE_LINE_CAPS[role]} lines",
                )
                for agy_only in FORBIDDEN_PORTABLE_TOKENS:
                    self.assertNotIn(agy_only, src, f"skills/{role}/SKILL.md contains AGY token {agy_only!r}")

            # Native tool-restricted subagents:
            # - critic strictly read_file-only, fail-safe inherit frontmatter (no model: pro)
            # - architect read_file + search_web
            # - verifier read_file + run_command (no edit/write)
            critic_md = (out / "agents" / "critic.md").read_text(encoding="utf-8")
            critic_meta, _ = _split_frontmatter(critic_md)
            self.assertIn("name: critic", critic_md)
            self.assertIn("subagent: true", critic_md)
            self.assertIn("mainAgent: false", critic_md)
            self.assertIn("tools: [read_file]", critic_md)
            self.assertNotIn("model", critic_meta)
            self.assertNotIn("model: pro", critic_md)
            for forbidden in ("edit_file", "write_file", "run_command"):
                self.assertNotIn(forbidden, critic_md)
            for marker in ("Checked:", "Verification Probes", ">= 80", "Escalation:"):
                self.assertIn(marker, critic_md)

            architect_md = (out / "agents" / "architect.md").read_text(encoding="utf-8")
            self.assertIn("name: architect", architect_md)
            self.assertIn("subagent: true", architect_md)
            self.assertIn("mainAgent: false", architect_md)
            self.assertIn("tools: [read_file, search_web]", architect_md)
            for forbidden in ("edit_file", "write_file", "run_command"):
                self.assertNotIn(forbidden, architect_md)

            verifier_md = (out / "agents" / "verifier.md").read_text(encoding="utf-8")
            self.assertIn("name: verifier", verifier_md)
            self.assertIn("subagent: true", verifier_md)
            self.assertIn("mainAgent: false", verifier_md)
            self.assertIn("tools: [read_file, run_command]", verifier_md)
            for forbidden in ("edit_file", "write_file"):
                self.assertNotIn(forbidden, verifier_md)
            for marker in ("Verification Probes", "$TMPDIR", "separately"):
                self.assertIn(marker, verifier_md)
            _, verifier_skill_body = _split_frontmatter(
                (REPO_ROOT / "skills" / "verifier" / "SKILL.md").read_text(encoding="utf-8")
            )
            _, verifier_agent_body = _split_frontmatter(verifier_md)
            self.assertEqual(verifier_agent_body, verifier_skill_body.rstrip() + "\n")

            if shutil.which("agy"):
                self.assertEqual(validate_plugin(out), 0)


if __name__ == "__main__":
    unittest.main()
