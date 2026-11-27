# mise-usage-skill Specification

## Purpose

Define the opinionated authoring, configuration, offline documentation, scaffold asset, and evaluation contract for the `mise-usage` Agent Skill.

## Requirements

### Requirement: Read-only global config alignment and version pinning

`skills/mise-usage/SKILL.md` SHALL treat `~/.config/mise/config.toml` as a read-only machine superset and project `mise.toml` as its portable subset. Agents SHALL seed project `mise.toml` from global config, match global versions and backends, prune unused tools, pin core runtimes and known breaking pins, commit `mise.lock` when CI gates on `"latest"` tools, and ask permission before editing `~/.config/mise/`.

#### Scenario: Seed a project mise.toml from global config without mutating global config

- **WHEN** an agent creates or updates a project `mise.toml` for a repository whose tools appear in `~/.config/mise/config.toml`
- **THEN** the agent writes only the project's needed tools into `mise.toml` matching global versions and backends, pins core runtimes and high-churn tools while using `"latest"` for stable utilities, and leaves `~/.config/mise/config.toml` unchanged.

#### Scenario: Project needs a tool missing from global config

- **WHEN** a project requires a tool or version not present in `~/.config/mise/config.toml`
- **THEN** the agent asks explicit permission before adding or modifying any entry in `~/.config/mise/config.toml` instead of editing global config silently.

#### Scenario: Prevent local-vs-CI drift on CI-gated `"latest"` tools and scope upgrades

- **WHEN** a project declares CI-gated tools (such as pre-1.0 evaluators/formatters `cue` or `biome`) as `"latest"` in `mise.toml`
- **THEN** the agent recommends keeping `"latest"` aligned with global config and committing `mise.lock` (`mise lock --platform ...`, falling back to minor-pinning only when opting out of `mise.lock`), and advises advancing `mise.lock` via an explicit local `update` task or dedicated scheduled GitHub Actions workflow (`MISE_SAFE=1 mise lock --bump`) rather than pre-commit hooks or push/PR CI jobs.

#### Scenario: Bootstrap mise.lock with sidecars and diagnose wheel-only pypi graph blockers

- **WHEN** a project adopts `mise.lock` with `[tool_config] locked = true` alongside `pypi:`/`pipx:` tools, or hits a `has no uv dependency graph` error on a transitive sdist-only dependency
- **THEN** the agent instructs generating `mise.lock` and `.mise/locks/` sidecars (`mise lock --platform ...`, inspected with `mise lock --sidecars`) before enabling `[tool_config] locked = true`, verifying offline with `mise lock --check` and plain local `mise install`, and warns not to commit a partial `mise.lock` with `jdx/mise-action@v5` (auto-`--locked`) when a `pypi:` tool lacks wheels—recommending either a git-tag URL (`pypi:git+...`) or opting out of `mise.lock` with minor pins.

### Requirement: Tool backend selection policy

`skills/mise-usage/SKILL.md` SHALL instruct agents to omit explicit backend prefixes for `mise` registry defaults. Agents SHALL specify a backend only when tool developers explicitly recommend a non-default backend or when the tool is absent from the registry, following `mise`'s current resolution order, agreeing with global config, and avoiding deprecated `ubi:` and legacy `pipx:` defaults where `pypi:` applies.

#### Scenario: Prefer mise registry defaults and current backends

- **WHEN** an agent adds a standard registry tool or a Python CLI tool to `mise.toml`
- **THEN** it omits redundant backend prefixes for registry defaults, uses `pypi:` rather than deprecated `ubi:` or legacy `[settings.pipx]` workarounds for Python packages, and matches the global config's backend when present.

### Requirement: Secrets and non-secret environment configuration

`skills/mise-usage/SKILL.md` SHALL instruct agents to use `[env]` or dotenv files for non-secret config and default to `fnox` + keychain (`[secrets.fnox]`, task `secrets = [...]`, `mise run --secrets`/`--secrets-all` before the task name, or `mise x --secrets` for non-`mise` commands) while respecting existing providers, rejecting nested `mise x --secrets -- mise run`, noting `mise x` redaction/file limits, and never writing secrets to plaintext config or output.

