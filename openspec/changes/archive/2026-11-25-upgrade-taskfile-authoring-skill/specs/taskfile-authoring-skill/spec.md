# taskfile-authoring-skill Specification

## Purpose

Define the opinionated authoring, Biome linting, intra-task style ordering, Go Task semantics, reusable local-task asset, offline documentation, and evaluation contract for the `taskfile-authoring` Agent Skill.

## ADDED Requirements

### Requirement: Biome linting by default

`skills/taskfile-authoring/SKILL.md` SHALL require Biome YAML linting and formatting (2-space indent, single quotes, `nursery.noDuplicateMapKeys: "error"`, explicit `files.includes` avoiding frontmatter-bearing Markdown and nested fixtures) when creating, adopting, or hardening a Taskfile, and SHALL proactively recommend Biome in unlinted Task repos. Routine edits in repos already using another YAML linter SHALL keep that linter passing unless asked to migrate.

#### Scenario: Adopt Task in a repository without a YAML linter

- **WHEN** a user asks to add Go Task to a repository that has no Taskfile linter
- **THEN** the agent configures `biome.json` for `Taskfile.yml` and included Taskfiles and wires `biome ci` into checks and CI before Task runs.

#### Scenario: Routine edit in a repository already using yamllint

- **WHEN** a user asks for a routine Taskfile edit in a repository that already runs `yamllint`
- **THEN** the agent keeps `yamllint` passing without migrating the repository to Biome unless asked.

### Requirement: GitHub Linguist recognition for Taskfiles

For Git-managed repositories using Go Task, `skills/taskfile-authoring/SKILL.md` SHALL instruct agents to configure `.gitattributes` with `linguist-detectable=true` scoped strictly to Taskfiles (`Taskfile.yml`, `Taskfile.*.yml`, and `taskfiles/**/*.yml` or the repository's existing included Taskfile directory) rather than blanket `*.yml`.

#### Scenario: Configure Linguist stats in a Git repository adopting Task

- **WHEN** an agent adds Go Task to a Git-managed repository
- **THEN** it adds or updates `.gitattributes` with `linguist-detectable=true` for `Taskfile.yml`, `Taskfile.*.yml`, and `taskfiles/**/*.yml` without marking unrelated `*.yml` files detectable.

### Requirement: Soft handoff to mise-usage for tool installation

When declaring `task` and `biome`, `skills/taskfile-authoring/SKILL.md` SHALL instruct agents to follow the `mise-usage` skill if the repository uses `mise` and `mise-usage` is available, with a standalone fallback matching the repository's existing `[tools]` version policy or non-`mise` tool manager.

#### Scenario: Declare task and biome in a mise-managed repository

- **WHEN** an agent adds `task` and `biome` to a repository that has `mise.toml`
- **THEN** it follows `mise-usage` when available (respecting global-config alignment) and falls back cleanly to the repository's existing `[tools]` convention when `mise-usage` is absent.

### Requirement: Unambiguous field ordering and custom YAML style rules

`skills/taskfile-authoring/SKILL.md` SHALL enforce the Task Style Guide plus three rules Biome does not check: canonical ordering over all 31 Go Task v3 task fields, never wrapping single-line non-piped commands solely for line length, and preferring literal block scalars (`|` or `|-`) over folded block scalars (`>-`) wherever interchangeable.

#### Scenario: Format and order a Taskfile task

- **WHEN** an agent authors or refactors a task with metadata, execution controls, variables, preconditions, freshness checks, and a long single-line non-piped command
- **THEN** the task fields follow the exact 31-field canonical order (`desc`, `summary`, `aliases`, `label`, `prefix`, `internal`, `silent`, `interactive`, `prompt`, `dir`, `platforms`, `watch`, `method`, `run`, `failfast`, `ignore_error`, `set`, `shopt`, `vars`, `env`, `dotenv`, `requires`, `preconditions`, `if`, `sources`, `generates`, `use_gitignore`, `status`, `deps`, `cmd`, `cmds`), the single-line command stays on one line, and multiline scripts use `|` or `|-` rather than `>-`.

### Requirement: Go Task semantics and atomic subtask guardrails

`skills/taskfile-authoring/SKILL.md` SHALL guard against core Go Task v3 semantics traps: constant task `vars:` blocking CLI overrides without `default`, parallel `deps:` vs sequential `cmds:`, separate subshells per command, `ref:` vs string expansion, `status:` vs `preconditions:`, `shellQuote` escaping, atomic `internal: true` subtasks, and avoiding unvalidated user paths in `dir:`.

#### Scenario: Author a task accepting an optional CLI override and ordered subtasks

- **WHEN** a user asks for a task accepting an overridable CLI variable and running build strictly before test
- **THEN** the agent uses `default` (instead of a hardcoded constant `vars:` entry that blocks CLI overrides), quotes interpolated values with `shellQuote`, and sequences build before test via `cmds:` (`- task: ...`) rather than `deps:`.

### Requirement: Optional gitignored local-chore Taskfile pattern and assets

`skills/taskfile-authoring/SKILL.md` SHALL document wiring an optional gitignored `Taskfile.local.yml` include (`optional: true`, `flatten: true`) for personal dev chores. The skill SHALL bundle reusable starter assets at `skills/taskfile-authoring/assets/Taskfile.local.yml` and executable `skills/taskfile-authoring/assets/watch-ci.sh`.

#### Scenario: Offer local dev chores without polluting committed project tasks

- **WHEN** a user asks to add personal release or CI-watch convenience tasks without committing them to every contributor's `Taskfile.yml`
- **THEN** the agent recommends the optional gitignored `Taskfile.local.yml` include pattern and starter assets rather than hardcoding personal chore tasks into the main `Taskfile.yml`.

### Requirement: Topic-routed upstream documentation with shell updater

`skills/taskfile-authoring/references/` SHALL replace static `schema.md` with 8 upstream `taskfile.dev` topic snapshots while preserving `references/lint-enforcement.md`. `skills/taskfile-authoring/scripts/update.sh` SHALL refresh those 8 files atomically and rewrite root-relative links to `https://taskfile.dev/...`, and `SKILL.md` SHALL route each question class to one reference file.

#### Scenario: Refresh taskfile-authoring offline documentation

- **WHEN** the maintainer runs `task update`
- **THEN** `skills/taskfile-authoring/scripts/update.sh` updates the 8 upstream snapshots (`agents.md`, `styleguide.md`, `variables.md`, `dependencies.md`, `loops.md`, `conditional-execution.md`, `up-to-date.md`, `includes.md`) atomically without modifying `references/lint-enforcement.md`, and `task skill:check NAME=taskfile-authoring` passes all link checks.

### Requirement: Fresh behavioral A/B evaluation coverage

`evals/taskfile-authoring/` SHALL replace its legacy evaluation cases with a 2-arm Promptfoo A/B suite (`promptfooconfig.yaml`) and matching `evals.json` covering 6 trap cases: CLI `default` + `shellQuote`, `deps` vs `cmds`, atomic `dir:`/`status:`/`for:` + pipe safety, Biome + custom style + 31-field order, restraint + `Taskfile.local.yml` chores, and doc-routing selectivity.

#### Scenario: Validate fresh taskfile-authoring evals offline

- **WHEN** the maintainer runs `task skill:check NAME=taskfile-authoring` and `promptfoo validate` on `evals/taskfile-authoring/promptfooconfig.yaml`
- **THEN** all skill frontmatter, relative link, eval dataset, fixture, and Promptfoo configuration checks pass with zero model calls.
