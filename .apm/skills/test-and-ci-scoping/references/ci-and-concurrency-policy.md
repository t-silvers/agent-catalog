# Multi-Agent Concurrency & CI Scoping Policy

Use this reference when setting test worker-parallelism defaults, wiring semantic verification tiers into a repository's task runner, or designing GitHub Actions CI workflows that stay fast, non-deadlocking, and secret-free.

## 1. Why Solo Wall Clock Misleads Under Multi-Agent Load

Optimizing for one developer running the full suite once in isolation produces harmful defaults when multiple coding, review, and verifier agents share a host:

- **Per-turn amplification:** Agents run checks repeatedly across edit-fix-verify loops and parallel Git worktrees. A 25–30s default suite compounds across every turn.
- **Synchronous tool-wait cliff (~10s):** Commands exceeding a harness's sync wait threshold get backgrounded, adding extra wakeup cycles, LLM round-trips, and context tokens on top of raw runtime.
- **Unbounded worker oversubscription:** When `N` concurrent agents each launch an auto-scaled worker pool, `N × host cores` workers—often spawning nested subprocesses—thrash CPU scheduling, RAM, and filesystem I/O. Even solo, per-worker interpreter/runtime startup + IPC overhead often makes `-n auto` slower than single-process on fast unit suites.

## 2. Cross-Stack Concurrency Controls (Shared Hosts vs. Dedicated CI)

Several ecosystems parallelize **by default**, which causes silent oversubscription across concurrent worktrees unless explicitly bounded:

| Stack / Runner                      | Default behavior                                      | Shared-host / local agent default                                                              | Dedicated single-tenant CI cap                                                           |
| ----------------------------------- | ----------------------------------------------------- | ---------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| **Python (`pytest`)**               | Single-process                                        | Keep single-process (do **not** put `-n auto` in `pyproject.toml` `addopts` or local tasks)    | Single-process unless slow integration justifies explicit `-n 2` (matching runner vCPUs) |
| **JS / TS (`vitest`)**              | Multi-worker pool (~all cores)                        | Cap local workers (`--maxWorkers=1` or `2`; prefer `pool: 'threads'` for pure unit tests)      | Explicit `--maxWorkers=<vcpus>` or CI matrix `--shard=i/n`                               |
| **JS / TS (`jest`)**                | `cores - 1` workers                                   | Cap local workers (`--runInBand` for fast unit or `--maxWorkers=2`)                            | Explicit `--maxWorkers=<vcpus>` or `--shard=i/n`                                         |
| **Go (`go test`)**                  | Parallel across packages (`GOMAXPROCS`)               | Cap package concurrency (`go test -p 2 ./...`) on shared multi-agent hosts                     | `go test -p <vcpus> ./...`                                                               |
| **Rust (`cargo test` / `nextest`)** | Parallel compile (`num_cpus`) + parallel test threads | Cap build & test jobs (`CARGO_BUILD_JOBS=2`, `--test-threads=2`) when worktrees share a laptop | Explicit `--jobs <vcpus>` / `nextest` CI profile                                         |

## 3. Semantic Verification Tiers Across Task Runners

Respect the repository's existing task runner and naming style (`test:fast`, `test-fast`, `test:unit`, `check`) rather than inventing a second runner. Aim for four offline, secret-free, VM-free semantic tiers:

| Semantic tier                                                  | When agents / humans run it                         | Target profile                                                                                                                      |
| -------------------------------------------------------------- | --------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| **Targeted file**                                              | Tight edit loop on one module                       | Single file/test; single-process; immediate feedback                                                                                |
| **Fast unit tier** (`test:fast` / `test-unit`)                 | Inner-loop edit checks                              | Pure in-process; well below ~10s sync cutoff (`< 2–3s` interpreted, `< 5–8s` compiled incremental); zero subprocesses or heavy SDKs |
| **Integration tier** (`test:integration`)                      | After changing CLI, DB, git, or heavy-SDK adapters  | Subprocess/contract tests; single-process or explicitly bounded                                                                     |
| **Full offline boundary gate** (`test:all` / `verify:offline`) | Once per change/PR boundary before handoff or merge | Full unit + integration + lint + schema + `--frozen` lockfile checks; zero VMs, zero network/keychain secrets                       |

### Example Wiring Patterns (Adapt to Existing Runner)

