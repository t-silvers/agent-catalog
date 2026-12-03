# Design

## Context

An audit of `skills/taskfile-authoring/` (`v0.4.1`) against a multi-pass `dotfiles` refactor and direct Go Task `v3.54.0` (`mvdan/sh`) testing exposed two distinct failure modes:
1. **Concrete runtime inaccuracies:** `SKILL.md:67` and its evals prescribe `cd --`, which fails in `mvdan/sh` (`usage: cd [dir]`, exit `2`); `mvdan/sh` `trap` accepts `EXIT` only; static `for:` / literal `matrix:` lists do not evaluate templates; `--force` bypasses `preconditions:`; `requires.vars` accepts ambient process env vars and empty strings `""`; `CLI_ARGS` forwards into subtasks unless cleared; and `assets/Taskfile.local.yml` violates several of these rules directly.
2. **Skill-authoring failure (checklist accumulation → defensive shell bloat):** Appending defensive guardrails to `SKILL.md` without a clear idiomatic center caused agents to treat developer Taskfiles like untrusted shell scripts—over-defining `vars:`, rendering absolute `{{joinPath .TASKFILE_DIR ...}}` paths instead of relative paths, wrapping `./scripts/script.sh` and static literals in `shellQuote`, writing inline `SMOKE=1` instead of task-level `env:`, adding root `set: [errexit, nounset, pipefail]` even though Go Task already defaults to `errexit`, cargo-culting `interactive: true`, over-quoting plain YAML scalars (`dir: 'my/dir'`), wiring control flow in shell scripts instead of Task's DAG (`deps:`, `preconditions:`, `status:`, `sources:`, `dir:` auto-creation, `includes:`), and over-defending simple downloads (`mktemp`+`trap` where at most a `status:` checksum check is warranted).

Simply copying this proposal's bullets into `SKILL.md` would repeat that exact mistake. This design explicitly pairs technical accuracy with **`my-skill-creator` skill-craft gates** (`skills/my-skill-creator/SKILL.md` + `references/best-practices.md`) so the finished skill teaches idiomatic taste and progressive disclosure rather than rule-dumping.

## Goals / Non-Goals

**Goals:**
- Rewrite `skills/taskfile-authoring/SKILL.md` (`0.4.1` → `0.5.0`) around idiomatic, non-defensive Go Task authoring while keeping `SKILL.md` concise (`<= 160` lines) via progressive disclosure into 12 routed `references/*.md` guides.
- Ensure every command, trap, and bundled asset in `skills/taskfile-authoring/` is empirically valid on Go Task `v3.54.0` (`mvdan/sh`).
- Prevent "proposal-to-skill dumping" via four explicit craft checks: (1) `<= 160`-line hard cap + `best-practices.md` cut-test on every line, (2) a compact concrete idiomatic Taskfile example showing desired taste directly, (3) anti-defensiveness/restraint assertions in `evals/taskfile-authoring/` and `worktree_ab`, and (4) an independent `critic` review explicitly judging `SKILL.md` against `my-skill-creator` craft standards (not just proposal checklist coverage).
- Keep all automated checks 100% offline, model-free, and VM-free (zero new dependencies or helper scripts; reuse existing `task`, `biome`, `check-jsonschema`, `scripts/update.sh`, and `evals/worktree_ab/`).

**Non-Goals:**
- Do not run live LLM evals automatically during `task check` or CI (opt-in live flat-rate subscription evals—`task eval:run NAME=taskfile-authoring` or `task eval:worktree:run`, now `HOME`-isolated with `--preflight` and `gemini-4-hydrogen`, zero API spend—remain strictly on-demand with user approval).
- Do not change `skills/taskfile-authoring/SKILL.md`'s frontmatter `description:` (so `evals/triggers.promptfoo.yaml` stays unchanged).
- Do not hand-edit any of the 12 upstream `taskfile.dev` snapshots managed by `scripts/update.sh`.
- Do not modify `dotfiles` or other consumer repositories.

## Decisions

### 1. Skill-Craft Structure for `SKILL.md` (`<= 160` lines, Show > Tell, Defaults > Menus)
Instead of appending 15 disconnected edge-case bullets, structure `SKILL.md` in five tight sections where every paragraph must pass `my-skill-creator/references/best-practices.md`'s cut test (*"Would a strong model get this wrong without this line, and is it NOT better delegated to a routed reference file?"*):

