# Tasks: mise-like skill ergonomics redesign

## 1. Pillar A: Global Control Plane & `skill-manager`

- [x] 1.1 Repoint `~/.apm/marketplaces.json` `agent-skills` entry from local `file://` path to `t-silvers/agent-skills`.
- [x] 1.2 Author `skills/skill-manager/SKILL.md` (~45–55 lines, harness-neutral, zero `references/`), `evals/skill-manager/evals.json`, and trigger routing tests in `evals/triggers.promptfoo.yaml`.
- [x] 1.3 Register `skill-manager` in `apm.yml` (`devDependencies.apm` + `marketplace.packages`), update `skills/README.md`, and add concise `task skill:promote` / `apm export-patch` handoff note to `skills/my-skill-creator/SKILL.md`.

## 2. Pillar B: Coarse Pure Stack Meta-Bundles & `skill_lint.py`

- [x] 2.1 Create 9 pure, public-only, hook-free `plugins/<bundle>/apm.yml` bundles (`dbt`, `dbt-platform`, `docker`, `docker-sandboxes`, `docker-agent`, `lean`, `mathlib`, `astral`, `dev-baseline`), each `<= 5` skills, leaving the 9 niche/quarantined upstream skills unbundled.
- [x] 2.2 Register all 9 new bundles in root `apm.yml` (`marketplace.packages`).
- [x] 2.3 Refine `scripts/skill_lint.py` `_check_skill_count` warning message for bundle expansion while keeping `MAX_SKILLS=5` default, and add unit test coverage in `scripts/test_skill_lint.py`.

## 3. Pillar C: `task skill:promote`, Legacy Cleanup & Release `v0.4.0`

- [x] 3.1 Add pure Taskfile `skill:promote` task (`SRC`, optional `NAME`) in `Taskfile.yml` and smoke-test promotion against a temporary skill fixture.
- [x] 3.2 Remove obsolete `.github/workflows/check-apm-skills.yml` and update `README.md`, `AGENTS.md`, and `docs/workflow-reference.md` to reference `t-silvers/github-actions/.github/workflows/reusable-apm-check.yml@v0.2.1` and the new bundles/ergonomics.
- [x] 3.3 Bump `mise.toml` `apm = "0.39.2"`, bump `apm.yml` `version: 0.4.0`, rebuild `marketplace.json` (`task catalog:build`), dev-install `skill-manager` (`task dev:install NAME=skill-manager`), run `task format`, `task eval:validate`, and full `task check`.
- [x] 3.4 Sync OpenSpec delta specs into `openspec/specs/` and archive `mise-like-skill-ergonomics`, commit, push `main`, confirm `Skill Checks` CI green, and cut annotated tag `v0.4.0`.
