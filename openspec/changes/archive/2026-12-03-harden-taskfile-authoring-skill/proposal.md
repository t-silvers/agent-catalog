# Proposal

## Why

A multi-pass real-world `Taskfile.yml` refactor in `dotfiles`—audited against Go Task `v3.54.0` (`mvdan/sh`)—revealed that `skills/taskfile-authoring/` (`v0.4.1`) not only contains runtime inaccuracies (`cd --` fails in `mvdan/sh`; `assets/Taskfile.local.yml` puts safety checks in `--force`-bypassed `preconditions:` and leaks `CLI_ARGS`), but also induces overly defensive, shell-script-heavy Taskfiles: agents over-define variables, render absolute `TASKFILE_DIR` paths instead of relative paths, wrap `./scripts/script.sh` and fixed literals in redundant `shellQuote`, duplicate `SMOKE=1` inline instead of task-level `env:`, add root `set: [errexit, nounset, pipefail]` even though Go Task already defaults to `errexit`, cargo-cult `interactive: true`, ignore Task DAG primitives (`deps:`, `preconditions:`, `status:`, `sources:`, `dir:` auto-creation, `includes:` namespace splitting), and misquote plain YAML scalars.

## What Changes

- **Recenter `SKILL.md` (`0.4.1` → `0.5.0`) on idiomatic, non-defensive Go Task authoring rather than rule-dumping:**
  - Teach Go Task's native DAG and developer-helper posture (`deps:`, `preconditions:`, `status:`, `sources:`/`generates:`, `dir:` auto-creation for fixed dirs vs. validation for user paths, splitting large/namespaced Taskfiles via `includes:`), relative paths and direct `./scripts/script.sh` invocation, minimal `vars:`, selective `shellQuote` (only for user-supplied or space/metacharacter-bearing values), direct `{{.ENV_VAR}}` template reads (never shelling out for env vars), task-level `env:` (with its ambient-env precedence caveat), plain unquoted YAML scalars (single quotes only when YAML syntax requires them), and accurate `interactive: true` scoping.
  - Fix `mvdan/sh` and Go Task `v3.54.0` semantic traps concisely without bloating `SKILL.md`: `cd` rejects flags including `--` and treats `-` as `OLDPWD`; `trap` supports `EXIT` only; static `for:` and literal `matrix:` lists are not template-evaluated; `--force` is for `status:`/`sources:` staleness yet also skips `preconditions:`; `requires.vars` accepts ambient env vars and empty strings `""`; root `set:` is rarely needed (`errexit` is already on—use command-level `set: [pipefail]` only on pipes); `vars: sh:` runs eagerly (including `--dry`) and caches run-wide by command string; `CLI_ARGS` is pre-quoted per token and forwards to subtasks unless cleared with `vars: { CLI_ARGS: '' }`.
  - Reconcile `yamllint -s` + `line-length` coexistence (keep `.yamllint` unchanged on routine edits; scope `rules.line-length.ignore` to Taskfiles on explicit refactors) and runnable `check-jsonschema --version` / `uvx` probing under `mise` shims.
- **Expand upstream documentation snapshots and routing (`scripts/update.sh`):** Extend `skills/taskfile-authoring/scripts/update.sh` from 8 → 12 official `taskfile.dev` guides by adding `arguments.md`, `required-variables.md`, `errors-and-cleanup.md`, and `environment.md` (preserving hand-authored `references/lint-enforcement.md`), keeping `SKILL.md` concise (`<= 160` lines) via genuine progressive disclosure instead of duplicating reference docs.
- **Harden and simplify bundled `assets/Taskfile.local.yml` (and audit `assets/watch-ci.sh`):** Make `Taskfile.local.yml` an exemplar of the updated skill (relative `./.github/scripts/watch-ci.sh`, no over-defined vars or redundant quotes, clean `CI_WORKFLOW` ambient-env handling, `interactive: true` only on `ci:watch`, `--force`-safe release + non-empty `TAG` guards in `cmds:`, and `CLI_ARGS: ''` isolation on internal subtasks).
- **Add skill-craft quality gates and anti-bloat evals:** Enforce `my-skill-creator` craft discipline (compact `<= 160`-line budget, concrete idiomatic example, cut-test against redundancy, dedicated `agent-roles@0.2.0` `critic` craft review under the `Plans, skills & rules` lens) and expand `evals/taskfile-authoring/` (with anti-leakage, plain-text-safe Promptfoo hygiene) + one offline `worktree_ab` fixture to test both runtime traps (removing broken `cd --`) and idiomatic non-defensive authoring (restraint against over-quoting, root `set:`, absolute paths, and shell-wired control flow).

## Capabilities

### New Capabilities

### Modified Capabilities
- `taskfile-authoring-skill`: Update idiomatic authoring/style posture, `yamllint` coexistence, runnable `check-jsonschema` probing, Go Task `v3.54.0` / `mvdan/sh` traps, 12-file upstream reference updater/routing, starter `Taskfile.local.yml` contract, and behavioral + runtime worktree A/B evaluation coverage (including anti-defensiveness/restraint checks and `my-skill-creator` craft gates).

## Impact

- `skills/taskfile-authoring/SKILL.md`, `skills/taskfile-authoring/scripts/update.sh`, 12 refreshed snapshots under `skills/taskfile-authoring/references/` (excluding hand-authored `lint-enforcement.md`), `skills/taskfile-authoring/assets/Taskfile.local.yml`, and `skills/taskfile-authoring/assets/watch-ci.sh`.
- `evals/taskfile-authoring/evals.json`, `evals/taskfile-authoring/promptfooconfig.yaml`, and one new offline fixture under `evals/worktree_ab/fixtures/`.
- Generated catalog metadata (`marketplace.json`, `apm.lock.yaml`) refreshed via `task catalog:build` and `task dev:install NAME=taskfile-authoring`.
