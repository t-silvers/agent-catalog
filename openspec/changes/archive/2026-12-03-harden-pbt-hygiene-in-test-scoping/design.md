# Design

## Context

`skills/test-and-ci-scoping/` (`v0.2.0`, member of `plugins/dev-baseline`) owns multi-agent test scoping, profiling, mechanical fast-tier guards, worktree flake isolation, and CI gating. Horizon 2E Gear 2 (`agent-lab@32d18d4`) validated a lightweight, worktree-safe deterministic PBT pattern (`Hypothesis` `fast`/`thorough` profiles + `.pytest_cache/hypothesis` home relocation) that executes 43 property + parity tests in `1.29s` without dirtying repo root or hitting wall-clock deadline flakes.

## Goals / Non-Goals

**Goals:**
- Encode language-agnostic PBT scoping and cache hygiene plus concrete Python/`Hypothesis`, Rust/`proptest`, Go/`rapid`, and JS/TS/`fast-check` recipes in `references/profiling-and-hygiene.md` §5.
- Keep `SKILL.md` concise (preserving progressive disclosure, `dev-baseline` `4/5` cap, negative boundary vs. `testing` for individual test craft, and zero overlap warnings in `skill-scanner`).
- Extend `evals/test-and-ci-scoping/{promptfooconfig.yaml,evals.json}` with a 6th context-grounded trap verifying PBT profile + `.hypothesis/` isolation + `RuleBasedStateMachine` scoping.

**Non-Goals:**
- Do not create a new standalone PBT skill or grow `plugins/dev-baseline`.
- Do not force `hypothesis` into repos or Tier-1 templates that do not use property-based testing.
- Do not introduce repo-specific identifiers (`agent-lab`, `agent-ops`, etc.) inside `skills/test-and-ci-scoping/`.

## Decisions

1. **Placement in `references/profiling-and-hygiene.md` §5 (not `ci-and-concurrency-policy.md`):**
   - PBT `fast`/`thorough` profiles, deadline flakes, and `.hypothesis/` cache dirtiness belong directly alongside §4 Multi-Agent Flakiness & Worktree Isolation in `profiling-and-hygiene.md` so `doc-routing-selectivity` for CI/worker policy remains unambiguous and focused.
2. **Exact Python/`Hypothesis` recipe:**
   - Guard `set_hypothesis_home_dir(REPO_ROOT / ".pytest_cache" / "hypothesis")` with `if not os.environ.get("HYPOTHESIS_STORAGE_DIRECTORY"):` so callers/CI can still override explicitly.
   - Register `fast` (`max_examples=25`, `deadline=None`, `derandomize=True`, `database=None`) and `thorough` (`max_examples=200`, `deadline=None`, `database=None`), loading `os.environ.get("HYPOTHESIS_PROFILE") or "fast"`.
   - Document `RuleBasedStateMachine` (and cross-stack stateful equivalents) as strictly test-only, tagged out of `test:fast` (e.g., `@pytest.mark.integration` or dedicated stateful tier), and reserved for high-churn multi-step stateful invariants.
3. **Minimal `SKILL.md` delta (`0.2.0` → `0.3.0`):**
   - Mention deterministic PBT profile/cache isolation once in Core Policies #6 and once in Reference Routing row 1 (zero bloat, zero sibling-overlap drift).

## Verification Plan

- `mise exec -- task skill:check NAME=test-and-ci-scoping`
- `mise exec -- task eval:validate`
- `mise exec -- task check` (`biome`, `skills-ref`, `skill-scanner --check-overlap`, `openspec validate --all --strict`, Python tests)
- Independent read-only `critic` (`Model="pro"`) audit before archive & local commit.
