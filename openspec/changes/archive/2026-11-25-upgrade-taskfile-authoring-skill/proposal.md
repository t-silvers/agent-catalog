# Proposal

## Why

The current `taskfile-authoring` skill (`skills/taskfile-authoring/`) lacks several concrete personal style rules, omits Go Task's official agent-gotcha and topic documentation, does not ship reusable local-chore templates, and relies on shallow legacy evals:

1. **Incomplete style and linting guidance:** `SKILL.md` treats Biome as passive ("Prefer Biome" only when adopting Task, and silent when editing an unlinted Taskfile), leaves intra-task field order unspecified, does not guard against agents unnecessarily wrapping single-line non-piped commands, and leaves `|` vs `>-` block-scalar selection ambiguous.
2. **Missing Task semantics traps and local-chore workflow:** Key Go Task v3 footguns documented in `taskfile.dev/agents.md` (constant task `vars:` overriding CLI arguments without `default`, `deps` parallelism vs `cmds` sequence, separate shell per command, `ref:` vs string template, `status` vs `preconditions`, and `dir:` silently creating missing directories) are absent or buried in a hand-maintained 40-line `references/schema.md` that cannot stay current via `task update`. There is also no reusable pattern for gitignored personal/dev chores (`Taskfile.local.yml` with CI watch and release helpers).
3. **Unreliable legacy evaluations:** Existing `evals/taskfile-authoring/evals.json` cases test basic fixture edits without a 2-arm Promptfoo A/B suite measuring lift on real Task semantics traps, custom style rules, Biome policy, or doc-routing selectivity.

## What Changes

- **Rewrite `skills/taskfile-authoring/SKILL.md`** with crisp, opinionated guidance covering:
  - **Biome linting by default** for projects using Task: configure Biome (`biome.json` inline starter with 2-space indent, single quotes, `nursery.noDuplicateMapKeys: "error"`, explicit `files.includes` covering `Taskfile.yml` and `taskfiles/**/*.yml` while avoiding frontmatter-bearing Markdown and nested fixtures) and wire `biome ci` into checks and CI before Task runs when adopting Task or hardening an unlinted Taskfile; preserve an existing alternative YAML linter (e.g., `yamllint`) on routine edits unless asked to migrate.
  - **GitHub Linguist recognition via `.gitattributes`:** in Git-managed repos using Task, mark Taskfiles (`Taskfile.yml`, `Taskfile.*.yml`, `taskfiles/**/*.yml`) with `linguist-detectable=true` so GitHub Linguist counts them as YAML without blanket `*.yml` matching lockfiles or CI workflows.
  - **Symmetric soft handoff to `mise-usage`** (with standalone fallback): when declaring `task` and `biome` in a `mise`-managed project, follow `mise-usage` if available; otherwise add them to `[tools]` matching the project's version policy or existing tool manager.
  - **Unambiguous total order over all 31 official Go Task v3 task fields** (aligned with `taskfile.dev/schema.json` and root `vars`, `env`, `dotenv` order).
  - **Explicit formatting guardrails beyond Biome:** do not wrap single-line, non-piped commands solely for line length; prefer `|` (or `|-` when trailing newlines break a value) over `>-` wherever interchangeable.
  - **Atomic subtasks & semantics traps:** `internal: true`, scoped `dir:`, `status:`, `for:` over tasks, never passing unvalidated user paths to `dir:`, and the core `taskfile.dev/agents.md` semantics gotchas.
  - **Optional gitignored `Taskfile.local.yml` pattern** wired via `includes: { local: { taskfile: ./Taskfile.local.yml, optional: true, flatten: true } }`.
  - **Explicit task-to-doc routing table** mapping each question class to one topic reference file.
- **Bundle reusable local-chore assets:** `skills/taskfile-authoring/assets/Taskfile.local.yml` (parameterized `ci:watch` and `release*` tasks) and `skills/taskfile-authoring/assets/watch-ci.sh` (portable POSIX `sh` GitHub Actions commit watcher).
- **Replace static `references/schema.md` with 8 topic-split upstream docs** fetched from `https://taskfile.dev` (`agents.md`, `styleguide.md`, `variables.md`, `dependencies.md`, `loops.md`, `conditional-execution.md`, `up-to-date.md`, `includes.md`) via a simple shell `skills/taskfile-authoring/scripts/update.sh` (rewriting root-relative links to `https://taskfile.dev/...`); retain hand-authored `references/lint-enforcement.md` and link online to large reference pages (`schema.md`, `templating.md`). Update `biome.json` to exclude fetched snapshots while continuing to check `references/lint-enforcement.md` and `assets/Taskfile.local.yml`.
- **Replace legacy evals in `evals/taskfile-authoring/`** with a fresh 2-arm Promptfoo A/B suite (`evals/taskfile-authoring/promptfooconfig.yaml`) and matching `evals/taskfile-authoring/evals.json` covering 6 trap scenarios (`cli-var-default-and-quote`, `deps-parallel-vs-cmds-seq`, `atomic-dir-status-and-pipe`, `biome-and-custom-style`, `restraint-and-local-chores`, and `doc-routing-selectivity`), keeping only fixtures actively referenced by those cases.

## Capabilities

### New Capabilities

- `taskfile-authoring-skill`: Behavioral contract for the `taskfile-authoring` Agent Skill covering Biome-by-default linting with `mise-usage` soft handoff, unambiguous 31-field task ordering and YAML style rules, Go Task v3 semantics guardrails, optional `Taskfile.local.yml` assets, topic-routed upstream docs refreshed via `scripts/update.sh`, and fresh A/B Promptfoo evaluations.

### Modified Capabilities

<!-- None: `skill-authoring` already specifies generic `skills/*/scripts/update.sh` discovery and on-demand Promptfoo suites. -->

## Impact

- `skills/taskfile-authoring/SKILL.md`, `skills/taskfile-authoring/scripts/update.sh`, `skills/taskfile-authoring/references/*` (remove `schema.md`, add 8 upstream snapshots, retain `lint-enforcement.md`), `skills/taskfile-authoring/assets/{Taskfile.local.yml,watch-ci.sh}`
- `evals/taskfile-authoring/promptfooconfig.yaml`, `evals/taskfile-authoring/evals.json`, `evals/taskfile-authoring/files/*`
- `biome.json` (exclude fetched snapshots under `skills/taskfile-authoring/references/*.md`, keep `lint-enforcement.md` and include `assets/Taskfile.local.yml`), `apm.lock.yaml` / `.agents/skills/taskfile-authoring/` (refreshed via `task dev:install NAME=taskfile-authoring`)
