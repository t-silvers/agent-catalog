# Profiling, Import Hygiene & Worktree Flake Hardening

Use this reference when diagnosing why a test suite or fast tier is slow, removing heavy SDK imports from collection/execution, enforcing fast-tier isolation mechanically, or eliminating multi-agent worktree flakes.

## 1. Profile Before Changing Anything

Never guess whether slowness is test bloat, subprocess bursts, or startup/import overhead. Measure collection/compile time separately from test execution:

| Stack                         | Slowest tests                                       | Collection / startup floor                                                                        | Subprocess & dependency audit                                         |
| ----------------------------- | --------------------------------------------------- | ------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| **Python (`pytest`)**         | `pytest --durations=20 -q`                          | `time pytest -m "not integration" --collect-only -q` and `python -X importtime -c "import <pkg>"` | `grep -rn -E "(subprocess\.                                           | os\.system | shutil\.which)" tests/` |
| **JS/TS (`vitest` / `jest`)** | `vitest run --reporter=verbose` / `jest --verbose`  | Compare `vitest run` transform/setup time vs test durations; run with `--pool=threads` vs `forks` | Audit global `setupFiles` imports (ORMs, browser drivers, cloud SDKs) |
| **Go (`go test`)**            | `go test -v -json ./...` (filter slow tests)        | `go test -c` compile time vs test run time                                                        | `go list -f '{{.Deps}}' ./pkg/...` to spot heavy transitive deps      |
| **Rust (`cargo test`)**       | `cargo nextest run` / `cargo test -- --report-time` | Separate `cargo test --no-run` link time from execution time                                      | `cargo tree -e dev` to audit heavy `dev-dependencies`                 |

Interpreting Python/interpreted gaps:

- **Large collection-only gap (> 1s):** Top-level imports in test files—**including files with module-level `pytestmark = pytest.mark.integration`**—execute during collection before `-m "not integration"` filters tests out. Eager package `__init__.py` re-exports and third-party `pytest11` plugins can also pull in heavy SDKs at startup.
- **One unexpectedly slow unit test (> 0.5s):** Often triggers a hidden lazy import or runtime metadata lookup on first call (e.g., an LLM/cloud/ORM client parsing provider registries when instantiated with default arguments).
- **Cluster of 0.1–0.4s "unit" tests:** Usually unmarked external subprocesses (`git`, shells, external CLIs, databases) that belong in the integration tier.

## 2. Eliminating Heavy SDK Fixed Costs Without Dropping Coverage

Apply minimal refactors so both task-runner commands and direct CLI filters stay fast without losing tests or churning file paths:

1. **Lazy package re-exports:** In Python, switch eager `__init__.py` files that re-export heavy-SDK submodules to PEP 562 `__getattr__` + `if TYPE_CHECKING:`. In JS/TS, avoid barrel `index.ts` files that pull server/DB/browser SDKs into pure utility imports.
2. **Pure-logic helper extraction:** Move pure functions (parsers, validators, math/AST helpers) out of SDK-coupled modules into a zero-SDK internal module and re-export from the public module for backward compatibility.
3. **Defer heavy imports inside integration tests:** Move top-level `import <heavy_sdk>` inside integration test functions or a thin helper (keeping annotations under `if TYPE_CHECKING:`) so collecting the test directory never loads heavy SDKs.
4. **Opt out of heavyweight runtime lookups in unit tests:** When a unit test instantiates a framework class only to check command rendering or config wiring, inject a lightweight stub or pass any explicit parsing/discovery opt-out flag so unit tests never initialize full client registries.
5. **Disable unnecessary auto-loaded plugins in fast runs:** Check `pytest --trace-config` for auto-loaded third-party `pytest11` plugins that import heavy packages before user code runs; disable unused ones explicitly (`-p no:<plugin>`).

## 3. Mechanical Fast-Tier Boundary Guards

Enforce fast-tier import isolation automatically so regressions fail immediately with a self-remediating message.

### Python (`pytest` hooks in `tests/conftest.py`)

