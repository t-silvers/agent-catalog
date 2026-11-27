# Spec Delta

## ADDED Requirements

### Requirement: Taskfile JSON Schema validation

`skills/taskfile-authoring/SKILL.md` SHALL require offline Taskfile JSON Schema validation (`check-jsonschema -v --builtin-schema vendor.taskfile`) alongside `biome ci` when creating, adopting, or hardening Taskfiles, and `references/lint-enforcement.md` SHALL include it as a data-only check. On routine edits in repos without it, agents SHALL validate opportunistically if available and recommend adding it without forcing a mid-fix migration.

#### Scenario: Adopt or harden Task in a repository

- **WHEN** a user asks to add Go Task or harden Taskfile checks in a repository
- **THEN** the agent pairs `biome ci` with `check-jsonschema -v --builtin-schema vendor.taskfile` over `Taskfile.yml` and included Taskfiles in both the project check task and CI before Task runs.

#### Scenario: Routine edit in a repository without schema validation

- **WHEN** a user asks for a routine Taskfile edit in a repository that does not declare `check-jsonschema`
- **THEN** the agent validates the edited Taskfile opportunistically if `check-jsonschema` or `uvx` is available on the host and recommends adding schema validation without migrating the repository toolchain mid-fix.

#### Scenario: Independent CI lint enforcement

- **WHEN** a user asks for Taskfile checks enforced outside a proposed change's control
- **THEN** `references/lint-enforcement.md` instructs running `check-jsonschema -v --builtin-schema vendor.taskfile` alongside `biome ci` as a strictly data-only check from trusted control.

### Requirement: Command-item schema boundaries and silent-drop guardrails

`skills/taskfile-authoring/SKILL.md` SHALL warn that Go Task silently ignores unknown YAML keys without failing, enumerate the allowed keys for `cmd:`, `task:`, and `defer:` objects under `cmds:` (explicitly excluding `env`, `dir`, `dotenv`, and `cmd:`-level `vars`), and direct per-command environment or directory scoping to inline POSIX assignments (`VAR={{.VAL | shellQuote}} cmd`), task-level `env:`/`dir:`, or `internal: true` atomic subtasks.

#### Scenario: Scope an environment variable to a single command

- **WHEN** a user asks to set an environment variable for only one command in a multi-command task (or asks why `env:` under `- cmd:` has no effect)
- **THEN** the agent explains that `cmds:` objects reject `env:` (and Go Task silently ignores unknown keys), removes `env:` from the `cmd:` object, and uses an inline POSIX prefix (`VAR=... cmd`), task-level `env:`, or an `internal: true` subtask with its own `env:` block.

#### Scenario: Pass environment configuration into a called task

- **WHEN** a user invokes another task from `cmds:` via `- task:` and needs to configure an environment variable for that subtask
- **THEN** the agent passes `vars:` on the `- task:` call (never `env:` or `dir:` on the task call) and maps them into the subtask's task-level `env:` block.

## MODIFIED Requirements

### Requirement: Soft handoff to mise-usage for tool installation

When declaring `task`, `biome`, and `check-jsonschema`, `skills/taskfile-authoring/SKILL.md` SHALL instruct agents to follow the `mise-usage` skill if the repository uses `mise` and `mise-usage` is available, with a standalone fallback matching the repository's existing `[tools]` version policy or non-`mise` tool manager (or `pre-commit`'s `check-taskfile` hook).

#### Scenario: Declare task and biome in a mise-managed repository

- **WHEN** an agent adds `task` and `biome` to a repository that has `mise.toml`
- **THEN** it follows `mise-usage` when available (respecting global-config alignment) and falls back cleanly to the repository's existing `[tools]` convention when `mise-usage` is absent.

#### Scenario: Declare check-jsonschema in a mise-managed repository

- **WHEN** an agent adds `check-jsonschema` to a repository that has `mise.toml`
- **THEN** it follows `mise-usage` when available (respecting global-config alignment and explicit `pypi:check-jsonschema` backend because `check-jsonschema` is absent from mise's registry) and falls back cleanly to the repository's existing `[tools]` convention or `pre-commit`'s `check-taskfile` hook when `mise-usage` is absent.

### Requirement: Fresh behavioral A/B evaluation coverage

`evals/taskfile-authoring/` SHALL maintain a 2-arm Promptfoo A/B suite (`promptfooconfig.yaml`) and matching `evals.json` covering 7 trap cases: CLI `default` + `shellQuote`, `deps` vs `cmds`, atomic `dir:`/`status:`/`for:` + pipe safety, Biome + custom style + 31-field order, restraint + `Taskfile.local.yml` chores, `cmds:` schema / per-command `env:` + schema validation, and doc-routing selectivity.

#### Scenario: Validate fresh taskfile-authoring evals offline

- **WHEN** the maintainer runs `task skill:check NAME=taskfile-authoring` and `promptfoo validate` on `evals/taskfile-authoring/promptfooconfig.yaml`
- **THEN** all skill frontmatter, relative link, eval dataset, fixture, and Promptfoo configuration checks pass with zero model calls.
