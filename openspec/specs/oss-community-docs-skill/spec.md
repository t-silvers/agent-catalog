# oss-community-docs-skill Specification

## Purpose

Defines the runtime bundle layout, public-OSS repository gating, distilled MIT-0 Good Docs Project community pack and repository-health standards, anti-fabrication grounding rules, and Promptfoo evaluation contract for the `oss-community-docs` Agent Skill.

## Requirements

### Requirement: Clean runtime bundle and sibling handoffs

The catalog SHALL ship a harness-neutral `skills/oss-community-docs/` runtime bundle containing `SKILL.md` with a task-to-doc reference routing table and flat 1-level `references/*.md` files, with zero evaluation files or hardcoded repository paths, declaring symmetric soft handoffs for `technical-docs` (README and product guides), `wshobson-adr`, and `getsentry-agents-md`.

#### Scenario: Runtime bundle passes focused validation and security scanning

- **WHEN** the maintainer runs `task skill:check NAME=oss-community-docs` and `task scan`
- **THEN** `skills-ref validate`, relative Markdown link checks, `evals/oss-community-docs/evals.json` validation, and `skill-scanner` all pass with zero `high`-severity findings

### Requirement: Public OSS repository gating and scope calibration

`skills/oss-community-docs/SKILL.md` SHALL inspect repository visibility/license signals before creating community or governance files, confirming intent before adding OSS files to a personal or `UNLICENSED` repository, and calibrating artifacts to project scale so small public libraries receive lean essential files rather than full enterprise governance packs unless explicitly requested.

#### Scenario: Preventing unsolicited enterprise governance in a small public library

- **WHEN** an agent applies `oss-community-docs` to prepare a small single-maintainer MIT CLI tool for public release
- **THEN** it scaffolds only proportionate core health files (such as `CONTRIBUTING.md`, `SECURITY.md`, a concise bug-report template, and SPDX license check) and omits heavyweight Code of Conduct incident/remediation/response-plan records or `GOVERNANCE.md` unless requested

#### Scenario: Guarding against adding OSS files to a personal repository

- **WHEN** an agent is invoked on a repository declaring `UNLICENSED` with no public distribution intent stated
- **THEN** it flags the personal/unlicensed posture and asks for confirmation before creating `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, or public issue templates

### Requirement: Distilled TGDP community pack and OSS health coverage

`skills/oss-community-docs/SKILL.md` and its `references/` SHALL cover distilled MIT-0 TGDP community artifacts (`CONTRIBUTING.md`, bug-report/issue and PR templates, `CODE_OF_CONDUCT.md` plus optional response/incident/remediation records, `SUPPORT.md`) together with `SECURITY.md` disclosure policies, `GOVERNANCE.md`, and SPDX license/third-party attribution hygiene.

#### Scenario: Authoring a contributing guide and security policy for a public repo

- **WHEN** an agent applies `oss-community-docs` to create `CONTRIBUTING.md` and `SECURITY.md` for a public repository
- **THEN** `CONTRIBUTING.md` documents verified local setup, test/lint commands, and PR expectations without duplicating the README, and `SECURITY.md` documents supported versions and private vulnerability reporting channels

### Requirement: Grounded contacts, workflows, and OpenSpec boundary

`skills/oss-community-docs/SKILL.md` SHALL ground contributor setup commands, CI checks, and license identifiers in actual repository files, SHALL mark missing maintainer emails, security advisories, or enforcement contacts as explicit placeholders rather than inventing contact details, and SHALL keep `openspec/` read-only when present.

#### Scenario: Handling missing security contact details without fabrication

- **WHEN** an agent drafts `SECURITY.md` or `CODE_OF_CONDUCT.md` for a repository that has no maintainer security email or GitHub Private Vulnerability Reporting preference on record
- **THEN** it marks the reporting channel as an explicit placeholder requiring maintainer confirmation instead of fabricating an email address or SLA

### Requirement: Offline-validatable A/B and trigger evaluation coverage

`evals/oss-community-docs/` SHALL provide `evals.json` and a 2-arm Promptfoo A/B suite (`promptfooconfig.yaml`) covering scale calibration, non-fabrication of maintainer contacts/commands, personal-vs-OSS gating, and paraphrased `doc-routing-selectivity`, while `evals/triggers.promptfoo.yaml` SHALL cover positive OSS health triggers and negative rejections against `technical-docs`.

#### Scenario: Offline validation of oss-community-docs evaluations

- **WHEN** the maintainer runs `task skill:check NAME=oss-community-docs` and `task eval:validate`
- **THEN** `evals/oss-community-docs/evals.json`, `evals/oss-community-docs/promptfooconfig.yaml`, and `evals/triggers.promptfoo.yaml` validate cleanly with zero model calls