Prefer `pytest_collection_finish` + `pytest_sessionfinish` hooks over a session fixture teardown (a failing session fixture blames the last test's teardown, whereas hooks report a clean session-level failure and also catch collection-only leaks):

```python
from __future__ import annotations

import sys

import pytest

# Replace with the repository's heavy optional SDKs (e.g., cloud/ML/ORM/browser packages).
_FAST_FORBIDDEN_MODULES = ("<heavy_sdk_a>", "<heavy_sdk_b>")


def _loaded_forbidden() -> list[str]:
    return sorted(
        ban
        for ban in _FAST_FORBIDDEN_MODULES
        if any(mod == ban or mod.startswith(f"{ban}.") for mod in sys.modules)
    )


def _check_fast_imports(session: pytest.Session, phase: str) -> None:
    if not session.items:
        return
    if any(item.get_closest_marker("integration") for item in session.items):
        return
    loaded = _loaded_forbidden()
    if loaded:
        raise pytest.UsageError(
            f"Fast unit tier loaded heavy SDK modules during {phase}: {loaded}. "
            "Defer imports, disable auto-loaded pytest11 plugins (-p no:<plugin>), "
            "or tag the test with @pytest.mark.integration."
        )


def pytest_collection_finish(session: pytest.Session) -> None:
    _check_fast_imports(session, "collection")


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    if exitstatus == 0:
        _check_fast_imports(session, "execution")
```

> **Note:** Check both positive pass (`pytest -m "not integration"`) and negative rejection (inject a dummy forbidden module into `sys.modules` in a one-shot check and confirm non-zero exit). If a unit test legitimately stubs a module in `sys.modules`, restore it with `monkeypatch.setitem` so it does not leak to session finish.

### Cross-Stack Mechanical Equivalents

| Stack       | Mechanical fast-tier boundary guard                                                                                                               |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Python**  | `pytest_collection_finish` / `pytest_sessionfinish` `sys.modules` check (or `import-linter` / `ruff` `TID251` banned-imports)                     |
| **JS / TS** | ESLint `no-restricted-imports` scoped to `**/*.unit.test.{ts,js}` or separate lightweight `vitest` project config                                 |
| **Go**      | Unit test running `go list -f '{{join .Deps "\n"}}'` asserting core packages exclude heavy integration packages                                   |
| **Rust**    | Separate integration tests under `tests/` gated behind Cargo feature flags (`--features integration`) rather than default unit `dev-dependencies` |

## 4. Multi-Agent Flakiness & Worktree Isolation Checklist

Concurrent agents sharing one host expose failure modes that pass 100% in solo runs. Audit and harden all five vectors:

| Failure vector                           | Why it flakes across concurrent worktrees                                                                                        | Hardening rule                                                                                                                                                                                                                      |
| ---------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Tight baseline timeouts**              | Spawning a fresh interpreter/binary takes 250–800ms on a loaded laptop; a `0.25s` budget fails non-hanging happy paths.          | Give non-hanging baselines/happy paths generous headroom (`>= 1.0–2.0s`, or separate baseline vs hang timeouts). Keep intentional hang sleeps far above the cutoff (e.g., `sleep(5)` for `timeout=0.75s`) or use an unbounded loop. |
| **Orphan child processes on timeout**    | `subprocess.run(..., shell=True, timeout=...)` kills only the parent shell, leaving grandchildren alive holding files/ports/CPU. | Avoid `shell=True`; launch subprocesses in their own process group (`start_new_session=True` on POSIX) and terminate the entire group (`os.killpg`) on timeout.                                                                     |
| **Hardcoded TCP ports**                  | Two worktrees binding `127.0.0.1:8080` collide with `EADDRINUSE`.                                                                | Bind port `0` (`127.0.0.1:0`) so the OS assigns an ephemeral free port, then read the bound socket address back.                                                                                                                    |
| **Shared temp, cache, or DB paths**      | Fixed `/tmp/<app>-cache`, shared SQLite paths, or host `$HOME`/`$XDG_*` cause cross-worktree corruption.                         | Scope every test to unique per-test dirs (`tmp_path`, `t.TempDir()`, `mkdtemp`) and override `HOME`/`XDG_CACHE_HOME`/DB URLs inside the test environment.                                                                           |
| **Test-order coupling & leaked globals** | Tests that rely on execution order or mutate env vars/cwd flake when filtered or reordered.                                      | Isolate env/cwd per test (`monkeypatch`, `t.Setenv`) and periodically verify order independence (`pytest-randomly`, `go test -shuffle=on`, `vitest --sequence.shuffle`).                                                            |

Never mask multi-agent flakes by adding blanket retries (`pytest-rerunfailures`, `jest.retryTimes`) as a first resort—fix the isolation or timeout headroom defect instead.
