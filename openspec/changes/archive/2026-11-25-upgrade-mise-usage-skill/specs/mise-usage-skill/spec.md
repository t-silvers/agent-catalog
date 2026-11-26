# mise-usage-skill Specification

## Purpose

Define the opinionated authoring, configuration, offline documentation, scaffold asset, and evaluation contract for the `mise-usage` Agent Skill.

## ADDED Requirements

### Requirement: Read-only global config alignment and version pinning

`skills/mise-usage/SKILL.md` SHALL treat `~/.config/mise/config.toml` as a read-only machine superset and project `mise.toml` as its portable subset. Agents SHALL seed project `mise.toml` from global config (or `mise generate config -t .tool-versions`), match global versions and backends to keep tool caches lean, prune unused tools, pin core runtimes and high-churn tools, default other tools to `"latest"`, and ask permission before editing `~/.config/mise/`.

#### Scenario: Seed a project mise.toml from global config without mutating global config

- **WHEN** an agent creates or updates a project `mise.toml` for a repository whose tools appear in `~/.config/mise/config.toml`
- **THEN** the agent writes only the project's needed tools into `mise.toml` matching global versions and backends, pins core runtimes and high-churn tools while using `"latest"` for stable utilities, and leaves `~/.config/mise/config.toml` unchanged.

#### Scenario: Project needs a tool missing from global config

- **WHEN** a project requires a tool or version not present in `~/.config/mise/config.toml`
- **THEN** the agent asks explicit permission before adding or modifying any entry in `~/.config/mise/config.toml` instead of editing global config silently.

### Requirement: Tool backend selection policy

`skills/mise-usage/SKILL.md` SHALL instruct agents to omit explicit backend prefixes for `mise` registry defaults. Agents SHALL specify a backend only when tool developers explicitly recommend a non-default backend or when the tool is absent from the registry, following `mise`'s current resolution order, agreeing with global config, and avoiding deprecated `ubi:` and legacy `pipx:` defaults where `pypi:` applies.

#### Scenario: Prefer mise registry defaults and current backends

- **WHEN** an agent adds a standard registry tool or a Python CLI tool to `mise.toml`
- **THEN** it omits redundant backend prefixes for registry defaults, uses `pypi:` rather than deprecated `ubi:` or legacy `[settings.pipx]` workarounds for Python packages, and matches the global config's backend when present.

### Requirement: Secrets and non-secret environment configuration

`skills/mise-usage/SKILL.md` SHALL instruct agents to use `[env]` or dotenv files for lightweight non-secret configuration and to default to `fnox` with keychain storage (`[secrets.fnox]`, task-level `secrets = [...]`, or `mise x --secrets`) for secrets while respecting an existing repository's secret provider. Agents SHALL never write secret values into committed plaintext config or command output.

#### Scenario: Separate non-secret settings from secrets

- **WHEN** a user asks to store both an application mode flag and an API token in a `mise`-managed project without an existing secret provider
- **THEN** the agent stores the non-secret flag in `[env]` or dotenv and configures `fnox` + keychain (`[secrets.fnox]`) rather than placing the API token in `[env]` or a committed `.env` file.

### Requirement: Task runner boundary and bundled scaffold preset

`skills/mise-usage/SKILL.md` SHALL prefer Go Task (`Taskfile.yml`, deferring to `taskfile-authoring` when available) for project workflows, permit lightweight `[tasks]` when appropriate, and use `~/.config/mise/tasks/` for inherited chores and `scaffold:*` presets. The skill SHALL bundle executable `skills/mise-usage/assets/scaffolds/python` and instruct agents to run `~/.config/mise/tasks/scaffold/python` or ask permission before installing it there.

#### Scenario: Scaffold a new Python project using the preset workflow

- **WHEN** a user asks to scaffold a Python project using `mise` presets
- **THEN** the agent checks for `~/.config/mise/tasks/scaffold/python`, requests permission before installing `skills/mise-usage/assets/scaffolds/python` into `~/.config/mise/tasks/scaffold/` if absent, and keeps multi-step project workflows in `Taskfile.yml` rather than generating a large `[tasks]` section in `mise.toml`.

### Requirement: Topic-routed offline documentation

`skills/mise-usage/references/` SHALL store 1:1 topic snapshots fetched from upstream `jdx/mise/main/docs/` (`backends.md`, `pypi.md`, `python-uv.md`, `secrets.md`, `fnox.md`, `configuration.md`, `ci.md`, `agents.md`, `presets.md`, `task-discovery.md`) instead of `llms.txt`. `skills/mise-usage/SKILL.md` SHALL include an explicit routing table mapping task types to their single relevant reference file so agents consult only the needed topic doc.

#### Scenario: Consult only the relevant reference file for a Python/uv question

- **WHEN** an agent handles a `mise` + Python/`uv` virtual-environment or tool question
- **THEN** `SKILL.md` routes it directly to `references/python-uv.md` and/or `references/pypi.md` without instructing it to read unrelated reference files such as `references/fnox.md` or `references/presets.md`.

### Requirement: Behavioral A/B and trigger evaluation coverage

`evals/mise-usage/` SHALL provide a 2-arm Promptfoo A/B suite (`promptfooconfig.yaml`) and matching `evals.json` covering global-config seeding with read-only protection, Python/`uv`/`pypi:`, `fnox` vs dotenv, task/scaffold boundaries, CI split with `mise exec`, and doc-routing selectivity. `evals/triggers.promptfoo.yaml` SHALL verify that `uv add` does not trigger `mise-usage`.

#### Scenario: Validate Promptfoo and skill checks offline

- **WHEN** the maintainer runs `task skill:check NAME=mise-usage` and `promptfoo validate` on `evals/mise-usage/promptfooconfig.yaml` and `evals/triggers.promptfoo.yaml`
- **THEN** all schema, link, fixture, and Promptfoo config validations pass with zero model calls.
