"""Offline unit tests for scripts/sync-consumers.py."""

from __future__ import annotations

import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
SYNC_SCRIPT = SCRIPTS_DIR / "sync-consumers.py"

CONSUMER_APM_YML = """\
name: demo
version: "0.1.0"
marketplaces:
  - name: agent-skills
    source: t-silvers/agent-skills
dependencies:
  apm:
    - { name: mise-usage, marketplace: agent-skills }
"""

OTHER_APM_YML = """\
name: unrelated
version: "0.1.0"
marketplaces:
  - name: other
    source: someone-else/other-skills
"""


def _write_stub_apm(bin_dir: Path, log_file: Path) -> Path:
    stub = bin_dir / "apm"
    stub.write_text(
        "#!/usr/bin/env sh\n"
        f'printf "%s|%s\\n" "$PWD" "$*" >> "{log_file}"\n'
        "exit 0\n",
        encoding="utf-8",
    )
    stub.chmod(stub.stat().st_mode | stat.S_IXUSR)
    return stub


def _init_git_repo(repo_dir: Path, *, dirty: bool = False) -> None:
    subprocess.run(["git", "init", "-q"], cwd=repo_dir, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo_dir, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=repo_dir, check=True)
    subprocess.run(["git", "add", "-A"], cwd=repo_dir, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo_dir, check=True)
    if dirty:
        (repo_dir / "dirty.txt").write_text("uncommitted\n", encoding="utf-8")


class SyncConsumersTest(unittest.TestCase):
    def test_missing_targets_fails_with_actionable_error(self) -> None:
        env = {k: v for k, v in os.environ.items() if k != "APM_CONSUMER_ROOTS"}
        proc = subprocess.run(
            [sys.executable, str(SYNC_SCRIPT), "outdated"],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("APM_CONSUMER_ROOTS", proc.stderr)

    def test_discovery_skips_dirty_repos_and_distinguishes_bootstrap_vs_update(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            log_file = root / "apm.log"
            stub = _write_stub_apm(root, log_file)

            clean_locked = root / "clean-locked"
            clean_locked.mkdir()
            (clean_locked / ".gitignore").write_text("apm_modules/\n", encoding="utf-8")
            (clean_locked / "apm.yml").write_text(CONSUMER_APM_YML, encoding="utf-8")
            (clean_locked / "apm.lock.yaml").write_text("lockfile_version: '4'\n", encoding="utf-8")
            _init_git_repo(clean_locked, dirty=False)

            clean_bootstrap = root / "clean-bootstrap"
            clean_bootstrap.mkdir()
            (clean_bootstrap / "apm.yml").write_text(CONSUMER_APM_YML, encoding="utf-8")
            _init_git_repo(clean_bootstrap, dirty=False)

            dirty_locked = root / "dirty-locked"
            dirty_locked.mkdir()
            (dirty_locked / "apm.yml").write_text(CONSUMER_APM_YML, encoding="utf-8")
            (dirty_locked / "apm.lock.yaml").write_text("lockfile_version: '4'\n", encoding="utf-8")
            _init_git_repo(dirty_locked, dirty=True)

            unrelated = root / "unrelated"
            unrelated.mkdir()
            (unrelated / "apm.yml").write_text(OTHER_APM_YML, encoding="utf-8")

            # Nested apm.yml inside apm_modules must be pruned.
            nested = clean_locked / "apm_modules" / "pkg"
            nested.mkdir(parents=True)
            (nested / "apm.yml").write_text(CONSUMER_APM_YML, encoding="utf-8")

            # 1. update mode skips dirty repo, updates clean_locked, bootstraps clean_bootstrap
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SYNC_SCRIPT),
                    "update",
                    "--roots",
                    str(root),
                    "--apm-bin",
                    str(stub),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
            self.assertIn("[SKIP dirty]", proc.stdout)
            calls = log_file.read_text(encoding="utf-8").splitlines()
            self.assertEqual(
                calls,
                [
                    f"{clean_bootstrap}|install",
                    f"{clean_locked}|update --yes",
                ],
            )

            # 2. outdated mode runs on both clean_locked and dirty_locked, reports bootstrap needed
            log_file.write_text("", encoding="utf-8")
            proc_out = subprocess.run(
                [
                    sys.executable,
                    str(SYNC_SCRIPT),
                    "outdated",
                    "--roots",
                    str(root),
                    "--apm-bin",
                    str(stub),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_out.returncode, 0, msg=proc_out.stdout + proc_out.stderr)
            self.assertIn("[NEEDS BOOTSTRAP]", proc_out.stdout)
            out_calls = log_file.read_text(encoding="utf-8").splitlines()
            self.assertEqual(
                out_calls,
                [
                    f"{clean_locked}|outdated",
                    f"{dirty_locked}|outdated",
                ],
            )

            # 3. --allow-dirty overrides the dirty-tree guard for an explicit --project
            log_file.write_text("", encoding="utf-8")
            proc_allow = subprocess.run(
                [
                    sys.executable,
                    str(SYNC_SCRIPT),
                    "update",
                    "--project",
                    str(dirty_locked),
                    "--allow-dirty",
                    "--dry-run",
                    "--apm-bin",
                    str(stub),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_allow.returncode, 0, msg=proc_allow.stdout + proc_allow.stderr)
            self.assertEqual(
                log_file.read_text(encoding="utf-8").splitlines(),
                [f"{dirty_locked}|update --yes --dry-run"],
            )


if __name__ == "__main__":
    unittest.main()
