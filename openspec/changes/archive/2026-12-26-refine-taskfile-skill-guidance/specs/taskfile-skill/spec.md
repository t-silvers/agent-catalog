# Spec Delta

## MODIFIED Requirements

### Requirement: Unambiguous field ordering and custom YAML style rules

`.apm/skills/taskfile/SKILL.md` SHALL enforce the Task Style Guide plus Biome-uncovered conventions: canonical root and 31-field task ordering, unquoted plain YAML scalars (single quotes only when YAML syntax requires them), `summary: |` with wrapped lines, unwrapped single-line non-piped commands, `|` over `>-`, and `interactive: true` scoped strictly to commands needing direct TTY stdin/stdout.

#### Scenario: Format and order a Taskfile task

- **WHEN** an agent authors or refactors a task with metadata, execution controls, `dir: web`, a template value `dir: '{{.MY_DIR}}'`, variables, preconditions, freshness checks, and a long single-line non-piped command
- **THEN** task fields follow the exact 31-field canonical order (`desc`, `summary`, `aliases`, `label`, `prefix`, `internal`, `silent`, `interactive`, `prompt`, `dir`, `platforms`, `watch`, `method`, `run`, `failfast`, `ignore_error`, `set`, `shopt`, `vars`, `env`, `dotenv`, `requires`, `preconditions`, `if`, `sources`, `generates`, `use_gitignore`, `status`, `deps`, `cmd`, `cmds`), plain scalars (`dir: web`) remain unquoted while YAML-special values (`'{{.MY_DIR}}'`, `'3'`, `''`) use single quotes, single-line commands stay unwrapped, multiline blocks use `|` or `|-`, and `interactive: true` is set only when the task's own command needs direct TTY stdin/stdout (not for `prompt:` or non-interactive wrapper tasks).

#### Scenario: Format task `summary:` fields

- **WHEN** an agent writes or revises a task that includes a `summary:` field
- **THEN** it always uses literal block scalar syntax (`summary: |`) and wraps prose lines to readable width (~80–100 characters, with blank lines between paragraphs or examples) rather than emitting a long unwrapped single-line string.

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

## ADDED Requirements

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
