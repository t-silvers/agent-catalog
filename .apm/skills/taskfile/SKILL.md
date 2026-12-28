---
name: taskfile
description: Use when writing, reviewing, refactoring, or linting Go Task Taskfiles (Taskfile.yml). Do not use for Make, Just, mise tasks, or migrating other task runners unless explicitly asked.
metadata:
  author: t-silvers
  tags: go-task
  version: "0.8.0"
---

# Taskfile authoring

## Idiomatic Go Task Posture & Script Extraction

Go Task is a declarative task index, not a shell script repository—keep tasks plain, minimal, and non-defensive.

- **Enforce an inline-shell ceiling:** Delegate to an executable `./scripts/<name>.sh` whenever a task needs heredocs or file generation (use unlink or temp-file + `chmod` + atomic `mv -f`, never symlink-following `> target`), stateful multi-step shell (`mktemp`/`trap` sandboxes that isolate or unset ambient credentials and `HOME`/`XDG_*`), non-trivial control flow (`if`/`for`/`case` beyond a 2–3 line command), or CI-shared logic.
- **Stay plain and non-defensive:** Use native primitives (`deps:`, `dir:`, `env:`, `for:`, `if:`, `status:`) to eliminate simple shell boilerplate (`mkdir -p`, `cd ... &&`, looping one-liners)—never wrap static cleanup commands (`rm -rf dist .task`) in redundant root `vars:`, `for:` loops, `internal: true` `clean:dir` + `requires.vars.enum` allowlists, per-dir `status:` probes, or symlink/non-directory refusal scripts. Skip `mktemp`+`trap` for small static downloads; at most add a `status:` existence/checksum check.
- **Keep commands local, direct, and offline-safe:** Task runs in `TASKFILE_DIR` by default—use relative paths and direct `./scripts/script.sh` calls (reserve `TASKFILE_DIR`, `ROOT_DIR`, `USER_WORKING_DIR` for cross-directory entrypoints). Avoid over-defining `vars:` for one-off paths, read env vars via `{{.HOME}}`/`{{.XDG_CACHE_HOME}}`, use task-level `env:` (ambient process env wins unless set inline), invoke local JS/TS binaries via `./node_modules/.bin/<tool>` or `npm exec --no -- <tool>` (never bare `npx`), and reserve `shellQuote` for user-supplied or space/metacharacter-bearing values (never static literals or pre-quoted `{{.CLI_ARGS}}`).
- **Respect existing interfaces on routine edits:** Inspect root `Taskfile.yml`, `includes`, and callers (`README.md`, hooks, CI) first; preserve existing `Makefile`, `package.json`, `cargo`, `mise` tasks, and CI steps unless asked to consolidate. Split growing multi-task namespaces into `includes:` (`taskfiles/<ns>.yml`).
  - *Python repos:* Prefer `ruff check .`, `ruff format --check .`, and `ty check` over hardcoded dir args (`src tests`) so `pyproject.toml` rules govern; guard `test` with `preconditions: [{ sh: test -d tests, msg: '...' }]` when a legacy repo lacks `tests/`.
  - *Multi-file entrypoints:* Prefer `task -t <entrypoint> -d "$PWD"` (or root `includes:` with `internal: true`) over `~/Taskfile.yml` shims and `dir: '{{.USER_WORKING_DIR}}'`; route sibling leading-`:` calls through validated `internal: true` `:ref:*` contracts in the root entrypoint, keep callers one include level below it, forbid `::` climbing, and keep leaf `tools/` modules free of leading `:` calls.

```yaml
version: '3'

includes:
  ops: ./taskfiles/ops.yml

tasks:
  build:
    desc: Build project binary
    sources: [src/**/*, package.json]
    generates: [dist/app]
    cmds:
      - ./scripts/build.sh

  fetch-fixture:
    desc: Fetch static smoke fixture
    internal: true
    dir: build
    status: [test -f fixture.json]
    cmds:
      - curl -fsSLO https://example.com/fixture.json

  test:smoke:
    desc: Run smoke suite against built binary
    summary: |
      Runs the offline smoke suite against dist/app with isolated cache state.
      Override FILTER to target a subset of cases.
    env:
      CACHE_DIR: '{{.HOME}}/.cache/app'
      SMOKE: '1'
    deps: [build, fetch-fixture]
    cmds:
      - ./scripts/smoke.sh {{.FILTER | default "all" | shellQuote}}
```