1. **Idiomatic Go Task Posture & Restraint** (~20 lines):
   - Tasks are power-user/developer helpers and DAG nodes—keep them plain, concise, and non-defensive (skip `mktemp`+`trap` gymnastics for small static downloads; at most add a `status:` checksum/existence check).
   - **Use Task's DAG and declarative features first:** `deps:` (parallel prerequisites), sequential `- task:` (ordered stages), `preconditions:`, `status:`, `sources:`/`generates:`, `dir:` (leverages automatic directory creation for fixed dirs like `dir: build`—no `mkdir -p` needed), and `includes:` (split growing or multi-task namespaced Taskfiles into `taskfiles/<ns>.yml`).
   - **Keep commands clean and local:** Prefer relative paths and direct `./scripts/script.sh` calls (Go Task runs in `TASKFILE_DIR` by default; reserve `TASKFILE_DIR`/`ROOT_DIR`/`USER_WORKING_DIR` for cross-directory entrypoints). Avoid over-defining `vars:` for one-off paths/strings. Reference env vars directly via Go templates (`{{.HOME}}`, `{{.XDG_CACHE_HOME}}`—never shell out for env vars). Use task-level `env:` for task environment variables (noting ambient process env wins unless overridden inline). Reserve `shellQuote` for user-supplied or space/metacharacter-bearing values—never static literals or pre-quoted `{{.CLI_ARGS}}`.
   - **Script extraction restraint:** Exhaust native Task primitives (`deps:`, `vars: sh:`, `if:`, `for:`, `status:`, `internal: true` subtasks) before creating new external `.sh` files; extract a script only for multi-step stateful/control-flow shell or CI-shared logic.
   - **One compact idiomatic example (~25 lines)** embodying relative paths, direct `./scripts/...`, task-level `env:`, `dir: build`, `deps:` + `status:`/`sources:`, `{{.HOME}}`, plain unquoted YAML scalars, and selective `shellQuote`.
2. **Linting, Schema Validation, Linguist & Tooling** (~25 lines):
   - Biome default + explicit `files.includes`; `yamllint -s` coexistence (preserve `.yamllint` unchanged on routine edits; scope `rules.line-length.ignore` to Taskfiles on explicit refactors).
   - Offline `check-jsonschema -v --builtin-schema vendor.taskfile`; on routine edits without it, probe runnable execution (`check-jsonschema --version`, else `uvx check-jsonschema`, never `command -v` alone due to `mise` shims).
   - Soft handoff to `mise-usage` + Taskfile-scoped `.gitattributes` `linguist-detectable=true` + minimal `biome.json` snippet.
3. **Style & Ordering Rules Biome Does Not Check** (~15 lines):
   - Canonical 14-field root order and 31-field task order.
   - Leave valid plain YAML scalars unquoted (`dir: web`, `RELEASE_BRANCH: main`); use single quotes only when YAML syntax requires them (`'{{.MY_DIR}}'`, `'3'`, `''`, `: `, `#`, `!`).
   - Do not wrap single-line non-piped commands solely for line length; prefer `|` over `>-`.
   - Set `interactive: true` **only** when the task's own command requires direct unbuffered TTY stdin/stdout (TUIs, pagers, subprocess prompts)—not for Task's built-in `prompt:` or non-interactive wrapper tasks.
