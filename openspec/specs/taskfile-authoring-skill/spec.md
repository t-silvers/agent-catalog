# taskfile-authoring-skill Specification

## Purpose

Define the opinionated authoring, Biome linting, intra-task style ordering, Go Task semantics, reusable local-task asset, offline documentation, and evaluation contract for the `taskfile-authoring` Agent Skill.

## Requirements

### Requirement: Biome linting by default

`skills/taskfile-authoring/SKILL.md` SHALL require Biome YAML linting/formatting (`2`-space indent, single quotes, `nursery.noDuplicateMapKeys: "error"`, explicit `files.includes` avoiding frontmatter Markdown and nested fixtures) when creating, adopting, or hardening Taskfiles, and recommend Biome in unlinted repos. Routine edits in `yamllint` repos SHALL keep `yamllint` passing without altering `.yamllint`; explicit refactors MAY scope `rules.line-length.ignore` strictly to Taskfiles.

#### Scenario: Adopt Task in a repository without a YAML linter

- **WHEN** a user asks to add Go Task to a repository that has no Taskfile linter
- **THEN** the agent configures `biome.json` (`2`-space indent, single quotes, `nursery.noDuplicateMapKeys: "error"`, explicit `files.includes`) for `Taskfile.yml` and included Taskfiles and wires `biome ci` into checks and CI before Task runs.

#### Scenario: Routine edit in a repository already using yamllint

- **WHEN** a user asks for a routine Taskfile edit in a repository that already runs `yamllint -s` with a `line-length` rule
- **THEN** the agent keeps `yamllint` passing without migrating to Biome or loosening `.yamllint` unless asked, preserving folds where required by the existing linter.

#### Scenario: Explicit refactor in a repository keeping yamllint

- **WHEN** a user asks for a deliberate Taskfile refactor or hardening pass in a repository that intends to stay on `yamllint -s`
- **THEN** the agent keeps all non-length rules strict and scopes `rules.line-length.ignore` strictly to `Taskfile.yml` / `Taskfile.*.yml` (or the included Taskfile directory) rather than wrapping single-line commands.

### Requirement: Taskfile JSON Schema validation

`skills/taskfile-authoring/SKILL.md` SHALL require offline `check-jsonschema -v --builtin-schema vendor.taskfile` alongside `biome ci` when creating, adopting, or hardening Taskfiles, and `references/lint-enforcement.md` SHALL include it as a data-only check. On routine edits without it, agents SHALL probe runnable execution (`check-jsonschema --version` or `uvx`) before recommending adoption.

#### Scenario: Adopt or harden Task in a repository

- **WHEN** a user asks to add Go Task or harden Taskfile checks in a repository
- **THEN** the agent pairs `biome ci` with `check-jsonschema -v --builtin-schema vendor.taskfile` over `Taskfile.yml` and included Taskfiles in both the project check task and CI before Task runs.

#### Scenario: Routine edit in a repository without schema validation

- **WHEN** a user asks for a routine Taskfile edit in a repository that does not declare `check-jsonschema` (including hosts with an unconfigured `mise` shim)
- **THEN** the agent verifies whether `check-jsonschema --version` succeeds before running it (falling back to `uvx check-jsonschema` when available) and recommends adding schema validation without migrating the repository toolchain mid-fix.

#### Scenario: Independent CI lint enforcement

- **WHEN** a user asks for Taskfile checks enforced outside a proposed change's control
- **THEN** `references/lint-enforcement.md` instructs running `check-jsonschema -v --builtin-schema vendor.taskfile` alongside `biome ci` as a strictly data-only check from trusted control.

### Requirement: GitHub Linguist recognition for Taskfiles

