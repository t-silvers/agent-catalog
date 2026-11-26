# Tasks

## 1. Topic-Split Upstream Documentation and Updater

- [x] 1.1 Create executable `skills/taskfile-authoring/scripts/update.sh` as a simple atomic bash loop fetching the 8 upstream `https://taskfile.dev` Markdown pages (`agents.md`, `styleguide.md`, `variables.md`, `dependencies.md`, `loops.md`, `conditional-execution.md`, `up-to-date.md`, `includes.md`) into `skills/taskfile-authoring/references/` with root-relative link rewriting (`](/...)` -> `](https://taskfile.dev/...)`), remove static `skills/taskfile-authoring/references/schema.md` while preserving `references/lint-enforcement.md`, and run `task update` to verify all 8 snapshots download cleanly.
- [x] 1.2 Update `biome.json` to exclude fetched snapshots (`!skills/taskfile-authoring/references/*.md`), keep `skills/taskfile-authoring/references/lint-enforcement.md` included, and include `skills/taskfile-authoring/assets/Taskfile.local.yml`; verify `biome ci .` checks the hand-authored reference and ignores fetched upstream snapshots.

## 2. Bundled Local-Chore Assets and Opinionated `SKILL.md`

- [x] 2.1 Create `skills/taskfile-authoring/assets/Taskfile.local.yml` (parameterized `ci:watch` and `release*` tasks conforming to Biome, the 31-field canonical order, unbroken single-line commands, and `|` block scalars) and executable `skills/taskfile-authoring/assets/watch-ci.sh` (portable POSIX `sh` GitHub Actions watcher); verify via `sh -n skills/taskfile-authoring/assets/watch-ci.sh`, `test -x skills/taskfile-authoring/assets/watch-ci.sh`, and `biome ci skills/taskfile-authoring/assets/Taskfile.local.yml`.
- [x] 2.2 Rewrite `skills/taskfile-authoring/SKILL.md` with Biome-by-default linting (inline `biome.json` starter + `files.includes` frontmatter/fixture guardrails, preserving existing `yamllint` on routine edits), symmetric soft handoff to `mise-usage` with standalone fallback, the unambiguous 31-field canonical task order, no wrapping of single-line non-piped commands, `|` over `>-` preference, `agents.md` semantics & atomic-subtask guardrails, optional gitignored `Taskfile.local.yml` include wiring, and the 9-doc routing table; verify via `skills-ref validate skills/taskfile-authoring` and `task scan`.
- [x] 2.3 Add `.gitattributes` GitHub Linguist guidance (`Taskfile.yml`, `Taskfile.*.yml`, `taskfiles/**/*.yml` with `linguist-detectable=true`, standardizing on `taskfiles/` for included Taskfiles) to `skills/taskfile-authoring/SKILL.md` and evals, add root `.gitattributes` to this repo, and verify via `task skill:check NAME=taskfile-authoring` and `task eval:validate`.

## 3. Fresh Behavioral A/B Evaluations

- [x] 3.1 Create `evals/taskfile-authoring/promptfooconfig.yaml` (`baseline` vs `with-skill`, `providers: [echo]`) covering the 6 trap cases (`cli-var-default-and-quote`, `deps-parallel-vs-cmds-seq`, `atomic-dir-status-and-pipe`, `biome-and-custom-style`, `restraint-and-local-chores`, `doc-routing-selectivity`), and verify offline with `mise exec -- promptfoo validate -c evals/taskfile-authoring/promptfooconfig.yaml`.
- [x] 3.2 Replace legacy cases in `evals/taskfile-authoring/evals.json` with the 6 fresh trap cases, prune unreferenced legacy fixtures under `evals/taskfile-authoring/files/` (or update kept fixtures to match declared `files`), and verify via `task skill:check NAME=taskfile-authoring`.

## 4. Integration and Verification

- [x] 4.1 Refresh the dev deployment via `task dev:install NAME=taskfile-authoring`, then run `task check` once to verify Biome, catalog, all skills, `skill-scanner`, `openspec validate --all --strict`, and `apm audit --ci` all pass.