4. **High-Fragility Semantic Traps (Low-Footprint Only)** (~35 lines, 1–2 lines per bullet—no reference duplication):
   - **Variable precedence & `requires.vars`:** Constant task `vars:` blocks CLI overrides (use `default` or root `vars:`); `requires.vars` checks only presence—both ambient process env and `""` pass (use `enum:` or non-empty check when invalid).
   - **Ordering, subshells & `cmds:` object boundaries:** `deps:` is parallel vs. `cmds:` sequential; each `cmds:` entry is a separate subshell; Go Task silently drops unknown YAML keys (`cmds:` objects reject `env:`/`dir:`/`dotenv:` and `cmd:`-level `vars:`); task-level `env:`/`dotenv:`/`dir:` do not propagate to subtasks; top-level `dotenv:` is forbidden in included Taskfiles.
   - **Loops, `ref:`, and `CLI_ARGS`:** Use `ref:` for lists/maps; static `for: [...]` and literal `matrix: { K: [...] }` do not evaluate templates (use relative items + templates in `cmd:`/`if:`, or `vars:` + `for: { var: }` / `ref:`); `{{.CLI_ARGS}}` is pre-quoted per token (never `shellQuote` it) and forwards into `- task:` unless cleared via `vars: { CLI_ARGS: '' }` (`{{.CLI_ARGS_LIST}}` for indexing).
   - **`--force`, `preconditions:`, `status:`, and `dir:`:** `--force` is meant for `status:`/`sources:` staleness yet also skips `preconditions:`—use `preconditions:` for normal prerequisites, avoid `--force` on non-idempotent tasks, and put truly irreversible guards in `cmds:`. Leverage `dir:` auto-creation for fixed dirs; validate user-supplied paths explicitly instead of passing them to `dir:`.
   - **`mvdan/sh`, `set:`, and `vars: sh:`:** Omit root `set:` by default—Go Task already runs `errexit` on single and multi-line commands (add `set: [pipefail]` locally only on pipes); `mvdan/sh` `cd` accepts no flags (`--`) and treats `-` as `OLDPWD` (prefer subcommand path flags like `git -C`, normalized `cd`, or POSIX `sh -c 'cd -- "$1" && ...'`), and `trap` accepts `EXIT` only; keep `vars: sh:` read-only (runs during `--dry` and caches run-wide by command string).
5. **Local Dev Chores (`Taskfile.local.yml`) & 12-File Reference Routing** (~30 lines):
   - Imperative cue to `assets/Taskfile.local.yml` and `assets/watch-ci.sh`.
   - Single-target routing table covering all 12 upstream `taskfile.dev` snapshots + `references/lint-enforcement.md`.

### 2. Expand Upstream Documentation Updater (8 → 12 Snapshots)
Add 4 verified (`200 OK`) upstream `taskfile.dev` guides to `skills/taskfile-authoring/scripts/update.sh`:
- `environment.md:docs/guide/environment.md`
- `arguments.md:docs/guide/arguments.md`
- `required-variables.md:docs/guide/required-variables.md`
- `errors-and-cleanup.md:docs/guide/errors-and-cleanup.md`
Keep `references/lint-enforcement.md` hand-authored and untouched; confirm root `biome.json` continues excluding `!skills/taskfile-authoring/references/*.md` while re-including `lint-enforcement.md`.

### 3. Exemplar Starter Asset (`assets/Taskfile.local.yml`)
Rewrite `assets/Taskfile.local.yml` so it practices what `SKILL.md` preaches:
- Direct relative `./.github/scripts/watch-ci.sh {{.CLI_ARGS}}` (no redundant `WATCH_CI_SCRIPT` var or `shellQuote` on a static repo path).
- Do not shadow ambient `CI_WORKFLOW` via root `vars: CI_WORKFLOW: ''` + `env:`: let ambient `CI_WORKFLOW` pass through cleanly to `./.github/scripts/watch-ci.sh` (or map `{{.CI_WORKFLOW | default ""}}` only when explicitly passed via `task ci:watch CI_WORKFLOW=...`).
- `interactive: true` only on `ci:watch` (not on `release` or `release:publish` solely for `prompt:`).
- Clean-tree, non-empty `TAG` (`test -n {{.TAG | shellQuote}}`, guarding against `requires.vars` passing `""`), and duplicate-tag checks in `cmds:` (`--force`-safe) rather than `preconditions:`.
- `vars: { CLI_ARGS: '' }` on `- task: check` and `- task: ci:watch`.
- Plain unquoted YAML scalars wherever valid.

### 4. Behavioral Evals + Anti-Defensiveness / Restraint Fixture
- Update `evals/taskfile-authoring/{evals.json,promptfooconfig.yaml}`:
  - Refresh stale pre-`agent-models/v1` header comments (`task eval:run NAME=taskfile-authoring`).
  - Replace broken `cd --` assertions with `mvdan/sh`-safe assertions, and ensure all rubrics follow our Round 1–3 Promptfoo lessons (zero baseline context leakage, plain-text-safe rubrics that never demand tool execution, non-over-packed conjunctive assertions).
  - Add 2 focused eval cases: (a) **idiomatic restraint & Task DAG** (testing relative paths, `./scripts/...`, task-level `env:`, `{{.HOME}}`, unquoted plain scalars, `dir:` auto-creation, `status:`/`deps:`, omitting root `set:`, selective `shellQuote`, and `includes:` suggestion for large namespaced files), and (b) **`mvdan/sh` / static `for:` / `--force` / `requires.vars` / `CLI_ARGS` isolation / `yamllint -s` coexistence**, plus extend `doc-routing-selectivity` across the 4 newly added references (`environment.md`, `arguments.md`, `required-variables.md`, `errors-and-cleanup.md`).
