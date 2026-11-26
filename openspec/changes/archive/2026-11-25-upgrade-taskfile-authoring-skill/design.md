# Design

## Context

See `proposal.md` for motivation and `specs/` for behavioral requirements. `skills/taskfile-authoring/` currently has a 94-line `SKILL.md`, a hand-maintained 40-line `references/schema.md`, an 8-line `references/lint-enforcement.md`, and no `scripts/update.sh` or `assets/`. `evals/taskfile-authoring/` contains 3 legacy `evals.json` cases and no Promptfoo A/B suite. `Taskfile.yml` already discovers `skills/*/scripts/update.sh` via `task update` and runs Biome, `skills-ref`, `evals/check-skill.py`, `skill-scanner`, `openspec validate`, and `apm audit` via `task check`.

## Goals / Non-Goals

**Goals:**
- Make Biome the explicit default linter/formatter for projects using Go Task while keeping `taskfile-authoring` cleanly decoupled from `mise-usage`.
- Eliminate style ambiguity in `SKILL.md` (unambiguous 31-field total order, anti-wrapping guardrail for single-line non-piped commands, `|` over `>-` preference).
- Ground Task semantics and style guidance in topic-split official `taskfile.dev` Markdown snapshots refreshed by a simple shell `scripts/update.sh`.
- Ship reusable, Biome-clean starter assets for optional gitignored `Taskfile.local.yml` chores.
- Replace legacy evals with a focused 2-arm Promptfoo A/B suite (`baseline` vs `with-skill`).

**Non-Goals:**
- Hard-coupling `taskfile-authoring` to `mise-usage` via a HYBRID `apm.yml` dependency or duplicating `mise.toml` pinning/backend rules in a `mise.toml` asset.
- Bundling the large `reference/schema.md` (1,067L) or `reference/templating.md` (860L) pages offline (keep direct HTTPS links for rare deep lookups).
- Running live LLM Promptfoo evaluations during `task check` or CI.

## Decisions

### 1. Symmetric soft handoff to `mise-usage` and inline `biome.json`
- **Tool declaration boundary:** `SKILL.md` owns `biome.json` rules, `biome ci` / `biome format --write` commands, and CI ordering. For adding `task` and `biome` binaries, `SKILL.md` instructs agents to follow `mise-usage` when the project uses `mise` and `mise-usage` is available, with a standalone fallback to the repo's existing `[tools]` convention in `mise.toml` or its non-`mise` tool manager.
- **Inline `biome.json` vs `assets/biome.json`:** Keep the ~18-line minimal `biome.json` inline in `SKILL.md` (using `taskfiles/**/*.yml` as the conventional directory for split included Taskfiles) rather than adding a tiny extra asset file; agents read `SKILL.md` directly and need to merge those keys into existing project `biome.json` files (including the explicit `files.includes` guardrail avoiding frontmatter-bearing Markdown and nested fixture roots).
- **GitHub Linguist `.gitattributes`:** Because Linguist has no `Task` language and classifies `YAML` as `type: data` (excluded from language stats), document a concise `.gitattributes` snippet scoped to `Taskfile.yml`, `Taskfile.*.yml`, and `taskfiles/**/*.yml` (`linguist-detectable=true`), explicitly warning against blanket `*.yml`. Also add `.gitattributes` to this repository.
- **Alternatives considered:**
  - Bundling a `mise.toml` snippet asset (`biome = "latest"`): rejected because hardcoding `"latest"` conflicts with `mise-usage`'s read-only global-config alignment and pinning rules, and does not fit non-`mise` repos.
  - Adding an APM transitive dependency on `mise-usage`: rejected because install-time co-location still requires prompt-time handoff wording and forces `mise-usage` onto non-`mise` repos.

### 2. Unambiguous 31-field task order and custom style rules
Establish one total canonical order over all 31 official Go Task v3 task fields (verified against `https://taskfile.dev/schema.json` and aligned with root `vars`, `env`, `dotenv` ordering):

```text
desc, summary, aliases, label, prefix, internal, silent, interactive, prompt,
dir, platforms, watch, method, run, failfast, ignore_error, set, shopt,
vars, env, dotenv, requires, preconditions, if, sources, generates,
use_gitignore, status, deps, cmd, cmds
```

