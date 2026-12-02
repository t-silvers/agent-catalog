# project-kickoff-skill Specification

## Purpose

Defines the harness-portable global day-0 control-plane skill (`project-kickoff`) that bridges deterministic `agent-kit kickoff` output and read-only `notes/` into canonical `INTENT.md`, `AGENTS.md`, and untracked `DECISIONS.md`, brownfield 3-bucket triage with health ratchet locking, and Gear-matched planning handoffs.

## Requirements

### Requirement: Lean progressive-disclosure runtime bundle and trigger separation

The catalog SHALL ship a harness-portable `skills/project-kickoff/` bundle with a lean `SKILL.md` router and flat `references/greenfield.md` and `references/brownfield-triage.md` files, keeping all Markdown links inside `skills/project-kickoff/` and disambiguating triggers from `architect`, `legacy-codebase-docs`, `skill-manager`, and `out-of-scope-findings`.

#### Scenario: Runtime bundle passes focused validation and security overlap scan

- **WHEN** the maintainer runs `task skill:check NAME=project-kickoff` and `task scan`
- **THEN** `skills-ref validate`, relative Markdown link checks, `evals/project-kickoff/evals.json` validation, and `skill-scanner --check-overlap --use-behavioral --use-trigger --fail-on-severity high` all pass with zero `high`-severity findings

### Requirement: Two-plane boundary, read-only notes, and mandatory human checkpoints

`skills/project-kickoff/SKILL.md` and `references/greenfield.md` SHALL start from deterministic `agent-kit kickoff` output, treat untracked repo-root `notes/` as strictly read-only without dumping binaries, enforce tracked `INTENT.md` (`<80`L) and `AGENTS.md` (`<60`L) plus untracked 7-column `DECISIONS.md`, and require explicit human approval before writing files.

#### Scenario: Greenfield kickoff distills read-only notes into approved canonical docs

- **WHEN** an agent applies `project-kickoff` to a new repository with `agent-kit kickoff` output and unstructured files in `notes/`
- **THEN** it loads only `references/greenfield.md`, reads text/Markdown files in `notes/` without mutating `notes/` or dumping binaries, runs one concise batched alignment pass covering goal/non-goals, operating envelope, unresolved stack choices, and Gear 1 vs. Gear 2/3, waits for explicit human approval before writing `INTENT.md`, `AGENTS.md`, and `DECISIONS.md` (`Date | Topic | Choice | Alternatives | Why | Revisit if | Origin`, `—` when `Revisit if` is unset), and hands off Gear 1 to `architect` (1 thin vertical E2E slice) or Gear 2/3 to `openspec-propose` / `openspec-explore`

### Requirement: Brownfield 3-bucket triage, ratchet floor lock, and custody handoffs

`skills/project-kickoff/references/brownfield-triage.md` SHALL confirm `agent-kit adopt --level 0|1|2`, run a read-only `verifier` + `architect` audit with selective `legacy-codebase-docs` gating, enforce 3-bucket triage (Bucket 1 blockers, Bucket 2 canonical context + ratchet lock, Bucket 3 deferred legacy debt via ratchet mode and `agent-kit finding emit`/`publish`), and gate edits on human approval.

#### Scenario: Brownfield onboarding isolates baseline blockers from deferred legacy debt

- **WHEN** an agent applies `project-kickoff` to an existing repository with failing tests, stale prose docs, high-complexity legacy modules, and an unrelated medium-severity defect
- **THEN** it loads only `references/brownfield-triage.md`, places failing tests and verify setup in Bucket 1, verified canonical docs and ratchet baseline lock in Bucket 2, defers untouched high-complexity legacy code in Bucket 3 behind `agent-kit` ratchet mode while staging qualifying follow-ups via `out-of-scope-findings` (`agent-kit finding emit` / `agent-kit finding publish`), waits for human confirmation before editing, and transitions to Gear-matched feature planning after `builder` -> `verifier` -> `critic` stabilization passes
