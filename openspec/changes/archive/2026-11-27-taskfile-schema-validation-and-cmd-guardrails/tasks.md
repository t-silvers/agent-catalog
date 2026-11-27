# Tasks

## 1. Repository Schema-Validation Dogfooding

- [x] 1.1 Add `"pypi:check-jsonschema" = "latest"` to `mise.toml` (leaving `~/.config/mise/config.toml` untouched), run `mise install`, and verify `mise exec -- check-jsonschema --version` succeeds.
- [x] 1.2 Add `check-jsonschema --version` to `doctor` and `check-jsonschema -v --builtin-schema vendor.taskfile Taskfile.yml skills/taskfile-authoring/assets/Taskfile.local.yml` right after `biome ci .` in `check` in `Taskfile.yml`, then verify the command passes on both repo Taskfiles and rejects a temporary `Taskfile.yml` containing `env:` under `- cmd:` with `Additional properties are not allowed ('env' was unexpected)`.
- [x] 1.3 Add `check-jsonschema -v --builtin-schema vendor.taskfile Taskfile.yml` right after `biome ci Taskfile.yml` (before `task doctor`) in `.github/workflows/ci.yml` without adding `pypi:check-jsonschema` to `MISE_DISABLE_TOOLS`, and verify `biome ci .github/workflows/ci.yml` passes.

## 2. Skill Guidance and Independent Lint Reference

- [x] 2.1 Update `skills/taskfile-authoring/SKILL.md` (bumping `metadata.version` to `"0.4.0"`) to pair `biome ci` with `check-jsonschema -v --builtin-schema vendor.taskfile` (using the `mise-usage` soft handoff for `pypi:check-jsonschema` or `pre-commit`'s `check-taskfile` hook, with opportunistic validation and non-disruptive recommendations on routine edits), document the Go Task silent-drop trap and exact allowed keys for `cmd:`, `task:`, and `defer:` items under `cmds:` (explicitly excluding `env`, `dir`, `dotenv`, and `cmd:`-level `vars`), and document the three valid scoping patterns (inline POSIX prefix `VAR={{.VAL | shellQuote}} cmd`, task-level `env:`/`dir:`, or `internal: true` atomic subtasks), then verify with `task skill:check NAME=taskfile-authoring`.
- [x] 2.2 Update `skills/taskfile-authoring/references/lint-enforcement.md` to pair `check-jsonschema -v --builtin-schema vendor.taskfile` with `biome ci` as a strictly data-only trusted CI check, and verify `biome ci skills/taskfile-authoring/references/lint-enforcement.md` passes.

## 3. Behavioral Eval Coverage and Dev Enrollment

- [x] 3.1 Add the `cmd-schema-and-env-scoping` trap case (diagnosing/fixing `env:` under `- cmd:`, passing `vars:` instead of `env:` on `- task:`, explaining silent key drops, and pairing `biome ci` with `check-jsonschema -v --builtin-schema vendor.taskfile`) to `evals/taskfile-authoring/evals.json` and `evals/taskfile-authoring/promptfooconfig.yaml`, then verify `task skill:check NAME=taskfile-authoring` and `task eval:validate` pass with zero model calls.
- [x] 3.2 Refresh the dev enrollment via `task dev:install NAME=taskfile-authoring` and verify `.agents/skills/taskfile-authoring/SKILL.md` matches `skills/taskfile-authoring/SKILL.md`.

## 4. Final Integration

- [x] 4.1 Run `task format` and `task check` once and verify all formatting, Taskfile schema validation, catalog, skill, security, OpenSpec, and APM checks pass cleanly.

## Workflow follow-up

- Run `task eval:run NAME=taskfile-authoring` on demand if live A/B verification of the new trap case is requested.
- Archive the change (`openspec-archive-change` / `openspec-sync-specs`) once reviewed and verified.
