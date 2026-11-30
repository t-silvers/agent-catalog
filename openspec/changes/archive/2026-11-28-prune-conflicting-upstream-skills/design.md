# Design: `prune-conflicting-upstream-skills`

## Context

`agent-skills` acts as the single vetted APM funnel for downstream repositories (`agent-references`, `agent-ops`, `agent-lab`, `agent-bench`, and standalone repos). During Phase 2 hardening, `scripts/skill_lint.py` (`task skill:lint`) was run read-only against `../agent-references`, exposing 8 hard errors and 2 warnings across 19 deployed skills:

- **Context bloat (`skill-count-cap`):** 19 deployed skills (from 16 `apm.yml` entries including the 4-skill `docs` meta-bundle) exceed the soft cap of `MAX_SKILLS=5`.
- **Semantic manifest contradictions (`banned-api-conflict`, `uv-pip-conflict`, `fnox-plaintext-secrets-conflict`):** `ludo-python-testing` prescribes `unittest.mock.patch` and `pytest-mock` in a repo banning `unittest.mock` via Ruff `TID251`; `untitled-data-dlt` prescribes `pip install` in a `uv.lock` repo and plaintext `.dlt/secrets.toml` in `fnox` repos.
- **Harness portability breakage (`non-portable-slash-delegation`, `non-portable-argument-hint`):** `duckdb-attach-db`, `duckdb-query`, and `duckdb-read-file` depend on Claude Code slash delegations (`/duckdb-skills:*`) and positional `$0`/`$@`/`${1:-...}` arguments with no cross-CLI fallback.
- **Trigger overlap and low-value bloat:** `openai-skill-creator` collides with authored `my-skill-creator`; `wshobson-adr` injects enterprise ADR checklists into single-user OpenSpec repos via `plugins/docs` and `plugins/oss-docs`; `science-predictingthepast` injects ancient epigraphy into `plugins/scientific-literature`.

## Goals / Non-Goals

- **Goals:**
  - Execute a strictly ordered, zero-breakage removal sequence so downstream consumer lockfiles and CI (`check-apm-skills.yml`) never fail on dangling marketplace entries.
  - Eliminate every verified harness-broken or policy-conflicting upstream package from the published catalog (`marketplace.json`) and slim meta-bundles to high-signal members only.
  - Use `task skill:lint` + `.agents/skill-overrides.md` as the deterministic regression guard across consumers.
- **Non-Goals:**
  - Forking or patching upstream `ludo-python-*` or `duckdb-*` skills inside `skills/` (generic Python testing and DuckDB CLI usage are already well-covered by `AGENTS.md`, `astral-*`, `test-and-ci-scoping`, and native model knowledge).
  - Mutating any downstream repo before human approval of this proposal.
  - Introducing runtime model calls, containers, or external services to skill linting.

## Decisions

### 1. Coordinated Two-Step Cutover Ordering (Consumers Before Catalog Removal)

Removing entries from `agent-skills/marketplace.json` before downstream `apm.yml` files drop those names causes `apm update --dry-run` (used by `task project:check` and reusable CI workflow `.github/workflows/check-apm-skills.yml`) to exit non-zero on missing marketplace packages.

**Sequence:**
1. **Inventory blast radius read-only:** Run `task project:inventory` locally and on GitHub (`t-silvers`) for each candidate removal (`ludo-python`, `duckdb-`, `wshobson-adr`, `openai-skill-creator`, `science-predictingthepast`, `untitled-data-dlt`).
2. **Trim downstream `apm.yml` + regenerate `apm.lock.yaml` first:** Update `agent-references`, `agent-ops`, `agent-lab`, and `agent-bench` so none directly request the soon-to-be-removed entries, and trim total deployed skills toward `<= 5` per repo (cherry-picking individual docs skills instead of full bundles where appropriate).
3. **Prune `agent-skills` catalog and meta-bundles:** Remove the 17 entries from `apm.yml`, update `plugins/{docs,oss-docs,scientific-literature}/apm.yml`, rebuild `marketplace.json` via `task catalog:build`, and verify offline via `task check`.
4. **Refresh consumer lockfiles for updated meta-bundles:** Push `agent-skills`, run `task project:update` on clean consumers still using `docs`, `oss-docs`, or `scientific-literature` so removed bundle members (`wshobson-adr`, `science-predictingthepast`) are pruned cleanly from `.agents/skills/` and `apm.lock.yaml`.
5. **Verify end-to-end:** Run `task project:check` and `task skill:lint PROJECT=<consumer>` across all four consumers.

