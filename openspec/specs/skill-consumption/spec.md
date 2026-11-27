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

The library SHALL expose `task project:check`, `task project:inventory`, `task project:outdated`, and `task project:update` backed by `scripts/sync-consumers.py` (discovering consumers via `source:` or `marketplace:` alias without committing local paths or private consumer lists). `project:check` SHALL run read-only `apm update --dry-run` even on dirty repos, `project:inventory` SHALL support local and optional `gh search code` discovery, and `project:update` SHALL skip dirty repos by default.

#### Scenario: Refresh clean downstream repos after pushing the catalog

- **WHEN** the maintainer runs `task project:update ROOTS=<dir>` (or configures `APM_CONSUMER_ROOTS` in gitignored `Taskfile.local.yml`) after pushing `agent-skills`
- **THEN** `scripts/sync-consumers.py` discovers downstream repos whose `apm.yml` references this catalog by `source:` or `marketplace:` alias (excluding the catalog checkout itself and nested vendor directories), skips any repo with uncommitted Git changes with a warning, and runs `apm update --yes` (or `apm install` for an unbootstrapped repo) in each clean consumer.

#### Scenario: Check downstream consumers and inventory blast radius read-only

- **WHEN** the maintainer runs `task project:check ROOTS=<dir>` or `task project:inventory ROOTS=<dir> GITHUB_OWNER=<owner> QUERY=<skill>`
- **THEN** `project:check` runs read-only `apm update --dry-run` across both clean and dirty locked consumers (failing loudly on removed skills or broken lockfile provenance), and `project:inventory` lists local consumers and GitHub `apm.yml` matches without modifying any repository.

### Requirement: Reusable read-only CI workflow for standalone consumers

The library SHALL ship `.github/workflows/check-apm-skills.yml` as a strictly read-only (`permissions: contents: read`) reusable `workflow_call` workflow with zero hardcoded consumer names or write tokens, isolating `apm` installation from caller `mise.toml` files and accepting an optional read-only `apm_token` secret for private catalog fetches.

#### Scenario: Standalone consumer opts in to read-only skill checks

- **WHEN** a downstream repository invokes `t-silvers/agent-skills/.github/workflows/check-apm-skills.yml@<ref>` with `permissions: contents: read` (and optional read-only `secrets.apm_token` when the catalog is private)
- **THEN** the workflow installs the configured `apm` version isolated from caller `mise.toml` config, validates `apm.lock.yaml` via `apm audit --ci` when enabled, runs read-only `apm update --dry-run`, writes the plan to `$GITHUB_STEP_SUMMARY`, and exits non-zero if a removed skill or lockfile error is detected without modifying repository files.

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

### Requirement: Curate documentation skills and posture-scoped meta-bundles

`apm.yml` SHALL catalog authored skills `technical-docs`, `oss-community-docs`, and `legacy-codebase-docs`, plus pinned upstream skills `wshobson-adr` (`wshobson/agents`, `c96b5f6552dba32e4492307493ee613581430715`, `MIT`) and `getsentry-agents-md` (`getsentry/skills`, `a582c51ee29d0f35e6ac321340796f77d43da733`, `Apache-2.0`), exposing pure meta-bundles `plugins/docs/apm.yml` (4 personal/internal skills) and `plugins/oss-docs/apm.yml` (all 5 skills including `oss-community-docs`).

#### Scenario: Install personal documentation bundle without OSS community boilerplate

- **WHEN** a downstream project with the `agent-skills` marketplace alias installs `{ name: docs, marketplace: agent-skills }`
- **THEN** APM resolves `technical-docs`, `legacy-codebase-docs`, `wshobson-adr`, and `getsentry-agents-md` under `.agents/skills/` without installing `oss-community-docs` or any hook files

#### Scenario: Install public open-source documentation bundle or cherry-pick one skill

- **WHEN** a public repository installs `{ name: oss-docs, marketplace: agent-skills }` or cherry-picks `{ name: technical-docs, marketplace: agent-skills }`
- **THEN** APM resolves all five documentation skills for `oss-docs` (or only `technical-docs` when cherry-picked) from single-source `apm.yml` and `marketplace.json` definitions with deterministic `apm install --frozen` hashes

### Requirement: Remove deprecated openai-harness-engineer from catalog

The catalog SHALL remove `openai-harness-engineer` from `skills/`, `evals/`, `apm.yml`, `marketplace.json`, `apm.lock.yaml`, `skills/README.md`, and `evals/triggers.promptfoo.yaml`, and update `skills/test-and-ci-scoping/SKILL.md` so no authored skill or catalog artifact references `openai-harness-engineer`.

#### Scenario: Catalog verification after removing openai-harness-engineer

- **WHEN** the maintainer runs `task catalog:build` and `task check`
- **THEN** `marketplace.json`, `apm.yml`, `apm.lock.yaml`, `evals/triggers.promptfoo.yaml`, and `skills/` contain zero references to `openai-harness-engineer`, and `task check` exits zero offline