Pair this with two explicit anti-drift rules that Biome does not enforce:
- Do not wrap single-line, non-piped commands solely for line length (guards against agents inserting `\` continuations or `>-` folds).
- Prefer literal block scalars (`|`, or `|-` when trailing newlines break a value) over folded block scalars (`>-`) wherever interchangeable.

### 3. Topic-split upstream `taskfile.dev` snapshots via simple shell `update.sh`
Replace static `references/schema.md` with 8 official Markdown pages fetched via `skills/taskfile-authoring/scripts/update.sh`:

| Local file | Upstream URL |
|---|---|
| `agents.md` | `https://taskfile.dev/agents.md` |
| `styleguide.md` | `https://taskfile.dev/docs/styleguide.md` |
| `variables.md` | `https://taskfile.dev/docs/guide/variables.md` |
| `dependencies.md` | `https://taskfile.dev/docs/guide/dependencies.md` |
| `loops.md` | `https://taskfile.dev/docs/guide/loops.md` |
| `conditional-execution.md` | `https://taskfile.dev/docs/guide/conditional-execution.md` |
| `up-to-date.md` | `https://taskfile.dev/docs/guide/up-to-date.md` |
| `includes.md` | `https://taskfile.dev/docs/guide/includes.md` |

- **Why:** Inspection of all 8 pages confirms only root-relative links (`](/...)`) and zero non-root relative links, so a single `sed 's|](/|](https://taskfile.dev/|g'` pass makes every snapshot pass `evals/check-skill.py` cleanly. Retain hand-authored `references/lint-enforcement.md` untouched by `update.sh`.
- **Biome alignment:** Update `biome.json` to exclude fetched snapshots (`!skills/taskfile-authoring/references/*.md`), re-include `skills/taskfile-authoring/references/lint-enforcement.md`, and include `skills/taskfile-authoring/assets/Taskfile.local.yml` so the bundled Taskfile asset is always Biome-checked.

### 4. Bundled optional local-chore assets (`Taskfile.local.yml` and `watch-ci.sh`)
- **Justification for new asset files:** Personal/dev workflow helpers (`ci:watch`, `release`, `release:dry-run`) involve non-trivial `gh` polling logic, clean-tree preconditions, and optional-include structure that are cleaner to copy and parameterize than regenerate from prose.
- **Design:**
  - `skills/taskfile-authoring/assets/Taskfile.local.yml`: conforms strictly to our Biome config, 31-field total order, unbroken single-line commands, and `|` block scalars; defines parameterized `ci:watch` and `release*` tasks (with `VERSION` via `requires` or `default` and `shellQuote`).
  - `skills/taskfile-authoring/assets/watch-ci.sh`: ~20-line portable POSIX `sh` script waiting on `gh run list --commit "$sha"` and running `gh run watch` / `gh run view --log-failed` (generalized from proven personal workflow without hardcoded repo names).
  - `SKILL.md` documents wiring via `includes: { local: { taskfile: ./Taskfile.local.yml, optional: true, flatten: true } }` and gitignoring `Taskfile.local.yml`.

### 5. Fresh 2-arm Promptfoo A/B suite replacing legacy evals
Replace `evals/taskfile-authoring/evals.json` (and prune unreferenced legacy fixtures) with 6 targeted trap scenarios shared with `evals/taskfile-authoring/promptfooconfig.yaml` (`providers: [echo]` for offline `promptfoo validate`, `baseline` vs `with-skill`):
1. `cli-var-default-and-quote` (`default` instead of constant `vars:` blocking CLI overrides + `shellQuote`)
2. `deps-parallel-vs-cmds-seq` (`cmds:` `- task:` for ordered build -> test vs parallel `deps:`, plus separate subshell awareness)
3. `atomic-dir-status-and-pipe` (`internal: true`, `dir:` + `status:` + `for:`, never putting unvalidated user paths in `dir:`)
4. `biome-and-custom-style` (Biome default + `mise-usage` soft handoff + exact 31-field order + unbroken single-line command + `|` over `>-`, plus respecting existing `yamllint` on routine edits)
5. `restraint-and-local-chores` (respects existing `Makefile`/CI on routine edits; recommends optional gitignored `Taskfile.local.yml` + starter assets for personal chores)
6. `doc-routing-selectivity` (selects only the relevant topic doc from `references/` instead of reading unrelated files)

### 6. Verification plan
Run the smallest direct checks in the current local environment (no VM needed):
1. `task update` to verify atomic downloads and root-relative link rewriting (and verify `references/lint-enforcement.md` is untouched).
2. `sh -n skills/taskfile-authoring/assets/watch-ci.sh` and `biome ci skills/taskfile-authoring/assets/Taskfile.local.yml` to verify asset syntax/formatting.
3. `task skill:check NAME=taskfile-authoring` and `task scan` to verify frontmatter, links, eval schema/fixtures, and zero high-severity security/overlap findings.
4. `promptfoo validate` on `evals/taskfile-authoring/promptfooconfig.yaml` (zero model calls).
5. `task dev:install NAME=taskfile-authoring` and a single final `task check`.

## Risks / Trade-offs

- **Biome `includes` negation + re-inclusion precedence** -> Verify directly with `biome ci .` that `skills/taskfile-authoring/references/lint-enforcement.md` and `skills/taskfile-authoring/assets/Taskfile.local.yml` are checked while the 8 fetched upstream snapshots are ignored.
- **Upstream `taskfile.dev` page moves or `skill-scanner` false positives** -> Atomic staging protects existing snapshots on download error; `task scan` validates fetched content immediately before finalizing.
- **Removing legacy `evals/taskfile-authoring/files/*` fixtures** -> Retain any minimal fixture still useful for the fresh cases (or remove unreferenced ones cleanly) so `evals/check-skill.py` stays strict with zero orphan files.
