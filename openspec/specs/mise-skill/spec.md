# mise-skill Specification

## Purpose

Define the authoring, configuration, secret-handling, Python/Go runtime alignment, scaffold asset, and topic-routed offline documentation contract for the `mise` Agent Skill.

## Requirements

### Requirement: Read-only global config alignment and locking posture

`.apm/skills/mise/SKILL.md` SHALL treat `~/.config/mise/config.toml` as a read-only superset and project `mise.toml` as its portable subset, requiring explicit user permission before editing anything under `~/.config/mise/`. It SHALL default to unlocked `mise.toml` (documenting opt-in `mise.lock`, `.mise/locks/` sidecar generation, and sdist-only `pypi:` caveats when a project opts into locking).

#### Scenario: Seed a project mise.toml without mutating global config

- **WHEN** an agent creates or updates a project `mise.toml`
- **THEN** it aligns versions and backends with `~/.config/mise/config.toml` where present, matches the repository's pinning and locking posture, leaves `~/.config/mise/` untouched without explicit permission, and handles opt-in `mise.lock` sidecars accurately when locking is requested.

### Requirement: Backend selection and Python/Go runtime integration

`.apm/skills/mise/SKILL.md` SHALL omit explicit backend prefixes for `mise` registry defaults, prefer `pypi:` over deprecated `ubi:` or legacy `pipx:` defaults, configure Python+`uv` projects with `python.uv_venv_auto = "source"` (or `"create|source"`), `PYTHONDONTWRITEBYTECODE = "1"`, and `UV_PYTHON_PREFERENCE = "only-system"`, and set `GOTOOLCHAIN = "local"` in Go projects.

#### Scenario: Configure a Python and uv project cleanly in mise.toml

- **WHEN** an agent configures `python`, `uv`, and a non-registry Python CLI tool in `mise.toml`
- **THEN** it omits redundant prefixes for registry tools, uses `pypi:` for the non-registry Python CLI, and wires `uv_venv_auto`, `PYTHONDONTWRITEBYTECODE`, and `UV_PYTHON_PREFERENCE` so `uv` uses `mise`'s Python cleanly.

### Requirement: Shared variables, non-secret env, and secret-provider boundaries

`.apm/skills/mise/SKILL.md` SHALL place shared path anchors in `[vars]` (rather than file-scoped `[env]`), keep non-secret settings in `[env]` or dotenv files, never write secrets into plaintext config or output, respect any existing secret provider (defaulting to `fnox` + keychain when none is configured), and document non-transitive `mise run --secrets` grants vs. `mise x --secrets` redaction limits.

#### Scenario: Separate non-secret settings from secrets and grant secrets safely

- **WHEN** a user configures environment settings alongside secret-backed tasks in a `mise` project
- **THEN** non-secret values live in `[vars]`/`[env]` or dotenv, secrets use the configured provider without plaintext leakage, and dual-mode tasks receive on-demand grants via `mise run --secrets` (flags before task name) rather than nested `mise x --secrets -- mise run`.

### Requirement: Task-runner boundary and bundled Python scaffold preset

`.apm/skills/mise/SKILL.md` SHALL prefer Go Task (`Taskfile.yml`, handing off to `taskfile` when available) for multi-step project workflows while permitting lightweight `[tasks]`, and SHALL bundle executable `assets/scaffolds/python` while asking permission before installing it into `~/.config/mise/tasks/scaffold/`.

#### Scenario: Scaffold a Python project using the bundled preset

- **WHEN** a user asks to scaffold a new Python project with `mise` presets
- **THEN** the agent runs `~/.config/mise/tasks/scaffold/python` if present or asks explicit permission before installing `assets/scaffolds/python` there, keeping multi-step project workflows in `Taskfile.yml`.

### Requirement: Topic-routed offline documentation

`.apm/skills/mise/references/` SHALL store 1:1 topic snapshots fetched from upstream `jdx/mise` docs via executable `scripts/update.sh`, and `SKILL.md` SHALL provide a task-to-doc routing table so agents read only the single reference relevant to their task.

#### Scenario: Consult only the relevant reference file

- **WHEN** an agent answers a `mise` Python/`uv` or backend question
- **THEN** `SKILL.md` routes it directly to the matching reference file without loading unrelated topics.
