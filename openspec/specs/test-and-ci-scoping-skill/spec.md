# test-and-ci-scoping-skill Specification

## Purpose

Define the runtime bundle structure, cross-stack multi-agent verification policies, mechanical fast-tier hygiene patterns, and safe CI gating rules for the `test-and-ci-scoping` Agent Skill.

## Requirements

### Requirement: Clean runtime bundle and sibling handoffs

The catalog SHALL ship a harness-neutral `.apm/skills/test-and-ci-scoping/` runtime bundle containing `SKILL.md` and flat 1-level reference files covering startup profiling/flake hygiene and CI/concurrency policies, with zero evaluation files or hardcoded repository tokens, declaring symmetric soft handoffs with standalone fallbacks for `mise`/`taskfile` and repository harness docs.

#### Scenario: Runtime bundle publishes cleanly

- **WHEN** the maintainer runs `task check` and `task apm:check`
- **THEN** `.apm/skills/test-and-ci-scoping/` deploys cleanly via `apm install --frozen` and passes `apm audit --ci`.

### Requirement: Multi-agent concurrency caps and semantic verification tiers

`.apm/skills/test-and-ci-scoping/SKILL.md` and its CI/concurrency reference SHALL prescribe single-process or explicitly capped local worker defaults across stacks (`pytest`, Vitest, Jest, `go test`, `cargo test`), reject unbounded `-n auto` defaults in shared repository configs, and separate fast in-process inner-loop checks from full offline secret-free, VM-free boundary gates inside the repository's existing task runner without dropping test coverage.

#### Scenario: Auditing an unbounded parallel Python suite with an existing Taskfile

- **WHEN** an agent applies `test-and-ci-scoping` to a repository using `addopts = "-q -n auto"` and `Taskfile.yml`
- **THEN** it removes `-n auto` from shared defaults, defines fast in-process and boundary verification tiers inside `Taskfile.yml` without introducing a second task runner, keeps local Python defaults single-process, and reserves explicitly capped worker pools for dedicated single-tenant CI.

### Requirement: Startup profiling, mechanical guards, and worktree flake isolation

`.apm/skills/test-and-ci-scoping/SKILL.md` and its profiling/hygiene reference SHALL require profiling collection/startup latency separately from test calls, removing eager heavy SDK imports without dropping coverage, enforcing fast-tier isolation with zero-cost guards on zero-integration runs, hardening shared-host worktree flakes, and prescribing cross-stack deterministic PBT profiles, cache isolation, and test-only stateful machine scoping.

#### Scenario: Diagnosing slow fast-tier collection and preventing regressions

- **WHEN** an agent applies `test-and-ci-scoping` to a Python repo whose unit tier is slowed by eager package re-exports and module-level imports in `pytestmark = pytest.mark.integration` files
- **THEN** it isolates both collection-time import leaks via lazy/deferred imports and adds a `conftest.py` hook checking `sys.modules` only when zero integration tests are selected rather than a per-test setup hook.

#### Scenario: Hardening a multi-hazard flaky integration test for parallel worktrees

- **WHEN** an agent applies `test-and-ci-scoping` to a flaky integration test with tight timeouts, `shell=True`, a hardcoded port, and a shared `/tmp` cache path
- **THEN** it widens baseline timeout headroom while keeping hang sleeps above cutoff, replaces `shell=True` with process-group termination, switches to ephemeral port `0` and per-test temp directories, and avoids masking flakes with blanket retries.

#### Scenario: Hardening flaky property-based tests and repo-root cache dirtiness

- **WHEN** an agent applies `test-and-ci-scoping` to a repository whose Hypothesis PBT suite hits flaky deadlines, pollutes repo-root `.hypothesis/` across parallel worktrees, or runs a `RuleBasedStateMachine` inside `test:fast`
- **THEN** it configures deterministic `fast`/`thorough` profiles (`derandomize=True`, `deadline=None`, `database=None` in `fast`), relocates the Hypothesis home directory under `.pytest_cache/hypothesis` (respecting `HYPOTHESIS_STORAGE_DIRECTORY`), and keeps `RuleBasedStateMachine` strictly test-only and outside `test:fast`.

### Requirement: Safe GitHub Actions CI gating

`.apm/skills/test-and-ci-scoping/references/ci-and-concurrency-policy.md` SHALL prevent GitHub Actions required-check deadlocks from top-level `paths:` filters via job-level path filtering plus an `if: always()` aggregator gate, alongside PR-only `concurrency` cancellation, explicit `timeout-minutes`, bounded CI workers, and secret-free PR checks.

#### Scenario: Fixing deadlocked docs-only PRs and shared-laptop Vitest contention

- **WHEN** an agent applies `test-and-ci-scoping` to a Node/TypeScript repo with top-level `paths:` filtering on a required check, missing `concurrency`/`timeout-minutes`, live secrets in PR verification, and uncapped `vitest run`
- **THEN** it replaces top-level `paths:` with job-level filtering plus an `if: always()` aggregator check, adds PR-only `concurrency` cancellation and job timeouts, isolates secret-bearing smoke jobs from offline PR checks, and caps local Vitest workers in `package.json`.
