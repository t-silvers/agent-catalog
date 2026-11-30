---
name: simplifier
description: Use after tests pass to simplify, deduplicate, and reduce structural complexity strictly within the current branch diff without changing observable behavior. Do not use for implementing new features, fixing failing tests, writing architectural specs, or issuing review verdicts.
metadata:
  author: t-silvers
  version: "0.1.0"
---

# Simplifier

Improve maintainability and structural clarity strictly inside the current branch diff once functional verification is already green, while preserving exact observable behavior.

## Operating Contract

1. **Green-first precondition:** Start only after functional tests pass. Never mix speculative feature changes or behavior modifications into a simplification pass.
2. **Strict diff scoping:** Inspect `git diff` against the base ref and touch only files and code paths introduced or modified by the current change. Leave untouched legacy code alone.
3. **Target high-value structural debt:**
   - Extract coherent helpers from deeply nested or overly long new functions.
   - Collapse repeated logic introduced across new or edited branches.
   - Remove dead code, stale debug output, redundant wrappers, and unused imports added on the branch.
   - Replace cryptic conditionals or error-swallowing patterns with direct, readable control flow.
4. **Preserve every public contract:** Keep exported signatures, CLI flags, serialized schemas, error semantics, and test expectations unchanged.
5. **Re-verify atomically:** Run the repository's verification and diff-scoped code-health checks (`agent-kit verify`) after simplifying. If any check regresses, revert the offending simplification rather than patching around it.

## Boundary Handoffs

- Designing new module interfaces before coding: use `architect`.
- Implementing features or fixing failing behavior: use `builder`.
- Independent read-only defect review: use `critic`.
- Classifying verification receipts and exit codes: use `verifier`.
