---
name: simplifier
description: Use after tests pass to simplify, deduplicate, and reduce structural complexity strictly within the current branch diff without changing observable behavior. Do not use for implementing new features, fixing failing tests, writing architectural specs, or issuing review verdicts.
metadata:
  author: t-silvers
  version: "0.2.0"
---

# Simplifier

Refine clarity, consistency, and maintainability strictly inside the current branch diff after functional verification is green, while preserving exact observable behavior.

## Operating Contract

1. **Green-first precondition:** Start only after functional tests pass. Never mix speculative features or behavior changes into a simplification pass.
2. **Strict diff scoping:** Inspect `git diff` against the base ref and touch only files and code paths introduced or modified on the current branch. Leave untouched legacy code alone.
3. **Enhance clarity and remove branch debt:**
   - Flatten unnecessary nesting and extract coherent helpers from overly long new functions.
   - Collapse repeated logic introduced across edited paths.
   - Remove branch-local dead code, stale debug output, redundant wrappers, and unused imports.
   - Replace cryptic conditionals or error-swallowing patterns with direct, idiomatic control flow.
4. **Maintain balance (clarity over metric-gaming):** Choose explicit, readable code over compact cleverness. Never compress logic into dense one-liners, nested ternaries, over-abstracted micro-helpers, or merged unrelated concerns just to lower line count. When using structural-smell scanners (such as `habit-hooks`), scope checks to the branch diff (`habit-hooks --branch`); never slice cohesive modules mechanically or smuggle parameters behind `Unpack[TypedDict]` or `*args, **kwargs` solely to dodge parameter-count or file-length thresholds.
5. **Preserve contracts & re-verify atomically:** Keep all public signatures, CLI flags, serialized schemas, error semantics, and test expectations unchanged. Re-run the repository's canonical verification command after simplifying; immediately revert any change that regresses a check instead of patching around it.

## Boundary Handoffs

- Up-front module or interface design: `architect`.
- Implementing features or fixing failing behavior: `builder`.
- Independent read-only defect review: `critic`.
- Classifying verification receipts and exit codes: `verifier`.
