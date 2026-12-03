## 1. Skill & Reference Authoring

- [x] 1.1 Add `## 5. Deterministic Property-Based Testing (PBT) & State-Machine Hygiene` to `skills/test-and-ci-scoping/references/profiling-and-hygiene.md` covering language-agnostic PBT scoping rules, the opt-in Python/`Hypothesis` `fast`/`thorough` + `.pytest_cache/hypothesis` recipe, cross-stack equivalents (`proptest`, `rapid`/`testing/quick`, `fast-check`), and `RuleBasedStateMachine` test-only / out-of-`test:fast` guidance.
- [x] 1.2 Update `skills/test-and-ci-scoping/SKILL.md`: bump `metadata.version` to `"0.3.0"` and add a concise pointer to deterministic PBT profile/cache hygiene in Core Policies #6 and Reference Routing row 1 without expanding `dev-baseline` or introducing trigger overlap.

## 2. Evaluation & Verification

- [x] 2.1 Add the `pbt-hypothesis-profile-and-cache-hygiene` A/B case to `evals/test-and-ci-scoping/promptfooconfig.yaml` and `evals/test-and-ci-scoping/evals.json` (total 6 cases: 5 context-grounded traps + `doc-routing-selectivity`).
- [x] 2.2 Run `mise exec -- task format`, `mise exec -- task skill:check NAME=test-and-ci-scoping`, `mise exec -- task eval:validate`, and `mise exec -- task check`, and complete an independent read-only `critic` (`Model="pro"`) audit.
