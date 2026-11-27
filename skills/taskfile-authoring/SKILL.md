---
name: taskfile-authoring
description: Use when writing, reviewing, refactoring, or linting Go Task Taskfiles (Taskfile.yml). Do not use for Make, Just, mise tasks, or migrating other task runners unless explicitly asked.
metadata:
  author: t-silvers
  tags: go-task
  version: "0.4.1"
---

# Taskfile authoring

## Purpose and Restraint

Go Task orchestrates multi-step project workflows—not necessarily a repository's sole command entrypoint. On routine edits, inspect the root `Taskfile.yml`, `includes`, and callers (`README.md`, hooks, CI) first and respect existing interfaces (`Makefile`, `package.json`, `cargo`, `mise` tasks, CI steps); only introduce or consolidate workflows into `Taskfile.yml` when asked or when the repo already uses Task for that workflow.

Start with Task's declarative features (`for`, `if`, `preconditions`, `sources`, `generates`, `status`, `requires.vars`) and Slim-Sprig templates. Keep commands short and direct; extract multi-step shell logic into a script file once it outgrows a few lines.

## Linting, Schema Validation, and Tool Setup

1. **Projects using Task should have Biome linting.**
   - **New `Taskfile.yml`, adopting Task, or hardening checks:** Configure **Biome** by default (`indentStyle: "space"`, `indentWidth: 2`, `yaml.formatter.quoteStyle: "single"`, `linter.rules.nursery.noDuplicateMapKeys: "error"`), include `Taskfile.yml` and included Taskfiles in `biome.json`, and **always wire `biome ci` into both the project check task and CI before Task runs**.
   - **Existing Task project with no YAML linter:** Proactively recommend adding Biome rather than leaving Taskfiles unlinted.
   - **Routine edit in a repo already using another YAML linter (e.g., `yamllint`):** Keep that linter passing instead of migrating mid-fix; offer to switch to Biome if the user wants to standardize.
   - **Keep `files.includes` explicit in `biome.json`** so Biome does not reformat frontmatter-bearing Markdown files (such as `SKILL.md`) or trip over nested fixture `biome.json` roots (ignore those with `!!<dir>`).
2. **Pair Biome with offline Taskfile JSON Schema validation (`check-jsonschema`).**
   - Go Task silently drops unknown YAML keys (exiting `0` with no warnings), and `biome ci` does not validate Taskfile's JSON Schema.
   - **New `Taskfile.yml`, adopting Task, or hardening checks:** Always pair `biome ci` with `check-jsonschema -v --builtin-schema vendor.taskfile` over `Taskfile.yml` and included Taskfiles in both the project check task and CI before Task runs (`-v` surfaces the exact unexpected key name instead of generic `anyOf` union noise).
   - **Routine edit in a repo without `check-jsonschema`:** Validate edited Taskfiles opportunistically if `check-jsonschema` (or `uvx check-jsonschema`) is available on the host and proactively recommend adding it rather than migrating the toolchain mid-fix.
