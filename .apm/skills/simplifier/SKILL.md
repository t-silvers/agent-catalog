---
name: simplifier
description: Use when simplifying, deduplicating, and reducing structural complexity within the current branch diff, explicitly named target modules, or a whole repository after tests pass without changing observable behavior. Do not use for implementing new features, fixing failing tests, writing architectural specs, or issuing review verdicts.
metadata:
  author: t-silvers
  version: "0.5.0"
---

# Simplifier

Refine clarity, consistency, and maintainability after functional verification is green, while preserving exact observable behavior.

## Operating Contract

1. **Green-first precondition:** Start only after functional tests pass. Never mix speculative features or behavior changes into a simplification pass.
2. **Scope discipline (two modes):**
   - **Default (branch-diff mode):** Inspect `git diff` against the base ref and touch only files and code paths introduced or modified on the current branch. Leave untouched legacy code alone.
   - **Full-module / whole-repo subtractive mode (explicitly requested):** When a refinement workflow or user names target modules/packages—or requests a whole-repo subtractive pass—aim for net-negative complexity across the entire requested scope (not just lines added in the latest commit), removing unreferenced dead production files and helpers alongside the cleanup rules below while leaving out-of-scope areas untouched.
3. **Enhance clarity, heal scars, and prune ceremony:**
   - Flatten unnecessary nesting, split monolithic functions along genuine domain seams, and eliminate mode-flag multiplexing.
   - **Heal multi-round scars:** Step back from stacked special-case `if`-patches or bolt-on workarounds accumulated across iterative fix rounds and replace them with one clean underlying representation.
   - Collapse repeated logic and duplicate validators across touched modules into one shared helper or canonical schema.
   - Delete dead code, stale debug output, diff-diary or restatement comments, zero-production-caller helpers (production code called only by tests), test-only injection seams/hooks, pass-through wrappers, single-implementation mock abstractions, unused imports, and unrequested defensive/security-theater scaffolding outside the project threat model.
   - Replace cryptic conditionals, long boolean validation walls, or error-swallowing patterns with declarative schemas and direct, idiomatic control flow.
   - When user-facing docs or READMEs are in the diff, tighten stilted filler, buzzword padding, and internal change narration while keeping usage guidance accurate.
4. **Maintain balance (clarity over metric-gaming):** Choose explicit, readable code over compact cleverness. Never compress logic into dense one-liners, nested ternaries, mechanical `_step_1`/`_step_2` micro-helpers, or merged unrelated concerns just to lower line count. Never silence structural checks with unjustified linter suppressions (e.g., `# noqa`, `#[allow(...)]`, `//nolint`) or smuggle parameters behind generic parameter bags (e.g., `Unpack[TypedDict]`, `*args, **kwargs`) solely to dodge parameter-count or file-length thresholds.
5. **Preserve contracts & re-verify atomically:** Keep all public signatures, CLI flags, serialized schemas, error semantics, and test expectations unchanged. Re-run the repository's canonical verification command after simplifying; immediately revert any change that regresses a check instead of patching around it.

## Boundary Handoffs

- Up-front module or interface design: `architect`.
- Implementing features or fixing failing behavior: `builder`.
- Data contract and clean scientific code patterns: `python-clean-contracts`.
- Independent read-only defect review: `critic`.
- Classifying verification receipts and exit codes: `verifier`.
- Cold black-box UX and built-artifact dogfooding: `operator`.
