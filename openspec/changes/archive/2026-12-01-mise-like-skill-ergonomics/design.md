# Design: mise-like skill ergonomics redesign

## Context

`microsoft/apm` `v0.39.2` (`commands/install.py`) writes resolved raw URLs—or machine-local `file://` URLs when a marketplace alias points to a local checkout—into project `apm.yml` when invoked positionally (`apm install <pkg>@agent-skills`) without emitting a `marketplaces:` block. That silently breaks CI and fresh clones. Meanwhile, Antigravity already loads the 5 role skills via `~/.gemini/config/plugins/agent-roles`, and Codex loads them via symlinks in `~/.agents/skills/{architect,builder,simplifier,critic,verifier}`; installing `roles` globally via APM would double-load every role skill.

## Goals / Non-Goals

**Goals:**
- Standardize consumer skill installation on declarative `apm.yml` authoring (`marketplaces:` + `{ name, marketplace: agent-skills }`) followed by bare `apm install`.
- Provide a single lightweight global `skill-manager` skill (~45–55 lines, zero `references/`) that stays disjoint from `my-skill-creator` (`skill-scanner --check-overlap` clean).
- Group everyday upstream and authored skills into 9 coarse pure meta-bundles (`<= 5` skills each) while keeping niche/quarantined skills (notably `untitled-data-dlt*`) opt-in and unbundled.
- Keep `scripts/skill_lint.py` `MAX_SKILLS=5` intact while making bundle-expansion warnings explicit when `apm_declared_count < len(deployed_skills)`.
- Provide a single pure Taskfile promotion command `task skill:promote SRC=<path>` and retire obsolete `.github/workflows/check-apm-skills.yml`.

**Non-Goals:**
- Do not modify `~/.gemini/config/config.json` or install `roles` globally via `~/.apm/apm.yml`.
- Do not introduce HYBRID `apm.yml` files inside `skills/<name>/` or hooks inside `plugins/*/apm.yml`.
- Do not bundle quarantined `untitled-data-dlt*` skills.

## Decisions

1. **Declarative `apm.yml` over positional `@agent-skills`:** `skills/skill-manager/SKILL.md` mandates editing `apm.yml` directly with `marketplaces:` + `{ name, marketplace: agent-skills }` and running bare `apm install`. Host `~/.apm/marketplaces.json` is repointed from `file://` to `t-silvers/agent-skills` so ad-hoc browsing/global installs also resolve from GitHub.
2. **Coarse bundle partitioning (`<= 5` skills per bundle):**
   - `dbt` (4): `using-dbt-for-analytics-engineering`, `adding-dbt-unit-test`, `running-dbt-commands`, `maintaining-dbt-documentation`
   - `dbt-platform` (5): `building-dbt-semantic-layer`, `configuring-dbt-mcp-server`, `querying-the-dbt-information-schema`, `troubleshooting-dbt-job-errors`, `using-dbt-state`
   - `docker` (4): `docker-project-foundations`, `docker-build-strategies`, `docker-compose-patterns`, `docker-destructive-guardrails`
   - `docker-sandboxes` (3): `docker-sandboxes-lifecycle`, `docker-sandboxes-network-credentials`, `docker-sandbox-create-kit-v3`
   - `docker-agent` (3): `docker-agent-config`, `docker-agent-run`, `docker-agent-deploy`
   - `lean` (4): `lean4-setup`, `lean-proof`, `lean-mwe`, `lean-bisect`
   - `mathlib` (5): `mathlib-build`, `mathlib-pr`, `mathlib-review`, `lean-pr`, `lean-nightly-testing`
   - `astral` (2): `astral-uv`, `astral-ty`
   - `dev-baseline` (3): `mise-usage`, `taskfile-authoring`, `test-and-ci-scoping`
   All 9 bundles live under `plugins/<bundle>/apm.yml` with zero `SKILL.md`, zero `.apm/` hooks, and zero duplicated SHAs.
3. **Refined `skill_lint.py` bundle-expansion note:** Keep `MAX_SKILLS=5` default. When `profile.apm_declared_count is not None and profile.apm_declared_count < len(skills)`, format the warning note as `(apm.yml declares N entries expanded via meta-bundles to M deployed skills)` and guide trimming bundles or cherry-picking skills.
4. **Pure Taskfile `task skill:promote SRC=<path>`:** Validate `<SRC>` with `skills-ref validate`, copy only clean runtime artifacts (`SKILL.md` and optional `references/`, `scripts/`, `assets/`) into `skills/<NAME>/` (defaulting `NAME` to basename of `SRC`, failing if target already exists), run `new:eval`, `skill:check`, and `scan`, and print concise next steps for `apm.yml` + `task catalog:build` (while documenting native `apm export-patch` for edits to already-cataloged skills).
5. **Retire `.github/workflows/check-apm-skills.yml`:** Zero consumer repositories invoke it (verified across `t-silvers/*`); `t-silvers/github-actions/.github/workflows/reusable-apm-check.yml@v0.2.1` (defaulting to APM `0.39.2`) supersedes it completely.

## Risks / Trade-offs

- **Trigger overlap with `my-skill-creator`:** Mitigated by strict frontmatter scope separation (`skill-manager` = equipping consumer repos via `apm.yml` / `apm` CLI / promoting local skills; `my-skill-creator` = authoring, reviewing, evaluating, and cataloging skills *inside* `agent-skills`), verified mechanically by `skill-scanner --check-overlap --use-trigger`.
- **APM `0.39.2` lockfile compatibility:** Bumping `agent-skills/mise.toml` `apm = "0.39.2"` ensures local `task check` and GitHub Actions CI run the exact APM release matching `github-actions@v0.2.1`.
