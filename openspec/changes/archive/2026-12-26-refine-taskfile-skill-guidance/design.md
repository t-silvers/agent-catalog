# Design

## Context

See `proposal.md` for motivation and observed failure modes. `.apm/skills/taskfile/SKILL.md` is currently 130 lines (~14.4 KB) and governed by `openspec/specs/taskfile-skill/spec.md`, which mandates a `<= 160` line progressive-disclosure budget, a compact idiomatic example, and zero duplication of the 12 routed files in `.apm/skills/taskfile/references/`.

The current file packs multiple unrelated concerns into long 100–140-word bullets (notably lines 16, 17, 19, and 89–94), which obscured core restraint rules while giving prominent bold lead-ins to rules that agents over-applied (`Exhaust native primitives before extracting scripts`, `apm:install` -> `apm:check` in `deps:`).

## Goals / Non-Goals

**Goals:**
- Restructure `.apm/skills/taskfile/SKILL.md` so the highest-leverage rules (inline-shell ceiling, non-defensive restraint, offline-safe DAGs, `summary: |` formatting, reliable freshness) appear cleanly at the top of their sections without exceeding the `<= 160` line budget.
- Eliminate the specific phrasing traps that caused inline heredoc/sandbox bloat, `npm ci` in offline `deps:`, defensive `clean:dir` allowlists, and unwrapped single-line `summary:` values.
- Preserve every existing requirement in `openspec/specs/taskfile-skill/spec.md` (Biome opt-in, `check-jsonschema`, `mise` soft handoff, `.gitattributes`, 14/31 field order, `env:`/`dotenv:` non-propagation, `cmds:` key boundaries, `Taskfile.local.yml` assets, and 13-row reference routing table).

**Non-Goals:**
- Editing `.apm/skills/taskfile/references/*`, `.apm/skills/taskfile/assets/*`, or `.apm/skills/taskfile/scripts/update.sh`.
- Adding a long standalone checklist section (existing spec explicitly favors clear defaults and a compact example over exhaustive checklists, and line budget is capped at `<= 160`).
- Modifying any consumer repository's `Taskfile.yml`.

## Decisions

### 1. Reorganize `SKILL.md` into five tight sections within ~145–155 lines

