# skill-consumption Specification

## Purpose

Equip downstream projects with authored and reviewed upstream skills from this APM marketplace with portable, reproducible frozen restores.

## Requirements

### Requirement: Publish a portable marketplace catalog

`apm.yml` SHALL declare all qualified local skills (including `modal` at `./skills/modal`), local pure meta-bundles (`./plugins/<bundle>`), and reviewed upstream skills (with repository, subdirectory, full commit SHA, and license) under `marketplace.packages`. `task catalog:build` SHALL run `apm pack` to generate root `marketplace.json` so downstream projects can declare `t-silvers/agent-skills` as a Git-backed marketplace and restore selections portably with `apm install --frozen`.

#### Scenario: Equip a project from the published marketplace

- **WHEN** a project declares `t-silvers/agent-skills` under `marketplaces` and selects skills under `dependencies.apm`
- **THEN** `apm install` deploys only runtime files under `.agents/skills/` and records Git-resolvable entries in `apm.lock.yaml` so `apm install --frozen` succeeds on fresh clones without a local copy of this repository.

#### Scenario: Downstream benchmark or lab repository consumes `modal` from `agent-skills`

- **WHEN** a sibling repository such as `agent-lab` or `agent-bench` lists `{ name: modal, marketplace: agent-skills }` in `apm.yml` and runs `apm install`
- **THEN** APM installs only `skills/modal/` runtime files into `.agents/skills/modal/` and records a reproducible lockfile entry without invoking `modal skills install` in the downstream repo.

### Requirement: Manage and browse catalog entries

The library SHALL expose `task catalog:browse` (alias `browse`) to list `apm.yml` entries, `task marketplace:browse NAME=<alias>` to inspect a registered marketplace, and `task catalog:add` / `task catalog:remove` to manage upstream entries without mutating library dev deployments.

#### Scenario: Preview local catalog edits

- **WHEN** the maintainer edits `apm.yml` and runs `task browse`
- **THEN** the listing reflects the checkout's current `marketplace.packages` immediately without requiring user-level registration.

### Requirement: Install or uninstall a skill into a selected project

The library SHALL expose `task project:install` (alias `install`) and `task project:uninstall` (alias `uninstall`) accepting `NAME` and `PROJECT`, forwarding extra arguments after `--` to APM.

#### Scenario: Install and remove one skill in a sibling project

- **WHEN** the maintainer runs `task install NAME=<skill> PROJECT=<dir>` and later `task uninstall NAME=<skill> PROJECT=<dir>`
- **THEN** APM operates in `<dir>` and updates only that project's manifest, lockfile, and deployments.

### Requirement: Check and refresh downstream consumer repositories

The library SHALL expose `task project:outdated` and `task project:update` backed by `scripts/sync-consumers.py`, targeting `PROJECT=<dir>` or `ROOTS` / `APM_CONSUMER_ROOTS` without committing local paths. `project:outdated` SHALL run read-only `apm outdated` checks, and `project:update` SHALL skip dirty Git worktrees by default while running `apm update --yes` (or `apm install` when unlocked) on clean repos.

#### Scenario: Refresh clean downstream repos after pushing the catalog

- **WHEN** the maintainer runs `task project:update ROOTS=<dir>` (or configures `APM_CONSUMER_ROOTS` in gitignored `Taskfile.local.yml`) after pushing `agent-skills`
- **THEN** `scripts/sync-consumers.py` discovers downstream repos whose `apm.yml` references this catalog (excluding the catalog checkout itself and nested vendor directories), skips any repo with uncommitted Git changes with a warning, and runs `apm update --yes` (or `apm install` for an unbootstrapped repo) in each clean consumer.

#### Scenario: Check outdated skills across clean and dirty repos

- **WHEN** the maintainer runs `task project:outdated ROOTS=<dir>`
- **THEN** `scripts/sync-consumers.py` runs `apm outdated` read-only across all discovered locked consumer repos without modifying lockfiles or working trees, and reports any repo missing `apm.lock.yaml`.

### Requirement: Publish pure meta-bundles under plugins/

Curated skill groups SHALL live under `plugins/<bundle>/apm.yml` as public-only, hook-free, target-agnostic APM meta-bundles (no `SKILL.md`, no `.apm/` hooks/primitives, and no private repo URLs or sibling paths), referencing cataloged public skills solely via `{ name: <skill>, marketplace: agent-skills }` without duplicating SHAs. `catalog:check` SHALL validate local skills or pure meta-bundles offline, and `biome.json` SHALL include `plugins/*/apm.yml`.

#### Scenario: Install a curated meta-bundle in a consumer project

- **WHEN** a downstream project declares `targets: [antigravity, codex]`, configures the `agent-skills` marketplace alias, and depends on `{ name: scientific-literature, marketplace: agent-skills }` or `{ name: genomics, marketplace: agent-skills }`
- **THEN** `apm install` transitively resolves every member skill through `marketplace.json`, deploys their runtime files cleanly under `.agents/skills/` with zero hook leakage into `.codex/hooks.json`, and records deterministic lockfile hashes for `apm install --frozen`.

#### Scenario: Validate local meta-bundle entries offline

- **WHEN** the maintainer, standalone CI, or umbrella `task repos:verify` runs `task check` without an external OpenSpec store registered
- **THEN** `biome ci .` validates `plugins/*/apm.yml` formatting and duplicate-key hygiene and `catalog:check` accepts local `source: ./plugins/<bundle>` entries with `apm.yml` (and no `SKILL.md` or `.apm/` directory) strictly offline with zero model calls, VMs, or keychain secrets.

### Requirement: Curate domain science skills without colliding helpers

`apm.yml` SHALL catalog the 23 curated domain skills from `google-deepmind/science-skills` pinned to an exact 40-character commit SHA with `Apache-2.0` license and `science-` name prefix, exposing `plugins/scientific-literature/apm.yml` (8 skills including `science-predictingthepast`) and `plugins/genomics/apm.yml` (15 skills) while excluding colliding helper skills (`uv`, `credentials`, `workflow_skill_creator`).

#### Scenario: Install curated scientific-literature bundle

- **WHEN** a downstream project installs `{ name: scientific-literature, marketplace: agent-skills }`
- **THEN** APM installs all 8 curated literature, clinical trials, FDA, and epigraphy skills (`science-clinical-trials-database`, `science-literature-search-arxiv`, `science-literature-search-biorxiv`, `science-literature-search-europepmc`, `science-literature-search-openalex`, `science-openfda-database`, `science-predictingthepast`, `science-pubmed-database`) and installs none of `uv`, `credentials`, or `workflow_skill_creator`.

#### Scenario: Install curated genomics bundle or cherry-pick one skill

- **WHEN** a downstream project installs `{ name: genomics, marketplace: agent-skills }` or cherry-picks an individual entry such as `{ name: science-clinvar-database, marketplace: agent-skills }`
- **THEN** APM resolves the 15 curated genomics skills (or only the single selected skill) from the same single-source pinned `apm.yml` -> `marketplace.json` definitions without deploying colliding helper skills.
