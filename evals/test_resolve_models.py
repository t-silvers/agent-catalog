"""Offline unit tests for evals/resolve-models.py and evals/cli-provider.sh."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

EVALS_DIR = Path(__file__).resolve().parent
RESOLVE_SCRIPT = EVALS_DIR / "resolve-models.py"
CLI_PROVIDER = EVALS_DIR / "cli-provider.sh"


def _run_resolver(*args: str, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(RESOLVE_SCRIPT), *args],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def _base_env(home: Path) -> dict[str, str]:
    return {
        "PATH": os.environ.get("PATH", ""),
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(home / ".config"),
    }


USER_BASE_TOML = """\
schema_version = "agent-models/v1"

[channels.agy-sub]
billing = "subscription"
transport = "cli"
cli = "agy"
auth_strategy = "agy-login"
scrub_env = ["GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY"]
max_concurrency = 2

[channels.codex-sub]
billing = "subscription"
transport = "cli"
cli = "codex"
auth_strategy = "codex-auth-json"
scrub_env = ["OPENAI_API_KEY", "CODEX_API_KEY"]
max_concurrency = 4

[channels.anthropic-api]
billing = "api"
transport = "api"
auth_strategy = "env-api-key"
secret_env = "ANTHROPIC_API_KEY"
max_concurrency = 6

[models."google/gemini-3.8-flash"]
status = "active"
channels = ["agy-sub"]
[models."google/gemini-3.8-flash".channel_ids]
agy-sub = "gemini-3.8-flash"
[models."google/gemini-3.8-flash".default_settings]
effort = "medium"

[models."openai/gpt-5.3-codex"]
status = "active"
channels = ["codex-sub"]
[models."openai/gpt-5.3-codex".channel_ids]
codex-sub = "gpt-5.3-codex"

[models."anthropic/claude-sonnet-4-6"]
status = "active"
channels = ["anthropic-api"]
[models."anthropic/claude-sonnet-4-6".channel_ids]
anthropic-api = "anthropic:messages:claude-sonnet-4-6"

[tiers.fast]
model = "google/gemini-3.8-flash"
channel = "agy-sub"
effort = "medium"

[tiers.coder]
model = "openai/gpt-5.3-codex"
channel = "codex-sub"
reasoning_effort = "high"

[profiles.skill-eval]
kind = "eval"
providers = ["tier:fast"]
triggers = ["tier:fast"]
grader = "tier:coder"
"""

OVERLAY_TOML = """\
schema_version = "agent-models/v1"

[profiles.skill-eval]
kind = "eval"
providers = ["tier:coder"]
max_concurrency = 3

