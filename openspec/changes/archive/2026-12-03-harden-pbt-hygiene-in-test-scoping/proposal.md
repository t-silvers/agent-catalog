# Proposal

## Why

Horizon 2E Gear 2 palate validation in `agent-lab` (`agent-lab@32d18d4`) proved that deterministic property-based testing (`Hypothesis` `fast`/`thorough` profiles with `set_hypothesis_home_dir(REPO_ROOT / ".pytest_cache" / "hypothesis")`) runs 43 property + parity tests in `1.29s` with zero flakes and zero repo-root `.hypothesis/` worktree dirtiness while catching real mock-drift defects. However, `skills/test-and-ci-scoping/` does not yet encode cross-stack deterministic PBT profile hygiene, cache-directory isolation, or stateful state-machine scoping (`RuleBasedStateMachine` strictly test-only and excluded from `test:fast`), leaving agents prone to slow default PBT deadlines, non-deterministic seeds, and dirty repo-root `.hypothesis/` caches across concurrent worktrees.

## What Changes

- **Add deterministic PBT & state-machine hygiene to `test-and-ci-scoping` (`v0.3.0`):**
  - Extend `skills/test-and-ci-scoping/references/profiling-and-hygiene.md` with a new `## 5. Deterministic Property-Based Testing (PBT) & State-Machine Hygiene` section providing:
    - Language-agnostic PBT scoping rules (`fast` deterministic low-example inner-loop profile vs. `thorough` boundary/CI profile, wall-clock deadline disabling for shared hosts, cache isolation outside repo root, and stateful state-machine scoping strictly test-only / out of `test:fast` / reserved for high-churn multi-step stateful invariants).
    - Concrete Python/`Hypothesis` `conftest.py` recipe (`set_hypothesis_home_dir(REPO_ROOT / ".pytest_cache" / "hypothesis")` guarded by `HYPOTHESIS_STORAGE_DIRECTORY`, `fast` with `max_examples=25, deadline=None, derandomize=True, database=None`, `thorough` with `max_examples=200, deadline=None, database=None`, opt-in without forcing `hypothesis` into Tier-1 templates).
    - Cross-stack equivalents table for Rust (`proptest`), Go (`rapid` / `testing/quick`), and JS/TS (`fast-check`).
  - Add concise pointers in `skills/test-and-ci-scoping/SKILL.md` (Core Policies #6 and Reference Routing row 1) and bump `metadata.version` from `"0.2.0"` to `"0.3.0"` while keeping `plugins/dev-baseline` at its `4/5` cap with zero new skills and zero trigger overlap.
- **Expand offline A/B eval coverage (`evals/test-and-ci-scoping/`):**
  - Add a 6th context-grounded A/B case (`pbt-hypothesis-profile-and-cache-hygiene`) in both `evals/test-and-ci-scoping/promptfooconfig.yaml` and `evals/test-and-ci-scoping/evals.json` verifying deterministic `fast`/`thorough` profiles, `.pytest_cache/hypothesis` cache isolation, and keeping `RuleBasedStateMachine` out of `test:fast`.

## Capabilities

### New Capabilities

### Modified Capabilities
- `test-and-ci-scoping-skill`: Add cross-stack deterministic PBT profile hygiene, cache-directory isolation, and stateful state-machine scoping to `skills/test-and-ci-scoping/` (`v0.3.0`) plus matching Promptfoo/JSON eval coverage.

## Impact

- `skills/test-and-ci-scoping/SKILL.md`, `skills/test-and-ci-scoping/references/profiling-and-hygiene.md`.
- `evals/test-and-ci-scoping/promptfooconfig.yaml`, `evals/test-and-ci-scoping/evals.json`.
- `openspec/specs/test-and-ci-scoping-skill/spec.md` (synced upon archive).
