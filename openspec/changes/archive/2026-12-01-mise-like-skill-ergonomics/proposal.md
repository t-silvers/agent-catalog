# Proposal: mise-like skill ergonomics redesign

## Why

Managing Agent Skills across personal repositories currently requires remembering dozens of individual catalog skill names, fighting positional `apm install <pkg>@agent-skills` footguns in APM `v0.39.2` (which omit `marketplaces:` and persist resolved raw or `file://` URLs into project `apm.yml`), manually copying repo-local skills into `agent-skills` when graduating them, and carrying a superseded legacy `.github/workflows/check-apm-skills.yml` workflow alongside `t-silvers/github-actions`.

Making `agent-skills` feel like `mise`—declare concise stack bundles in project `apm.yml`, rely on a single narrow global `skill-manager` control-plane skill, and graduate proven repo-local skills in one command—eliminates daily friction without sacrificing strict reproducibility or context hygiene.

## What Changes

- **Pillar A (Global Control Plane):**
  - Author a narrow, harness-neutral `skills/skill-manager/SKILL.md` (~45–55 lines, zero heavy `references/`) teaching declarative `apm.yml` authoring (`marketplaces:` + `{ name, marketplace: agent-skills }` + bare `apm install`), explicitly banning positional `apm install <pkg>@agent-skills`, guiding bundle selection under `MAX_SKILLS=5`, protecting global scope (never installing `roles` globally via APM), and handing off catalog authoring/review to `my-skill-creator`.
  - Add `evals/skill-manager/evals.json` and trigger routing cases in `evals/triggers.promptfoo.yaml`, register `skill-manager` in `apm.yml`, and document repointing `~/.apm/marketplaces.json` from `file://` to `t-silvers/agent-skills` (paired with `agent-stack` `task skills:bootstrap`).
- **Pillar B (Pure Coarse Stack Bundles, each `<= 5` skills):**
  - Add 9 pure, public-only, hook-free, target-agnostic meta-bundles under `plugins/<bundle>/apm.yml`: `dbt` (4), `dbt-platform` (5), `docker` (4), `docker-sandboxes` (3), `docker-agent` (3), `lean` (4), `mathlib` (5), `astral` (2), and `dev-baseline` (3).
  - Keep the 9 niche/quarantined upstream skills (`answering-natural-language-questions-with-dbt`, `awesome-copilot-review-and-refactor`, `colima`, `dagster-expert`, `docker-docs`, `fetching-dbt-docs`, `untitled-data-dlt`, `untitled-data-dlt-dagster`, `working-with-dbt-mesh`) unbundled.
  - Keep `MAX_SKILLS=5` in `scripts/skill_lint.py` and refine its `skill-count-cap` warning text to call out coarse meta-bundle expansion.
- **Pillar C (`task skill:promote` & Legacy Cleanup):**
  - Add pure Taskfile `task skill:promote SRC=<path>` in `Taskfile.yml` composing `skills-ref validate`, clean runtime-file copy, `new:eval`, `skill:check`, and `scan` (paired with native `apm export-patch` for edits to already-cataloged skills).
  - Retire obsolete `.github/workflows/check-apm-skills.yml`, update docs and `openspec/specs/skill-consumption/spec.md` to reference `t-silvers/github-actions/.github/workflows/reusable-apm-check.yml@v0.2.1`, bump `apm` in `mise.toml` to `0.39.2`, and prepare release `v0.4.0`.

## Capabilities

### New Capabilities

- `skill-manager-skill`: Narrow global control-plane skill for declarative project `apm.yml` skill management, bundle selection, graduation via `task skill:promote`, and handoff to `my-skill-creator`.

### Modified Capabilities

- `skill-consumption`: Add the 9 coarse pure stack meta-bundles (`<= 5` skills each), retire `.github/workflows/check-apm-skills.yml` in favor of `t-silvers/github-actions@v0.2.1`, and refine `skill_lint.py` bundle-expansion cap warning text.
- `skill-authoring`: Add `task skill:promote SRC=<path>` to graduate proven repo-local skills into `skills/<name>/` and `evals/<name>/`.

## Impact

- Affected repo files: `skills/skill-manager/SKILL.md`, `evals/skill-manager/evals.json`, `evals/triggers.promptfoo.yaml`, `skills/my-skill-creator/SKILL.md`, `skills/README.md`, `plugins/{dbt,dbt-platform,docker,docker-sandboxes,docker-agent,lean,mathlib,astral,dev-baseline}/apm.yml`, `scripts/skill_lint.py`, `scripts/test_skill_lint.py`, `Taskfile.yml`, `apm.yml`, `marketplace.json`, `apm.lock.yaml`, `mise.toml`, `.github/workflows/check-apm-skills.yml` (removed), `README.md`, `AGENTS.md`, `docs/workflow-reference.md`.
- Companion umbrella change (outside this repo): opt-in `task skills:bootstrap` in `agent-stack/Taskfile.yml` and repointing host `~/.apm/marketplaces.json` to `t-silvers/agent-skills`.
