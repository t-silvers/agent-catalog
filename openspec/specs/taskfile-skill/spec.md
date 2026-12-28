# taskfile-skill Specification

## Purpose

Define the idiomatic Go Task authoring posture, offline-safe DAG and freshness practices, schema and linter integration, v3 semantic traps, local-chore assets, and topic-routed offline references for the `taskfile` Agent Skill.

## Requirements

### Requirement: Idiomatic Go Task posture and inline-shell ceiling

`.apm/skills/taskfile/SKILL.md` SHALL keep Taskfiles declarative and non-defensive: using native Task primitives and relative paths, extracting heredocs, stateful `mktemp`/`trap` sandboxes, or complex shell blocks into executable `./scripts/` files, avoiding defensive wrappers around static cleanups, and invoking local JS/TS binaries offline-safely instead of bare `npx`.

#### Scenario: Keep cleanup tasks plain and extract stateful shell to scripts

- **WHEN** a user asks for a disposable-directory cleanup task alongside a sandboxed test or shim-install task
- **THEN** the agent writes direct `rm -rf` commands for known disposable paths, extracts heredoc/sandbox plumbing into executable `./scripts/` files, and invokes local binaries via `./node_modules/.bin/` or `npm exec --no --`.

### Requirement: Offline-safe verification DAGs, freshness, and honest destructive prompts

`.apm/skills/taskfile/SKILL.md` SHALL keep network or environment-mutating installs out of `deps:` on read-only verification tasks, guide reliable `sources:`/`generates:` freshness (concrete entrypoints, manifests, omitting `run: once` when rebuilds follow `clean`), distinguish `status:` from `if:` and idempotent commands, and require destructive prompts and summaries to list every deleted path accurately.

#### Scenario: Decouple installs from checks and configure reliable build freshness

- **WHEN** an agent wires `install`, `build`, `lint`, `check`, and `uninstall` tasks in a repository
- **THEN** verification tasks stay offline (using explicit `install` tasks and fast read-only preconditions), `build` tracks concrete entrypoints without `run: once` rebuild traps, and destructive tasks disclose every deleted path before irreversible commands run.

### Requirement: Offline schema validation, opt-in linting, Linguist, and mise handoff

`.apm/skills/taskfile/SKILL.md` SHALL require `check-jsonschema -v --builtin-schema vendor.taskfile` when adopting or hardening Taskfiles (consolidating multi-Taskfile validation with `method: none`, `sources:`, and `for: sources`), treat Biome YAML linting as opt-in while respecting existing `yamllint` repos, scope `.gitattributes` `linguist-detectable=true` strictly to Taskfiles, and hand off `mise.toml` edits to `mise` when available.

#### Scenario: Adopt Taskfile checks without forcing unrelated linters

- **WHEN** an agent adds Taskfile validation to a standard Python repo, a Biome-enabled repo, or an existing `yamllint` repo
- **THEN** it wires offline `check-jsonschema -v --builtin-schema vendor.taskfile`, adds Biome only where opted in, preserves passing `yamllint` on routine edits, scopes Linguist rules to Taskfiles, and defers `mise.toml` changes to `mise` when available.

### Requirement: Taskfile style conventions and high-fragility v3 semantics

`.apm/skills/taskfile/SKILL.md` SHALL document canonical root/task ordering, plain YAML scalars, wrapped `summary: |`, and scoped `interactive: true`, alongside fragile Go Task v3 traps: silent unknown-key drops in `cmds:`, non-propagating task `env:`/`dotenv:`/`dir:`, forbidden top-level `dotenv:` in includes, `--force` bypassing `preconditions:`, `CLI_ARGS` quoting/forwarding, static loops, `requires.vars`, and `mvdan/sh` quirks.

#### Scenario: Avoid silent-drop and propagation traps in multi-task workflows

- **WHEN** an agent passes environment values into called subtasks, uses `dotenv:` with included files, guards irreversible steps, or forwards `CLI_ARGS`
- **THEN** it maps `vars:` into each subtask's `env:` (never placing `env:` on `- cmd:` or `- task:`), keeps top-level `dotenv:` in root `Taskfile.yml`, puts irreversible guards in `cmds:` rather than `--force`-bypassed `preconditions:`, and passes `{{.CLI_ARGS}}` without `shellQuote` (clearing `CLI_ARGS: ''` on subtasks that should not inherit caller flags).

### Requirement: Optional local dev chores and bundled starter assets

`.apm/skills/taskfile/SKILL.md` SHALL document the optional gitignored `Taskfile.local.yml` pattern for single-maintainer repos—noting that public or shared repos preferring a strict shipping/local boundary should keep personal helpers in global `mise` tasks or invoke `task -t Taskfile.local.yml` directly—and SHALL bundle idiomatic starter assets at `assets/Taskfile.local.yml` and executable `assets/watch-ci.sh`.

#### Scenario: Choose the right local-chore boundary and starter assets

- **WHEN** a user asks to add personal release or CI-watch tasks without polluting committed contributor workflows
- **THEN** the agent points to the bundled `assets/Taskfile.local.yml` and `assets/watch-ci.sh` starters and distinguishes single-maintainer optional includes from strict public-repo separation.

### Requirement: Progressive-disclosure SKILL.md and topic-routed offline references

`.apm/skills/taskfile/SKILL.md` SHALL stay concise (`<= 160` lines) via a task-to-doc routing table pointing to flat topic snapshots under `references/` (plus hand-authored `references/lint-enforcement.md`), refreshed atomically by executable `scripts/update.sh` with root-relative links rewritten to `https://taskfile.dev/...`.

#### Scenario: Refresh offline Taskfile references without overwriting hand-authored docs

- **WHEN** a maintainer runs `.apm/skills/taskfile/scripts/update.sh`
- **THEN** it refreshes the upstream `taskfile.dev` snapshots atomically with canonical HTTPS links while leaving `references/lint-enforcement.md` untouched.
