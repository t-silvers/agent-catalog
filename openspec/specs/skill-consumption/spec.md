# skill-consumption Specification

## Purpose

Equip downstream projects with authored and reviewed upstream skills from this public APM marketplace with portable, reproducible frozen restores.

## Requirements

### Requirement: Publish a portable marketplace catalog

`apm.yml` SHALL declare all qualified local skills, curated bundles (`./plugins/<bundle>`), and reviewed upstream skills (repo, subdir, 40-char SHA, SPDX license — including `modal` from `modal-labs/modal-client`) under `marketplace.packages`. `task pack` (`apm pack --force`) SHALL generate root `marketplace.json` so downstream projects restore selections portably via `apm install --frozen` or `apm install --root <dir> --frozen`.

#### Scenario: Equip a project from the published marketplace

- **WHEN** a project declares `t-silvers/agent-catalog` under `marketplaces` and selects skills under `dependencies.apm`
- **THEN** `apm install` deploys only runtime files under `.agents/skills/` and records Git-resolvable entries in `apm.lock.yaml` so `apm install --frozen` succeeds on fresh clones without a local copy of this repository.

#### Scenario: Downstream repository consumes `modal` from `agent-catalog`

- **WHEN** a downstream repository lists `{ name: modal, marketplace: agent-catalog }` in `apm.yml` and runs `apm install`
- **THEN** APM installs the pinned upstream `modal-labs/modal-client/py/modal/skills/modal` `SKILL.md` into `.agents/skills/modal/` and records a reproducible lockfile entry without invoking `modal skills install` in the downstream repo.

### Requirement: Publish curated skill and read-only MCP bundles under plugins/

Curated groups SHALL live under `plugins/<bundle>/apm.yml` as public-safe, hook-free, target-agnostic APM bundles (no `SKILL.md`, `.apm/` hooks, secrets, or private URLs), referencing cataloged skills via `{ name, marketplace: agent-catalog }` and—for dedicated `plugins/*-mcp/apm.yml` bundles—credential-free stdio `dependencies.mcp` servers, with descriptions synced to root `apm.yml`. `biome.json` SHALL include `plugins/*/apm.yml`.

#### Scenario: Install a curated meta-bundle in a consumer project

- **WHEN** a downstream project configures the `agent-catalog` marketplace alias and depends on `{ name: scientific-literature, marketplace: agent-catalog }` or `{ name: genomics, marketplace: agent-catalog }`
- **THEN** `apm install` transitively resolves every member skill through `marketplace.json`, deploys their runtime files cleanly under `.agents/skills/` with zero hook leakage, and records deterministic lockfile hashes for `apm install --frozen`.

### Requirement: Curate domain science skills without colliding helpers

`apm.yml` SHALL catalog the 22 curated domain skills from `google-deepmind/science-skills` pinned to an exact 40-character commit SHA with `Apache-2.0` license and `science-` name prefix, exposing `plugins/scientific-literature/apm.yml` (7 literature, clinical trials, and FDA skills, excluding ancient-epigraphy `science-predictingthepast`) and `plugins/genomics/apm.yml` (15 skills) while excluding colliding helper skills (`uv`, `credentials`, `workflow_skill_creator`).

#### Scenario: Install curated scientific-literature bundle

- **WHEN** a downstream project installs `{ name: scientific-literature, marketplace: agent-catalog }`
- **THEN** APM installs the 7 curated literature, clinical trials, and FDA skills and installs none of `science-predictingthepast`, `uv`, `credentials`, or `workflow_skill_creator`.

#### Scenario: Install curated genomics bundle or cherry-pick one skill

- **WHEN** a downstream project installs `{ name: genomics, marketplace: agent-catalog }` or cherry-picks an individual entry such as `{ name: science-clinvar-database, marketplace: agent-catalog }`
- **THEN** APM resolves the 15 curated genomics skills (or only the single selected skill) from the same single-source pinned `apm.yml` -> `marketplace.json` definitions without deploying colliding helper skills.

### Requirement: Curate documentation skills and posture-scoped meta-bundles

`apm.yml` SHALL catalog authored skills `technical-docs` (covering single-page docs, audits, and legacy-codebase reconstruction) and `oss-community-docs`, plus pinned upstream skill `getsentry-agents-md` (`getsentry/skills`, `a582c51ee29d0f35e6ac321340796f77d43da733`, `Apache-2.0`), exposing pure meta-bundles `plugins/docs/apm.yml` (`technical-docs`, `getsentry-agents-md`) and `plugins/oss-docs/apm.yml` (adding `oss-community-docs`).

#### Scenario: Install personal documentation bundle without OSS community boilerplate

- **WHEN** a downstream project with the `agent-catalog` marketplace alias installs `{ name: docs, marketplace: agent-catalog }`
- **THEN** APM resolves `technical-docs` and `getsentry-agents-md` under `.agents/skills/` without installing `oss-community-docs` or any hook files.

### Requirement: Portable role skills and stack meta-bundles under plugins/

`apm.yml` SHALL catalog the 5 canonical role skills (`architect`, `builder`, `simplifier`, `critic`, `verifier`) under `.apm/skills/` and pure, hook-free, target-agnostic meta-bundles under `plugins/<bundle>/apm.yml` (`roles`, `dbt`, `dbt-platform`, `docker`, `docker-sandboxes`, `docker-agent`, `lean`, `mathlib`, `astral`, `dev-baseline`), referencing cataloged skills via `{ name: <skill>, marketplace: agent-catalog }`.

#### Scenario: Install a stack bundle without excluded hazardous upstream skills

- **WHEN** a consumer project declares `t-silvers/agent-catalog` as `agent-catalog` and adds `{ name: dbt, marketplace: agent-catalog }` or `{ name: dev-baseline, marketplace: agent-catalog }` in `apm.yml` and runs bare `apm install`
- **THEN** APM resolves only the bundle's member skills (`mise`, `taskfile`, `test-and-ci-scoping` for `dev-baseline`) from `marketplace.json` with zero hooks.

### Requirement: Global control-plane skill without duplicate role loading

`apm.yml` SHALL catalog `agent-catalog-manager` (`./.apm/skills/agent-catalog-manager`) for optional global installation (`~/.apm/apm.yml`) while keeping `roles` and domain bundles out of global APM installs so harnesses never double-load role skills.

#### Scenario: Equip global control plane with agent-catalog-manager only

- **WHEN** a workstation registers `t-silvers/agent-catalog` in `~/.apm/marketplaces.json` and installs `agent-catalog-manager` via `~/.apm/apm.yml`
- **THEN** `agent-catalog-manager` is available globally to guide declarative project `apm.yml` authoring while `roles` and domain bundles remain unmanaged by global APM.
