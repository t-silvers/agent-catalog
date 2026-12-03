# Spec Delta

## MODIFIED Requirements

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

### Requirement: Context-grounded A/B and trigger evaluation coverage

`evals/test-and-ci-scoping/` SHALL maintain a 2-arm Promptfoo A/B suite (`promptfooconfig.yaml`) and matching `evals.json` covering five context-grounded traps (including PBT profile and cache hygiene) plus paraphrased `doc-routing-selectivity`, and `evals/triggers.promptfoo.yaml` SHALL cover cross-stack positive triggers alongside near-miss individual-test-craft rejection.

#### Scenario: Offline validation of eval dataset, Promptfoo suite, and triggers

- **WHEN** the maintainer runs `task skill:check NAME=test-and-ci-scoping`, `task eval:validate`, and `task check`
- **THEN** `evals/test-and-ci-scoping/evals.json`, `evals/test-and-ci-scoping/promptfooconfig.yaml`, `evals/triggers.promptfoo.yaml`, and `openspec validate --all --strict` all pass with zero model calls
