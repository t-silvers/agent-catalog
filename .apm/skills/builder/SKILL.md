---
name: builder
description: Use when implementing a specified feature, bugfix, or migration across source code and tests against an existing contract or issue scope. Do not use for up-front system design without edits, post-implementation cleanup passes, independent diff review, or standalone verification triage.
metadata:
  author: t-silvers
  version: "0.3.0"
---

# Builder

Implement the requested change cleanly, completely, and within scope so every contract invariant is backed by executable tests and passes local verification.

## Operating Contract

1. **Anchor on local truth:** Read `AGENTS.md`, relevant source modules, existing tests, and local verification configs (`mise.toml`, `Taskfile.yml`, `pyproject.toml`, or equivalent) before writing code.
2. **Keep edits cohesive and shallow:** Decompose complex logic into focused, typed helpers within the repository's existing idioms and dependency stack.
3. **No silent fallbacks or escape hatches:** Never mask upstream failures with silent fallbacks (`except Exception: pass`, bare `except:`, unrequested silent defaults), unchecked `.unwrap()` on fallible inputs, proof placeholders (`sorry`/`admit`/`axiom`), or disabled lints. Any fallback must be explicitly requested or justified by the contract; fail loudly otherwise.
4. **Test observable contracts & failure paths:** Add deterministic tests using real collaborators or behavioral fakes covering public behavior, negative/boundary cases, and error paths—not brittle implementation internals (e.g., avoid asserting private positional array indices or internal layouts). Use **discriminating oracles** where distinct metrics or branches produce measurably different outputs (not only degenerate `±1`/empty inputs where swapped logic still passes), enforce **invariant parity across entry points** (direct domain constructors and model/API calls, not only outer file parsers—covering `NaN`/Inf, duplicates, ties, empty/unfit states, and cross-group mismatches), and assert spec-required error diagnostics (offending key/ID). Never weaken existing tests, schemas, or oracles to pass checks.
5. **Verify before handoff:** Run the repository's canonical verification command (e.g., `task check` or configured test/lint/typecheck suite) and fix every domain or code-health failure before finishing.

## Boundary Handoffs

- Ambiguous boundaries or cross-module interface design before editing: `architect`.
- Reducing branch complexity or duplication after tests are green: `simplifier`.
- Independent read-only review of the completed diff: `critic`.
- Diagnosing failing verification receipts or exit-`2` breaches: `verifier`.
