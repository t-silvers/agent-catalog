# taskfile-skill Specification

## Purpose

Define the opinionated authoring, Biome linting, intra-task style ordering, Go Task semantics, reusable local-task asset, and offline documentation contract for the `taskfile` Agent Skill.

## Requirements

### Requirement: Opt-in Biome YAML linting

`.apm/skills/taskfile/SKILL.md` SHALL state that standard Python repos omit Biome by default, and SHALL require scoped Biome YAML linting (`2`-space indent, single quotes, `nursery.noDuplicateMapKeys: "error"`, explicit `files.includes`) only in repos opting into Biome. Routine edits in `yamllint` repos SHALL keep `yamllint` passing without altering `.yamllint`; deliberate refactors MAY scope `rules.line-length.ignore` strictly to Taskfiles.

#### Scenario: Adopt Task in a standard Python repository

- **WHEN** a user asks to add Go Task to a standard Python repository that has not opted into Biome
- **THEN** the agent validates `Taskfile.yml` with `check-jsonschema -v --builtin-schema vendor.taskfile` without adding `biome` or `biome.json`.

#### Scenario: Adopt Task in a Biome-enabled repository

- **WHEN** a user asks to add Go Task to a JS/TS, config-heavy, or Biome-enabled repository
- **THEN** the agent configures `biome.json` (`2`-space indent, single quotes, `nursery.noDuplicateMapKeys: "error"`, explicit `files.includes`) for `Taskfile.yml` and included Taskfiles and wires `biome ci` into checks and CI before Task runs.

#### Scenario: Routine edit in a repository already using yamllint

- **WHEN** a user asks for a routine Taskfile edit in a repository that already runs `yamllint -s` with a `line-length` rule
- **THEN** the agent keeps `yamllint` passing without migrating to Biome or loosening `.yamllint` unless asked, preserving folds where required by the existing linter.

#### Scenario: Explicit refactor in a repository keeping yamllint

- **WHEN** a user asks for a deliberate Taskfile refactor or hardening pass in a repository that intends to stay on `yamllint -s`
- **THEN** the agent keeps all non-length rules strict and scopes `rules.line-length.ignore` strictly to `Taskfile.yml` / `Taskfile.*.yml` (or the included Taskfile directory) rather than wrapping single-line commands.

### Requirement: Taskfile JSON Schema validation

`.apm/skills/taskfile/SKILL.md` SHALL require offline `check-jsonschema -v --builtin-schema vendor.taskfile` (paired with `biome ci` when the repository opts into Biome) when creating, adopting, or hardening Taskfiles, and `references/lint-enforcement.md` SHALL include it as a data-only check. On routine edits without it, agents SHALL probe runnable execution (`check-jsonschema --version` or `uvx`) before recommending adoption.

#### Scenario: Adopt or harden Task in a repository

- **WHEN** a user asks to add Go Task or harden Taskfile checks in a repository
- **THEN** the agent wires `check-jsonschema -v --builtin-schema vendor.taskfile` (paired with `biome ci` when Biome is opted in) over `Taskfile.yml` and included Taskfiles in both the project check task and CI before Task runs.

#### Scenario: Routine edit in a repository without schema validation

- **WHEN** a user asks for a routine Taskfile edit in a repository that does not declare `check-jsonschema` (including hosts with an unconfigured `mise` shim)
- **THEN** the agent verifies whether `check-jsonschema --version` succeeds before running it (falling back to `uvx check-jsonschema` when available) and recommends adding schema validation without migrating the repository toolchain mid-fix.

#### Scenario: Independent CI lint enforcement

- **WHEN** a user asks for Taskfile checks enforced outside a proposed change's control
- **THEN** `references/lint-enforcement.md` instructs running `check-jsonschema -v --builtin-schema vendor.taskfile` alongside `biome ci` as a strictly data-only check from trusted control.

### Requirement: GitHub Linguist recognition for Taskfiles

