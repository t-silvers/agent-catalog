# Proposal: `prune-conflicting-upstream-skills`

## Why

Running deterministic semantic linting (`task skill:lint`) across active consumer repositories (starting with `agent-references`, which currently deploys 19 skills against a soft cap of `MAX_SKILLS=5`) surfaced concrete, recurring hazards in several pinned upstream catalog entries:

1. **`ludo-python-*` (`ludo-technologies/python-best-practices`):** `ludo-python-testing` affirmatively prescribes `unittest.mock.patch` and `pytest-mock` (`mocker.patch`), directly violating Ruff `TID251` `unittest.mock` bans in strict Python repos, ships a broken relative link (`../tooling/rules/test-pytest.md`) when `ludo-python-tooling` is absent, and overlaps with Astral's first-party skills (`astral-ruff`, `astral-ty`, `astral-uv`) and authored `test-and-ci-scoping`.
2. **`duckdb-*` (`duckdb/duckdb-skills`):** Built as Claude Code slash-command plugins using `argument-hint:`, `allowed-tools: Bash`, positional `$0`/`$@`/`${1:-...}` templates without cross-CLI fallbacks, and Claude-only `/duckdb-skills:*` slash delegations that break in Antigravity and Codex.
3. **`untitled-data-dlt` (`untitled-data-company/data-skills`):** Prescribes `pip install` in `uv.lock` repositories and plaintext `.dlt/secrets.toml` in `fnox` keychain-backed repositories.
4. **`wshobson-adr` (`wshobson/agents`):** Injects heavyweight team review ceremonies (`brew install adr-tools`, multi-engineer/team sign-off checklists) into every `plugins/docs` and `plugins/oss-docs` consumer, duplicating OpenSpec `design.md` decisions in single-user repos and inflating deployed skill counts.
5. **`openai-skill-creator` (`openai/skills`):** Superseded by authored `my-skill-creator`, collides on skill-authoring triggers, and prescribes Codex-only `agents/openai.yaml` / `init_skill.py` workflows that contradict this catalog's harness-neutral `task new` and APM conventions.
6. **`science-predictingthepast` (`google-deepmind/science-skills`):** Niche ancient-epigraphy skill bundled inside `plugins/scientific-literature/apm.yml`, adding irrelevant context bloat to scientific/biomedical literature consumers.

Removing catalog entries before trimming downstream `apm.yml` manifests would break `apm update --dry-run` / `apm install` across consumers (`agent-references`, `agent-ops`, `agent-lab`, `agent-bench`). This change defines a coordinated, zero-breakage pruning sequence: trim downstream `apm.yml` dependencies first, then prune the catalog and meta-bundles, then verify every consumer with `task project:check` and `task skill:lint`.

## What Changes

- **Phase 1 — Downstream consumer `apm.yml` trims (coordinated prerequisite before catalog removal):**
  - Run `task project:inventory` across local consumer roots and GitHub (`t-silvers`) to confirm exact references across `agent-references`, `agent-ops`, `agent-lab`, and `agent-bench` (plus any other consumer repos).
  - Trim conflicting and excess skills in each consumer repo's `apm.yml` so active deployed skills stay lean (targeting `<= 5` active skills, or explicitly waived in `.agents/skill-overrides.md`):
    - **`agent-references`:** Remove `ludo-python-testing`, `duckdb-query`, `duckdb-attach-db`, `duckdb-read-file`, and `untitled-data-dlt` (and replace the 4-skill `docs` bundle with only cherry-picked skills if needed to stay within cap); refresh lockfile cleanly.
    - **`agent-ops`, `agent-lab`, `agent-bench`:** Audit via `task skill:lint PROJECT=<repo>`, remove any references to `ludo-python-*`, `duckdb-*`, `wshobson-adr`, `openai-skill-creator`, `science-predictingthepast`, or conflicting `untitled-data-dlt`, and replace `docs`/`oss-docs` or `scientific-literature` lockfiles after Phase 2.