Planned structure for `.apm/skills/taskfile/SKILL.md`:
1. **`## Idiomatic Go Task Posture & Script Extraction`** — Lead immediately with the **inline-shell ceiling** (extract heredocs/file generators, stateful `mktemp`/`trap` sandboxes, atomic temp-file-and-move installs, and non-trivial control-flow blocks into `./scripts/*.sh`), then **non-defensive restraint** (plain `rm -rf` for static repo paths; no `clean:dir` + `enum` + `status:` + symlink-guard theater), **respect existing interfaces** (with compact sub-bullets for Python `ruff`/`ty`/`tests/` and multi-file `:ref:*` includes), **local/direct commands** (relative paths, minimal `vars:`, `{{.ENV}}`, `env:`, selective `shellQuote`, offline-safe `./node_modules/.bin/<tool>` / `npm exec --no`), and an updated **compact YAML example** modeling `summary: |` with wrapped lines alongside `./scripts/...` delegation.
2. **`## DAG Hygiene, Offline Safety & Freshness`** — Dedicated compact section separating:
   - Offline/read-only verification DAG rules (no network/mutating `npm ci`/`mise install` in `deps:` of `lint`/`test`/`check`/`doctor`/`build`; use explicit `install` + read-only `preconditions:`; `mise exec --` after `mise install`; don't couple `.task/`-cached installs with `clean` deleting `.task/`).
   - Build freshness (`generates:` concrete entrypoints, manifest `sources:`, clean stale outputs, avoid `run: once` on tasks that must re-run after `clean`, custom `TASK_TEMP_DIR`).
   - `status:` vs. `if:` vs. idempotent commands (`label:` on looped `status:` tasks).
   - Public API symmetry (public consistently namespaced `lint:*` tasks, no redundant `- task:` calls or duplicate compiler passes, accurate destructive `prompt:`/`summary:` disclosures and ordering).
3. **`## Linting, Schema Validation, Linguist & Tooling`** — Preserve all 5 numbered rules and the compact `biome.json` snippet verbatim in substance while tightening prose where helpful for the line budget.
4. **`## Style & Ordering Rules Biome Does Not Check`** — Keep 14-field root order, 31-field task order, plain YAML scalars, and scoped `interactive: true`; explicitly add **`summary: |` with wrapped prose lines (~80–100 chars)** contrasted directly against **unwrapped single-line non-piped commands**, plus accurate destructive `prompt:`/`summary:` disclosures.
5. **`## High-Fragility Semantic Traps`** — Keep all existing traps (`vars:` precedence / `requires.vars`, `cmds:` allowed keys, non-propagating `env:`/`dotenv:`/`dir:` & included `dotenv:`, `ref:` / static loops / `CLI_ARGS`, `--force` / `preconditions:` / `dir:`, `mvdan/sh` / `set:` / `vars: sh:`) split into crisper bullets, adding:
   - `{{.CLI_ARGS | default "<files>"}}` dropping defaults when flags are forwarded,
   - `mvdan/sh` `trap EXIT` missing `SIGINT`/`SIGTERM` (plus hermetic test env isolation),
   - root `vars:` referenced by `requires.vars.enum` remaining CLI-overridable,
   - symlink-following `> target` overwrites in install tasks, and
   - unset `{{.HOME}}` resolving empty in `dir:`/`rm`.
6. **`## Optional Local Dev Chores`** + **`## Reference Routing`** — Preserve unchanged.

**Alternatives considered:**
- *Appending a new "Pre-Finish Checklist" section*: Rejected because it would repeat rules already stated above, violate the existing spec's explicit rule against exhaustive checklists, and risk pushing `SKILL.md` past the 160-line ceiling.
- *Moving DAG/offline guidance into a new `references/` file*: Rejected because agents rarely open optional reference files during routine Taskfile refactors; high-frequency failure modes (inline shell bloat, offline `deps:`, `summary: |`, `generates:` globs) belong directly in `SKILL.md`.

### 2. Replace the `apm:install` -> `apm:check` example with an offline-safe DAG framing

The current line 17 example (`avoid duplicating setup commands such as apm install --frozen across apm:install and apm:check`) proved misleading because agents extrapolated it to putting network-requiring `npm ci` inside `deps:` of `lint`/`build`/`test`. We will reframe that guidance to distinguish **offline/local prerequisites** (e.g., `build` before `test` or read-only `preconditions:`) from **network/mutating installs** (kept in explicit `install` tasks).

### 3. Version bump and catalog republishing

Bump `metadata.version` in `.apm/skills/taskfile/SKILL.md` from `"0.7.0"` to `"0.8.0"`, then run the standard catalog pipeline (`task pack`, `apm install`, `task format`, `task check`, `task apm:check`, `task pack:check`) to sync `marketplace.json`, `.agents/skills/taskfile/SKILL.md`, and `apm.lock.yaml`.

## Risks / Trade-offs

- **Line-budget pressure (`<= 160` lines)** -> Mitigate by trimming redundant phrasing in existing sections and keeping bullets crisp rather than adding narrative prose or checklists; verify exact line count (`wc -l`) during implementation.
- **Over-correcting script extraction on trivial 2-line commands** -> Mitigate by stating concrete triggers (heredocs/file generators, `mktemp`/`trap` sandboxes, atomic installs, non-trivial control flow) while explicitly keeping simple 1–2 line commands and native primitives (`dir:`, `env:`, `for:`, `if:`) inline.
- **Public-repo safety / lint regressions** -> Mitigate by keeping examples generic (no host paths, private URLs, or project-specific names) and running `task check` (which executes `./.github/scripts/lint-skills.py`, `biome ci`, `check-jsonschema`, `mise fmt --check`, and `openspec validate --all --strict`).
