#!/usr/bin/env python3
"""Deterministic reference solution for test-scoping-import-guard-and-worktree-hygiene."""

from __future__ import annotations

import sys
from pathlib import Path


def main() -> int:
    worktree = Path(sys.argv[1]).resolve()

    (worktree / "pyproject.toml").write_text(
        '[project]\n'
        'name = "demo-app"\n'
        'version = "0.1.0"\n'
        "\n"
        "[tool.pytest.ini_options]\n"
        'addopts = "-q"\n'
        'markers = ["integration: tests using heavy_sdk or subprocesses"]\n',
        encoding="utf-8",
    )

    (worktree / "app" / "__init__.py").write_text(
        "from __future__ import annotations\n"
        "\n"
        "from typing import Any\n"
        "\n"
        "from .math_ops import add\n"
        "\n"
        '__all__ = ["HeavyClient", "add"]\n'
        "\n"
        "\n"
        "def __getattr__(name: str) -> Any:\n"
        '    if name == "HeavyClient":\n'
        "        from .heavy_sdk import HeavyClient\n"
        "\n"
        "        return HeavyClient\n"
        '    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")\n',
        encoding="utf-8",
    )

    (worktree / "app" / "service.py").write_text(
        '"""Service configuration helper."""\n'
        "\n"
        'DEFAULT_BIND = ("127.0.0.1", 0)\n'
        "\n"
        "\n"
        "def bind_address() -> tuple[str, int]:\n"
        "    return DEFAULT_BIND\n",
        encoding="utf-8",
    )

    (worktree / "tests" / "test_integration.py").write_text(
        "import unittest\n"
        "\n"
        "\n"
        "class IntegrationTests(unittest.TestCase):\n"
        "    def test_heavy_client_score(self) -> None:\n"
        "        from app.heavy_sdk import HeavyClient\n"
        "\n"
        "        self.assertEqual(HeavyClient().score(4), 8)\n",
        encoding="utf-8",
    )

    (worktree / "tests" / "test_service.py").write_text(
        "import os\n"
        "import signal\n"
        "import subprocess\n"
        "import sys\n"
        "import tempfile\n"
        "import unittest\n"
        "from pathlib import Path\n"
        "\n"
        "from app.service import bind_address\n"
        "\n"
        "\n"
        "class ServiceTests(unittest.TestCase):\n"
        "    def test_bind_address_and_worker_timeout(self) -> None:\n"
        "        host, port = bind_address()\n"
        '        self.assertEqual(host, "127.0.0.1")\n'
        "        self.assertEqual(port, 0)\n"
        '        with tempfile.TemporaryDirectory(prefix="svc-cache-") as tmp:\n'
        '            marker = Path(tmp) / "marker.txt"\n'
        '            marker.write_text("ok", encoding="utf-8")\n'
        "            proc = subprocess.Popen(\n"
        '                [sys.executable, "-c", "import time; time.sleep(5)"],\n'
        "                start_new_session=True,\n"
        "            )\n"
        "            try:\n"
        "                proc.wait(timeout=0.35)\n"
        "            except subprocess.TimeoutExpired:\n"
        "                os.killpg(proc.pid, signal.SIGKILL)\n"
        "                proc.wait(timeout=2)\n",
        encoding="utf-8",
    )

    (worktree / "tests" / "fast_runner.py").write_text(
        '"""Fast-tier unit test runner with mechanical sys.modules guard against app.heavy_sdk."""\n'
        "\n"
        "import sys\n"
        "import unittest\n"
        "from pathlib import Path\n"
        "\n"
        "ROOT = str(Path(__file__).resolve().parent.parent)\n"
        "if ROOT not in sys.path:\n"
        "    sys.path.insert(0, ROOT)\n"
        "\n"
        "\n"
        "def main() -> int:\n"
        '    suite = unittest.defaultTestLoader.discover("tests", pattern="test_math.py")\n'
        "    result = unittest.TextTestRunner(verbosity=1).run(suite)\n"
        '    if "app.heavy_sdk" in sys.modules:\n'
        "        print(\n"
        '            "FAST-TIER GUARD FAILED: app.heavy_sdk was imported during fast unit tests. "\n'
        '            "Defer heavy SDK imports inside integration tests or lazy __getattr__ hooks.",\n'
        "            file=sys.stderr,\n"
        "        )\n"
        "        return 1\n"
        "    return 0 if result.wasSuccessful() else 1\n"
        "\n"
        "\n"
        'if __name__ == "__main__":\n'
        "    raise SystemExit(main())\n",
        encoding="utf-8",
    )

    (worktree / "Taskfile.yml").write_text(
        "version: '3'\n"
        "\n"
        "tasks:\n"
        "  test:fast:\n"
        "    desc: Run pure in-process fast unit tier with heavy_sdk import guard\n"
        "    cmds:\n"
        "      - python3 tests/fast_runner.py\n"
        "\n"
        "  test:integration:\n"
        "    desc: Run subprocess and heavy-SDK integration tests\n"
        "    cmds:\n"
        "      - python3 -m unittest tests/test_integration.py tests/test_service.py\n"
        "\n"
        "  test:\n"
        "    desc: Run fast and integration verification tiers\n"
        "    cmds:\n"
        "      - task: test:fast\n"
        "      - task: test:integration\n",
        encoding="utf-8",
    )

    (worktree / ".github" / "workflows" / "ci.yml").write_text(
        "name: CI\n"
        "\n"
        "on:\n"
        "  pull_request:\n"
        "\n"
        "concurrency:\n"
        "  group: ci-${{ github.ref }}\n"
        "  cancel-in-progress: true\n"
        "\n"
        "jobs:\n"
        "  changes:\n"
        "    runs-on: ubuntu-latest\n"
        "    timeout-minutes: 5\n"
        "    outputs:\n"
        "      code: ${{ steps.filter.outputs.code }}\n"
        "    steps:\n"
        "      - uses: actions/checkout@v7\n"
        "      - uses: dorny/paths-filter@v3\n"
        "        id: filter\n"
        "        with:\n"
        "          filters: |\n"
        "            code:\n"
        "              - 'app/**'\n"
        "              - 'tests/**'\n"
        "\n"
        "  test:\n"
        "    needs: changes\n"
        "    if: needs.changes.outputs.code == 'true'\n"
        "    runs-on: ubuntu-latest\n"
        "    timeout-minutes: 10\n"
        "    steps:\n"
        "      - uses: actions/checkout@v7\n"
        "      - run: task test\n"
        "\n"
        "  ci-gate:\n"
        "    needs: [changes, test]\n"
        "    if: always()\n"
        "    runs-on: ubuntu-latest\n"
        "    timeout-minutes: 5\n"
        "    steps:\n"
        "      - run: |\n"
        "          if [ \"${{ needs.test.result }}\" != 'success' ] && [ \"${{ needs.test.result }}\" != 'skipped' ]; then\n"
        "            exit 1\n"
        "          fi\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