**Go Task (`Taskfile.yml`):**

```yaml
tasks:
  test:fast:
    desc: Run pure in-process unit tests (single-process)
    cmds:
      - uv run --locked pytest -m 'not integration'

  test:integration:
    desc: Run subprocess and contract integration tests (single-process)
    cmds:
      - uv run --locked pytest -m integration

  verify:offline:
    desc: Run full offline boundary gate (tests, lint, lockfiles)
    cmds:
      - uv run --locked pytest
      - ruff check .
```

**`mise.toml`** (when `mise` is already the repo's task runner):

```toml
[tasks."test:fast"]
description = "Run pure in-process unit tests (single-process)"
run = "uv run --locked pytest -m 'not integration'"

[tasks."test:integration"]
description = "Run subprocess and contract integration tests (single-process)"
run = "uv run --locked pytest -m integration"

[tasks."verify:offline"]
description = "Run full offline boundary gate"
run = ["uv run --locked pytest", "ruff check ."]
```

**`package.json`** (JS/TS):

```json
{
  "scripts": {
    "test:fast": "vitest run --project unit --maxWorkers=1",
    "test:integration": "vitest run --project integration --maxWorkers=1",
    "verify:offline": "npm run lint && npm run typecheck && npm run test:fast && npm run test:integration"
  }
}
```

## 4. Safe GitHub Actions CI Patterns

### Pitfall: Required-Status-Check Deadlock on `paths:` Filters

Never attach a branch-protection **required check** to a workflow that uses top-level `on: pull_request: paths: [...]`. When a PR modifies only excluded files (e.g., `README.md`), GitHub skips the workflow completely and the PR hangs indefinitely in _"Expected — Waiting for status to be reported"_.

### Recommended Pattern: Staged Checks, Safe Path Filter + Aggregator Gate

```yaml
name: ci
on:
  pull_request:
  push:
    branches: [main]

# Cancel stale PR runs immediately when coding agents push rapid fixup commits (without aborting main pushes).
concurrency:
  group: '${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}'
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

permissions:
  contents: read

jobs:
  changes:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    outputs:
      code: ${{ steps.filter.outputs.code }}
    steps:
      - uses: actions/checkout@<commit-sha> # v4
        with:
          persist-credentials: false
      - uses: dorny/paths-filter@<commit-sha> # v3
        id: filter
        with:
          filters: |
            code:
              - 'src/**'
              - 'tests/**'
              - 'pyproject.toml'
              - 'uv.lock'

  fast-checks:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@<commit-sha> # v4
        with:
          persist-credentials: false
      # Restore cached deps via lockfile hash, then run lint + fast unit tier.
      - run: echo "Run lint, schema checks, and fast unit tier here"

  integration:
    needs: [changes, fast-checks]
    if: github.event_name == 'push' || needs.changes.outputs.code == 'true'
    runs-on: ubuntu-latest
    timeout-minutes: 20
    # Pass explicit runner-sized worker caps only here (e.g., -n 2 on 2-vCPU runners).
    steps:
      - uses: actions/checkout@<commit-sha> # v4
        with:
          persist-credentials: false
      - run: echo "Run integration tier here (offline, zero cloud/LLM secrets)"

  # Protect branch rules on THIS single aggregator job so skipped jobs never deadlock PRs.
  ci-gate:
    needs: [fast-checks, integration]
    if: always()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - name: Verify required upstream jobs passed or cleanly skipped
        run: |
          if [ "${{ needs.fast-checks.result }}" != "success" ]; then exit 1; fi
          if [ "${{ needs.integration.result }}" != "success" ] && [ "${{ needs.integration.result }}" != "skipped" ]; then exit 1; fi
```

Key CI invariants to keep in every workflow:

- **Always set `concurrency` (`cancel-in-progress: true`)** on PR workflows so rapid agent iterations do not queue redundant runs.
- **Always set explicit `timeout-minutes`** on every job (GitHub's default is 360 minutes).
- **Separate offline PR gates from live secret-bearing workflows** (cloud sandboxes, live LLM evals, deploys) so PR checks never require secrets or start VMs.
- **Shard before oversubscribing:** When a dedicated CI integration job outgrows one runner, prefer CI matrix sharding (e.g., `--shard=1/4` or test-group matrices) over exceeding a runner's vCPU count with local worker forks.