#### Scenario: Separate non-secret settings from secrets

- **WHEN** a user asks to store both an application mode flag and an API token in a `mise`-managed project without an existing secret provider
- **THEN** the agent stores the non-secret flag in `[env]` or dotenv and configures `fnox` + keychain (`[secrets.fnox]`) rather than placing the API token in `[env]` or a committed `.env` file.

#### Scenario: Grant secrets on demand to a dual-mode mise task without leaking or failing

- **WHEN** a user runs a dual-mode `mise` task (whose offline/local path must not prompt the keychain) against a backend requiring `fnox` secrets, or debugs why `mise x --secrets KEY -- mise run <task>` did not pass `KEY`
- **THEN** the agent explains that `mise` secret grants are non-transitive across nested `mise run` tasks/dependencies, recommends `mise run --secrets KEY <task>` or `mise run --secrets-all <task>` (flags before the task name) to preserve task output redaction, and notes `mise x --secrets` redaction/file-secret limits plus `fnox.toml` `env = "exec"` / `redact_exec = true`.

### Requirement: Task runner boundary and bundled scaffold preset

`skills/mise-usage/SKILL.md` SHALL prefer Go Task (`Taskfile.yml`, deferring to `taskfile-authoring` when available) for project workflows, permit lightweight `[tasks]` when appropriate, and use `~/.config/mise/tasks/` for inherited chores and `scaffold:*` presets. The skill SHALL bundle executable `skills/mise-usage/assets/scaffolds/python` and instruct agents to run `~/.config/mise/tasks/scaffold/python` or ask permission before installing it there.

#### Scenario: Scaffold a new Python project using the preset workflow

- **WHEN** a user asks to scaffold a Python project using `mise` presets
- **THEN** the agent checks for `~/.config/mise/tasks/scaffold/python`, requests permission before installing `skills/mise-usage/assets/scaffolds/python` into `~/.config/mise/tasks/scaffold/` if absent, and keeps multi-step project workflows in `Taskfile.yml` rather than generating a large `[tasks]` section in `mise.toml`.

### Requirement: Topic-routed offline documentation

`skills/mise-usage/references/` SHALL store 1:1 topic snapshots fetched from upstream `jdx/mise/main/docs/` (`backends.md`, `pypi.md`, `python-uv.md`, `secrets.md`, `fnox.md`, `configuration.md`, `mise-lock.md`, `deps.md`, `ci.md`, `agents.md`, `presets.md`, `task-discovery.md`) instead of `llms.txt`. `skills/mise-usage/SKILL.md` SHALL include an explicit routing table mapping task types to their single relevant reference file so agents consult only the needed topic doc.

#### Scenario: Consult only the relevant reference file for a Python/uv question

- **WHEN** an agent handles a `mise` + Python/`uv` virtual-environment or tool question
- **THEN** `SKILL.md` routes it directly to `references/python-uv.md` and/or `references/pypi.md` without instructing it to read unrelated reference files such as `references/fnox.md` or `references/presets.md`.

### Requirement: Behavioral A/B and trigger evaluation coverage

`evals/mise-usage/` SHALL provide a 2-arm Promptfoo A/B suite (`promptfooconfig.yaml`) and matching `evals.json` covering global-config seeding, Python/`uv`/`pypi:`, `fnox` secrets and task grants, task/scaffold boundaries, CI splits (`MISE_DISABLE_TOOLS`, `uv run --no-sync`), `mise.lock` drift/bootstrap/sdist nuances, and doc-routing selectivity. `evals/triggers.promptfoo.yaml` SHALL verify `uv add` does not trigger `mise-usage`.

#### Scenario: Validate Promptfoo and skill checks offline

- **WHEN** the maintainer runs `task skill:check NAME=mise-usage` and `promptfoo validate` on `evals/mise-usage/promptfooconfig.yaml` and `evals/triggers.promptfoo.yaml`
- **THEN** all schema, link, fixture, and Promptfoo config validations pass with zero model calls.