For Git-managed repositories using Go Task, `skills/taskfile-authoring/SKILL.md` SHALL instruct agents to configure `.gitattributes` with `linguist-detectable=true` scoped strictly to Taskfiles (`Taskfile.yml`, `Taskfile.*.yml`, and `taskfiles/**/*.yml` or the repository's existing included Taskfile directory) rather than blanket `*.yml`.

#### Scenario: Configure Linguist stats in a Git repository adopting Task

- **WHEN** an agent adds Go Task to a Git-managed repository
- **THEN** it adds or updates `.gitattributes` with `linguist-detectable=true` for `Taskfile.yml`, `Taskfile.*.yml`, and `taskfiles/**/*.yml` without marking unrelated `*.yml` files detectable.

### Requirement: Soft handoff to mise-usage for tool installation

When declaring `task`, `biome`, and `check-jsonschema`, `skills/taskfile-authoring/SKILL.md` SHALL instruct agents to follow the `mise-usage` skill if the repository uses `mise` and `mise-usage` is available, with a standalone fallback matching the repository's existing `[tools]` version policy or non-`mise` tool manager (or `pre-commit`'s `check-taskfile` hook).

#### Scenario: Declare task and biome in a mise-managed repository

- **WHEN** an agent adds `task` and `biome` to a repository that has `mise.toml`
- **THEN** it follows `mise-usage` when available (respecting global-config alignment) and falls back cleanly to the repository's existing `[tools]` convention when `mise-usage` is absent.

#### Scenario: Declare check-jsonschema in a mise-managed repository