- Add 1 compact offline `worktree_ab` fixture `evals/worktree_ab/fixtures/taskfile-idiomatic-dag-and-traps/` (reusing the existing `worktree_ab` harness; existing `taskfile-cli-var-and-dir-safety/reference/apply.py` already uses valid POSIX `sh -c 'cd -- "$1" ...'`, and `evals/test_worktree_ab.py` discovers new fixtures dynamically via `assertGreaterEqual(..., 5)`):
  - Exercises live Go Task `v3.54.0` execution on static-vs-var `for:` templating, `CLI_ARGS` subtask clearing, `mvdan/sh`-safe user `TARGET_DIR` (failing if missing without creating it), `dir:` auto-creation + `status:` skip, task-level `env:`, and `biome ci` + `check-jsonschema` validation—plus oracle checks rejecting root `set:` cargo-culting and `cd --`.

### 5. Dedicated `agent-roles@0.2.0` Skill-Craft & Eval Audit Before Completion
During apply, after drafting `SKILL.md`, updating `assets/` + `evals/`, and running deterministic offline checks, generate `agent-kit review-bundle --role critic` and invoke our newly deployed `agent-roles@0.2.0` `critic` (`Model="pro"`, escalating to `Model="inherit"` only on the 3 objective triggers) briefed with `skills/my-skill-creator/SKILL.md`, `skills/my-skill-creator/references/best-practices.md`, verified Go Task `v3.54.0` host facts, and objective receipts. Under `critic`'s `Plans, skills & rules` lens (`>= 80` confidence gate, `Checked:`, disposable-`$TMPDIR` `Verification Probes` handed to `verifier` if needed), audit:
- Proposal-dumping / bloat (`> 160` lines or duplicating routed `references/*.md`),
- Any rule phrasing likely to induce defensive shell boilerplate, over-quoting, or cargo-cult flags,
- Contradictions between `SKILL.md`, `assets/Taskfile.local.yml`, and `evals/taskfile-authoring/`, and Promptfoo anti-leakage / plain-text rubric hygiene.

*(Optional post-apply palate validation: with user approval, run on-demand `HOME`-isolated `task eval:run NAME=taskfile-authoring` or `task eval:worktree:run`—now backed by `--preflight` and `gemini-4-hydrogen`—before archiving.)*

## Risks / Trade-offs

- **Risk:** Tightening `SKILL.md` to `<= 160` lines could accidentally drop a subtle existing spec invariant (e.g., 31-field canonical order, `cmds:` allowed keys, included `dotenv:`). → **Mitigation:** Cross-check the rewritten `SKILL.md` against every requirement in `openspec/specs/taskfile-authoring-skill/spec.md` + the delta spec AND all `evals/taskfile-authoring/` assertions.
- **Risk:** Removing over-defensive guidance could cause agents to forget `shellQuote` on genuinely unsafe user-supplied values. → **Mitigation:** Keep `shellQuote` explicitly required for user-supplied/metacharacter-bearing values (verified by existing `taskfile-cli-var-and-dir-safety` oracle!) while explicitly contrasting against static repo paths/literals.

## Verification Plan

1. Targeted: `bash -n skills/taskfile-authoring/scripts/update.sh`, `sh -n skills/taskfile-authoring/assets/watch-ci.sh`, `wc -l skills/taskfile-authoring/SKILL.md` (`<= 160`), `biome ci skills/taskfile-authoring/assets/Taskfile.local.yml evals/taskfile-authoring/evals.json evals/taskfile-authoring/promptfooconfig.yaml`, `check-jsonschema -v --builtin-schema vendor.taskfile skills/taskfile-authoring/assets/Taskfile.local.yml`, `task skill:check NAME=taskfile-authoring`, `task eval:worktree:check`, and `task eval:validate`.
2. Skill-craft review: independent read-only `critic` pass auditing `SKILL.md` against `my-skill-creator` craft standards and anti-defensiveness (not merely proposal compliance).
3. Integration: `task catalog:build`, `task dev:install NAME=taskfile-authoring`, and one final offline `task check` (`openspec validate --all --strict`, `skill-scanner`, `apm audit --ci`).