[profiles.skill-eval-matrix]
kind = "eval"
providers = ["tier:fast", "tier:coder"]
grader = { model = "anthropic/claude-sonnet-4-6", channel = "anthropic-api" }
"""


class ResolveModelsTests(unittest.TestCase):
    def test_layered_merge_and_list_replacement(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            user_cfg = root / ".config" / "agent-models" / "config.toml"
            user_cfg.parent.mkdir(parents=True)
            user_cfg.write_text(USER_BASE_TOML, encoding="utf-8")

            overlay = root / "overlay.toml"
            overlay.write_text(OVERLAY_TOML, encoding="utf-8")

            repo = root / "repo"
            (repo / ".git").mkdir(parents=True)

            env = _base_env(root)
            env["AGENT_MODELS_CONFIG"] = str(overlay)

            res = _run_resolver("--role", "eval", "--repo-root", str(repo), env=env)
            self.assertEqual(res.returncode, 0, res.stderr)
            payload = json.loads(res.stdout)
            # providers list was replaced (not appended) by overlay, while grader stayed merged from user base.
            self.assertEqual(payload["providers"], [f"exec:{CLI_PROVIDER} codex:gpt-5.3-codex@high"])
            self.assertEqual(payload["grader"], f"exec:{CLI_PROVIDER} codex:gpt-5.3-codex@high")
            # min(profile.max_concurrency=3, codex-sub.max_concurrency=4) == 3
            self.assertEqual(payload["max_concurrency"], 3)
            self.assertEqual(payload["billing_modes"], ["subscription"])
            self.assertEqual(payload["scrub_env"], ["CODEX_API_KEY", "OPENAI_API_KEY"])

    def test_matrix_resolution_and_min_concurrency(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            user_cfg = root / ".config" / "agent-models" / "config.toml"
            user_cfg.parent.mkdir(parents=True)
            user_cfg.write_text(USER_BASE_TOML, encoding="utf-8")
            overlay = root / "overlay.toml"
            overlay.write_text(OVERLAY_TOML, encoding="utf-8")
            repo = root / "repo"
            (repo / ".git").mkdir(parents=True)

            env = _base_env(root)
            env["AGENT_MODELS_CONFIG"] = str(overlay)
            res = _run_resolver(
                "--role",
                "eval",
                "--profile",
                "skill-eval-matrix",
                "--repo-root",
                str(repo),
                "--promptfoo-config",
                "promptfooconfig.yaml",
                "--dry-run",
                "--",
                "--no-cache",
                env=env,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            payload = json.loads(res.stdout)
            self.assertEqual(
                payload["providers"],
                [
                    f"exec:{CLI_PROVIDER} agy:gemini-3.8-flash@medium",
                    f"exec:{CLI_PROVIDER} codex:gpt-5.3-codex@high",
                ],
            )
            self.assertEqual(payload["grader"], "anthropic:messages:claude-sonnet-4-6")
            self.assertEqual(payload["max_concurrency"], 2)
            self.assertEqual(payload["billing_modes"], ["api", "subscription"])
            self.assertEqual(
                payload["argv"],
                [
                    "promptfoo",
                    "eval",
                    "-c",
                    "promptfooconfig.yaml",
                    "--providers",
                    f"exec:{CLI_PROVIDER} agy:gemini-3.8-flash@medium",
                    f"exec:{CLI_PROVIDER} codex:gpt-5.3-codex@high",
                    "--grader",
                    "anthropic:messages:claude-sonnet-4-6",
                    "-j",
                    "2",
                    "--no-cache",
                ],
            )

    def test_ci_isolation_skips_user_config(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            user_cfg = root / ".config" / "agent-models" / "config.toml"
            user_cfg.parent.mkdir(parents=True)
            user_cfg.write_text(USER_BASE_TOML, encoding="utf-8")
            repo = root / "repo"
            (repo / ".git").mkdir(parents=True)

            env = _base_env(root)
            env["AGENT_MODELS_NO_USER_CONFIG"] = "1"
            res = _run_resolver("--role", "eval", "--repo-root", str(repo), env=env)
            self.assertEqual(res.returncode, 3)
            self.assertIn("No model provider configured", res.stderr)

    def test_does_not_walk_up_past_git_boundary(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            # Ancestor outside repo has both models.toml and .agent-models.toml
            (root / "models.toml").write_text(USER_BASE_TOML, encoding="utf-8")
            (root / ".agent-models.toml").write_text(USER_BASE_TOML, encoding="utf-8")
            repo = root / "nested" / "standalone-repo"
            (repo / ".git").mkdir(parents=True)

            env = _base_env(root)
            env["AGENT_MODELS_NO_USER_CONFIG"] = "1"
            res = _run_resolver("--role", "triggers", "--repo-root", str(repo), env=env)
            self.assertEqual(res.returncode, 3)

    def test_override_precedence_works_standalone(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repo = root / "repo"
            (repo / ".git").mkdir(parents=True)

            env = _base_env(root)
            env["AGENT_MODELS_NO_USER_CONFIG"] = "1"
            env["EVAL_PROVIDER"] = "codex:gpt-5.3-codex"
            res = _run_resolver(
                "--role",
                "eval",
                "--provider",
                "agy:gemini-3.8-flash@high",
                "--grader",
                "anthropic:messages:claude-sonnet-4-6",
                "--repo-root",
                str(repo),
                env=env,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            payload = json.loads(res.stdout)
            self.assertEqual(payload["providers"], [f"exec:{CLI_PROVIDER} agy:gemini-3.8-flash@high"])
            self.assertEqual(payload["grader"], "anthropic:messages:claude-sonnet-4-6")
            self.assertEqual(payload["sources"], [])

    def test_invalid_schema_exits_2(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bad = root / "bad.toml"
            bad.write_text(
                'schema_version = "agent-models/v1"\n'
                '[channels.api]\nbilling = "api"\ntransport = "api"\nsecret_env = "sk-plaintext"\n',
                encoding="utf-8",
            )
            env = _base_env(root)
            env["AGENT_MODELS_NO_USER_CONFIG"] = "1"
            res = _run_resolver("--role", "eval", "--config", str(bad), env=env)
            self.assertEqual(res.returncode, 2)
            self.assertIn("secret_env", res.stderr)

    def test_repo_shared_and_local_layer_precedence(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repo = root / "repo"
            (repo / ".git").mkdir(parents=True)
            (repo / ".agent-models.toml").write_text(USER_BASE_TOML, encoding="utf-8")
            (repo / ".agent-models.local.toml").write_text(
                'schema_version = "agent-models/v1"\n'
                '[profiles.skill-eval]\nkind = "eval"\nproviders = ["tier:coder"]\n',
                encoding="utf-8",
            )
            env = _base_env(root)
            env["AGENT_MODELS_NO_USER_CONFIG"] = "1"
            res = _run_resolver("--role", "eval", "--repo-root", str(repo), env=env)
            self.assertEqual(res.returncode, 0, res.stderr)
            payload = json.loads(res.stdout)
            self.assertEqual(payload["providers"], [f"exec:{CLI_PROVIDER} codex:gpt-5.3-codex@high"])
            self.assertEqual(len(payload["sources"]), 2)


class CliProviderTests(unittest.TestCase):
    def _write_stub(self, path: Path, body: str) -> None:
        path.write_text(body, encoding="utf-8")
        path.chmod(path.stat().st_mode | stat.S_IXUSR)

    def test_agy_forwards_model_effort_and_scrubs_env(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bin_dir = Path(td) / "bin"
            bin_dir.mkdir()
            self._write_stub(
                bin_dir / "agy",
                "#!/usr/bin/env bash\n"
                "printf 'ARGS=%s\\n' \"$*\"\n"
                "printf 'KEYS=%s|%s|%s|%s|%s\\n' "
                "\"${GEMINI_API_KEY:-}\" \"${GOOGLE_API_KEY:-}\" \"${OPENAI_API_KEY:-}\" "
                "\"${CODEX_API_KEY:-}\" \"${CUSTOM_API_KEY:-}\"\n",
            )
            env = {
                "PATH": f"{bin_dir}:{os.environ.get('PATH', '')}",
                "GEMINI_API_KEY": "secret-g",
                "GOOGLE_API_KEY": "secret-go",
                "OPENAI_API_KEY": "secret-o",
                "CODEX_API_KEY": "secret-c",
                "CUSTOM_API_KEY": "secret-custom",
                "CLI_PROVIDER_SCRUB_ENV": "CUSTOM_API_KEY,OPENAI_API_KEY",
            }
            res = subprocess.run(
                ["bash", str(CLI_PROVIDER), "agy:gemini-3.8-flash@medium", "hello"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("--model gemini-3.8-flash --effort medium", res.stdout)
            self.assertIn("KEYS=||||", res.stdout)

    def test_codex_forwards_model_reasoning_effort_and_scrubs_env(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bin_dir = Path(td) / "bin"
            bin_dir.mkdir()
            self._write_stub(
                bin_dir / "codex",
                "#!/usr/bin/env bash\n"
                "out=''\n"
                "args=(\"$@\")\n"
                "for ((i=0; i<${#args[@]}; i++)); do\n"
                "  if [[ \"${args[$i]}\" == '-o' ]]; then out=\"${args[$((i+1))]}\"; fi\n"
                "done\n"
                "printf 'ARGS=%s\\nKEYS=%s|%s\\n' \"$*\" \"${OPENAI_API_KEY:-}\" \"${CODEX_API_KEY:-}\" > \"$out\"\n",
            )
            env = {
                "PATH": f"{bin_dir}:{os.environ.get('PATH', '')}",
                "OPENAI_API_KEY": "secret-o",
                "CODEX_API_KEY": "secret-c",
            }
            res = subprocess.run(
                ["bash", str(CLI_PROVIDER), "codex:gpt-5.3-codex@high", "hello"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("-m gpt-5.3-codex -c model_reasoning_effort=high", res.stdout)
            self.assertIn("KEYS=|", res.stdout)

    def test_cli_provider_isolates_home_from_global_plugins_and_skills(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bin_dir = root / "bin"
            fake_home = root / "real_home"
            (fake_home / ".gemini" / "antigravity-cli").mkdir(parents=True)
            (fake_home / ".gemini" / "config" / "plugins" / "agent-roles").mkdir(parents=True)
            (fake_home / ".agents" / "skills" / "critic").mkdir(parents=True)
            (fake_home / ".codex").mkdir(parents=True)
            (fake_home / ".codex" / "auth.json").write_text("{}", encoding="utf-8")
            (fake_home / ".codex" / "hooks.json").write_text("{}", encoding="utf-8")
            bin_dir.mkdir()
            self._write_stub(
                bin_dir / "agy",
                "#!/usr/bin/env bash\n"
                'printf "HOME=%s|CLI=%d|PLUGINS=%d|SKILLS=%d\\n" '
                '"$HOME" "$(test -d "$HOME/.gemini/antigravity-cli" && echo 1 || echo 0)" '
                '"$(test -e "$HOME/.gemini/config" && echo 1 || echo 0)" '
                '"$(test -e "$HOME/.agents" && echo 1 || echo 0)"\n',
            )
            self._write_stub(
                bin_dir / "codex",
                "#!/usr/bin/env bash\n"
                'out=""\nargs=("$@")\nfor ((i=0; i<${#args[@]}; i++)); do\n'
                '  if [[ "${args[$i]}" == "-o" ]]; then out="${args[$((i+1))]}"; fi\n'
                "done\n"
                'printf "HOME=%s|AUTH=%d|HOOKS=%d|SKILLS=%d\\n" '
                '"$HOME" "$(test -f "$HOME/.codex/auth.json" && echo 1 || echo 0)" '
                '"$(test -e "$HOME/.codex/hooks.json" && echo 1 || echo 0)" '
                '"$(test -e "$HOME/.agents" && echo 1 || echo 0)" > "$out"\n',
            )
            env = {"PATH": f"{bin_dir}:{os.environ.get('PATH', '')}", "HOME": str(fake_home)}

            agy_res = subprocess.run(
                ["bash", str(CLI_PROVIDER), "agy:gemini-4-hydrogen@medium", "hello"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(agy_res.returncode, 0, agy_res.stderr)
            self.assertNotIn(str(fake_home), agy_res.stdout)
            self.assertIn("CLI=1|PLUGINS=0|SKILLS=0", agy_res.stdout)

            codex_res = subprocess.run(
                ["bash", str(CLI_PROVIDER), "codex:gpt-6.2-sol@low", "hello"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(codex_res.returncode, 0, codex_res.stderr)
            self.assertNotIn(str(fake_home), codex_res.stdout)
            self.assertIn("AUTH=1|HOOKS=0|SKILLS=0", codex_res.stdout)

    def test_preflight_passes_valid_model_and_fails_exit_4_on_invalid_model(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            self._write_stub(
                bin_dir / "agy",
                "#!/usr/bin/env bash\n"
                'if [[ "$*" == *"bad-model"* ]]; then\n'
                '  echo "error: invalid model selection (bad-model)" >&2\n'
                "  exit 1\n"
                "fi\n"
                "echo OK\n",
            )
            env = {
                "PATH": f"{bin_dir}:{os.environ.get('PATH', '')}",
                "AGENT_MODELS_NO_USER_CONFIG": "1",
            }
            ok = subprocess.run(
                [
                    sys.executable,
                    str(RESOLVE_SCRIPT),
                    "--role",
                    "triggers",
                    "--provider",
                    "agy:gemini-4-hydrogen@medium",
                    "--preflight",
                ],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)

            bad = subprocess.run(
                [
                    sys.executable,
                    str(RESOLVE_SCRIPT),
                    "--role",
                    "triggers",
                    "--provider",
                    "agy:bad-model@medium",
                    "--preflight",
                ],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(bad.returncode, 4)
            self.assertIn("invalid model selection", bad.stderr)


if __name__ == "__main__":
    unittest.main()
