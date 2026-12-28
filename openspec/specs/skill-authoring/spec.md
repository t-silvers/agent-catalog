# skill-authoring Specification

## Purpose

Maintain portable, clean Agent Skills in `.apm/skills/` with deterministic catalog verification, and define the authoring, upstream vetting, bundle publishing, and offline reference workflow for the `skill-authoring` Agent Skill.

## Requirements

### Requirement: Self-contained APM runtime bundles

Authored skills under `.apm/skills/<name>/` SHALL contain only runtime bundle files (`SKILL.md` and optional `references/`, `scripts/`, and `assets/`), leaving out evaluation suites, nested `apm.yml` files, repo-level docs, and vendor-specific harness files.

#### Scenario: Author and publish a new catalog skill

- **WHEN** a maintainer adds `.apm/skills/<name>/SKILL.md`, registers `source: ./.apm/skills/<name>` in `apm.yml`, and links it in `README.md`
- **THEN** `apm install` deploys it via `includes: auto` into `.agents/skills/` and `task pack` (`apm pack --strict-metadata`) publishes it in `marketplace.json`.

### Requirement: Deterministic, model-free repository verification

The catalog SHALL verify formatting, schemas, shell scripts, skill/manifest/README parity, and OpenSpec specs deterministically via `task check`, verify APM lockfile and audit state via `task apm:check`, and verify clean marketplace generation via `task pack:check`, while keeping `.apm/` excluded from Biome formatting so YAML frontmatter stays intact.

#### Scenario: Run catalog verification gates

- **WHEN** a maintainer runs `task check`, `task apm:check`, and `task pack:check`
- **THEN** static formatting, schema, shell, parity, OpenSpec, APM audit, and clean-pack checks all pass without model calls.

### Requirement: Skill-owned offline reference updates

Skills that vendor upstream documentation SHALL keep any bundled `scripts/update.sh` script inside `.apm/skills/<name>/scripts/` executable (`test -x`) and atomic, rewriting root-relative links to canonical upstream HTTPS URLs, recording attributions in `THIRD_PARTY_NOTICES.md`, and preserving previous snapshots if a download fails.

#### Scenario: Refresh an offline upstream reference

- **WHEN** a maintainer runs a skill's bundled `scripts/update.sh`
- **THEN** it fetches the configured upstream docs atomically, rewrites root-relative links to canonical upstream HTTPS URLs, and leaves existing snapshots intact on fetch failure.

### Requirement: Catalog workflow, upstream vetting, and curated bundles

`.apm/skills/skill-authoring/SKILL.md` SHALL document authoring and reviewing catalog skills from source (never deployed `.agents/skills/` copies), vetting upstream skills with exact 40-character commit SHAs and SPDX licenses, keeping `plugins/` bundles public, hook-free, and target-agnostic (allowing credential-free read-only stdio MCPs only under `plugins/*-mcp/`), and handing off consumer installation to `agent-catalog-manager`.

#### Scenario: Vet and catalog an upstream skill

- **WHEN** an agent adds a public upstream skill to `agent-catalog`
- **THEN** it reviews the upstream source for safety, harness neutrality, and license compatibility, pins an exact 40-character commit SHA and SPDX license in `apm.yml`, regenerates `marketplace.json` with `task pack`, and lets consumer projects consume it from `marketplace: agent-catalog`.
