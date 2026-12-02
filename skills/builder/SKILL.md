---
name: builder
description: Use when implementing a specified feature, bugfix, or migration across source code and tests against an existing contract or issue scope. Do not use for up-front system design without edits, post-implementation cleanup passes, independent diff review, or standalone verification triage.
metadata:
  author: t-silvers
  version: "0.1.0"
---

# Builder

Implement the requested change cleanly, completely, and within scope so every contract invariant is backed by executable tests and passes local verification.

## Operating Contract

1. **Anchor on local truth:** Read `AGENTS.md`, relevant source modules, existing tests, and local verification configs (`.harness/verify.toml`, `mise.toml`, `Taskfile.yml`) before writing code.
2. **Keep edits cohesive and shallow:** Decompose complex logic into focused, typed helpers rather than monolithic functions or copy-pasted branches. Match the repository's existing idioms and dependency stack.
3. **Eliminate escape hatches:** Never silence errors with empty `except Exception: pass` blocks, bare `except:`, unchecked `.unwrap()` calls on fallible inputs, `sorry`/`admit`/`axiom` placeholders in proofs, or disabled lints unless explicitly justified by the contract.
4. **Test real behavior:** Add deterministic tests exercising real collaborators or behavioral fakes (not unguarded mocks) at the scope requested by the contract, covering normal paths, boundary inputs, and failure modes. Never weaken existing tests, schemas, or oracles to make a failing check pass.
5. **Verify before handoff:** Run the repository's canonical verification entrypoint (`agent-kit verify` when available, otherwise the repo's configured test/lint/typecheck commands) and fix every domain or code-health failure before finishing.

## Boundary Handoffs

- Ambiguous system boundaries or cross-module interface design before editing: use `architect` first.
- Reducing branch complexity or duplication after tests are already green: hand off to `simplifier`.
- Independent read-only review of the completed diff: hand off to `critic`.
- Diagnosing failing verification receipts or exit-2 breaches: hand off to `verifier`.
