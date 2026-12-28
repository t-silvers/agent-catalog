# skill-consumption Specification

## Purpose

Equip downstream projects with authored and reviewed upstream skills and curated bundles from this public APM catalog with portable, reproducible frozen restores.

## Requirements

### Requirement: Portable marketplace index and deterministic restores

`apm.yml` SHALL declare authored local skills (`./.apm/skills/<name>`), curated bundles (`./plugins/<bundle>`), and reviewed upstream skills (HTTPS source, exact 40-character commit SHA, and SPDX license) under `marketplace.packages`. `task pack` (`apm pack --strict-metadata`) SHALL generate root `marketplace.json` so downstream projects restore locked selections via `apm install --frozen` or `apm install --root <dir> --frozen`.

#### Scenario: Equip a project from the published catalog

- **WHEN** a consumer project declares `t-silvers/agent-catalog` under `marketplaces:` and lists skills or bundles under `dependencies.apm`
- **THEN** `apm install` deploys runtime files under `.agents/skills/` and writes portable Git-resolvable lockfile entries so `apm install --frozen` succeeds on fresh clones without a local checkout of `agent-catalog`.

### Requirement: Public, hook-free, target-agnostic bundles under plugins/

Curated bundles SHALL live under `plugins/<bundle>/apm.yml` without `SKILL.md`, `.apm/` hooks, `targets:`/`target:`, secrets, or private URLs, referencing cataloged skills via `{ name, marketplace: agent-catalog }` (with credential-free read-only stdio `dependencies.mcp` entries permitted only under `plugins/*-mcp/`), and keeping each bundle's `description` synchronized with root `apm.yml`.

#### Scenario: Install a curated bundle transitively

- **WHEN** a consumer project declares the `agent-catalog` alias and depends on a bundle such as `dev-baseline`, `dbt`, `scientific-literature`, or `genomics`
- **THEN** `apm install` resolves every member skill through `marketplace.json`, deploys their runtime files under `.agents/skills/` with zero hooks, and locks reproducible revisions for `apm install --frozen`.

### Requirement: Curated upstream pinning without colliding helpers

When cataloging upstream skill repositories, `apm.yml` SHALL exclude helpers that collide with catalog skills or promote unsafe credential handling (such as upstream `uv`, `credentials`, or `workflow_skill_creator` helpers), and SHALL offer posture-scoped documentation bundles separating internal/personal docs (`plugins/docs`) from public open-source community health (`plugins/oss-docs`).

#### Scenario: Install posture-scoped docs or curated science skills without collisions

- **WHEN** a consumer project installs `docs` or a curated `google-deepmind/science-skills` bundle (`scientific-literature` or `genomics`)
- **THEN** APM installs only the bundle's intended skills—omitting public OSS community boilerplate from `docs` and omitting excluded colliding or plaintext-credential helper skills from the science bundles.

### Requirement: Separation of global utilities and project-scoped bundles

`apm.yml` SHALL publish `agent-catalog-manager` for optional user-scope installation while guiding consumers to keep role and domain bundles project-scoped so unrelated sessions stay focused and harnesses do not double-load role skills.

#### Scenario: Keep role and domain bundles scoped to projects

- **WHEN** a developer equips user scope with `agent-catalog-manager` and equips repositories with `roles` or domain stacks
- **THEN** `agent-catalog-manager` guides project-level `apm.yml` setup while keeping `roles` and domain bundles out of `~/.apm/apm.yml`.