- **WHEN** an agent adds `check-jsonschema` to a repository that has `mise.toml`
- **THEN** it follows `mise-usage` when available (respecting global-config alignment and explicit `pypi:check-jsonschema` backend because `check-jsonschema` is absent from mise's registry) and falls back cleanly to the repository's existing `[tools]` convention or `pre-commit`'s `check-taskfile` hook when `mise-usage` is absent.

### Requirement: Unambiguous field ordering and custom YAML style rules

`skills/taskfile-authoring/SKILL.md` SHALL enforce the Task Style Guide plus Biome-uncovered conventions: canonical ordering over root and all 31 task fields, leaving valid plain YAML scalars unquoted (single quotes only when YAML syntax requires them), never wrapping single-line non-piped commands solely for line length, preferring `|` over `>-`, and scoping `interactive: true` strictly to commands needing direct TTY stdin/stdout.

#### Scenario: Format and order a Taskfile task

- **WHEN** an agent authors or refactors a task with metadata, execution controls, `dir: web`, a template value `dir: '{{.MY_DIR}}'`, variables, preconditions, freshness checks, and a long single-line non-piped command
- **THEN** task fields follow the exact 31-field canonical order (`desc`, `summary`, `aliases`, `label`, `prefix`, `internal`, `silent`, `interactive`, `prompt`, `dir`, `platforms`, `watch`, `method`, `run`, `failfast`, `ignore_error`, `set`, `shopt`, `vars`, `env`, `dotenv`, `requires`, `preconditions`, `if`, `sources`, `generates`, `use_gitignore`, `status`, `deps`, `cmd`, `cmds`), plain scalars (`dir: web`) remain unquoted while YAML-special values (`'{{.MY_DIR}}'`, `'3'`, `''`) use single quotes, single-line commands stay unwrapped, multiline scripts use `|` or `|-`, and `interactive: true` is set only when the task's own command needs direct TTY stdin/stdout (not for `prompt:` or non-interactive wrapper tasks).

### Requirement: Go Task semantics and atomic subtask guardrails

`skills/taskfile-authoring/SKILL.md` SHALL teach idiomatic, non-defensive Go Task authoring and core v3 semantics: Task's DAG (`deps:` vs. sequential `cmds:`, separate subshells, `ref:`, `preconditions:`, `status:`, `sources:`/`generates:`, `includes:`, `internal: true` subtasks), relative paths and `./scripts/script.sh`, minimal `vars:`, selective `shellQuote`, task-level `env:`, `{{.ENV_VAR}}`, and fixed `dir:` auto-creation vs. user paths.

#### Scenario: Author an idiomatic multi-task Taskfile without defensive shell bloat

- **WHEN** a user asks to author or refactor developer/convenience tasks using local scripts, task environment variables (`SMOKE=1`), a fixed output directory, a small static download, and a growing namespace of tasks
- **THEN** the agent uses relative paths and direct executable `./scripts/...` invocations, sets task-level `env:` (noting ambient env precedence), reads environment variables directly via `{{.HOME}}`/`{{.ENV_VAR}}`, relies on `dir:` auto-creation, `internal: true` atomic subtasks, and `status:`/`sources:`/`deps:` instead of defensive `mkdir -p`/`mktemp`+`trap` shell boilerplate, avoids over-defining `vars:` or quoting static literals with `shellQuote`, and suggests splitting large shared namespaces into included Taskfiles.

#### Scenario: Author a task accepting an optional CLI override and ordered subtasks

- **WHEN** a user asks for a task accepting an overridable CLI variable and running build strictly before test
- **THEN** the agent uses `default` (or root-level `vars:` when shared) instead of a constant task-level `vars:` entry that blocks CLI overrides, passes lists/maps/booleans via `ref:`, accounts for separate subshells per `cmds:` entry, quotes user-supplied/metacharacter-bearing values with `shellQuote`, and sequences build before test via `cmds:` (`- task: ...`) while reserving `deps:` for parallel prerequisites.

### Requirement: Task-level env non-propagation and included Taskfile dotenv rules

`skills/taskfile-authoring/SKILL.md` SHALL warn that task-level `env:`, `dotenv:`, and `dir:` apply only to that task's direct shell commands (never propagating into `- task:` or `deps:` subtasks) and that top-level `dotenv:` is forbidden in included Taskfiles, while task-level `dotenv:` inside an included Taskfile is permitted and resolves relative paths against the task's effective `dir:`.

#### Scenario: Pass environment values from a wrapper task into a subtask

- **WHEN** a wrapper task invokes subtasks via `- task:` in `cmds:` or `deps:` and needs those subtasks to receive environment variables
- **THEN** the agent explains that task-level `env:` (and `dotenv:`/`dir:`) does not propagate to subtasks (even though it is schema-valid YAML), and instead declares shared values in root `env:`/`dotenv:` or passes `vars:` on `- task:` mapped into the subtask's own `env:` block.

#### Scenario: Use `dotenv:` with included Taskfiles

- **WHEN** a user needs `.env` files loaded for tasks defined in an included Taskfile
- **THEN** the agent explains that top-level `dotenv:` is forbidden in included Taskfiles (failing at load time even with `flatten: true` or `dir:`) and either moves file-level `dotenv:` to the root `Taskfile.yml` or uses task-level `dotenv:` inside the included file (resolving relative paths against the task's effective `dir:`).

### Requirement: Command-item schema boundaries and silent-drop guardrails

`skills/taskfile-authoring/SKILL.md` SHALL warn that Go Task silently ignores unknown YAML keys without failing, enumerate the allowed keys for `cmd:`, `task:`, and `defer:` objects under `cmds:` (explicitly excluding `env`, `dir`, `dotenv`, and `cmd:`-level `vars`), and direct per-command environment or directory scoping to inline POSIX assignments (`VAR={{.VAL | shellQuote}} cmd`), task-level `env:`/`dir:` for that task's own shell commands, or `internal: true` atomic subtasks.

#### Scenario: Scope an environment variable to a single command

- **WHEN** a user asks to set an environment variable for only one command in a multi-command task (or asks why `env:` under `- cmd:` has no effect)
- **THEN** the agent explains that `cmds:` objects reject `env:` (and Go Task silently ignores unknown keys), removes `env:` from the `cmd:` object, and uses an inline POSIX prefix (`VAR=... cmd`), task-level `env:`, or an `internal: true` subtask with its own `env:` block.

#### Scenario: Pass environment configuration into a called task

- **WHEN** a user invokes another task from `cmds:` via `- task:` and needs to configure an environment variable for that subtask
- **THEN** the agent passes `vars:` on the `- task:` call (never `env:` or `dir:` on the task call) and maps them into the subtask's task-level `env:` block.

### Requirement: Optional gitignored local-chore Taskfile pattern and assets

`skills/taskfile-authoring/SKILL.md` SHALL document wiring an optional gitignored `Taskfile.local.yml` include (`optional: true`, `flatten: true`) for personal dev chores. The skill SHALL bundle idiomatic starter assets at `skills/taskfile-authoring/assets/Taskfile.local.yml` (relative `./.github/scripts/watch-ci.sh`, minimal vars/quotes, `interactive: true` only on `ci:watch`, `--force`-safe release guards, `CLI_ARGS: ''` isolation) and executable `skills/taskfile-authoring/assets/watch-ci.sh`.

#### Scenario: Offer local dev chores without polluting committed project tasks

- **WHEN** a user asks to add personal release or CI-watch convenience tasks without committing them to every contributor's `Taskfile.yml`
- **THEN** the agent recommends the optional gitignored `Taskfile.local.yml` include pattern and starter assets rather than hardcoding personal chore tasks into the main `Taskfile.yml`.

#### Scenario: Starter Taskfile.local.yml exemplifies idiomatic Task authoring and safety

- **WHEN** a maintainer inspects or validates `skills/taskfile-authoring/assets/Taskfile.local.yml`
- **THEN** it uses relative script invocation without redundant vars or quotes, avoids shadowing ambient `CI_WORKFLOW`, marks only `ci:watch` as `interactive: true`, enforces release clean-tree, non-empty `TAG`, and duplicate-tag checks in `cmds:` rather than `--force`-bypassed `preconditions:`, isolates `CLI_ARGS: ''` on `task: check` and `task: ci:watch`, and passes `biome ci` and `check-jsonschema`.

### Requirement: Topic-routed upstream documentation with shell updater

`skills/taskfile-authoring/references/` SHALL hold 12 upstream `taskfile.dev` topic snapshots while preserving hand-authored `references/lint-enforcement.md`. `skills/taskfile-authoring/scripts/update.sh` SHALL refresh all 12 snapshots atomically and rewrite root-relative links to `https://taskfile.dev/...`, and `SKILL.md` SHALL route each question class to one reference file without duplicating reference prose.

#### Scenario: Refresh taskfile-authoring offline documentation

- **WHEN** the maintainer runs `task update`
- **THEN** `skills/taskfile-authoring/scripts/update.sh` updates all 12 upstream snapshots (`agents.md`, `styleguide.md`, `variables.md`, `environment.md`, `arguments.md`, `required-variables.md`, `dependencies.md`, `loops.md`, `conditional-execution.md`, `errors-and-cleanup.md`, `up-to-date.md`, `includes.md`) atomically without modifying `references/lint-enforcement.md`, and `task skill:check NAME=taskfile-authoring` passes all link checks.

### Requirement: Fresh behavioral A/B evaluation coverage

`evals/taskfile-authoring/` SHALL maintain a 2-arm Promptfoo A/B suite (`promptfooconfig.yaml`, leak-free with plain-text-safe rubrics) and matching `evals.json` covering the existing 8 Go Task traps (without invalid `cd --`), 3 new idiomatic/runtime traps, and 12-file doc-routing selectivity, paired with offline `evals/worktree_ab/` fixtures running real `task`, `biome ci`, and `check-jsonschema` against sibling `:ro` oracles.

#### Scenario: Validate fresh taskfile-authoring evals offline

- **WHEN** the maintainer runs `task skill:check NAME=taskfile-authoring`, `task eval:worktree:check`, and `promptfoo validate` on `evals/taskfile-authoring/promptfooconfig.yaml`
- **THEN** all skill frontmatter, relative link, eval dataset, Promptfoo configuration, and offline worktree A/B oracle/reference checks pass with zero model calls and zero references to `cd --` in `mvdan/sh` tasks.

### Requirement: mvdan/sh, --force, requires.vars, and set/sh-var precision

`skills/taskfile-authoring/SKILL.md` SHALL document four fragile Go Task v3 invariants concisely: `mvdan/sh` `cd` rejects flags (`--`) and `trap` supports `EXIT` only; `--force` targets `status:`/`sources:` yet also skips `preconditions:`; `requires.vars` accepts ambient env vars and `""`; and root `set:` is rarely needed (`errexit` is default; keep `vars: sh:` pure given `--dry` execution and run-wide caching).

#### Scenario: Enter a user-supplied directory without dir: auto-creation or broken cd --

- **WHEN** a user asks for a task that fails instead of creating a missing caller-supplied `TARGET_DIR`
- **THEN** the agent avoids `dir: '{{.TARGET_DIR}}'` and avoids `cd --` in `mvdan/sh`, using explicit existence checks with subcommand path flags (`git -C`), plain/normalized `cd`, or POSIX `sh -c 'cd -- "$1" && ...' _ {{.TARGET_DIR | shellQuote}}`.

#### Scenario: Apply --force, requires.vars, and set: accurately without boilerplate

- **WHEN** a user authors tasks with `preconditions:`, `requires.vars`, pipelines, or `vars: sh:`
- **THEN** the agent omits boilerplate root `set: [errexit, nounset, pipefail]` (adding `set: [pipefail]` only on specific piped commands), uses `enum:` or non-empty checks when `""` or ambient env values must not satisfy `requires.vars`, keeps `preconditions:` for normal prerequisites while avoiding `--force` on non-idempotent tasks (putting only irreversible guards in `cmds:`), and keeps `vars: sh:` read-only.

### Requirement: Static loop non-templating and CLI_ARGS forwarding semantics

`skills/taskfile-authoring/SKILL.md` SHALL warn that static `for: [...]` and literal `matrix: { KEY: [...] }` lists do not evaluate Go templates, and that `{{.CLI_ARGS}}` is pre-quoted per token (never wrap in `shellQuote`) and forwards automatically into `- task:` subtasks unless cleared with `vars: { CLI_ARGS: '' }`.

#### Scenario: Loop over templated paths and forward CLI_ARGS safely

- **WHEN** a task loops over paths built from `{{.HOME}}` or forwards `-- ...` arguments while calling internal subtasks
- **THEN** the agent iterates relative items with templates inside `cmd:`/`if:` (or `vars:` + `for: { var: ... }` / `matrix: { KEY: { ref: .VAR } }`), passes `{{.CLI_ARGS}}` unquoted (using `{{.CLI_ARGS_LIST}}` for positional indexing), and clears `vars: { CLI_ARGS: '' }` on subtasks that should not inherit caller flags.

### Requirement: Concise skill-craft quality bar and progressive disclosure

`skills/taskfile-authoring/SKILL.md` SHALL adhere to `my-skill-creator` authoring discipline: keep body length concise (`<= 160` lines) via progressive disclosure into the 12 routed `references/*.md` files, provide clear defaults with a compact idiomatic example rather than option menus or exhaustive checklists, and pass an explicit anti-defensiveness craft audit before completion.

#### Scenario: Audit rewritten SKILL.md against my-skill-creator craft standards

- **WHEN** `skills/taskfile-authoring/SKILL.md` is revised under this change
- **THEN** the file stays concise (`<= 160` lines), includes a compact idiomatic Taskfile example demonstrating DAG features, relative paths, task-level `env:`, direct `{{.ENV_VAR}}`, and plain YAML scalars, duplicates none of the 12 routed reference guides, and passes independent `critic` review specifically checking `my-skill-creator` craft quality and anti-defensiveness.
