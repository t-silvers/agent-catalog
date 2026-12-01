# agent-skills

Personal APM catalog for authored and reviewed Agent Skills.

## Repository Map

- `skills/<name>/` — Runtime skill bundles (`SKILL.md`, `references/`, `scripts/`, `assets/`). Never place evals or test fixtures here.
- `plugins/<name>/` — Pure, public-only, hook-free APM meta-bundles (`apm.yml` only; no `SKILL.md` or `.apm/`) grouping cataloged skills via `marketplace: agent-skills`.
- `evals/<name>/` — Behavioral cases (`evals.json`), fixtures (`files/`), and optional Promptfoo A/B suites (`promptfooconfig.yaml`).
- `evals/triggers.promptfoo.yaml` — Cross-skill trigger-routing suite across authored skills.
- `evals/check-skill.py` — Link and eval-dataset validator called by `task skill:check`.
- `evals/resolve-models.py` & `evals/cli-provider.sh` — Zero-lock-in optional `agent-models/v1` Promptfoo resolver and hermetic CLI adapter (`<cli>[:<model>][@<effort>]`).
- `evals/worktree_ab/` & `evals/test_worktree_ab.py` — `nono`-sandboxed (`v0.82.0`) tool-enabled worktree A/B skill evaluation harness, starter positive + negative-control fixtures, sibling `:ro` oracles, and offline unit tests.
- `apm.yml` & `marketplace.json` — Catalog manifest (`apm.yml`) and generated marketplace index (`task catalog:build`).
- `scripts/sync-consumers.py` & `scripts/test_sync_consumers.py` — Downstream consumer discovery and safe `apm outdated` / `apm update --yes` runner (plus offline unit tests).
- `scripts/skill_lint.py` & `scripts/test_skill_lint.py` — Zero-model semantic linter for deployed `.agents/skills/` against target repo manifests (`task skill:lint`, plus offline unit tests).
- `Taskfile.yml` & `mise.toml` — Workflow entrypoints and declared CLI toolchain.
- `docs/workflow-reference.md` — Local registration, OpenSpec ownership, scopes, and release steps.
- `docs/upstream-notes.md` — Exception-only notes on upstream exclusions, overlaps, MCP boundaries, and runtime caveats.
- `openspec/` — Capability specs (`openspec/specs/`) and active change proposals (`openspec/changes/`).

## Canonical Commands

Run through `mise exec --` if tools are not on `PATH`:

- `task skill:check NAME=<name>` — Focused check for one skill (frontmatter, local links, `evals.json`).
- `task skill:promote SRC=<path> [NAME=<name>]` — Graduate a repo-local skill cleanly into `skills/<name>/` and `evals/<name>/`, validating with `skills-ref`, `skill:check`, and `scan` (use native `apm export-patch` for edits to already-cataloged skills).
- `task skill:lint [PROJECT=.] [MAX_SKILLS=5]` — Deterministic semantic lint of deployed `.agents/skills/` against target repo manifests (`pyproject.toml`, `uv.lock`, `fnox.toml`, `mise.toml`, `apm.yml`, `.agents/skill-overrides.md`).
- `task format` — Format tracked YAML, JSON, and Markdown files with Biome.
- `task check` — Full model-free gate (Biome, catalog, all skills, unit tests, `eval:worktree:check`, `skill-scanner`, `openspec validate --all --strict`, `apm audit --ci`).
- `task eval:worktree:check` / `task eval:worktree:list` — 100% offline verification of `nono` v0.82.0 profiles, sibling `:ro` oracle enforcement, unfixed-fails / reference-passes fixtures, and retirement-report logic.
- `task eval:worktree:run [RUNNER=fake|codex[:model][@effort]|agy[:model][@effort]] [SKILL=<name>] [FIXTURE=<id>] [DRY_RUN=1]` — Paired A/B worktree runs (Condition A bare baseline vs. Condition B `.agents/skills/<name>`), scored by hidden sibling `:ro` oracles. **Retirement rule:** flag a skill as `RETIRE_CANDIDATE` (retire/demote or harden fixtures) whenever bare baseline already matches Condition B across all positive fixtures (0% lift), and fail on any positive or negative-control regression (`REGRESSING`).
- `task catalog:build` — Regenerate `marketplace.json` from `apm.yml`.
- `task dev:install NAME=<name>` — Enroll or refresh an authored skill in `.agents/skills/` and `apm.lock.yaml`.
- `task project:check` / `task project:inventory` / `task project:outdated` / `task project:update` — Read-only `apm update --dry-run` checks, local/GitHub `apm.yml` inventory, outdated checks, or safe clean-repo refreshes (`PROJECT=<dir>`, `ROOTS=<dirs>`, `GITHUB_OWNER=<owner>`, `QUERY=<term>`, or `APM_CONSUMER_ROOTS` via gitignored `Taskfile.local.yml`).
- `task update` — Refresh offline references (`skills/*/scripts/update.sh`).
- `task eval:run NAME=<name> [PROFILE=skill-eval | PROVIDER=<spec> GRADER=<spec>]` / `task eval:triggers [PROFILE=skill-eval | PROVIDER=<spec>]` — On-demand Promptfoo runs using optional `agent-models/v1` profiles (`~/.config/agent-models/config.toml` or `$AGENT_MODELS_CONFIG`) or explicit overrides (only when explicitly requested).

## Standing Rules

- Default to unpinned tool/dependency declarations (except Python, apm, and node).
- Single-user personal project: write plain code for actual usage without defensive guards against hypothetical callers.
- Check existing language, stdlib, and codebase mechanics before adding wrappers or helpers; extract shared abstractions only from concrete duplication, never synthetic test doubles.
- New files cannot be created without user permission or instruction. Explain why a new file is needed when requesting permission. Invoking a skill that creates file(s), such as `openspec-propose`, confers permission.
- Write good code that works. Code can work, but be very bad. Bad code is unacceptable.
- Consider implementation details and instructions; do not implement blindly. Engage the user when unclear or when better options should be considered.
- Use the smallest check that settles the change: read wording and run `task skill:check NAME=<name>` for an edited skill; exercise a changed command directly; use strict OpenSpec validation for planning-only changes; run `task check` (or rely on passing CI on the same inputs) once for final integration.
- Request independent review only for a concrete uncertainty and use a failing example only when it distinguishes a plausible regression. Stop once the direct check settles the question.
- Use the current environment for project work. Create or start a local or cloud VM only when the user explicitly approves that VM for the task (including commands that start a VM indirectly through a container tool). If a check requires a VM, explain what it would establish and why the current environment is insufficient, then wait for approval.
- Use your editor's direct patch/edit tool for text edits so they appear in turn review. Use the project's normal tools (`apm install`, `apm pack`, `biome format`) for generated files and lockfiles, and mention any files those tools changed in the final summary.
- Treat the current project's dependencies and design as a draft; proactively suggest better tools or approaches during discussion.
