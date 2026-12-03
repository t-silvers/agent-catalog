---
name: test-and-ci-scoping
description: Use when auditing, profiling, scoping, or hardening test suites, verification tiers, or CI gates (fast-vs-integration splits, startup/import overhead, multi-agent concurrency caps, flaky worktree isolation, safe CI path filtering). Do not use for writing individual test assertions/fixtures/mocks, editing AGENTS.md maps, or authoring OpenSpec changes.
metadata:
  author: t-silvers
  version: "0.3.0"
---

# Test, Check & CI Scoping

Audit and harden repository test suites, verification tiers, and CI gates so concurrent coding, review, and verification agents iterate quickly without oversubscribing shared hosts, flaking across parallel worktrees, or deadlocking PR checks.

## Core Policies

1. **Optimize for multi-agent throughput, not solo wall clock.** Judge latency by per-turn amplification across agent edit loops, synchronous tool-wait cutoffs (~10s backgrounding tax), per-invocation CPU/RSS startup floors, and cross-worktree I/O contention.
2. **Prevent unbounded worker oversubscription on shared hosts.** Never leave unbounded multi-core parallelism (`pytest -n auto`, default full-CPU Jest/Vitest fork pools, uncapped `CARGO_BUILD_JOBS` or `go test -p`) enabled in shared repo defaults or local agent tasks. Concurrency belongs *across* concurrent agents and worktrees (`N × cores` fork explosions thrash RAM/I/O and cause timeout flakes). Keep interpreted/forking local runs single-process and cap default-parallel runners explicitly; reserve runner-sized worker caps for dedicated single-tenant CI workflows.
3. **Separate inner-loop verification from boundary gates.** Expose offline, secret-free, VM-free semantic tiers through the repository's existing task runner and naming conventions:
   - **Fast inner loop (unit tier or targeted file):** Pure in-process unit checks well under the harness sync cutoff (typically `< 2–3s` interpreted, `< 5–8s` compiled incremental), zero external subprocesses, zero heavy optional SDK imports, zero network/VM/secret access.
   - **Boundary gate (integration tier + full offline verification):** Subprocess, heavy-SDK contract, lint, schema, and lockfile checks run once at change or PR boundaries—never on every minor edit turn.
4. **Profile before prescribing fixes.** Always measure—or explicitly instruct profiling before finalizing any config split—three buckets separately: (a) collection/startup/compile overhead, per-module import cost, and auto-loaded test plugins, (b) unmarked subprocesses or runtime SDK lookups inside the fast tier, and (c) genuine integration/E2E bursts.
5. **Enforce fast-tier isolation mechanically.** Prefer deterministic, zero-cost boundary guards (e.g., session-level `sys.modules` hooks checking forbidden imports only when zero integration tests are selected—never per-test setup hooks that break full-suite runs—or static import/dependency-graph rules) whose failure message tells the agent how to remediate, and verify both positive pass and negative rejection.
6. **Isolate tests for parallel worktrees, deterministic PBT, and safe CI.** Eliminate shared-host flake vectors (razor-thin baseline timeouts, orphan subprocess trees on timeout, hardcoded ports, shared temp/cache/DB paths, test-order coupling) and avoid GitHub Actions `paths:` required-check deadlocks via always-run aggregator gates, `concurrency` cancellation, and explicit job timeouts. When a repo uses property-based testing (opt-in—never force PBT into minimal Tier-1 repos), separate a deterministic low-example `fast` profile (`derandomize=True`/fixed seed, `deadline=None`, `database=None`) from a higher-example `thorough` profile selected via `HYPOTHESIS_PROFILE` (default `fast`), relocate Hypothesis storage out of repo-root `.hypothesis/` into `.pytest_cache/hypothesis` via `set_hypothesis_home_dir` guarded by `HYPOTHESIS_STORAGE_DIRECTORY`, and keep stateful machines (`RuleBasedStateMachine` / equivalents) strictly test-only and outside `test:fast`.

## Workflow