- **Phase 2 — BREAKING catalog & meta-bundle pruning in `agent-skills`:**
  - Remove from `apm.yml` (`marketplace.packages`) and regenerate `marketplace.json` via `task catalog:build`:
    - `ludo-python-coding-standards`, `ludo-python-data-science`, `ludo-python-testing`, `ludo-python-tooling`, `ludo-python-web-application` (5 entries)
    - `duckdb-attach-db`, `duckdb-convert-file`, `duckdb-docs`, `duckdb-install`, `duckdb-query`, `duckdb-read-file`, `duckdb-read-memories`, `duckdb-s3-explore`, `duckdb-spatial` (9 entries)
    - `openai-skill-creator` (1 entry)
    - `wshobson-adr` (1 entry)
    - `science-predictingthepast` (1 entry)
  - Update pure meta-bundles:
    - `plugins/docs/apm.yml`: drop `wshobson-adr` (retaining `getsentry-agents-md`, `legacy-codebase-docs`, `technical-docs`).
    - `plugins/oss-docs/apm.yml`: drop `wshobson-adr` (retaining `getsentry-agents-md`, `legacy-codebase-docs`, `oss-community-docs`, `technical-docs`).
    - `plugins/scientific-literature/apm.yml`: drop `science-predictingthepast` (retaining 7 literature/biomedical skills).
  - Decide final disposition for `untitled-data-dlt` and `untitled-data-dlt-dagster`: either remove both if zero active Dagster+dlt consumers remain after inventory, OR retain strictly as opt-in specialist entries gated by `task skill:lint` (`uv-pip-conflict` / `fnox-plaintext-secrets-conflict`) requiring explicit `.agents/skill-overrides.md` waivers when installed in `uv`/`fnox` repos.
- **Phase 3 — Lockfile refresh & verification:**
  - Push pruned `agent-skills` catalog, run `task project:update` on clean consumers, and confirm `task project:check` and `task skill:lint PROJECT=<repo>` exit cleanly with zero unwaived errors across `agent-references`, `agent-ops`, `agent-lab`, and `agent-bench`.

## Capabilities

### New Capabilities

*(None — extends `skill-consumption` with coordinated catalog pruning and semantic lint enforcement.)*

### Modified Capabilities

- `skill-consumption`: Remove conflicting/non-portable upstream catalog entries (`ludo-python-*`, `duckdb-*`, `openai-skill-creator`, `wshobson-adr`, `science-predictingthepast`), slim `plugins/{docs,oss-docs,scientific-literature}/apm.yml`, and codify deterministic semantic `task skill:lint` verification with soft active-skill cap (`MAX_SKILLS=5`) and `.agents/skill-overrides.md` waivers.

## Impact

- **Files modified in `agent-skills` (upon approval/apply):**
  - `apm.yml`, `marketplace.json` (regenerated via `task catalog:build`)
  - `plugins/docs/apm.yml`, `plugins/oss-docs/apm.yml`, `plugins/scientific-literature/apm.yml`
  - `docs/upstream-notes.md` (already documents verified hazards; update status from proposed to pruned after apply)
  - `openspec/specs/skill-consumption/spec.md` (synced upon archive)
- **Downstream consumers (`agent-references`, `agent-ops`, `agent-lab`, `agent-bench`):**
  - Must remove pruned skill names from their `apm.yml` and refresh `apm.lock.yaml` BEFORE the `agent-skills` pruning commit is pushed (or in the same coordinated release window) so CI `check-apm-skills.yml` / `apm update --dry-run` never fails on missing marketplace entries.
- **Out of scope during proposal drafting:**
  - No downstream repository files, no `apm.yml` removals in `agent-skills`, and no modifications to ratified `openspec/specs/skill-consumption/spec.md` occur until this proposal is explicitly approved and applied.
