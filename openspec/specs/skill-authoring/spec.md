# skill-authoring Specification

## Purpose

Maintain portable, clean Agent Skills in `.apm/skills/` with native APM verification gates, and define the single-funnel catalog workflow, authoring discipline, and offline reference contract for the `skill-authoring` Agent Skill.

## Requirements

### Requirement: Native APM runtime bundles

Authored skills under `.apm/skills/<name>/` SHALL contain only runtime bundle files (`SKILL.md` and optional `references/`, `scripts/`, and `assets/`), with zero evaluation files, repo-level docs, or vendor-specific harness files.

#### Scenario: Author a new skill

- **WHEN** the maintainer creates `.apm/skills/<name>/SKILL.md` and registers `source: ./.apm/skills/<name>` in `apm.yml`
- **THEN** `apm install` deploys it via `includes: auto` into `.agents/skills/` and `apm pack --force` (`task pack`) publishes it in `marketplace.json`.

### Requirement: Model-free repository verification

`task check` SHALL run Biome linting, JSON Schema validation (`Taskfile.yml`, `renovate.json`), `mise fmt --check`, offline `.apm/skills/` static lint (`.github/scripts/lint-skills.py`), and `openspec validate --all --strict`. `task apm:check` SHALL run `apm install --frozen` and `apm audit --ci`, and `task pack:check` SHALL run `apm pack --check-clean`. `.apm/` SHALL remain excluded in `biome.json` so frontmatter Markdown is never reformatted.

#### Scenario: Run repository checks

- **WHEN** the maintainer runs `task check`, `task apm:check`, and `task pack:check`
- **THEN** formatting, schema validation, strict OpenSpec validation, APM lock/audit verification, and clean-pack checks all pass with zero model calls.

### Requirement: Skill-owned offline reference updates

Skills that track external docs SHALL keep any bundled `scripts/update.sh` script inside `.apm/skills/<name>/scripts/` executable (`test -x`) and atomic, rewriting root-relative links to canonical upstream HTTPS URLs, preserving upstream license attributions in `THIRD_PARTY_NOTICES.md`, and preserving previous snapshots if a download fails.

#### Scenario: Refresh the mise offline reference

- **WHEN** the maintainer executes `.apm/skills/mise/scripts/update.sh`
- **THEN** it fetches the configured upstream `jdx/mise/main/docs/*.md` topic pages into `.apm/skills/mise/references/` atomically, rewrites VitePress root-relative links (`](/...)`) to `](https://mise.jdx.dev/...)`, and preserves previous snapshots if any download fails.

### Requirement: Single-funnel catalog enforcement and curated bundles

`.apm/skills/skill-authoring/SKILL.md` SHALL enforce the single-funnel catalog flow, keep `plugins/` and `marketplace.json` public-safe and hook-free (zero HYBRID `apm.yml` inside `.apm/skills/<name>/`; credential-free read-only stdio MCP bundles allowed under `plugins/*-mcp/`), route consumer equipping to `agent-catalog-manager`, distinguish GUI plugins from APM skills, and ship references refreshed by `scripts/update.sh`.

#### Scenario: Consumer project asks to add a public upstream skill

- **WHEN** an agent is asked to add an existing public skill to a consumer project
- **THEN** it checks `agent-catalog` first, vets and catalogs the upstream skill in `agent-catalog/apm.yml` (40-char commit SHA, SPDX `license`, publisher-prefixed name if generic) plus `task pack`, and equips the project from `marketplace: agent-catalog` rather than adding an unreviewed URL directly.
