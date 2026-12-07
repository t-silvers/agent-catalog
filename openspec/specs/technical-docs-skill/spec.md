# technical-docs-skill Specification

## Purpose

Defines the runtime bundle layout, personal-versus-OSS repository posture rules, Diátaxis information architecture, distilled MIT-0 Good Docs Project page conventions, editorial style, code-first truth grounding, legacy codebase reconstruction mode, and conditional OpenSpec boundaries for the `technical-docs` Agent Skill.

## Requirements

### Requirement: Clean runtime bundle and sibling handoffs

The catalog SHALL ship a harness-neutral `.apm/skills/technical-docs/` runtime bundle containing `SKILL.md` with a task-to-doc reference routing table and flat 1-level `references/*.md` files (`page-templates.md`, `style-and-grounding.md`, `audit-and-ia.md`, `survey-and-evidence.md`, `coverage-ledger.md`), with zero evaluation files or hardcoded repository paths, declaring symmetric soft handoffs for `oss-community-docs` and `getsentry-agents-md`.

#### Scenario: Runtime bundle publishes cleanly

- **WHEN** the maintainer runs `task check` and `task apm:check`
- **THEN** `.apm/skills/technical-docs/` deploys cleanly via `apm install --frozen` and passes `apm audit --ci`.

### Requirement: Repository posture detection for personal versus public OSS docs

`.apm/skills/technical-docs/SKILL.md` SHALL inspect repository posture signals (`LICENSE` versus `UNLICENSED`, manifest privacy fields, existing `CONTRIBUTING.md`, or asking when ambiguous) before structuring documentation, pruning open-source community boilerplate on personal/internal repositories while preserving external onboarding, compatibility, license, and community-doc pointers on public open-source repositories.

#### Scenario: Drafting a README for a personal repository

- **WHEN** an agent applies `technical-docs` to write a `README.md` for a personal repository marked `UNLICENSED` with no `CONTRIBUTING.md`
- **THEN** it produces a concise README covering purpose, prerequisites, quick bootstrap/commands, layout, and categorized `docs/` links while omitting badge walls, contributing sections, Code of Conduct, support boilerplate, and unrequested release-note theater.

#### Scenario: Drafting a README for a public open-source repository

- **WHEN** an agent applies `technical-docs` to write a `README.md` for a public MIT-licensed library with external users
- **THEN** it includes clear problem framing, installation and quickstart steps, compatibility expectations, license statement, and links to dedicated community files without cramming full governance text into the README.

### Requirement: Diátaxis information architecture and distilled TGDP conventions

`.apm/skills/technical-docs/SKILL.md` and its `references/` SHALL classify each documentation page into a single Diátaxis quadrant (Tutorial, How-to, Reference, or Explanation), provide distilled MIT-0 Good Docs Project page skeletons and Keep a Changelog conventions, apply distilled Google Developer Documentation Style Guide mechanics, and require code-first truth grounding.

#### Scenario: Auditing and splitting a tangled documentation page

- **WHEN** an agent applies `technical-docs` to audit a single page that mixes architecture rationale, step-by-step setup procedures, and an exhaustive CLI flag table
- **THEN** it recommends or performs a Diátaxis split into dedicated Explanation, How-to, and Reference pages with cross-links instead of preserving a mixed document.

### Requirement: Legacy codebase documentation reconstruction mode

`.apm/skills/technical-docs/SKILL.md` and `references/{survey-and-evidence,coverage-ledger}.md` SHALL cover full codebase documentation reconstruction: surveying and budgeting surfaces first, enforcing code-over-spec-over-prose evidence, proving `live`/`dormant`/`dead` reachability before writing present tense, separating defects/drift into a findings log, and tracking progress and `[source wanted: ...]` gaps in a coverage ledger.

#### Scenario: Reconstructing stale documentation across an inherited repository

- **WHEN** an agent applies `technical-docs` to reconstruct missing or stale docs across an existing repository
- **THEN** it inventories surfaces first, verifies `live`/`dormant`/`dead` reachability against running code, tracks status and `[source wanted: ...]` gaps in a coverage ledger, logs code-vs-spec drift separately, and writes each reconstructed page using Diátaxis and TGDP structure.

### Requirement: Conditional OpenSpec boundary rules

When `openspec/` is present in the target repository, `.apm/skills/technical-docs/SKILL.md` SHALL keep OpenSpec artifacts read-only, prohibit creating competing planning trees (`docs/product-specs/`, `docs/specs/`, `docs/rfcs/`, `docs/exec-plans/`) or copying `SHALL`/`WHEN-THEN` boilerplate into user docs, rank running code above `openspec/specs/` while surfacing drift, exclude unshipped `openspec/changes/` from current-behavior docs, and distinguish change-scoped `design.md` from durable ADRs.

#### Scenario: Documenting a repository that uses OpenSpec

- **WHEN** an agent applies `technical-docs` in a repository containing `openspec/specs/` and an active unshipped `openspec/changes/new-auth/`
- **THEN** it does not edit `openspec/`, does not create `docs/product-specs/`, does not document unshipped `new-auth` behavior as live, and reports any drift discovered between code and `openspec/specs/`.
