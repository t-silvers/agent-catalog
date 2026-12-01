## REMOVED Requirements

### Requirement: Reusable read-only CI workflow for standalone consumers

**Reason**: Superseded by the dedicated public reusable workflow `t-silvers/github-actions/.github/workflows/reusable-apm-check.yml@v0.2.1` (zero consumers invoke `.github/workflows/check-apm-skills.yml`).
**Migration**: Point standalone consumer CI workflows to `t-silvers/github-actions/.github/workflows/reusable-apm-check.yml@v0.2.1` (SHA-pinned) with `permissions: contents: read`.

## ADDED Requirements

### Requirement: Coarse public stack meta-bundles under plugins/

`apm.yml` SHALL publish 9 additional pure, public-only, hook-free, target-agnostic meta-bundles under `plugins/<bundle>/apm.yml`—`dbt` (4), `dbt-platform` (5), `docker` (4), `docker-sandboxes` (3), `docker-agent` (3), `lean` (4), `mathlib` (5), `astral` (2), and `dev-baseline` (3)—each containing at most 5 skills referenced via `{ name, marketplace: agent-skills }`, while keeping niche and quarantined upstream skills (including `untitled-data-dlt*`) unbundled.

#### Scenario: Install a coarse stack bundle without quarantined upstream skills

- **WHEN** a consumer project declares `t-silvers/agent-skills` as `agent-skills` and adds `{ name: dbt, marketplace: agent-skills }` or `{ name: dev-baseline, marketplace: agent-skills }` in `apm.yml` and runs bare `apm install`
- **THEN** APM resolves only the bundle's `<= 5` member skills from `marketplace.json` with zero hooks and without deploying unbundled or quarantined skills such as `untitled-data-dlt`

#### Scenario: Validate all coarse stack bundles offline

- **WHEN** the maintainer or CI runs `task check`
- **THEN** `biome ci .` and `task catalog:check` validate every `plugins/*/apm.yml` offline, confirming each bundle declares only cataloged public skills via `marketplace: agent-skills` with no `SKILL.md` or `.apm/` directory

### Requirement: Global skill-manager catalog entry without duplicate role loading

`apm.yml` SHALL catalog `skill-manager` (`./skills/skill-manager`) for global control-plane installation (`~/.apm/apm.yml` with `apm install -g`) while keeping `roles` out of global APM installs so Antigravity's native `agent-roles` plugin and Codex `~/.agents/skills/` symlinks never double-load role skills.

#### Scenario: Equip global control plane with skill-manager only

- **WHEN** a workstation registers `t-silvers/agent-skills` in `~/.apm/marketplaces.json` and installs only `skill-manager` via `~/.apm/apm.yml` and `apm install -g`
- **THEN** `skill-manager` is available globally to guide declarative project `apm.yml` authoring while `roles` remains unmanaged by global APM

## MODIFIED Requirements

### Requirement: Deterministic semantic linting of deployed consumer skills

The library SHALL ship stdlib Python CLI `scripts/skill_lint.py` wired to `task skill:lint` (`PROJECT=.`, `MAX_SKILLS=5`) checking deployed `.agents/skills/*/SKILL.md` against repo manifests for active-skill cap and bundle-expansion warnings, non-portable harness syntax, Ruff `TID251` banned-API conflicts, `uv`/`fnox`/`modal` conflicts, and compatibility frontmatter while honoring `.agents/skill-overrides.md` waivers.

#### Scenario: Linting a consumer repository with conflicting deployed skills

- **WHEN** the maintainer runs `task skill:lint PROJECT=<repo>` against a `uv.lock` Python repository banning `unittest.mock` via Ruff `TID251` that deploys `ludo-python-testing`, `duckdb-query`, `untitled-data-dlt`, or more than `MAX_SKILLS` skills without waivers
- **THEN** `scripts/skill_lint.py` reports the soft cap warning, non-portable slash/argument syntax errors, banned-API conflict, and `uv`/`pip` conflict read-only without mutating `<repo>` and exits non-zero

#### Scenario: Reporting coarse bundle expansion in skill-count-cap warnings

- **WHEN** a project's `apm.yml` declares fewer entries than the deployed skill count under `.agents/skills/` (for example, 2 bundles expanding to 7 skills against default `MAX_SKILLS=5`)
- **THEN** `scripts/skill_lint.py` emits a `skill-count-cap` warning noting that `apm.yml` entries expanded via meta-bundles beyond `MAX_SKILLS=5` and recommending trimming bundles or cherry-picking individual skills

#### Scenario: Honoring explicit waivers in .agents/skill-overrides.md

- **WHEN** a target repository declares explicit `waive: <rule> <skill>` entries in `.agents/skill-overrides.md`
- **THEN** `task skill:lint PROJECT=<repo>` marks matching findings as waived and exits `0` when zero unwaived errors remain