### 2. Per-Group Disposition Matrix

| Upstream Group | Entries | Disposition | Replacement / Rationale |
| --- | --- | --- | --- |
| `ludo-python-*` | 5 (`coding-standards`, `data-science`, `testing`, `tooling`, `web-application`) | **Remove from catalog** | Replaced by `astral-ruff`, `astral-ty`, `astral-uv`, `test-and-ci-scoping`, and repo `AGENTS.md` testing policies (zero `unittest.mock` conflicts, zero broken `../tooling/` links). |
| `duckdb-*` | 9 (`attach-db`, `convert-file`, `docs`, `install`, `query`, `read-file`, `read-memories`, `s3-explore`, `spatial`) | **Remove from catalog** | Claude-only slash-command plugin syntax (`/duckdb-skills:*`, `$0`/`$@`, `argument-hint`) incompatible with Antigravity and Codex. |
| `openai-skill-creator` | 1 | **Remove from catalog** | Superseded by authored `my-skill-creator` (which embeds distilled patterns in `references/openai-skill-creator.md`). |
| `wshobson-adr` | 1 (+ remove from `plugins/docs` & `plugins/oss-docs`) | **Remove from catalog & meta-bundles** | Team-ceremony boilerplate (`brew install adr-tools`, multi-engineer checklists) collides with single-user OpenSpec `design.md` workflow and inflates `docs` bundle count. |
| `science-predictingthepast` | 1 (+ remove from `plugins/scientific-literature`) | **Remove from catalog & meta-bundle** | Ancient epigraphy skill misplaced inside general scientific/biomedical literature bundle. |
| `untitled-data-dlt` / `untitled-data-dlt-dagster` | 2 | **Conditional: drop from `agent-references`; retain in catalog only if active Dagster+dlt consumers exist (waiver-gated)** | `dlt-skill` triggers `uv-pip-conflict` and `fnox-plaintext-secrets-conflict`. Remove from `agent-references` (which uses plain `dlt[duckdb]` + `AGENTS.md` invariants); retain in catalog strictly for Dagster+dlt repos with explicit `.agents/skill-overrides.md` waivers, or remove if inventory shows zero active consumers. |

### 3. Semantic Enforcement via `task skill:lint`

`scripts/skill_lint.py` enforces the post-pruning invariant deterministically offline (zero model calls, stdlib Python only):
- Flags `> MAX_SKILLS` (default `5`) deployed skills as `skill-count-cap` warning (failing under `--strict`).
- Fails on non-portable slash delegations, `argument-hint` + positional args without fallback, Ruff `TID251` banned-API prescriptions, `pip install` in `uv.lock` repos, plaintext `.dlt/secrets.toml` / `~/.modal.toml` in `fnox` repos, self-contradictory `modal skills update`, and unmet `requires_tools` / `conflicts_with` frontmatter.
- Honors explicit, auditable repo-local waivers in `.agents/skill-overrides.md` (`waive: <rule> <skill>`).

## Risks / Trade-offs

- **Risk: Hidden consumer repo still pinned to a pruned skill.**
  - *Mitigation:* Run `task project:inventory ROOTS=<dev-roots> GITHUB_OWNER=t-silvers QUERY=<skill>` for every pruned name before removing from `apm.yml`; remember `apm install --frozen` still resolves old commits until `apm update` runs, while `task project:check` immediately surfaces any un-trimmed consumer.
- **Risk: Legitimate niche need for ADRs or epigraphy later.**
  - *Mitigation:* Git history and `docs/upstream-notes.md` preserve the exact upstream URLs and commit SHAs; re-adding a single entry via `task catalog:add` is trivial if a future repo genuinely needs it.

## Verification Plan

Smallest checks that settle this change once approved and applied:
1. `mise exec -- task project:inventory` confirms zero remaining consumer references to removed skills.
2. `mise exec -- task catalog:build && mise exec -- task check` passes offline in `agent-skills`.
3. `mise exec -- task project:check PROJECT=<repo>` and `mise exec -- task skill:lint PROJECT=<repo>` pass across `agent-references`, `agent-ops`, `agent-lab`, and `agent-bench`.
