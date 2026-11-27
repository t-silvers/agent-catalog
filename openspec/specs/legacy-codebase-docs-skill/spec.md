# legacy-codebase-docs-skill Specification

## Purpose

Defines the standalone runtime bundle, survey-first inventory workflow, code-first evidence hierarchy with OpenSpec drift surfacing, dead-versus-dormant-versus-live verification, quirks-and-findings separation, coverage ledger, and Promptfoo evaluation contract for the `legacy-codebase-docs` Agent Skill.

## Requirements

### Requirement: Clean standalone runtime bundle and sibling handoffs

The catalog SHALL ship a standalone, harness-neutral `skills/legacy-codebase-docs/` runtime bundle containing `SKILL.md` with a task-to-doc reference routing table and flat 1-level `references/*.md` files, with zero evaluation files or hard dependency on external base skills, declaring symmetric soft handoffs to `technical-docs` (page structure and style), `wshobson-adr`, and `getsentry-agents-md`.

#### Scenario: Runtime bundle passes focused validation and security scanning

- **WHEN** the maintainer runs `task skill:check NAME=legacy-codebase-docs` and `task scan`
- **THEN** `skills-ref validate`, relative Markdown link checks, `evals/legacy-codebase-docs/evals.json` validation, and `skill-scanner` all pass with zero `high`-severity findings

### Requirement: Survey-first inventory and depth-per-surface budgeting

`skills/legacy-codebase-docs/SKILL.md` SHALL require surveying the repository's real surfaces (entry points, packages, configs, storage/schemas, external integrations, CI/task entrypoints, and existing docs) before writing documentation prose, budgeting documentation depth to high-impact surfaces instead of generating uniform boilerplate per file.

#### Scenario: Starting documentation recovery on an undocumented repository

- **WHEN** an agent applies `legacy-codebase-docs` to a legacy codebase with outdated or missing documentation
- **THEN** it produces a surface inventory and prioritized documentation plan before drafting prose, focusing deep coverage on active entry points, contracts, and operational boundaries rather than summarizing trivial modules one-for-one

### Requirement: Code-first evidence hierarchy and OpenSpec drift detection

`skills/legacy-codebase-docs/SKILL.md` and its `references/` SHALL enforce an explicit evidence hierarchy (`code, tests, schemas, and git HEAD > openspec/specs/ when present > existing prose docs and comments`), back load-bearing claims with verifiable repository anchors, keep `openspec/` read-only, and surface spec-vs-code or doc-vs-code contradictions as explicit drift findings.

#### Scenario: Reconciling stale docs and drifting OpenSpec specs against code

- **WHEN** an agent applies `legacy-codebase-docs` to a repository where `README.md` and `openspec/specs/` describe behavior that contradicts the current implementation and tests
- **THEN** it documents current verified code behavior with source anchors, flags the spec and README contradictions explicitly in its drift findings, and does not silently overwrite `openspec/specs/`

### Requirement: Dead, dormant, and live proofs with quirks-and-findings separation

`skills/legacy-codebase-docs/SKILL.md` SHALL verify reachability before describing code as active behavior—distinguishing `live`, `dormant` (wired but disabled or gated), and `dead` (unreachable) code—and SHALL separate factual current-behavior docs from a dedicated quirks/defects/unknowns record rather than silently normalizing bugs or embedding refactor proposals in reference prose.

#### Scenario: Encountering an unreachable handler and a subtle production quirk

- **WHEN** an agent surveying a codebase finds an unrouted legacy endpoint and a silent truncation bug in an active worker
- **THEN** it marks the endpoint dead (excluding it from active API usage docs), documents the worker's actual behavior accurately, and records the truncation defect and cleanup recommendation in the separate findings/quirks log

### Requirement: Coverage ledger and incremental reconstruction handoff

`skills/legacy-codebase-docs/SKILL.md` and its `references/` SHALL maintain a coverage ledger mapping each surveyed surface to its target document, verification status, source anchors, and explicit gaps (marking unverifiable runtime/org facts as `[source wanted: ...]` rather than guessing), handing off individual page authoring to `technical-docs` (with standalone Diátaxis/posture fallback) while respecting personal-versus-OSS posture.

#### Scenario: Tracking reconstruction progress and missing operational context

- **WHEN** an agent reconstructs documentation for a service whose deployment credentials and on-call owner are not stored in the repository
- **THEN** it tracks completed versus pending surfaces in the coverage ledger, records explicit `[source wanted: ...]` markers for missing non-repo operational facts, and structures produced docs via `technical-docs` conventions without inventing external facts

### Requirement: Offline-validatable A/B and trigger evaluation coverage

`evals/legacy-codebase-docs/` SHALL provide `evals.json` and a 2-arm Promptfoo A/B suite (`promptfooconfig.yaml`) covering survey-first planning, code-over-spec drift surfacing, dead-vs-dormant classification with quirks separation, coverage-ledger gap marking, and paraphrased `doc-routing-selectivity`, while `evals/triggers.promptfoo.yaml` SHALL distinguish codebase-wide reconstruction from single-page edits (`technical-docs`).

#### Scenario: Offline validation of legacy-codebase-docs evaluations

- **WHEN** the maintainer runs `task skill:check NAME=legacy-codebase-docs` and `task eval:validate`
- **THEN** `evals/legacy-codebase-docs/evals.json`, `evals/legacy-codebase-docs/promptfooconfig.yaml`, and `evals/triggers.promptfoo.yaml` validate cleanly with zero model calls