1. **Inspect existing wiring:** Read the repository's task runner (`Taskfile.yml`, `mise.toml`, `Makefile`, `package.json`), test config (`pyproject.toml`, `vitest.config.*`, `Cargo.toml`, etc.), and CI workflows (`.github/workflows/*.yml`).
2. **Profile empirical bottlenecks:** Measure full-suite time, fast-subset time, collection/startup-only time, slowest test calls, heavy dependency import times, and unmarked subprocess/network/filesystem touchpoints (see [references/profiling-and-hygiene.md](references/profiling-and-hygiene.md)).
3. **Partition tiers without dropping coverage:**
   - Tag subprocess, external-CLI, database, and heavy-SDK contract tests into the integration tier so 100% of existing tests still run at boundaries.
   - Remove eager heavy imports and unnecessary runtime SDK initialization from fast-tier collection and execution (pure-logic helper extraction, lazy exports, deferred integration imports, or SDK opt-out flags).
4. **Add mechanical guards and eliminate worktree flakes:**
   - Install a zero-cost fast-tier import/dependency guard and verify both positive pass and negative rejection (e.g., an injected forbidden import fails fast runs).
   - Fix worktree isolation hazards: ephemeral ports (`:0`), per-test temp/cache dirs, explicit process-group cleanup on timeout (e.g., `Popen(..., start_new_session=True)` + `os.killpg`, never `shell=True`), order-independence checks, and load-resilient baseline timeout headroom.
5. **Wire tiered task-runner & CI gates:**
   - Add or refine semantic fast/integration/full/verify tasks inside the repository's existing task runner (preserving local naming conventions; single-process or explicitly capped workers; zero secrets/VMs).
   - Stage CI workflows fast-first with `concurrency: cancel-in-progress`, explicit `timeout-minutes`, safe path filtering with an always-run aggregator check, and explicit CI worker caps matching runner vCPUs (see [references/ci-and-concurrency-policy.md](references/ci-and-concurrency-policy.md)).
6. **Verify all tiers offline:** Confirm the fast tier meets its latency and zero-forbidden-import invariants, confirm the guard rejects violations, and confirm the full boundary gate passes 100% green without starting VMs or touching secrets.

## Boundaries & Sibling Handoffs

- Follow `testing` when available (otherwise fall back to standard language unit-test patterns) for individual test structure, AAA layout, fixtures, parametrization, and mocking; under this skill, limit `conftest.py` or test-setup edits to suite-wide boundary and hygiene hooks.
- Follow `mise-usage` or `taskfile-authoring` when available (otherwise match the repository's existing task runner and naming conventions) when editing `mise.toml` or `Taskfile.yml`; never introduce a second task runner unrequested.
- Leave root `AGENTS.md` structure, progressive `docs/` maps, and broader repository instruction design to repository conventions (or `getsentry-agents-md` when present); if asked to note new check commands, keep any addition to a single pointer line matching existing docs.
- Never auto-start local or cloud VMs during verification audits, and keep offline verification tasks strictly free of keychain or cloud credential lookups.

## Reference Routing

Consult **only** the reference file matching your task—do not read unrelated files:

| When working on... | Read only |
| --- | --- |
| Profiling collection/import overhead, eliminating heavy SDK imports, writing mechanical import/dependency guards (`pytest` hooks, ESLint, `go list`, Cargo), fixing parallel-worktree flakiness (timeouts, process-group kill, ports, temp dirs, test order), or hardening deterministic PBT profiles/caches (`Hypothesis`, `proptest`, `rapid`, `fast-check`, stateful machines) | [references/profiling-and-hygiene.md](references/profiling-and-hygiene.md) |
| Multi-agent concurrency caps (`pytest`, Vitest, Jest, Go, Cargo), semantic tier wiring across task runners, and GitHub Actions patterns (safe path-filter aggregator gates, `concurrency`, `timeout-minutes`, bounded CI workers, secret-free PR splits) | [references/ci-and-concurrency-policy.md](references/ci-and-concurrency-policy.md) |
