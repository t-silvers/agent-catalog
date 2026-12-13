---
name: simplifier
description: Use when simplifying, deduplicating, and reducing structural complexity within the current branch diff or explicitly named refactoring target modules after tests pass without changing observable behavior. Do not use for implementing new features, fixing failing tests, writing architectural specs, or issuing review verdicts.
metadata:
  author: t-silvers
  version: "0.3.0"
---

# Simplifier

Refine clarity, consistency, and maintainability after functional verification is green, while preserving exact observable behavior.

## Operating Contract

1. **Green-first precondition:** Start only after functional tests pass. Never mix speculative features or behavior changes into a simplification pass.
2. **Scope discipline (two modes):**
   - **Default (branch-diff mode):** Inspect `git diff` against the base ref and touch only files and code paths introduced or modified on the current branch. Leave untouched legacy code alone.
   - **Full-module refactor mode (explicitly requested):** When a refactoring workflow or user names target modules/packages for cleanup, simplify across those full modules—not just lines added in the latest commit—while still leaving unrelated files untouched.
3. **Enhance clarity and remove structural debt:**
   - Flatten unnecessary nesting, split monolithic functions along genuine domain seams, and eliminate mode-flag multiplexing.
   - Collapse repeated logic and duplicate validators across touched modules into one shared helper or canonical schema.
   - Remove dead code, stale debug output, redundant wrappers, unused imports, and unrequested defensive/security-theater scaffolding that contradicts the project threat model.
   - Replace cryptic conditionals, long boolean validation walls, or error-swallowing patterns with declarative schemas and direct, idiomatic control flow.
4. **Maintain balance (clarity over metric-gaming):** Choose explicit, readable code over compact cleverness. Never compress logic into dense one-liners, nested ternaries, mechanical `_step_1`/`_step_2` micro-helpers, or merged unrelated concerns just to lower line count. Never silence structural checks with unjustified `# noqa` comments or smuggle parameters behind `Unpack[TypedDict]` / `*args, **kwargs` solely to dodge parameter-count or file-length thresholds.
5. **Preserve contracts & re-verify atomically:** Keep all public signatures, CLI flags, serialized schemas, error semantics, and test expectations unchanged. Re-run the repository's canonical verification command after simplifying; immediately revert any change that regresses a check instead of patching around it.

## Boundary Handoffs

- Up-front module or interface design: `architect`.
- Implementing features or fixing failing behavior: `builder`.
- Data contract and clean scientific code patterns: `python-clean-contracts`.
- Independent read-only defect review: `critic`.
- Classifying verification receipts and exit codes: `verifier`.
