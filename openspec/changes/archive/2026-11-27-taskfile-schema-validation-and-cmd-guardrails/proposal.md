# Proposal

## Why

Go Task v3 silently drops unknown YAML keys (`task --list-all`, `task --dry`, and task execution all exit `0` with no warnings), and Biome only checks YAML syntax, formatting, and duplicate keys rather than Taskfile's JSON Schema. Because `skills/taskfile-authoring/SKILL.md` enumerates root (14) and task (31) fields without documenting valid `cmds:` item fields or requiring Taskfile schema validation, agents can emit invalid command-level keys such as `env:` under `- cmd:` that pass both `biome ci` and `task` while silently leaving environment variables unset.

## What Changes

- Document the Go Task silent-drop trap and the exact allowed keys for `cmds:` item objects (`cmd:`, `task:`, `defer:`) in `skills/taskfile-authoring/SKILL.md`, along with the three valid scoping patterns for per-command `env`/`dir` (inline POSIX assignment `VAR={{.VAL | shellQuote}} cmd`, task-level `env:`, or an `internal: true` atomic subtask).
- Extend `skills/taskfile-authoring/SKILL.md` and `skills/taskfile-authoring/references/lint-enforcement.md` to pair `biome ci` with offline Taskfile JSON Schema validation (`check-jsonschema -v --builtin-schema vendor.taskfile`) for new, adopted, or hardened Taskfile setups (declaring `check-jsonschema` via the existing `mise-usage` soft handoff or `pre-commit`'s `check-taskfile` hook), while keeping routine edits non-disruptive in repos without it.
- Dogfood `check-jsonschema` in this repository (`mise.toml`, `Taskfile.yml`, and `.github/workflows/ci.yml`) to validate `Taskfile.yml` and `skills/taskfile-authoring/assets/Taskfile.local.yml` alongside `biome ci` before Task runs in CI and during `task check`.
- Add a behavioral trap case covering invalid command-level `env:`/`dir:` and Taskfile schema validation to `evals/taskfile-authoring/evals.json` and `evals/taskfile-authoring/promptfooconfig.yaml`, and refresh the dev enrollment (`task dev:install NAME=taskfile-authoring`) with a bumped skill metadata version (`0.4.0`).

## Capabilities

### New Capabilities

_(None — all requirement changes refine the existing `taskfile-authoring-skill` capability.)_

### Modified Capabilities

- `taskfile-authoring-skill`: Add Taskfile JSON Schema validation (`check-jsonschema -v --builtin-schema vendor.taskfile`) alongside Biome linting (including in independent CI enforcement), add the `cmds:` object allowed-keys / silent-drop guardrail and valid per-command `env`/`dir` scoping patterns, and expand the behavioral A/B evaluation suite to cover this trap.

## Impact

- Skill bundle: `skills/taskfile-authoring/SKILL.md` (metadata version `0.3.0` -> `0.4.0`), `skills/taskfile-authoring/references/lint-enforcement.md`, and deployed dev copy via `task dev:install NAME=taskfile-authoring` (`.agents/skills/taskfile-authoring/` and `apm.lock.yaml`).
- Evaluation suite: `evals/taskfile-authoring/evals.json` and `evals/taskfile-authoring/promptfooconfig.yaml`.
- Repository checks and CI: `mise.toml` (adds `"pypi:check-jsonschema" = "latest"`), `Taskfile.yml` (`doctor` and `check`), and `.github/workflows/ci.yml` (runs `check-jsonschema` alongside `biome ci Taskfile.yml` before `task` runs).
- Global user config (`~/.config/mise/config.toml`) is intentionally not modified.
