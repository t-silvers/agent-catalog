# technical-docs-skill Specification

## Purpose

Defines the runtime bundle layout, personal-versus-OSS repository posture rules, Diátaxis information architecture, distilled MIT-0 Good Docs Project page conventions, editorial style, code-first truth grounding, conditional OpenSpec boundaries, and Promptfoo evaluation contract for the `technical-docs` Agent Skill.

## Requirements

### Requirement: Clean runtime bundle and sibling handoffs

The catalog SHALL ship a harness-neutral `skills/technical-docs/` runtime bundle containing `SKILL.md` with a task-to-doc reference routing table and flat 1-level `references/*.md` files, with zero evaluation files or hardcoded repository paths, declaring symmetric soft handoffs for `oss-community-docs`, `legacy-codebase-docs`, `wshobson-adr`, and `getsentry-agents-md`.

#### Scenario: Runtime bundle passes focused validation and security scanning

- **WHEN** the maintainer runs `task skill:check NAME=technical-docs` and `task scan`
- **THEN** `skills-ref validate`, relative Markdown link checks, `evals/technical-docs/evals.json` validation, and `skill-scanner` all pass with zero `high`-severity findings

### Requirement: Repository posture detection for personal versus public OSS docs

`skills/technical-docs/SKILL.md` SHALL inspect repository posture signals (`LICENSE` versus `UNLICENSED`, manifest privacy fields, existing `CONTRIBUTING.md`, or asking when ambiguous) before structuring documentation, pruning open-source community boilerplate on personal/internal repositories while preserving external onboarding, compatibility, license, and community-doc pointers on public open-source repositories.

#### Scenario: Drafting a README for a personal repository

- **WHEN** an agent applies `technical-docs` to write a `README.md` for a personal repository marked `UNLICENSED` with no `CONTRIBUTING.md`
- **THEN** it produces a concise README covering purpose, prerequisites, quick bootstrap/commands, layout, and categorized `docs/` links while omitting badge walls, contributing sections, Code of Conduct, support boilerplate, and unrequested release-note theater

#### Scenario: Drafting a README for a public open-source repository

- **WHEN** an agent applies `technical-docs` to write a `README.md` for a public MIT-licensed library with external users
- **THEN** it includes clear problem framing, installation and quickstart steps, compatibility expectations, license statement, and links to dedicated community files without cramming full governance text into the README

### Requirement: Diátaxis information architecture and anti-mixing

`skills/technical-docs/SKILL.md` and its `references/` SHALL classify each documentation page into a single Diátaxis quadrant (Tutorial, How-to, Reference, or Explanation) and cross-link rather than mix learning walkthroughs, task procedures, reference tables, and conceptual rationale on one page.

#### Scenario: Auditing and splitting a tangled documentation page

- **WHEN** an agent applies `technical-docs` to audit a single page that mixes architecture rationale, step-by-step setup procedures, and an exhaustive CLI flag table
- **THEN** it recommends or performs a Diátaxis split into dedicated Explanation, How-to, and Reference pages with cross-links instead of preserving a mixed document

### Requirement: Distilled TGDP page conventions and Keep a Changelog

`skills/technical-docs/references/` SHALL provide distilled MIT-0 Good Docs Project structures (README, quickstart, tutorial, how-to, concept, table-first reference, troubleshooting, runbook, and release notes) plus Keep a Changelog conventions, and SHALL omit optional sections when unneeded instead of padding boilerplate.

#### Scenario: Writing a troubleshooting guide or how-to procedure

- **WHEN** an agent applies `technical-docs` to author a how-to guide or troubleshooting document
- **THEN** how-to guides address one goal with `Overview`, `Before you start`, bare-infinitive task headings, verb-led numbered steps (at most 10 steps per section), and `See also` links, while troubleshooting entries follow `Symptom`, `Cause`, and `Solution` structure with concrete recovery commands

### Requirement: Editorial style and code-first truth grounding

`skills/technical-docs/SKILL.md` and its style reference SHALL apply distilled Google Developer Documentation Style Guide rules (second person, active voice, present tense, condition-before-action, sentence-case headings, spelling out acronyms on first use per document, descriptive kebab-case filenames, and zero AI filler) and require verifying commands, paths, and behavior against repository source or marking unverified claims explicitly rather than inventing them.

#### Scenario: Grounding documentation claims against repository code

- **WHEN** an agent applies `technical-docs` to document a CLI workflow whose existing README flags disagree with the codebase
- **THEN** it verifies exact flags, defaults, and paths against the repository source/tests, removes filler phrasing, and flags any unverified claim explicitly instead of copying stale prose or guessing

### Requirement: Conditional OpenSpec boundary rules

When `openspec/` is present in the target repository, `skills/technical-docs/SKILL.md` SHALL keep OpenSpec artifacts read-only, prohibit creating competing planning trees (`docs/product-specs/`, `docs/specs/`, `docs/rfcs/`, `docs/exec-plans/`) or copying `SHALL`/`WHEN-THEN` boilerplate into user docs, rank running code above `openspec/specs/` while surfacing drift, exclude unshipped `openspec/changes/` from current-behavior docs, and distinguish change-scoped `design.md` from durable ADRs.

#### Scenario: Documenting a repository that uses OpenSpec

- **WHEN** an agent applies `technical-docs` in a repository containing `openspec/specs/` and an active unshipped `openspec/changes/new-auth/`
- **THEN** it does not edit `openspec/`, does not create `docs/product-specs/`, does not document unshipped `new-auth` behavior as live, and reports any drift discovered between code and `openspec/specs/`

### Requirement: Offline-validatable A/B and trigger evaluation coverage

`evals/technical-docs/` SHALL provide `evals.json` and a 2-arm Promptfoo A/B suite (`promptfooconfig.yaml`) covering personal-vs-OSS posture pruning, Diátaxis quadrant splitting, code-first truth grounding with OpenSpec boundaries, TGDP procedure/troubleshooting structure, and paraphrased `doc-routing-selectivity`, while `evals/triggers.promptfoo.yaml` SHALL cover positive routing and near-miss rejections against sibling skills.

#### Scenario: Offline validation of technical-docs evaluations

- **WHEN** the maintainer runs `task skill:check NAME=technical-docs` and `task eval:validate`
- **THEN** `evals/technical-docs/evals.json`, `evals/technical-docs/promptfooconfig.yaml`, and `evals/triggers.promptfoo.yaml` validate cleanly with zero model calls
