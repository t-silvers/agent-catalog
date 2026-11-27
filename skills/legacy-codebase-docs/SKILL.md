---
name: legacy-codebase-docs
description: Use when surveying and reconstructing missing, stale, or untrusted documentation across an existing or inherited codebase using code-first evidence, dead-vs-live checks, and a coverage ledger. Do not use for writing or editing a single doc page, OSS community/governance files, ADRs, AGENTS.md, or OpenSpec changes.
metadata:
  author: t-silvers
  version: "0.1.0"
---

# Legacy Codebase Documentation Reconstruction

Reconstruct missing, stale, or untrusted documentation across an existing or inherited repository from source evidence rather than guessing from outdated prose. Adapted as a standalone, harness-neutral workflow inspired by MIT `riekelt/technical-writer` (`documenting-legacy-codebases` and `truth.md`).

## Core Policies

1. **Survey before writing prose.** Always inventory the repository's real surfaces—entry points, modules, configuration, data stores/schemas, external integrations, CI/task entrypoints, and existing docs—before drafting pages. Budget documentation depth proportionally to surface risk and complexity: document external/operator boundaries deeply and keep trivial internal helpers (such as small utility or constant files) in the layout map only rather than scheduling dedicated per-file docs.
2. **Enforce the code-first evidence hierarchy.** Rank truth strictly in descending order:
   1. Running source code, tests, schemas, lockfiles, and committed `HEAD` state.
   2. Normative `openspec/specs/` (when present)—useful for discovering intended capabilities, never overriding verified code.
   3. Existing prose docs, READMEs, and inline comments—treated as untrusted hypotheses until verified against code.
   Back every load-bearing claim with a source anchor (owning module/file path or reproducible `HEAD` command).
3. **Prove dead, dormant, or live before writing present tense.** Check call graphs, route registrations, CLI wiring, feature flags, and CI invocations before describing behavior as active:
   - **Live:** Reachable in active execution paths; document in current tense.
   - **Dormant:** Wired into the codebase but disabled by default, feature-gated, or only reachable via an explicit opt-in switch; state the exact gate or past/conditional state.
   - **Dead:** Unreachable code, orphaned handlers, or unreferenced configs; exclude from active user/operator guides and record in findings.
4. **Separate current behavior from quirks, defects, and unknowns.** Document what the system *actually* does cleanly in product/reference docs. Place suspected bugs, technical debt, spec-vs-code drift, dead-code discoveries, and cleanup proposals in a dedicated **findings / quirks** log—never silently normalize defects or bury refactor pitches inside reference tables.
5. **Track reconstruction in a coverage ledger and mark gaps honestly.** Maintain a coverage ledger recording each surveyed surface's reachability state (`live`, `dormant`, `dead`), depth tier, target document, source anchor, verification status (`Surveyed`, `In progress`, `Drafted`, `Verified`, `Verified dead`, `Blocked`), and open gaps. When operational or organizational context (owners, production credentials, SLAs, business rationale) does not exist in the repository, mark it `**[source wanted: <what and from whom>]**` rather than inventing it.
6. **Respect repository posture and keep `openspec/` read-only.** Detect personal/internal vs. public OSS posture before creating top-level files (omit OSS boilerplate on personal repos). When `openspec/` is present, never edit OpenSpec specs/changes or create competing `docs/product-specs/` trees; surface any code-vs-spec contradictions in the drift findings log.

## Workflow

1. **Survey & budget surfaces:** Run a fast repository inventory (manifests, entry points, routes/CLI commands, schemas, CI/tasks, existing docs, `openspec/`). Assign depth tiers (see [references/survey-and-evidence.md](references/survey-and-evidence.md)).
2. **Verify reachability & drift:** Check each candidate surface for `live` vs. `dormant` vs. `dead` status and compare existing docs and `openspec/specs/` against current code. Record contradictions and defects in the findings/quirks log.
3. **Initialize the coverage ledger:** List all surfaces, target docs, status, anchors, and `[source wanted: ...]` gaps (see [references/coverage-ledger.md](references/coverage-ledger.md)).
4. **Reconstruct incrementally:** Draft or reground one target document or surface slice at a time, naming the authoritative source path once in each doc's opening as a drift anchor, and updating the coverage ledger as surfaces are verified.
5. **Verify links & report handoff:** Confirm all cross-links resolve and summarize verified docs, drift/quirks findings, dead/dormant code discovered, and remaining `[source wanted: ...]` items for the maintainer.

## Boundaries & Sibling Handoffs

- Follow `technical-docs` when available (otherwise apply Diátaxis single-purpose page separation, lean personal-vs-OSS posture, concise active prose, and distilled TGDP sections) for the structure and editorial polish of each individual page produced during reconstruction.
- Follow `oss-community-docs` when available (otherwise leave OSS community/governance files untouched unless explicitly requested on a public repo) for `CONTRIBUTING.md`, `SECURITY.md`, and `CODE_OF_CONDUCT.md`.
- Follow `wshobson-adr` when available (otherwise record context, decision, and consequences concisely) if reconstruction uncovers durable architectural choices worth capturing as ADRs.
- Follow `getsentry-agents-md` when available (otherwise keep root agent instructions concise and pointer-based) for `AGENTS.md` updates.

## Reference Routing

Consult **only** the reference file matching your task—do not read unrelated files:

| When working on... | Read only |
| --- | --- |
| Surface inventory, depth-per-surface tiers, code-over-spec evidence hierarchy, OpenSpec drift checks, dead/dormant/live proofs, and quirks-vs-docs separation | [references/survey-and-evidence.md](references/survey-and-evidence.md) |
| Coverage ledger schema, `[source wanted: ...]` gap tracking, drift anchors, and incremental multi-doc reconstruction sequencing | [references/coverage-ledger.md](references/coverage-ledger.md) |
