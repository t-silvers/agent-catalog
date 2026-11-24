---
name: openai-harness-engineer
description: Use when designing, auditing, shrinking, or hardening a repository's agent harness (AGENTS.md map, progressive docs/, boundary linters, worktree verification, drift checks). Do not use for authoring OpenSpec changes or building/operating Symphony orchestrator daemons.
metadata:
  author: t-silvers
---

# Repository Harness Engineering

Design and tighten repository-level harnesses so any coding agent can orient quickly, verify its own work deterministically, and stay within architectural boundaries.

## Core Rule

**Humans steer; agents execute.** When an agent fails repeatedly, do not add vague prompting advice. Diagnose what context, capability, or mechanical guardrail is missing and encode it in the repository.

## Instructions

### Step 1: Inspect the Repository Before Editing

Inspect the target repository before proposing or writing harness files. Check for whichever of these are present.

1. Agent instructions such as AGENTS.md, GEMINI.md, CLAUDE.md, and path-scoped rules.
2. The OpenSpec directory with its config.yaml, specs, and changes, or a task tracker in the target repository's .beads/, .beans/, or .tickets/ directory. OpenSpec workflow skills may live outside the checkout, so use the planning artifacts to identify OpenSpec.
3. Symphony's WORKFLOW.md or other worktree automation configuration.
4. Taskfile.yml, Makefile, package.json, pyproject.toml, Cargo.toml, CI workflows, Git hooks, and linters. Check whether the app and tests can run in parallel Git worktrees.

### Step 2: Select the Workflow Mode

Choose only the mode matching the user's request—do not scaffold an entire enterprise harness upfront.

#### Mode A: Minimal Bootstrap (New or Unharnessed Repo)

1. Create or trim the target repository's canonical AGENTS.md to about 60–100 lines. Use it as a **table of contents** with the following items.
   - Repository directory map and pointers to deeper docs, including the OpenSpec directory when present.
   - Canonical, non-interactive build, test, lint, and typecheck commands.
   - Universal non-negotiable invariants (short list).
2. Ensure one deterministic verification entrypoint exists (using the repo's existing task runner or scripts).
3. Create ARCHITECTURE.md only if the codebase has non-trivial modules or layer boundaries.

#### Mode B: Audit & Shrink Existing Harness

1. Identify instruction files longer than 150 lines, rules repeated across the root instructions, OpenSpec configuration, or Symphony workflow, stale paths, and missing verification commands.
2. Move deep domain guides, schemas, and design rationale into the repository's docs directory. Leave short pointers in AGENTS.md.
3. Add or recommend a lightweight doc-link/structure check in CI so pointers do not rot.

#### Mode C: Promote Failure to Guardrail

When addressing a recurring agent mistake, escalate along this ladder from lowest to highest leverage:

1. **Context gap.** Add a concise pointer in AGENTS.md to the authoritative doc or schema.
2. **Pattern ambiguity:** Add or clean up a canonical in-repo utility/example so agents copy the right pattern.
3. **Invariant violation:** Write a deterministic linter rule or structural test (e.g., layer import boundaries, boundary schema parsing, file-size limits) whose **error message tells the agent exactly how to fix the violation**.

#### Mode D: Runtime Legibility & Drift Hygiene

1. Make the app and test suite bootable per Git worktree without port, database, or cache collisions (a prerequisite for parallel agents and Symphony workspaces).
2. Expose machine-readable runtime feedback (structured logs, CLI health checks, DOM/UI inspection, or ephemeral metrics) where manual QA is the bottleneck.
3. Document opinionated "golden principles" and run drift/doc-gardening checks **manually first**. Only propose scheduled/background cleanup PR automation after the check is proven low-noise and reliable in manual runs.

## Boundaries & Gotchas

- **OpenSpec owns planning.** When the target repository uses OpenSpec, its specs and changes directories own behavior specs and active execution plans. Keep product specs, execution plans, progress, and handoffs in that planning system. Avoid competing paths in the target repository such as docs/product-specs/, docs/exec-plans/, feature_list.json, progress.md, and session-handoff.md. Leave the installed openspec-* workflow skill directories to the OpenSpec installer.
- **Symphony owns orchestration.** Use the target repository's AGENTS.md for the repository map, commands, and invariants. Symphony's WORKFLOW.md owns polling, workspace hooks, and tracker transitions. Use this skill for harness work and leave Symphony daemon code to the Symphony workflow.
- **Maintain one canonical set of root instructions.** Keep shared instructions in AGENTS.md. Some harnesses load both AGENTS.md and GEMINI.md, so avoid duplicating or symlinking the same instructions.
- **Use bare skill names in shared instructions.** Write `openspec-apply-change` in AGENTS.md, the OpenSpec configuration, or WORKFLOW.md so each harness can apply its own invocation syntax.
- **Avoid premature complexity:** Do not generate empty `docs/` directories, speculative ADRs, or background CI bots the repo does not yet need.
- **Do not infer repo conventions:** If build commands, layer boundaries, or verification targets are ambiguous, ask the user before codifying them.
- **Explicit user instructions win:** If the user specifies a custom layout or guardrail, follow their instructions over the reference defaults.

## References

- Read [OpenAI Harness Engineering patterns](references/openai-harness-engineering.md) for these tasks.
  - Designing a docs layout that reveals detail progressively or auditing AGENTS.md.
  - Defining domain layer rules (`Types -> Config -> Repo -> Service -> Runtime -> UI`, `Providers`) or self-remediating custom linters.
  - Planning worktree-isolated runtime/observability loops, agent-to-agent PR review loops, or entropy/garbage-collection practices.
- Read [the OpenSpec and Symphony responsibility guide](references/stack_boundaries_reference_openspec_and_symphony.md) when the target repository uses OpenSpec or Symphony, or when preparing it for parallel worktree orchestration.

## Expected Output

When finishing a harness task, report the following.

1. **Findings.** Note any OpenSpec setup, tracker, or Symphony workflow you found, along with gaps or overlaps.
2. **Changes made:** Files created or updated and the specific invariant or bottleneck each addresses.
3. **Verification:** Exact check/lint/test commands run and their results, plus any remaining manual follow-ups.
