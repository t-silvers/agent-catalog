# Tasks: `prune-conflicting-upstream-skills`

> **Status:** Completed and archived (`2026-11-28`). All 4 local consumer repositories trimmed, re-locked, and verified; catalog pruned and `marketplace.json` rebuilt.

## 1. Blast-Radius Inventory & Pre-Flight Audit (Read-Only)

- [x] 1.1 Run `task project:inventory` locally across sibling repos (`agent-references`, `agent-ops`, `agent-lab`, `agent-bench`, and any other `APM_CONSUMER_ROOTS`) and optionally with `GITHUB_OWNER=t-silvers` to confirm every `apm.yml` reference to `ludo-python-*`, `duckdb-*`, `untitled-data-dlt*`, `wshobson-adr`, `openai-skill-creator`, `science-predictingthepast`, `docs`, `oss-docs`, and `scientific-literature`.
- [x] 1.2 Run read-only `task skill:lint PROJECT=<repo>` against `agent-references`, `agent-ops`, `agent-lab`, and `agent-bench` to record baseline deployed skill counts and conflicts.
- [x] 1.3 Confirm final disposition of `untitled-data-dlt` and `untitled-data-dlt-dagster` based on whether any active Dagster+dlt repository remains (dropped from `agent-references`; retained strictly opt-in/waiver-gated in catalog per delta spec).

## 2. Coordinated Downstream `apm.yml` Trims (Prerequisite Before Catalog Removal)

- [x] 2.1 **`agent-references`:** Remove `ludo-python-testing`, `duckdb-query`, `duckdb-attach-db`, `duckdb-read-file`, and `untitled-data-dlt` from `apm.yml`; slim remaining selections toward `<= 5` active skills (5 active skills, 0 errors, 0 warnings), run `apm install`, and verify offline checks (`task check`).
- [x] 2.2 **`agent-ops`:** Remove any references to pruned upstream skills in `apm.yml` (and `templates/repo-bootstrap/apm.yml`), slim deployed skills toward `<= 5` (5 active skills, 0 errors, 0 warnings), run `apm install`, and verify offline checks (`mise run agent:verify`).
- [x] 2.3 **`agent-lab`:** Remove any references to pruned upstream skills in `apm.yml`, slim deployed skills toward `<= 5` (5 active skills, 0 unwaived errors, pre-push `modal` waiver in `.agents/skill-overrides.md`), run `apm install`, and verify offline checks (`mise run agent:verify`).
- [x] 2.4 **`agent-bench`:** Remove any references to pruned upstream skills in `apm.yml`, slim deployed skills toward `<= 5` (5 active skills, 0 unwaived errors, pre-push `modal` waiver in `.agents/skill-overrides.md`), run `apm install`, and verify offline checks (`mise run verify:offline`).

## 3. Catalog & Meta-Bundle Pruning in `agent-skills`

- [x] 3.1 Remove the 5 `ludo-python-*` entries, 9 `duckdb-*` entries, `openai-skill-creator`, `wshobson-adr`, and `science-predictingthepast` from `apm.yml` (`marketplace.packages`).
- [x] 3.2 Remove `wshobson-adr` from `plugins/docs/apm.yml` and `plugins/oss-docs/apm.yml`, and remove `science-predictingthepast` from `plugins/scientific-literature/apm.yml`.
- [x] 3.3 Rebuild `marketplace.json` via `task catalog:build`, update `docs/upstream-notes.md` status notes from proposed to pruned, and run `task format` and `task check`.

## 4. Post-Trim Consumer Refresh & Final Verification

- [x] 4.1 Dissolved `docs` bundle and removed all pruned skills directly across `agent-references`, `agent-ops`, `agent-lab`, and `agent-bench` via `apm install` + `apm install --frozen` (post-push `task project:update` will refresh `modal` in `agent-bench`/`agent-lab` and retire their temporary pre-push waivers once `agent-skills` is pushed).
- [x] 4.2 Run `task skill:lint PROJECT=<repo>` across `agent-references`, `agent-ops`, `agent-lab`, and `agent-bench` confirming zero unwaived semantic lint errors and `<= 5` active skills across all 4 repos.
- [x] 4.3 Archive `openspec/changes/prune-conflicting-upstream-skills/` and sync its delta spec into `openspec/specs/skill-consumption/spec.md`.
