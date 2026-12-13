---
name: builder
description: Use when implementing a specified feature, bugfix, or migration across source code and tests against an existing contract or issue scope. Do not use for up-front system design without edits, post-implementation cleanup passes, independent diff review, or standalone verification triage.
metadata:
  author: t-silvers
  version: "0.4.0"
---

# Builder

Implement the requested change cleanly, completely, and within scope so every contract invariant is backed by executable tests and passes local verification.

## Operating Contract

1. **Anchor on local truth and reuse canonical helpers:** Read `AGENTS.md`, relevant source modules, existing tests, and local verification configs (`mise.toml`, `Taskfile.yml`, `pyproject.toml`, or equivalent) before writing code. Search for existing canonical validators, interchange schemas, and shared helpers first—reuse or vendor them consistently instead of hand-rolling parallel copies.
2. **Keep edits cohesive, shallow, and typed:** Decompose complex logic into focused helpers along domain seams within the repository's existing idioms and dependency stack. Keep parameter and return type annotations complete on all new and modified non-test functions, and prefer declarative strict schemas (e.g., `msgspec.Struct` when available) over long procedural dict-validation chains.
3. **No silent fallbacks, escape hatches, or unrequested theater:** Never mask upstream failures with silent fallbacks (`except Exception: pass`, bare `except:`, unrequested silent defaults), unchecked `.unwrap()` on fallible inputs, proof placeholders (`sorry`/`admit`/`axiom`), or unjustified disabled lints (`# noqa`). Conversely, do not invent paranoid security theater (e.g., local-file TOCTOU temp copies, ancestor symlink walks, footer micro-policing) outside the project's threat model.
4. **Test observable contracts & failure paths:** Add deterministic tests using real collaborators or behavioral fakes covering public behavior, negative/boundary cases, and error paths—not brittle implementation internals (e.g., avoid asserting private positional array indices or internal layouts). Use **discriminating oracles** where distinct metrics or branches produce measurably different outputs (not only degenerate `±1`/empty inputs where swapped logic still passes), enforce **invariant parity across entry points** (direct domain constructors and model/API calls, not only outer file parsers—covering `NaN`/Inf, duplicates, ties, empty/unfit states, and cross-group mismatches), and assert spec-required error diagnostics (offending key/ID). Never weaken existing tests, schemas, or oracles to pass checks.
5. **Verify before handoff:** Run the repository's canonical verification command (e.g., `task check` or configured test/lint/typecheck suite) and fix every domain or code-health failure before finishing.

## Boundary Handoffs

- Ambiguous boundaries or cross-module interface design before editing: `architect`.
- Python data contract and scientific pipeline idioms: `python-clean-contracts`.
- Reducing complexity or duplication after tests are green: `simplifier`.
- Independent read-only review of the completed diff: `critic`.
- Diagnosing failing verification receipts or exit-`2` breaches: `verifier`.
