# skill-consumption Specification

## Purpose

Equip downstream projects with authored and reviewed upstream skills from this APM marketplace with portable, reproducible frozen restores.

## Requirements

### Requirement: Publish a portable marketplace catalog

`apm.yml` SHALL declare all qualified local skills (including `modal` at `./skills/modal`) and reviewed upstream skills (with repository, subdirectory, full commit SHA, and license) under `marketplace.packages`. `task catalog:build` SHALL run `apm pack` to generate root `marketplace.json` so downstream projects can declare `t-silvers/agent-skills` as a Git-backed marketplace and restore selections portably with `apm install --frozen`.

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
