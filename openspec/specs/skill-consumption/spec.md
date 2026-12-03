# skill-consumption Specification

## Purpose

Equip downstream projects with authored and reviewed upstream skills from this APM marketplace with portable, reproducible frozen restores.

## Requirements

### Requirement: Publish a portable marketplace catalog

`apm.yml` SHALL declare all qualified local skills (including `modal` at `./.apm/skills/modal`), local pure meta-bundles (`./plugins/<bundle>`), and reviewed upstream skills (with repository, subdirectory, full commit SHA, and license) under `marketplace.packages`. `task pack` SHALL run `apm pack --force` to generate root `marketplace.json` so downstream projects can declare `t-silvers/agent-skills` as a Git-backed marketplace and restore selections portably with `apm install --frozen`.

#### Scenario: Equip a project from the published marketplace

- **WHEN** a project declares `t-silvers/agent-skills` under `marketplaces` and selects skills under `dependencies.apm`
- **THEN** `apm install` deploys only runtime files under `.agents/skills/` and records Git-resolvable entries in `apm.lock.yaml` so `apm install --frozen` succeeds on fresh clones without a local copy of this repository.

#### Scenario: Downstream repository consumes `modal` from `agent-skills`

- **WHEN** a downstream repository lists `{ name: modal, marketplace: agent-skills }` in `apm.yml` and runs `apm install`
- **THEN** APM installs only `.apm/skills/modal/` runtime files into `.agents/skills/modal/` and records a reproducible lockfile entry without invoking `modal skills install` in the downstream repo.

### Requirement: Publish pure meta-bundles under plugins/

Curated skill groups SHALL live under `plugins/<bundle>/apm.yml` as public-safe, hook-free, target-agnostic APM meta-bundles (no `SKILL.md`, no `.apm/` hooks/primitives, and no private repo URLs or sibling paths), referencing cataloged public skills solely via `{ name: <skill>, marketplace: agent-skills }` without duplicating SHAs. `biome.json` SHALL include `plugins/*/apm.yml`.

#### Scenario: Install a curated meta-bundle in a consumer project

- **WHEN** a downstream project declares `targets: [antigravity, codex]`, configures the `agent-skills` marketplace alias, and depends on `{ name: scientific-literature, marketplace: agent-skills }` or `{ name: genomics, marketplace: agent-skills }`
- **THEN** `apm install` transitively resolves every member skill through `marketplace.json`, deploys their runtime files cleanly under `.agents/skills/` with zero hook leakage into `.codex/hooks.json`, and records deterministic lockfile hashes for `apm install --frozen`.

### Requirement: Curate domain science skills without colliding helpers

`apm.yml` SHALL catalog the 22 curated domain skills from `google-deepmind/science-skills` pinned to an exact 40-character commit SHA with `Apache-2.0` license and `science-` name prefix, exposing `plugins/scientific-literature/apm.yml` (7 literature, clinical trials, and FDA skills, excluding ancient-epigraphy `science-predictingthepast`) and `plugins/genomics/apm.yml` (15 skills) while excluding colliding helper skills (`uv`, `credentials`, `workflow_skill_creator`).

#### Scenario: Install curated scientific-literature bundle

- **WHEN** a downstream project installs `{ name: scientific-literature, marketplace: agent-skills }`
- **THEN** APM installs the 7 curated literature, clinical trials, and FDA skills and installs none of `science-predictingthepast`, `uv`, `credentials`, or `workflow_skill_creator`.

#### Scenario: Install curated genomics bundle or cherry-pick one skill

- **WHEN** a downstream project installs `{ name: genomics, marketplace: agent-skills }` or cherry-picks an individual entry such as `{ name: science-clinvar-database, marketplace: agent-skills }`
- **THEN** APM resolves the 15 curated genomics skills (or only the single selected skill) from the same single-source pinned `apm.yml` -> `marketplace.json` definitions without deploying colliding helper skills.

### Requirement: Curate documentation skills and posture-scoped meta-bundles

`apm.yml` SHALL catalog authored skills `technical-docs`, `oss-community-docs`, and `legacy-codebase-docs`, plus pinned upstream skill `getsentry-agents-md` (`getsentry/skills`, `a582c51ee29d0f35e6ac321340796f77d43da733`, `Apache-2.0`), exposing pure meta-bundles `plugins/docs/apm.yml` (3 personal/internal skills, excluding `wshobson-adr`) and `plugins/oss-docs/apm.yml` (all 4 skills including `oss-community-docs`).

#### Scenario: Install personal documentation bundle without OSS community boilerplate

- **WHEN** a downstream project with the `agent-skills` marketplace alias installs `{ name: docs, marketplace: agent-skills }`
- **THEN** APM resolves `technical-docs`, `legacy-codebase-docs`, and `getsentry-agents-md` under `.agents/skills/` without installing `wshobson-adr`, `oss-community-docs`, or any hook files.

### Requirement: Portable role skills and coarse public stack meta-bundles under plugins/

`apm.yml` SHALL catalog the 5 canonical role skills (`architect`, `builder`, `simplifier`, `critic`, `verifier`) under `.apm/skills/`, the 3 glob-scoped instruction files under `.apm/instructions/`, and pure, hook-free, target-agnostic meta-bundles under `plugins/<bundle>/apm.yml` (`roles`, `dbt`, `dbt-platform`, `docker`, `docker-sandboxes`, `docker-agent`, `lean`, `mathlib`, `astral`, `dev-baseline`), referencing cataloged skills via `{ name: <skill>, marketplace: agent-skills }`.

#### Scenario: Install a coarse stack bundle without quarantined upstream skills

- **WHEN** a consumer project declares `t-silvers/agent-skills` as `agent-skills` and adds `{ name: dbt, marketplace: agent-skills }` or `{ name: dev-baseline, marketplace: agent-skills }` in `apm.yml` and runs bare `apm install`
- **THEN** APM resolves only the bundle's member skills from `marketplace.json` with zero hooks and without deploying unbundled or quarantined skills such as `untitled-data-dlt`.

### Requirement: Global control-plane skill without duplicate role loading

`apm.yml` SHALL catalog `skill-manager` (`./.apm/skills/skill-manager`) for optional global installation (`~/.apm/apm.yml`) while keeping `roles` and domain bundles out of global APM installs so harnesses never double-load role skills.

#### Scenario: Equip global control plane with skill-manager only

- **WHEN** a workstation registers `t-silvers/agent-skills` in `~/.apm/marketplaces.json` and installs `skill-manager` via `~/.apm/apm.yml`
- **THEN** `skill-manager` is available globally to guide declarative project `apm.yml` authoring while `roles` and domain bundles remain unmanaged by global APM.