3. **Declare `task`, `biome`, and `check-jsonschema` via a soft handoff to `mise-usage`.**
   - Ensure `task`, `biome`, and `check-jsonschema` are declared in the repository's tool manager (or `pre-commit`'s `check-taskfile` hook for schema validation).
   - If the repository uses `mise` (`mise.toml`), **delegate `mise.toml` edits to the `mise-usage` skill when available** (respecting global-config alignment and explicit `pypi:check-jsonschema` backend because `check-jsonschema` is absent from mise's registry—never hardcode `"latest"` blindly); fall back to matching the repository's existing `[tools]` version policy (or its non-`mise` tool manager / `pre-commit` hook) only when `mise-usage` is absent.
4. **Register Taskfiles with GitHub Linguist in Git repos.**
   - GitHub Linguist has no `Task` language and excludes `YAML` (`type: data`) from repository language stats by default. In Git-managed repositories adopting or using Go Task, add (or update) `.gitattributes` scoped strictly to Taskfiles—never blanket `*.yml` (which would count lockfiles and CI workflows):
     ```gitattributes
     Taskfile.yml linguist-detectable=true
     Taskfile.*.yml linguist-detectable=true
     taskfiles/**/*.yml linguist-detectable=true
     ```
     *(Use the repository's existing included Taskfile directory if it already differs from `taskfiles/`.)*
5. **Run affected tasks directly** (`mise exec -- task ...` when tools are off `PATH`) in addition to linting and schema validation so execution order and runtime behavior are verified.

## Style Guide and Formatting Rules

Apply the official [Task Style Guide](references/styleguide.md) plus three explicit conventions Biome does not enforce:

1. **Unambiguous canonical order for all 14 root fields:** `version`, `includes`, `output`, `method`, `run`, `interval`, `silent`, `set`, `shopt`, `use_gitignore`, `vars`, `env`, `dotenv`, `tasks` (2-space indent, blank lines separating root sections and tasks, single quotes for literals/templates, `kebab-case` and `namespace:task`, `UPPERCASE` vars, compact `{{.VAR}}`, `{{.HOME}}` over `$HOME`).
2. **Unambiguous canonical order for all 31 Go Task v3 task fields:**
   `desc`, `summary`, `aliases`, `label`, `prefix`, `internal`, `silent`, `interactive`, `prompt`, `dir`, `platforms`, `watch`, `method`, `run`, `failfast`, `ignore_error`, `set`, `shopt`, `vars`, `env`, `dotenv`, `requires`, `preconditions`, `if`, `sources`, `generates`, `use_gitignore`, `status`, `deps`, `cmd`, `cmds`. *(Set `interactive: true` on tasks that launch TUIs, interactive prompts, or local UI viewers.)*
3. **Do not wrap single-line, non-piped commands solely for line length.** Keep single-line commands intact on one line instead of inserting `\` continuations or `>-` folds.
4. **Prefer `|` over `>-` wherever interchangeable.** Use literal block scalars (`|`, or `|-` when a trailing newline breaks a value, e.g., escaping `: ` in YAML) rather than folded scalars (`>-`).

## Semantics Traps and Atomic Subtasks

- **CLI variable overrides:** Constant task-level `vars:` override CLI arguments (`task deploy ENV=prod`). Use `{{.ENV | default "dev"}}` (or root-level `vars:`) for overridable defaults.
- **Order vs parallelism:** `deps:` runs tasks concurrently. Use sequential `- task: ...` entries under `cmds:` whenever order matters (such as `build` before `test`).
- **Separate shells:** Every entry in `cmds:` runs in its own subshell; `cd`, `export`, and shell variables do not carry over to the next item.
- **Silent key drops & `cmds:` object boundaries:** Go Task silently ignores unknown YAML keys without failing `task --dry` or execution. `cmds:` entries **never accept `env:`, `dir:`, `dotenv:`, or `cmd:`-level `vars:`**—allowed object keys are strictly:
  - `cmd:` item: `cmd`, `silent`, `set`, `shopt`, `ignore_error`, `platforms`, `if`, `timeout` (plus `for` in loops).
  - `task:` item: `task`, `vars`, `silent`, `ignore_error`, `if`, `timeout` (plus `for`, `platforms` in loops).
  - `defer:` item: `defer`, `timeout` (plus `silent` on shell `defer:` strings).
  To scope `env` or `dir`: use an inline POSIX assignment on that command (`FOO={{.VAL | shellQuote}} mycmd`, portable across platforms in Task's built-in `mvdan/sh` shell), task-level `env:`/`dir:` for that task's own shell commands, or an `internal: true` atomic subtask with its own `env:`/`dir:` invoked via `- task:` (pass `vars:` on `- task:` and map them in the subtask's `env:` block—never put `env:` or `dir:` on `- task:`).
- **Task-level `env:` / `dotenv:` / `dir:` do not propagate to subtasks:** A task's own `env:`, `dotenv:`, and `dir:` apply only to that task's direct shell commands—never to subtasks invoked via `- task:` in `cmds:` or `deps:` (and `check-jsonschema` will not flag `env:` on a wrapper task). Put shared environment values in the root Taskfile's `env:`/`dotenv:`, or pass `vars:` on `- task:` and map them in the subtask's own `env:` block.
- **Included Taskfile `dotenv:` restriction:** Top-level `dotenv:` is forbidden in included Taskfiles (Go Task fails at load time even with `flatten: true` or `dir:`, while per-file `check-jsonschema` still passes). Declare file-level `dotenv:` in the root `Taskfile.yml`, or use **task-level** `dotenv:` on individual tasks inside the included file (relative paths resolve against that task's effective `dir:`—the include/task `dir:`, or the root Taskfile's directory if unset).
- **Typed values:** Pass lists, maps, and booleans with `ref:` rather than string templates.
- **`status:` vs `preconditions:`:** `status:` skips the task cleanly when exit 0 (up-to-date check); `preconditions:` fails the task when non-zero.
- **Shell quoting:** Escape interpolated shell values with `{{.VAR | shellQuote}}`.
- **Atomic subtasks & `dir:` safety:** Break complex workflows into `internal: true` subtasks scoped with `dir:`, `status:`, and `for:`. **Never pass unvalidated user-supplied paths to `dir:`**—Go Task silently runs `mkdir -p` for missing `dir:` paths; use `cd -- {{.DIR | shellQuote}}` with `preconditions:` for user paths.

## Optional Local Dev Chores

Keep personal convenience tasks (`ci:watch`, release helpers) out of committed project tasks by wiring a gitignored `Taskfile.local.yml`:

```yaml
includes:
  local:
    taskfile: ./Taskfile.local.yml
    optional: true
    flatten: true
```

Always start by copying and parameterizing the bundled starter assets [assets/Taskfile.local.yml](assets/Taskfile.local.yml) and [assets/watch-ci.sh](assets/watch-ci.sh) instead of authoring `ci:watch` or `release` helpers from scratch.

## Reference Routing

Consult **only** the reference file relevant to your question—do not read unrelated files:

| When working on... | Read only |
|---|---|
| Core Go Task v3 semantics traps (`vars`, `deps`, subshells, `ref:`, `defer:`) | [references/agents.md](references/agents.md) |
| Official naming, quoting, and Taskfile layout style | [references/styleguide.md](references/styleguide.md) |
| `vars`, `env`, `dotenv`, `ref:`, `CLI_ARGS`, variable precedence | [references/variables.md](references/variables.md) |
| `deps:` concurrency vs sequential `cmds:` task calls, `run:` | [references/dependencies.md](references/dependencies.md) |
| `for:` loops over lists, vars, matrix, and `sources` | [references/loops.md](references/loops.md) |
| `preconditions:`, `if:`, `requires:` guards | [references/conditional-execution.md](references/conditional-execution.md) |
| `sources:`, `generates:`, `method:`, `status:` fingerprinting | [references/up-to-date.md](references/up-to-date.md) |
| `includes`, `optional`, `flatten`, `dir`, `vars` overrides | [references/includes.md](references/includes.md) |
| Independent CI lint enforcement outside PR control | [references/lint-enforcement.md](references/lint-enforcement.md) |

For full field schemas or Slim-Sprig function lists, see the online [Schema Reference](https://taskfile.dev/docs/reference/schema) and [Templating Reference](https://taskfile.dev/docs/reference/templating).

## Example: Minimal Biome Config for Taskfiles

```json
{
  "files": {
    "includes": ["Taskfile.yml", "taskfiles/**/*.yml", "biome.json"]
  },
  "formatter": {
    "indentStyle": "space",
    "indentWidth": 2
  },
  "yaml": {
    "formatter": {
      "quoteStyle": "single"
    }
  },
  "linter": {
    "rules": {
      "nursery": {
        "noDuplicateMapKeys": "error"
      }
    }
  }
}
```

Check formatting and schema without writing, then format:

```sh
biome ci Taskfile.yml
check-jsonschema -v --builtin-schema vendor.taskfile Taskfile.yml
biome format --write Taskfile.yml
```