For Git-managed repositories using Go Task, `.apm/skills/taskfile/SKILL.md` SHALL instruct agents to configure `.gitattributes` with `linguist-detectable=true` scoped strictly to Taskfiles (`Taskfile.yml`, `Taskfile.*.yml`, and `taskfiles/**/*.yml` or the repository's existing included Taskfile directory) rather than blanket `*.yml`.

#### Scenario: Configure Linguist stats in a Git repository adopting Task

- **WHEN** an agent adds Go Task to a Git-managed repository
- **THEN** it adds or updates `.gitattributes` with `linguist-detectable=true` for `Taskfile.yml`, `Taskfile.*.yml`, and `taskfiles/**/*.yml` without marking unrelated `*.yml` files detectable.

### Requirement: Soft handoff to mise for tool installation

When declaring `task`, `check-jsonschema`, and (when opted in) `biome`, `.apm/skills/taskfile/SKILL.md` SHALL instruct agents to follow the `mise` skill if the repository uses `mise` and `mise` is available, with a standalone fallback matching the repository's existing `[tools]` version policy or non-`mise` tool manager (or `pre-commit`'s `check-taskfile` hook).

#### Scenario: Declare task and biome in a mise-managed repository

- **WHEN** an agent adds `task` and `biome` to a repository that has `mise.toml`
- **THEN** it follows `mise` when available (respecting global-config alignment) and falls back cleanly to the repository's existing `[tools]` convention when `mise` is absent.

#### Scenario: Declare check-jsonschema in a mise-managed repository

