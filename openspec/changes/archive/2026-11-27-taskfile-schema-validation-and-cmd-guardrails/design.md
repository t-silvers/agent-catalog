# Design

## Context

See `proposal.md` for motivation and `specs/taskfile-authoring-skill/spec.md` for behavioral requirements. Today `skills/taskfile-authoring/SKILL.md` (version `0.3.0`) documents 14 root fields, 31 task fields, Biome YAML linting, and core semantics traps, while keeping `reference/schema.md` (1,067 lines) online-only. This repository already declares `python = "3.14"`, `uv = "latest"`, `biome = "latest"`, `task = "latest"`, and `pypi:` tools (`pypi:cisco-ai-skill-scanner`, `pypi:git+...#subdirectory=skills-ref`) in `mise.toml`, runs `biome ci Taskfile.yml` before `task doctor` in `.github/workflows/ci.yml`, and runs `biome ci .` in `Taskfile.yml`'s `check` task.

## Goals / Non-Goals

**Goals:**
- Prevent agents from authoring invalid `cmds:` object fields (such as `env:` or `dir:` under `- cmd:`, or `env:`/`dir:` under `- task:`) by documenting the silent-drop trap, valid command-object keys, and valid scoping patterns directly in `SKILL.md`.
- Close the entire Go Task silent-drop bug class mechanically across CLI agents, humans, and CI using offline Taskfile JSON Schema validation (`check-jsonschema -v --builtin-schema vendor.taskfile`) alongside `biome ci`, without adding custom wrapper scripts or vendoring `schema.json` inside the skill bundle.
- Dogfood `check-jsonschema` in `agent-skills` (`mise.toml`, `Taskfile.yml`, `.github/workflows/ci.yml`) and add behavioral A/B eval coverage.

**Non-Goals:**
- Relying on IDE extensions (`redhat.vscode-yaml`, Taskfile LSPs) or harness-specific hooks for enforcement.
- Bundling `https://taskfile.dev/schema.json` or a custom `scripts/validate.sh` wrapper inside `skills/taskfile-authoring/`.
- Modifying user-global `~/.config/mise/config.toml` or running live LLM Promptfoo evaluations during `task check` or CI.

## Decisions

### 1. Pair `biome ci` with `check-jsonschema -v --builtin-schema vendor.taskfile`
- **Concrete justification for adding `"pypi:check-jsonschema" = "latest"`:** Existing repo tools cannot settle Taskfile schema validity—Go Task `3.54.0` silently drops unknown keys (exit `0`, zero warnings on `task --list-all`, `task --dry`, and task execution), and `biome ci` checks YAML syntax, formatting, and duplicate keys (`noDuplicateMapKeys`) without JSON Schema validation.
- **Why `check-jsonschema` with `--builtin-schema vendor.taskfile` and `-v`:**
  - Ships an offline vendored copy of `https://taskfile.dev/schema.json` (verified current with Go Task 3.54: all 31 task fields, `failfast`, `timeout`, `additionalProperties: false` on root, `task`, `cmd_call`, `for_cmd_call`, `task_call`, `for_task_call`, `defer_*`, `precondition_obj`, `requires_obj`, and `var_subkey`), requiring zero network calls in CI and zero schema files checked into consumer repos.
  - Resolves YAML anchors (`&`/`*`) transparently—verified passing on this repo's `Taskfile.yml` and `skills/taskfile-authoring/assets/Taskfile.local.yml`.
  - Passing `-v` (`--verbose`) is essential on failure because Taskfile's `cmd` schema is an `anyOf` union: without `-v`, `check-jsonschema` summarizes only `is not of type 'string'`, whereas `-v` prints `Additional properties are not allowed ('env' was unexpected)`.
