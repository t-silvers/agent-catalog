# test-and-ci-scoping-skill Specification

## Purpose

Defines the runtime bundle structure, cross-stack multi-agent verification policies, mechanical fast-tier hygiene patterns, safe CI gating rules, and Promptfoo evaluation contract for the `test-and-ci-scoping` Agent Skill.

## Requirements

### Requirement: Clean runtime bundle and sibling handoffs

The catalog SHALL ship a harness-neutral `skills/test-and-ci-scoping/` runtime bundle containing `SKILL.md` and two flat reference files (`references/profiling-and-hygiene.md` and `references/ci-and-concurrency-policy.md`), with zero evaluation files or repo-specific hardcoded tokens inside `skills/test-and-ci-scoping/`, and SHALL declare symmetric soft handoffs with standalone fallbacks for `testing`, `mise-usage`/`taskfile-authoring`, and repository harness docs.

#### Scenario: Runtime bundle passes skill validation and overlap scanning

- **WHEN** the maintainer runs `task skill:check NAME=test-and-ci-scoping` and `task scan`
- **THEN** `skills-ref validate`, relative Markdown link checks, and `skill-scanner --check-overlap` all pass with zero `high`-severity findings and zero trigger-overlap warnings

### Requirement: Multi-agent concurrency caps and semantic verification tiers

`skills/test-and-ci-scoping/SKILL.md` and `references/ci-and-concurrency-policy.md` SHALL prescribe single-process or explicitly capped local worker defaults across stacks (`pytest`, Vitest, Jest, `go test`, `cargo test`), reject unbounded `-n auto` defaults in shared repository configs, and separate fast in-process inner-loop checks from full offline secret-free, VM-free boundary gates inside the repository's existing task runner without dropping test coverage.

#### Scenario: Auditing an unbounded parallel Python suite with an existing Taskfile

- **WHEN** an agent applies `test-and-ci-scoping` to a repository using `addopts = "-q -n auto"` and `Taskfile.yml`
- **THEN** it removes `-n auto` from shared defaults, defines fast in-process and boundary verification tiers inside `Taskfile.yml` without introducing a second task runner, keeps local Python defaults single-process, and reserves explicitly capped worker pools for dedicated single-tenant CI

### Requirement: Startup profiling, mechanical guards, and worktree flake isolation

`skills/test-and-ci-scoping/SKILL.md` and `references/profiling-and-hygiene.md` SHALL require profiling collection/startup latency separately from test calls, removing eager heavy SDK imports without dropping coverage, enforcing fast-tier isolation with zero-cost guards on zero-integration runs, hardening shared-host worktree flakes, and prescribing cross-stack deterministic PBT profiles, cache isolation, and test-only stateful machine scoping.

#### Scenario: Diagnosing slow fast-tier collection and preventing regressions

- **WHEN** an agent applies `test-and-ci-scoping` to a Python repo whose unit tier is slowed by eager package re-exports and module-level imports in `pytestmark = pytest.mark.integration` files
- **THEN** it isolates both collection-time import leaks via lazy/deferred imports and adds a `conftest.py` hook checking `sys.modules` only when zero integration tests are selected rather than a per-test setup hook

#### Scenario: Hardening a multi-hazard flaky integration test for parallel worktrees

- **WHEN** an agent applies `test-and-ci-scoping` to a flaky integration test with tight timeouts, `shell=True`, a hardcoded port, and a shared `/tmp` cache path
- **THEN** it widens baseline timeout headroom while keeping hang sleeps above cutoff, replaces `shell=True` with process-group termination, switches to ephemeral port `0` and per-test temp directories, and avoids masking flakes with blanket retries

#### Scenario: Hardening flaky property-based tests and repo-root cache dirtiness

- **WHEN** an agent applies `test-and-ci-scoping` to a repository whose Hypothesis PBT suite hits flaky deadlines, pollutes repo-root `.hypothesis/` across parallel worktrees, or runs a `RuleBasedStateMachine` inside `test:fast`
- **THEN** it configures deterministic `fast`/`thorough` profiles (`derandomize=True`, `deadline=None`, `database=None` in `fast`), relocates the Hypothesis home directory under `.pytest_cache/hypothesis` (respecting `HYPOTHESIS_STORAGE_DIRECTORY`), and keeps `RuleBasedStateMachine` strictly test-only and outside `test:fast`

### Requirement: Safe GitHub Actions CI gating

`skills/test-and-ci-scoping/references/ci-and-concurrency-policy.md` SHALL document avoiding GitHub Actions required-status-check deadlocks from top-level `on: pull_request: paths:` filters by using an always-triggered workflow with job-level path filtering plus an `if: always()` aggregator gate, alongside workflow `concurrency` (`cancel-in-progress: true`), explicit `timeout-minutes`, bounded CI worker caps, and separation of secret-free offline PR checks from live secret-bearing jobs.

#### Scenario: Fixing deadlocked docs-only PRs and shared-laptop Vitest contention

- **WHEN** an agent applies `test-and-ci-scoping` to a Node/TypeScript repo with top-level `paths:` filtering on a required check, missing `concurrency`/`timeout-minutes`, live secrets in PR verification, and uncapped `vitest run`
- **THEN** it replaces top-level `paths:` with job-level filtering plus an `if: always()` aggregator check, adds `concurrency` cancellation and job timeouts, isolates secret-bearing smoke jobs from offline PR checks, and caps local Vitest workers in `package.json`

### Requirement: Context-grounded A/B and trigger evaluation coverage

`evals/test-and-ci-scoping/` SHALL maintain a 2-arm Promptfoo A/B suite (`promptfooconfig.yaml`) and matching `evals.json` covering five context-grounded traps (including PBT profile and cache hygiene) plus paraphrased `doc-routing-selectivity`, and `evals/triggers.promptfoo.yaml` SHALL cover cross-stack positive triggers alongside near-miss individual-test-craft rejection.

#### Scenario: Offline validation of eval dataset, Promptfoo suite, and triggers

- **WHEN** the maintainer runs `task skill:check NAME=test-and-ci-scoping`, `task eval:validate`, and `task check`
- **THEN** `evals/test-and-ci-scoping/evals.json`, `evals/test-and-ci-scoping/promptfooconfig.yaml`, `evals/triggers.promptfoo.yaml`, and `openspec validate --all --strict` all pass with zero model calls