- **WHEN** an agent adds `check-jsonschema` to a repository that has `mise.toml`
- **THEN** it follows `mise` when available (respecting global-config alignment and explicit `pypi:check-jsonschema` backend because `check-jsonschema` is absent from mise's registry) and falls back cleanly to the repository's existing `[tools]` convention or `pre-commit`'s `check-taskfile` hook when `mise` is absent.

### Requirement: Unambiguous field ordering and custom YAML style rules

`.apm/skills/taskfile/SKILL.md` SHALL enforce the Task Style Guide plus Biome-uncovered conventions: canonical root and 31-field task ordering, unquoted plain YAML scalars (single quotes only when YAML syntax requires them), `summary: |` with wrapped lines, unwrapped single-line non-piped commands, `|` over `>-`, and `interactive: true` scoped strictly to commands needing direct TTY stdin/stdout.

#### Scenario: Format and order a Taskfile task

- **WHEN** an agent authors or refactors a task with metadata, execution controls, `dir: web`, a template value `dir: '{{.MY_DIR}}'`, variables, preconditions, freshness checks, and a long single-line non-piped command
- **THEN** task fields follow the exact 31-field canonical order (`desc`, `summary`, `aliases`, `label`, `prefix`, `internal`, `silent`, `interactive`, `prompt`, `dir`, `platforms`, `watch`, `method`, `run`, `failfast`, `ignore_error`, `set`, `shopt`, `vars`, `env`, `dotenv`, `requires`, `preconditions`, `if`, `sources`, `generates`, `use_gitignore`, `status`, `deps`, `cmd`, `cmds`), plain scalars (`dir: web`) remain unquoted while YAML-special values (`'{{.MY_DIR}}'`, `'3'`, `''`) use single quotes, single-line commands stay unwrapped, multiline blocks use `|` or `|-`, and `interactive: true` is set only when the task's own command needs direct TTY stdin/stdout (not for `prompt:` or non-interactive wrapper tasks).

#### Scenario: Format task `summary:` fields

- **WHEN** an agent writes or revises a task that includes a `summary:` field
- **THEN** it always uses literal block scalar syntax (`summary: |`) and wraps prose lines to readable width (~80–100 characters, with blank lines between paragraphs or examples) rather than emitting a long unwrapped single-line string.

### Requirement: Go Task semantics and atomic subtask guardrails

`.apm/skills/taskfile/SKILL.md` SHALL teach idiomatic, non-defensive Go Task authoring and core v3 semantics: Task's DAG (`deps:` vs. sequential `cmds:`, separate subshells, `ref:`, `preconditions:`, `status:`, `sources:`/`generates:`, `includes:`, `internal: true` subtasks), relative paths and `./scripts/script.sh`, minimal `vars:`, selective `shellQuote`, task-level `env:`, `{{.ENV_VAR}}`, and fixed `dir:` auto-creation vs. user paths.

#### Scenario: Author an idiomatic multi-task Taskfile without defensive shell bloat

- **WHEN** a user asks to author or refactor developer/convenience tasks using local scripts, task environment variables (`SMOKE=1`), a fixed output directory, a small static download, and a growing namespace of tasks
- **THEN** the agent uses relative paths and direct executable `./scripts/...` invocations, sets task-level `env:` (noting ambient env precedence), reads environment variables directly via `{{.HOME}}`/`{{.ENV_VAR}}`, relies on `dir:` auto-creation, `internal: true` atomic subtasks, and `status:`/`sources:`/`deps:` instead of defensive `mkdir -p`/`mktemp`+`trap` shell boilerplate, avoids over-defining `vars:` or quoting static literals with `shellQuote`, and suggests splitting large shared namespaces into included Taskfiles.

#### Scenario: Author a task accepting an optional CLI override and ordered subtasks

- **WHEN** a user asks for a task accepting an overridable CLI variable and running build strictly before test
- **THEN** the agent uses `default` (or root-level `vars:` when shared) instead of a constant task-level `vars:` entry that blocks CLI overrides, passes lists/maps/booleans via `ref:`, accounts for separate subshells per `cmds:` entry, quotes user-supplied/metacharacter-bearing values with `shellQuote`, and sequences build before test via `cmds:` (`- task: ...`) while reserving `deps:` for parallel prerequisites.

### Requirement: Task-level env non-propagation and included Taskfile dotenv rules

`.apm/skills/taskfile/SKILL.md` SHALL warn that task-level `env:`, `dotenv:`, and `dir:` apply only to that task's direct shell commands (never propagating into `- task:` or `deps:` subtasks) and that top-level `dotenv:` is forbidden in included Taskfiles, while task-level `dotenv:` inside an included Taskfile is permitted and resolves relative paths against the task's effective `dir:`.

#### Scenario: Pass environment values from a wrapper task into a subtask

- **WHEN** a wrapper task invokes subtasks via `- task:` in `cmds:` or `deps:` and needs those subtasks to receive environment variables
- **THEN** the agent explains that task-level `env:` (and `dotenv:`/`dir:`) does not propagate to subtasks (even though it is schema-valid YAML), and instead declares shared values in root `env:`/`dotenv:` or passes `vars:` on `- task:` mapped into the subtask's own `env:` block.

#### Scenario: Use `dotenv:` with included Taskfiles

- **WHEN** a user needs `.env` files loaded for tasks defined in an included Taskfile
- **THEN** the agent explains that top-level `dotenv:` is forbidden in included Taskfiles (failing at load time even with `flatten: true` or `dir:`) and either moves file-level `dotenv:` to the root `Taskfile.yml` or uses task-level `dotenv:` inside the included file (resolving relative paths against the task's effective `dir:`).

### Requirement: Command-item schema boundaries and silent-drop guardrails

`.apm/skills/taskfile/SKILL.md` SHALL warn that Go Task silently ignores unknown YAML keys without failing, enumerate the allowed keys for `cmd:`, `task:`, and `defer:` objects under `cmds:` (explicitly excluding `env`, `dir`, `dotenv`, and `cmd:`-level `vars`), and direct per-command environment or directory scoping to inline POSIX assignments (`VAR={{.VAL | shellQuote}} cmd`), task-level `env:`/`dir:` for that task's own shell commands, or `internal: true` atomic subtasks.

#### Scenario: Scope an environment variable to a single command

- **WHEN** a user asks to set an environment variable for only one command in a multi-command task (or asks why `env:` under `- cmd:` has no effect)
- **THEN** the agent explains that `cmds:` objects reject `env:` (and Go Task silently ignores unknown keys), removes `env:` from the `cmd:` object, and uses an inline POSIX prefix (`VAR=... cmd`), task-level `env:`, or an `internal: true` subtask with its own `env:` block.

#### Scenario: Pass environment configuration into a called task

- **WHEN** a user invokes another task from `cmds:` via `- task:` and needs to configure an environment variable for that subtask
- **THEN** the agent passes `vars:` on the `- task:` call (never `env:` or `dir:` on the task call) and maps them into the subtask's task-level `env:` block.

### Requirement: Optional gitignored local-chore Taskfile pattern and assets

`.apm/skills/taskfile/SKILL.md` SHALL document wiring an optional gitignored `Taskfile.local.yml` include (`optional: true`, `flatten: true`) for personal dev chores. The skill SHALL bundle idiomatic starter assets at `.apm/skills/taskfile/assets/Taskfile.local.yml` and executable `.apm/skills/taskfile/assets/watch-ci.sh`.

#### Scenario: Offer local dev chores without polluting committed project tasks

- **WHEN** a user asks to add personal release or CI-watch convenience tasks without committing them to every contributor's `Taskfile.yml`
- **THEN** the agent recommends the optional gitignored `Taskfile.local.yml` include pattern and starter assets rather than hardcoding personal chore tasks into the main `Taskfile.yml`.

#### Scenario: Starter Taskfile.local.yml exemplifies idiomatic Task authoring and safety

- **WHEN** a maintainer inspects or validates `.apm/skills/taskfile/assets/Taskfile.local.yml`
- **THEN** it uses relative script invocation without redundant vars or quotes, avoids shadowing ambient `CI_WORKFLOW`, marks only `ci:watch` as `interactive: true`, enforces release clean-tree, non-empty `TAG`, and duplicate-tag checks in `cmds:` rather than `--force`-bypassed `preconditions:`, isolates `CLI_ARGS: ''` on `task: check` and `task: ci:watch`, and passes `biome ci` and `check-jsonschema`.

### Requirement: Topic-routed upstream documentation with shell updater

`.apm/skills/taskfile/references/` SHALL hold 12 upstream `taskfile.dev` topic snapshots while preserving hand-authored `references/lint-enforcement.md`. `.apm/skills/taskfile/scripts/update.sh` SHALL refresh all 12 snapshots atomically and rewrite root-relative links to `https://taskfile.dev/...`, and `SKILL.md` SHALL route each question class to one reference file without duplicating reference prose.

#### Scenario: Refresh taskfile offline documentation

- **WHEN** the maintainer runs `.apm/skills/taskfile/scripts/update.sh`
- **THEN** it updates all 12 upstream snapshots (`agents.md`, `styleguide.md`, `variables.md`, `environment.md`, `arguments.md`, `required-variables.md`, `dependencies.md`, `loops.md`, `conditional-execution.md`, `errors-and-cleanup.md`, `up-to-date.md`, `includes.md`) atomically without modifying `references/lint-enforcement.md`.

### Requirement: mvdan/sh, --force, requires.vars, and set/sh-var precision

`.apm/skills/taskfile/SKILL.md` SHALL document fragile Go Task v3 invariants concisely: `mvdan/sh` `cd` rejects flags and `trap` supports `EXIT` only; `--force` targets `status:`/`sources:` yet also skips `preconditions:`; `requires.vars` accepts ambient env and `""` (and root `vars:` in `enum:` remain CLI-overridable); unset `{{.HOME}}` resolves empty in `dir:`/`rm`; and root `set:` is rarely needed (`errexit` is default; keep `vars: sh:` pure).

#### Scenario: Enter a user-supplied directory without dir: auto-creation or broken cd --

- **WHEN** a user asks for a task that fails instead of creating a missing caller-supplied `TARGET_DIR`
- **THEN** the agent avoids `dir: '{{.TARGET_DIR}}'` and avoids `cd --` in `mvdan/sh`, using explicit existence checks with subcommand path flags (`git -C`), plain/normalized `cd`, or POSIX `sh -c 'cd -- "$1" && ...' _ {{.TARGET_DIR | shellQuote}}`.

#### Scenario: Apply --force, requires.vars, and set: accurately without boilerplate

- **WHEN** a user authors tasks with `preconditions:`, `requires.vars`, pipelines, or `vars: sh:`
- **THEN** the agent omits boilerplate root `set: [errexit, nounset, pipefail]` (adding `set: [pipefail]` only on specific piped commands), uses `enum:` or non-empty checks when `""` or ambient env values must not satisfy `requires.vars` (without treating root-var `enum:` refs as a security allowlist), keeps `preconditions:` for normal prerequisites while avoiding `--force` on non-idempotent tasks (putting only irreversible guards in `cmds:`), and keeps `vars: sh:` read-only.

#### Scenario: Handle signal cleanup and unset HOME safely

- **WHEN** a task needs temp-directory cleanup on `SIGINT`/`SIGTERM` or references `{{.HOME}}` in `dir:` or `rm` paths
- **THEN** the agent extracts stateful `mktemp`/`trap` workflows to an external script instead of relying on `mvdan/sh`'s `EXIT`-only `trap`, and recognizes that an unset `HOME` renders empty in `{{.HOME}}/.local/bin` (yielding `/.local/bin`).

### Requirement: Static loop non-templating and CLI_ARGS forwarding semantics

`.apm/skills/taskfile/SKILL.md` SHALL warn that static `for: [...]` and literal `matrix: { KEY: [...] }` lists do not evaluate Go templates, and that `{{.CLI_ARGS}}` is pre-quoted per token (never wrap in `shellQuote`), forwards automatically into `- task:` subtasks unless cleared with `vars: { CLI_ARGS: '' }`, and drops default file targets when combined with `default` and a caller passes flags after `--`.

#### Scenario: Loop over templated paths and forward CLI_ARGS safely

- **WHEN** a task loops over paths built from `{{.HOME}}` or forwards `-- ...` arguments while calling internal subtasks
- **THEN** the agent iterates relative items with templates inside `cmd:`/`if:` (or `vars:` + `for: { var: ... }` / `matrix: { KEY: { ref: .VAR } }`), passes `{{.CLI_ARGS}}` unquoted (using `{{.CLI_ARGS_LIST}}` for positional indexing), and clears `vars: { CLI_ARGS: '' }` on subtasks that should not inherit caller flags.

#### Scenario: Avoid dropping default test or file globs when forwarding CLI flags

- **WHEN** a task uses `{{.CLI_ARGS | default "<files>"}}` and a caller forwards CLI flags (such as `task test -- --test-name-pattern foo`)
- **THEN** the agent warns that any non-empty `CLI_ARGS` bypasses `default`, dropping the default file list unless handled explicitly (for example, via a script or dedicated filter variable).

### Requirement: Concise skill-craft quality bar and progressive disclosure

`.apm/skills/taskfile/SKILL.md` SHALL adhere to `skill-authoring` authoring discipline: keep body length concise (`<= 160` lines) via progressive disclosure into the 12 routed `references/*.md` files, provide clear defaults with a compact idiomatic example rather than option menus or exhaustive checklists, and pass an explicit anti-defensiveness craft audit before completion.

#### Scenario: Audit rewritten SKILL.md against skill-authoring craft standards

- **WHEN** `.apm/skills/taskfile/SKILL.md` is audited
- **THEN** the file stays concise (`<= 160` lines), includes a compact idiomatic Taskfile example demonstrating `summary: |` with wrapped lines, DAG features, relative paths, external `./scripts/...` delegation, task-level `env:`, direct `{{.ENV_VAR}}`, and plain YAML scalars, and duplicates none of the 12 routed reference guides.

### Requirement: Inline-shell ceiling and script extraction

`.apm/skills/taskfile/SKILL.md` SHALL enforce an inline-shell ceiling requiring agents to extract heredocs/file generators, stateful multi-step shell (`mktemp`/`trap` sandboxes, atomic temp-file-and-move installs), and non-trivial control-flow blocks into executable `./scripts/` files instead of embedding them in `Taskfile.yml`, while forbidding defensive `internal: true` + `requires.vars.enum` + `status:` + symlink-guard wrappers around static repo paths.

#### Scenario: Extract shim installers and hermetic test sandboxes to external scripts

- **WHEN** a task needs to generate executable wrapper scripts via heredocs or run a temp-sandboxed test suite with `mktemp`, `trap`, and isolated environment variables
- **THEN** the agent delegates to an executable `./scripts/<name>.sh` instead of embedding multi-line heredocs or sandbox plumbing in `Taskfile.yml`, replaces installed shims atomically (unlink or temp file + `chmod` + `mv -f`, never symlink-following `> target`), and isolates or unsets ambient credentials and `HOME`/`XDG_*` paths inside the test script.

#### Scenario: Keep static cleanup tasks plain without defensive allowlists

- **WHEN** a task deletes known disposable repository directories (such as `dist`, `.task`, or `node_modules`)
- **THEN** the agent writes plain direct `rm -rf` commands rather than introducing redundant root `vars:` lists, `for:` loops, an `internal: true` helper with `requires.vars.enum`, a per-directory `status:` check, or symlink/non-directory refusal shell blocks.

### Requirement: Offline-safe verification DAG and toolchain execution

`.apm/skills/taskfile/SKILL.md` SHALL forbid wiring network-requiring or environment-mutating install tasks (`npm ci`, `mise install`) into `deps:` of read-only or offline verification tasks (`lint`, `test`, `check`, `doctor`, `build`), and SHALL require offline-safe local tool invocations and explicit toolchain activation after `mise install`.

#### Scenario: Decouple dependency installation from offline verification tasks

- **WHEN** an agent wires `lint`, `build`, `test`, `check`, or `doctor` in a repository that also has an `install` task running `npm ci` or `mise install`
- **THEN** the agent keeps mutating/network installs in explicit `install` tasks (optionally guarding verification tasks with fast read-only `preconditions:` such as `test -d node_modules`) and avoids caching `install:*` via `.task/` checksums that `clean` invalidates while leaving `node_modules/` intact.

#### Scenario: Invoke local binaries offline-safely and activate post-install toolchains

- **WHEN** tasks invoke project-local JS/TS binaries or run build/install commands immediately after `mise install` in the same Task invocation
- **THEN** the agent invokes local binaries via `./node_modules/.bin/<tool>` or `npm exec --no -- <tool>` (never bare `npx <tool>` that can hit npm or install the wrong package) and runs post-`mise install` commands through `mise exec --` when newly installed tools are not guaranteed to be on `PATH`.

### Requirement: Build freshness, status-vs-if, and run-once guardrails

`.apm/skills/taskfile/SKILL.md` SHALL require `sources:`/`generates:` freshness declarations to name concrete key outputs alongside manifest sources (with stale-output cleanup), reserve `run: once` so it does not skip rebuilds after `clean`, and distinguish `status:` (artifact up-to-date checks, with `label:` when looped) from `if:` (optional skips) and idempotent commands.

#### Scenario: Configure reliable build freshness without stale outputs or skipped rebuilds

- **WHEN** an agent configures up-to-date tracking on a `build` task compiling sources to `dist/`
- **THEN** it names concrete key entrypoints (such as `dist/cli.js`) in `generates:` rather than relying solely on globs that may never match or mask deleted entrypoints, includes manifest files (`package.json`) in `sources:`, cleans stale `dist/` artifacts before emitting when deleted/renamed sources would persist, and omits `run: once` when compound invocations like `task build clean build` must rebuild.

#### Scenario: Distinguish status:, if:, and idempotent commands

- **WHEN** an agent considers guarding a command with `status:` or `if:`
- **THEN** it uses `status:` strictly for build/artifact up-to-date checks (adding `label:` when looped so `--dry` and normal runs identify each item rather than repeating unlabeled up-to-date lines), uses `if:` to skip optional work silently, and uses neither for already-idempotent commands like `rm -rf`.

### Requirement: Task API symmetry and destructive-prompt accuracy

`.apm/skills/taskfile/SKILL.md` SHALL require keeping standalone lint and diagnostic tasks public with consistent namespaces, avoiding redundant `- task:` calls or duplicate compiler passes in composite tasks, and requiring destructive `prompt:`/`summary:` text to list every deleted path accurately (including nested subtasks and potentially tracked directories).

#### Scenario: Design ergonomic public verification tasks without duplicate work

- **WHEN** a repository has multiple lint or verification steps (such as spec validation and usage-spec linting) aggregated under `check`
- **THEN** the agent keeps standalone lint/diagnostic tasks public and consistently namespaced (e.g., `lint:specs` and `lint:usage` rather than hiding `usage:lint` behind `internal: true`), avoids redundant `- task:` calls already covered by `deps:`, avoids running duplicate full compiler passes unnecessarily, and uses `deps:` where independent checks can run concurrently.

#### Scenario: Disclose all deleted paths accurately in destructive prompts

- **WHEN** an agent writes a destructive task with `prompt:` and `summary:` (such as `uninstall`) that also invokes `clean` or deletes agent/package directories
- **THEN** `prompt:` and `summary:` explicitly name every deleted path (including directories removed via nested `- task:` calls and directories like `.agents/` that may contain git-tracked files), and irreversible deletions do not execute ahead of guarded steps that can abort mid-task.