## DAG Hygiene, Offline Safety & Freshness

- **Model the DAG deliberately:** Put parallel offline prerequisites in `deps:`, ordered stages in sequential `- task:` calls under `cmds:`, atomic helpers in `internal: true` tasks, and fixed work folders in `dir:` (auto-created—no `mkdir -p`).
- **Keep verification DAGs offline and non-mutating:** Never wire network-requiring or environment-mutating install tasks (`npm ci`, `mise install`) into `deps:` of read-only/offline tasks (`lint`, `test`, `check`, `doctor`, `build`). Keep installs in explicit `install` tasks (optionally guarding verification tasks with fast read-only `preconditions:` like `test -d node_modules`), avoid caching `install:*` via `.task/` checksums that `clean` wipes while leaving `node_modules/` intact, and run commands right after `mise install` in the same Task run via `mise exec --` when newly installed tools may not yet be on `PATH`.
- **Make `sources:`/`generates:` reliable and avoid `run: once` rebuild traps:** Name concrete key entrypoints (e.g., `dist/cli.js`) in `generates:` rather than globs alone (`dist/**/*.d.ts` never matches without declarations; `dist/**/*.js` masks a deleted entrypoint), include manifest files (`package.json`, `tsconfig.json`) in `sources:`, clean stale build outputs before emit when deleted/renamed sources would persist, omit `run: once` on `build` tasks that must re-run after `clean` (`task build clean build`), and remember `clean` hardcoding `.task` misses custom `TASK_TEMP_DIR`.
- **Choose `status:`, `if:`, or neither:** Reserve `status:` strictly for build/artifact up-to-date checks (add `label:` when looped so `--dry` and normal runs identify each item instead of repeating unlabeled `"is up to date"` lines); use `if:` to skip optional work silently; use neither for already-idempotent commands (`rm -rf`).
- **Keep task APIs ergonomic and minimal:** Expose a clean public surface with consistent namespaces (using aliases where helpful for namespaced tasks), mark internal helper subtasks `internal: true` and place them below public tasks, avoid redundant `- task:` calls already covered by `deps:` or duplicate full compiler passes (`tsc --noEmit` + `tsc`) in `check`, and use `deps:` where independent checks can run concurrently.
- **Keep destructive tasks honest and safely ordered:** On destructive tasks (`uninstall`), list every deleted path explicitly in `prompt:` and `summary:` (including nested `- task: clean` targets and directories like `.agents/` that may hold git-tracked files), and never run irreversible deletions before guarded steps that can abort mid-task.

## Linting, Schema Validation, Linguist & Tooling

1. **Biome YAML linting (when Biome is opted in):** Standard Python repos omit Biome by default (relying on Ruff, `mise fmt --check`, and `check-jsonschema`). In JS/TS, config-heavy infrastructure, or repos opting into Biome for YAML/JSON/Markdown formatting, configure Biome (`indentStyle: "space"`, `indentWidth: 2`, `yaml.formatter.quoteStyle: "single"`, `linter.rules.nursery.noDuplicateMapKeys: "error"`) with explicit `files.includes` (`["Taskfile.yml", "taskfiles/**/*.yml", "biome.json"]`—avoiding frontmatter Markdown like `SKILL.md` and ignoring nested fixture roots via `!!<dir>`), and wire `biome ci` into checks and CI before Task runs.
   - **Existing `yamllint` repos:** On routine edits, keep `yamllint -s` passing without migrating to Biome or altering `.yamllint` (preserve folds if required). On deliberate Taskfile refactors in repos staying on `yamllint -s`, keep all non-length rules strict and scope `rules.line-length.ignore` strictly to `Taskfile.yml` / `Taskfile.*.yml` (or the included Taskfile dir) instead of wrapping commands.