- **Rollout restraint (matching Biome's existing tiering):**
  - *New `Taskfile.yml`, adopting Task, or hardening checks:* declare `check-jsonschema` via the `mise-usage` soft handoff (`"pypi:check-jsonschema" = "latest"`, since `check-jsonschema` is absent from mise's built-in registry) or `pre-commit`'s `check-taskfile` hook, and wire `check-jsonschema -v --builtin-schema vendor.taskfile` into both the project check task and CI before Task runs.
  - *Routine edit in a repo without `check-jsonschema`:* validate edited Taskfiles opportunistically if `check-jsonschema` or `uvx` is available on the host and recommend adding it, without migrating the repo toolchain mid-fix.
- **Alternatives considered:**
  - *Prose + evals only:* rejected because Go Task silently drops any unknown/misplaced key, leaving CLI agents and CI blind to every schema mistake not explicitly enumerated in prose.
  - *`aqua:sourcemeta/jsonschema` (native binary):* zero Python dependency and supports YAML natively, but ships no built-in Taskfile schema—every consumer repo would need to commit a `schema.json` copy or maintain `jsonschema.json` + `jsonschema install`.
  - *Skill-bundled `scripts/validate.sh` + `assets/schema.json`:* adds a wrapper script and ~31 KB vendored schema to the skill, still depends on a host validator binary, and still provides no CI enforcement unless repos wire a validator anyway.
  - *IDE-only diagnostics (`redhat.vscode-yaml` / Taskfile LSP):* excluded per user decision; also invisible to headless CLI agents and CI, and SchemaStore's default `fileMatch` misses `Taskfile.local.yml`, `Taskfile.*.yml`, and `taskfiles/**/*.yml`.

### 2. Concise `cmds:` schema boundary and valid scoping patterns in `SKILL.md`
Keep `reference/schema.md` online-only and place a focused guardrail directly in `SKILL.md` (under **Semantics Traps and Atomic Subtasks**):
- Call out that **Go Task silently ignores unknown YAML keys** (failing neither `task --dry` nor execution).
- Enumerate exact allowed keys on `cmds:` item objects (verified against `https://taskfile.dev/schema.json`):
  - `cmd:` item: `cmd`, `silent`, `set`, `shopt`, `ignore_error`, `platforms`, `if`, `timeout` (plus `for` in loops) — **never `env`, `dir`, `vars`, or `dotenv`**.
  - `task:` item: `task`, `vars`, `silent`, `ignore_error`, `if`, `timeout` (plus `for`, `platforms` in loops) — **never `env` or `dir`**.
  - `defer:` item: `defer`, `timeout` (plus `silent` on shell `defer:` strings).
- Document the three valid scoping patterns for per-command `env`/`dir`:
  1. Inline POSIX assignment on a single command (`FOO={{.VAL | shellQuote}} mycmd`, portable across platforms in Task's built-in `mvdan/sh` shell).
  2. Task-level `env:`/`dir:` when scoped to the whole task.
  3. An `internal: true` atomic subtask with its own `env:`/`dir:`, called via `- task:` (passing `vars:` and mapping them in the subtask's `env:` block when parameterized).

### 3. Dogfooding in `agent-skills` and independent enforcement doc
- `mise.toml`: add `"pypi:check-jsonschema" = "latest"` (unpinned per `AGENTS.md`, explicit `pypi:` backend verified absent from `mise registry`, leaving `~/.config/mise/config.toml` untouched).
- `Taskfile.yml`:
  - Add `check-jsonschema --version` to `doctor`.
  - Add `check-jsonschema -v --builtin-schema vendor.taskfile Taskfile.yml skills/taskfile-authoring/assets/Taskfile.local.yml` directly after `biome ci .` in `check`.
- `.github/workflows/ci.yml`:
  - Keep `pypi:check-jsonschema` enabled in CI (do not add to `MISE_DISABLE_TOOLS`).
  - Run `check-jsonschema -v --builtin-schema vendor.taskfile Taskfile.yml` immediately after `biome ci Taskfile.yml` and before `task doctor` so malformed root `Taskfile.yml` keys fail before Task runs.
- `skills/taskfile-authoring/references/lint-enforcement.md`: add `check-jsonschema -v --builtin-schema vendor.taskfile` alongside `biome ci` as a trusted data-only CI check.

### 4. Behavioral eval coverage (`cmd-schema-and-env-scoping`)
Add a 7th trap case (`cmd-schema-and-env-scoping`) to `evals/taskfile-authoring/evals.json` and `evals/taskfile-authoring/promptfooconfig.yaml`:
- Context: a Taskfile where one command under `cmds:` attaches `env: { NODE_ENV: test }` to `- cmd:` (leaving `$NODE_ENV` empty at runtime even though `biome ci` and `task` exit `0`), plus a `- task:` call needing a custom env value.
- Assertions: deterministic `icontains` for `check-jsonschema` and `vendor.taskfile`, plus a prose-safe `llm-rubric` verifying the response explains Go Task silently drops unknown keys (and `cmds:` objects do not accept `env:`/`dir:`), fixes the single command via inline POSIX assignment / task-level `env:` / `internal: true` subtask, passes `vars:` (not `env:`) on `- task:` calls, and pairs `biome ci` with `check-jsonschema -v --builtin-schema vendor.taskfile`.
- Bump `skills/taskfile-authoring/SKILL.md` metadata `version` to `"0.4.0"` and refresh `.agents/skills/taskfile-authoring/` + `apm.lock.yaml` via `task dev:install NAME=taskfile-authoring`.

### 5. Verification plan
Run the smallest direct checks in the current local environment (no VM needed):
1. `mise install` and `mise exec -- check-jsonschema --version` to confirm `"pypi:check-jsonschema"` installs cleanly via `mise` + `uv`.
2. Direct positive check: `mise exec -- check-jsonschema -v --builtin-schema vendor.taskfile Taskfile.yml skills/taskfile-authoring/assets/Taskfile.local.yml` exits `0`.
3. Direct failing regression check (in a temp file outside the repo): verify a `Taskfile.yml` containing `- cmd: ... / env: ...` is rejected non-zero with `Additional properties are not allowed ('env' was unexpected)`.
4. `task skill:check NAME=taskfile-authoring`, `task eval:validate`, and `task dev:install NAME=taskfile-authoring`.
5. Single final integration gate: `task format` and `task check`.

## Risks / Trade-offs

- **Vendored schema lag in `check-jsonschema` (`vendor.taskfile`)** -> `vendor.taskfile` is currently synced with Go Task 3.54 (`failfast`, `timeout`, all 31 task keys); if a future Task release introduces a brand-new key before `check-jsonschema` updates, projects can temporarily pass `--schemafile https://taskfile.dev/schema.json` until `check-jsonschema` catches up.
- **Python/`uv` requirement in non-Python consumer repos** -> `mise`'s `pypi:` backend isolates `check-jsonschema` automatically when `uv` is present, and `pre-commit` (`check-taskfile`) works independently of repo language; `SKILL.md` keeps routine edits non-disruptive so repos without it are never forced into a mid-fix migration.
- **Noisy default output on `anyOf` union errors** -> Documenting `-v` (`--verbose`) in `SKILL.md`, `Taskfile.yml`, `ci.yml`, and `references/lint-enforcement.md` ensures failures surface the exact unexpected property name (`Additional properties are not allowed`).