2. **Offline JSON Schema validation (`check-jsonschema`):** Go Task silently drops unknown YAML keys, and `biome ci` does not check Taskfile's schema. When creating, adopting, or hardening Taskfiles, wire `check-jsonschema -v --builtin-schema vendor.taskfile` (paired with `biome ci` when the repo opts into Biome) over `Taskfile.yml` and included Taskfiles in checks and CI before Task runs (`-v` prints the exact unexpected key). For multi-Taskfile repos, consolidate schema validation into a single root `lint` task—prefer Go Task's `method: none` + `sources:` + `for: sources` (or `shopt: [globstar, nullglob]` with `check-jsonschema -v --builtin-schema vendor.taskfile Taskfile.yml taskfiles/**/*.yml`) instead of splitting checks across included files. On routine edits in repos without it, probe runnable execution (`check-jsonschema --version`, else `uvx check-jsonschema`—never `command -v` alone due to unconfigured `mise` shims) and recommend adding it without migrating toolchains mid-fix.
3. **Tool declaration (soft handoff to `mise`):** Declare `task`, `check-jsonschema`, and (when opted in) `biome` in the repo's tool manager (or `pre-commit`'s `check-taskfile` hook). In `mise.toml` repos, **delegate `mise.toml` edits to the `mise` skill when available** (respecting global-config alignment and explicit `pypi:check-jsonschema` because it is absent from mise's registry—never hardcode `"latest"` blindly); fall back to matching the repo's existing `[tools]` version policy (or non-`mise` tool manager) only when `mise` is unavailable.
4. **GitHub Linguist recognition (Git repos):** Add/update `.gitattributes` scoped strictly to Taskfiles (never blanket `*.yml`):
   ```gitattributes
   Taskfile.yml linguist-detectable=true
   Taskfile.*.yml linguist-detectable=true
   taskfiles/**/*.yml linguist-detectable=true
   ```
   *(Match the repo's existing included Taskfile directory if not `taskfiles/`.)*
5. **Verify by executing affected tasks** (`mise exec -- task ...` when off `PATH`) alongside `check-jsonschema` (and `biome ci` when the repo opts into Biome).

```json
{
  "files": { "includes": ["Taskfile.yml", "taskfiles/**/*.yml", "biome.json"] },
  "formatter": { "indentStyle": "space", "indentWidth": 2 },
  "yaml": { "formatter": { "quoteStyle": "single" } },
  "linter": { "rules": { "nursery": { "noDuplicateMapKeys": "error" } } }
}
```

## Style & Ordering Rules Biome Does Not Check

Follow the [Task Style Guide](references/styleguide.md) (`kebab-case`, `namespace:task`, `UPPERCASE` vars, compact `{{.VAR}}`, `{{.HOME}}` over `$HOME`, blank lines between root sections/tasks) plus six rules Biome does not enforce:

1. **Root field order (14):** `version`, `includes`, `output`, `method`, `run`, `interval`, `silent`, `set`, `shopt`, `use_gitignore`, `vars`, `env`, `dotenv`, `tasks`.
2. **Task field order (31):** `desc`, `summary`, `aliases`, `label`, `prefix`, `internal`, `silent`, `interactive`, `prompt`, `dir`, `platforms`, `watch`, `method`, `run`, `failfast`, `ignore_error`, `set`, `shopt`, `vars`, `env`, `dotenv`, `requires`, `preconditions`, `if`, `sources`, `generates`, `use_gitignore`, `status`, `deps`, `cmd`, `cmds`.
3. **Plain YAML scalars:** Leave valid plain scalars unquoted (`dir: web`, `RELEASE_BRANCH: main`); use single quotes only when YAML syntax requires them (`'{{.MY_DIR}}'`, `'3'`, `''`, or values with `: `, `#`, `!`).
4. **Always use `summary: |` with wrapped lines:** Always format `summary:` with literal block scalar syntax (`summary: |`) and wrap prose lines to readable width (~80–100 chars, using blank lines between paragraphs or examples)—never emit long unwrapped single-line `summary:` strings; on destructive tasks, ensure both `summary:` and `prompt:` name every deleted path.
5. **Unwrapped single-line commands & literal `|`:** Never wrap single-line non-piped `cmds:` solely for line length (unless preserving an existing `yamllint` rule on a routine edit). Prefer `|` (or `|-`) over `>-` for multiline blocks (and extract scripts once inline shell crosses the ceiling above).
6. **Scoped `interactive: true`:** Set `interactive: true` **only** when the task's own command needs direct unbuffered TTY stdin/stdout (TUIs, pagers, subprocess prompts)—not for Task's built-in `prompt:` or non-interactive wrapper tasks.

## High-Fragility Semantic Traps

- **Variable precedence & `requires.vars`:** Constant task `vars:` override CLI args (`task deploy ENV=prod`); use `{{.ENV | default "dev"}}` or root `vars:`. `requires.vars` checks only presence—both ambient process env and `""` satisfy it (use `enum:` or a non-empty check when invalid), and root `vars:` referenced by `enum:` remain CLI-overridable (not a security allowlist).
- **Execution order & subshells:** `deps:` runs concurrently; sequence ordered stages (`build` before `test`) via `- task:` in `cmds:`. Each `cmds:` entry runs in its own subshell (`cd`/`export` do not carry over).
- **`cmds:` object boundaries (silent drop):** Go Task silently ignores unknown YAML keys—`cmds:` objects **never** accept `env:`, `dir:`, `dotenv:`, or `cmd:`-level `vars:` (allowed keys: `cmd:` → `cmd`, `silent`, `set`, `shopt`, `ignore_error`, `platforms`, `if`, `timeout`, `for`; `task:` → `task`, `vars`, `silent`, `ignore_error`, `if`, `timeout`, `for`, `platforms`; `defer:` → `defer`, `timeout`, `silent`). Scope single-command env via inline POSIX prefix (`FOO={{.VAL | shellQuote}} cmd`), task-level `env:`/`dir:`, or an `internal: true` subtask.
- **Non-propagating `env:`/`dotenv:`/`dir:` & included `dotenv:`:** Task-level `env:`, `dotenv:`, and `dir:` apply only to that task's direct shell commands—never to `- task:` or `deps:` subtasks (use root `env:`/`dotenv:` for globals, or pass `vars:` on `- task:` mapped into the subtask's own `env:`). Top-level `dotenv:` is forbidden in included Taskfiles (fails at load time even with `flatten: true` or `dir:`, while per-file `check-jsonschema` still passes); put file-level `dotenv:` in root `Taskfile.yml`, or use task-level `dotenv:` inside the included file (relative paths resolve against the task's effective `dir:`).
- **Typed `ref:` & static loops:** Pass lists, maps, and booleans with `ref:`. Static `for: [...]` and literal `matrix: { K: [...] }` do **not** evaluate Go templates—iterate relative items with templates in `cmd:`/`if:`, or define a `vars:` list and use `for: { var: ... }` / `matrix: { K: { ref: .VAR } }`.
- **`CLI_ARGS` quoting, forwarding & `default`:** `{{.CLI_ARGS}}` is pre-quoted per token (never wrap in `shellQuote`; use `{{.CLI_ARGS_LIST}}` for indexing), propagates into `- task:` subtasks unless cleared with `vars: { CLI_ARGS: '' }`, and bypasses `default` whenever *any* flag is passed after `--` (so `{{.CLI_ARGS | default "<files>"}}` drops the default file list unless handled via a script or dedicated filter var).
- **`--force`, `status:`, `preconditions:` & `dir:`:** `status:` skips cleanly on exit 0; `preconditions:` fails on non-zero. `--force` targets `status:`/`sources:` staleness yet also bypasses `preconditions:`—use `preconditions:` for normal prerequisites, avoid `--force` on non-idempotent tasks, and put truly irreversible guards in `cmds:`. Fixed `dir:` auto-creates missing directories; **never** pass unvalidated user paths to `dir:` (validate explicitly with `test -d`), and note that unset `{{.HOME}}` renders empty in `dir:`/`rm` (turning `'{{.HOME}}/.local/bin'` into `/.local/bin`).
- **`mvdan/sh` portability quirks:** `cd` rejects all flags including `--` and treats `-` as `OLDPWD` (use subcommand path flags like `git -C`, `./`-prefixed `cd`, or POSIX `sh -c 'cd -- "$1" && ...' _ {{.DIR | shellQuote}}`); `trap` accepts `EXIT` only (missing `SIGINT`/`SIGTERM`, so extract `mktemp`/`trap` sandboxes to an external script and avoid symlink-following `> target` overwrites in install scripts).
- **`set:` & `vars: sh:`:** Omit root `set:` by default—Go Task already enables `errexit` on single and multi-line commands (add command-level `set: [pipefail]` only on pipes; `set:` does not apply to `vars: sh:` or `if:`). Keep `vars: sh:` read-only—it runs eagerly (including `--dry`) and caches run-wide by command string.

## Optional Local Dev Chores

Keep personal helpers (`ci:watch`, release tasks) out of committed project tasks with a gitignored `Taskfile.local.yml` (best suited to single-maintainer repos; for public or shared repos preferring a strict shipping/local boundary, keep personal chores in global `~/.config/mise/tasks/` or invoke `task -t Taskfile.local.yml` directly instead of adding an optional include to shipping `Taskfile.yml`):

```yaml
includes:
  local:
    taskfile: ./Taskfile.local.yml
    optional: true
    flatten: true
```

Always start by copying and parameterizing [assets/Taskfile.local.yml](assets/Taskfile.local.yml) and [assets/watch-ci.sh](assets/watch-ci.sh) instead of authoring `ci:watch` or `release` helpers from scratch.

## Reference Routing

Consult **only** the reference file matching your question—do not read unrelated files:

| When working on... | Read only |
|---|---|
| Core Go Task v3 semantics overview (`vars`, `deps`, subshells, `ref:`) | [references/agents.md](references/agents.md) |
| Official naming, quoting, and Taskfile layout style | [references/styleguide.md](references/styleguide.md) |
| `vars`, dynamic `sh:` vars, `ref:`, precedence, templating | [references/variables.md](references/variables.md) |
| `env:`, `dotenv:`, process-env precedence, `.env` file order | [references/environment.md](references/environment.md) |
| CLI `NAME=value`, `{{.CLI_ARGS}}`, wildcard `.MATCH` task names | [references/arguments.md](references/arguments.md) |
| `requires.vars`, `enum:`, interactive missing-var prompts | [references/required-variables.md](references/required-variables.md) |
| `deps:` concurrency vs sequential `cmds:` task calls, `run:`, `failfast` | [references/dependencies.md](references/dependencies.md) |
| `for:` loops over lists, vars, `matrix`, and `sources` | [references/loops.md](references/loops.md) |
| `preconditions:`, `if:`, `platforms:`, confirmation `prompt:` | [references/conditional-execution.md](references/conditional-execution.md) |
| `defer:` cleanup, `.EXIT_CODE`, `ignore_error:` | [references/errors-and-cleanup.md](references/errors-and-cleanup.md) |
| `sources:`, `generates:`, `method:`, `status:` fingerprinting | [references/up-to-date.md](references/up-to-date.md) |
| `includes`, `optional`, `flatten`, `dir`, `vars` overrides | [references/includes.md](references/includes.md) |
| Independent CI lint/schema enforcement outside PR control | [references/lint-enforcement.md](references/lint-enforcement.md) |

Full schemas and Slim-Sprig functions: [Schema Reference](https://taskfile.dev/docs/reference/schema) and [Templating Reference](https://taskfile.dev/docs/reference/templating).
