# Upstream curation notes

[Back to README](../README.md)

Exception-only reference notes for upstream Agent Package Manager (APM) catalog entries: intentional exclusions, overlapping skills, Model Context Protocol (MCP) boundaries, verified semantic/portability hazards, rejected alternatives, and runtime caveats. Check [apm.yml](../apm.yml) for pinned commits and licenses, [workflow-reference.md](workflow-reference.md) for catalog mechanics, and run `task skill:lint PROJECT=<repo>` to detect live skill-vs-manifest conflicts in any consumer repo.

## Dagster and dlt

- **`dagster-io/skills` (`dagster-expert`):** Upstream merged `dg` and `dagster-integrations` into `dagster-expert`, moved `dignified-python` private, and left `plugins/dagster-expert/` as a deprecated migration stub. This catalog pins `plugins/dagster/skills/dagster-expert` from `release-stable` (`v1.13.31`) and omits the bundled OAuth Dagster+ MCP server (`https://mcp.agent.dagster.cloud/mcp` for US or `https://mcp.agent.eu.dagster.cloud/mcp` for EU) so hosted OAuth MCP configuration stays per-harness. If you connect Dagster+ MCP separately, `dagster-expert` detects its tools automatically and falls back to `dg api` otherwise.
- **`untitled-data-company/data-skills` (`untitled-data-dlt`, `untitled-data-dlt-dagster`):** Cataloged alongside `dagster-expert` because `dagster-expert`'s `references/integrations/dagster-dlt/INDEX.md` is a link stub to Dagster docs, whereas `untitled-data-dlt-dagster` covers Component (`defs.yaml` and `loads.py`), Pythonic (`@dlt_assets`), secrets, incremental loading, backfills, and parallelization. This catalog excludes upstream `skills/uv` in favor of `astral-uv`.
  - **Verified hazards in `untitled-data-dlt` (`dlt-skill/SKILL.md`):**
    1. Prescribes `pip install "dlt[<destination>,workspace]"` (line 92) and `python scripts/install_packages.py` inside `uv`-managed (`uv.lock`) repositories, contradicting `astral-uv` (flagged by `skill:lint` as `uv-pip-conflict`).
    2. Prescribes storing credentials in plaintext `.dlt/secrets.toml` (lines 96, 109, 338, 380) and bundles `assets/templates/.dlt/secrets.toml`, contradicting `fnox` keychain-backed secret injection (`fnox.toml` / `mise` `[secrets.fnox]`; flagged by `skill:lint` as `fnox-plaintext-secrets-conflict`).
    3. `untitled-data-dlt-dagster` still directs external-compute tasks to the retired `dagster-integrations` skill name (now part of `dagster-expert`) and suggests `npx skills add` for companion skills (install from `agent-skills` via APM instead).
  - **Guidance:** Removed from `agent-references/apm.yml`; retained in the catalog strictly as opt-in specialist entries for Dagster+dlt repos. Prefer concise repo-local `AGENTS.md` / `fnox` instructions for small `dlt` pipelines; where `untitled-data-dlt` is kept, add explicit repo-local waivers in `.agents/skill-overrides.md` documenting `uv` and `fnox` precedence.

## Python best practices (`ludo-technologies/python-best-practices`)

- **`ludo-python-*` (`ludo-python-coding-standards`, `ludo-python-data-science`, `ludo-python-testing`, `ludo-python-tooling`, `ludo-python-web-application`):** **Pruned from catalog** (archived change `2026-11-28-prune-conflicting-upstream-skills`).
  - **Verified hazards in `ludo-python-testing` (`testing/SKILL.md`):**
    1. Affirmatively prescribes `unittest.mock.patch` and `pytest-mock` (`mocker.patch(..., autospec=True)`, `MockerFixture`, lines 100–108), directly conflicting with repositories that ban `unittest.mock` via Ruff `TID251` (`[tool.ruff.lint.flake8-tidy-imports.banned-api]`) in favor of real collaborators, `monkeypatch`, or explicit I/O fakes (flagged by `skill:lint` as `banned-api-conflict`).
    2. Uses Claude Code-specific `paths:` frontmatter globs (lines 4–8) and embeds a broken cross-skill relative link `[tooling / test-pytest](../tooling/rules/test-pytest.md)` (line 118) whenever `ludo-python-tooling` is not co-installed (flagged by `skill:lint` as `broken-cross-skill-link`).
    3. Overlaps across tooling/testing policy with first-party `astral-ty` and `astral-uv` (plus `astral-ruff`, later pruned in `v0.4.0` in favor of mechanical Ruff CLI enforcement) and authored `test-and-ci-scoping`.

## DuckDB skills (`duckdb/duckdb-skills`)

- **`duckdb-*` (`duckdb-attach-db`, `duckdb-convert-file`, `duckdb-docs`, `duckdb-install`, `duckdb-query`, `duckdb-read-file`, `duckdb-read-memories`, `duckdb-s3-explore`, `duckdb-spatial`):** **Pruned from catalog** (archived change `2026-11-28-prune-conflicting-upstream-skills`).
  - **Verified hazards in `duckdb-attach-db`, `duckdb-query`, and `duckdb-read-file` (`SKILL.md`):**
    1. Built as Claude Code slash-command plugins rather than harness-neutral Agent Skills: declare Claude-only `argument-hint:` and `allowed-tools: Bash` frontmatter and rely on positional template arguments (`$0`, `$@`, `${1:-...}`) with no cross-CLI fallback (flagged by `skill:lint` as `non-portable-argument-hint`).
    2. Delegate via Claude-only slash commands (`/duckdb-skills:install-duckdb`, `/duckdb-skills:query`, `/duckdb-skills:duckdb-docs`) that fail in Antigravity and Codex (flagged by `skill:lint` as `non-portable-slash-delegation`).
    3. `attach-db` and `query` encourage persistent `.duckdb-skills/state.sql` or `~/.duckdb-skills/<project-id>/state.sql` session state that conflicts with ephemeral, cache-isolated, or single-writer DuckDB lakehouse architectures.

## Skill authoring (`openai/skills`)

- **`openai-skill-creator` (`openai/skills`, `skills/.system/skill-creator`):** **Pruned from catalog** (archived change `2026-11-28-prune-conflicting-upstream-skills`).
  - **Verified hazards:** Completely superseded by authored `my-skill-creator` (which already carries a distilled reference snapshot at `skills/my-skill-creator/references/openai-skill-creator.md`). Upstream `openai-skill-creator` prescribes Codex-only `agents/openai.yaml` metadata, `scripts/init_skill.py` / `scripts/quick_validate.py`, and forbids extra YAML frontmatter keys—directly colliding with `my-skill-creator`'s triggers and contradicting this catalog's harness-neutral `task new`, `skills-ref validate`, `evals/`, and APM marketplace flow.

## Google DeepMind science skills

- **`google-deepmind/science-skills` (`science-*`, `genomics`, `scientific-literature`):** This catalog excludes upstream `skills/uv` (collides with `astral-uv` and recommends `curl | sh` over `mise`), `skills/credentials` (instructs appending plaintext API keys to `~/.env`), `skills/workflow_skill_creator` (collides with `my-skill-creator` and `openai-skill-creator`), and the structural-biology and chemistry subsets.
- **`science-predictingthepast` (pruned):** Removed from `plugins/scientific-literature/apm.yml` and the catalog (`2026-11-28-prune-conflicting-upstream-skills`) because it targets ancient Greek/Latin epigraphy restoration (`predictingthepast`) rather than general scientific/biomedical literature search (`arxiv`, `biorxiv`, `europepmc`, `openalex`, `pubmed`, `clinical-trials`, `openfda`).
- **Runtime prerequisites and secrets:** Ensure `uv` is available on `PATH` (for example via `mise`). Most databases work keyless at lower rate limits. When a skill requires an API key (`ALPHAGENOME_API_KEY`, `NCBI_API_KEY`, `OPENALEX_API_KEY`, `OPENFDA_API_KEY`, `USER_EMAIL`), supply it through standard environment variables (such as `fnox`/`mise` grants or a gitignored project `.env`) rather than `~/.env`.

## Documentation specialists

- **`getsentry/skills` (`getsentry-agents-md`) and `wshobson/agents` (`wshobson-adr`, pruned):** `getsentry-agents-md` remains cataloged alongside authored `technical-docs`, `oss-community-docs`, and `legacy-codebase-docs` (grouped in `plugins/docs` and `plugins/oss-docs`).
  - **Verified hazards in `wshobson-adr` (`architecture-decision-records/SKILL.md`, pruned):** Prescribes `brew install adr-tools` (outside `mise`) and heavyweight multi-team review checklists ("At least 2 senior engineers reviewed", "Affected teams consulted", "Team notified", "Implementation tickets created", lines 134–148) that conflict with lean single-user repositories where architectural decisions live in OpenSpec `design.md`. Removed from `plugins/docs`, `plugins/oss-docs`, and the catalog (`2026-11-28-prune-conflicting-upstream-skills`).
- **Rejected alternatives:** This catalog excludes `riekelt/technical-writer` specialists because they depend on a shared `technical-writing` base skill whose broad trigger and design-doc/issue routing collide with `technical-docs` and OpenSpec (its MIT truth-grounding and legacy-survey patterns are adapted directly into `technical-docs` and `legacy-codebase-docs`). It also excludes `wondelai/skills` `technical-documentation` because its catch-all documentation trigger collides with `technical-docs`.

## Code review and refactoring

- **`awesome-copilot-review-and-refactor` (`github/awesome-copilot`, `skills/review-and-refactor`):** **Pruned from catalog** — superseded by authored `critic` and `simplifier` role skills (`0.2.0`), with zero downstream consumer references confirmed via `task project:inventory`.
- **`receiving-code-review` (`obra/superpowers`, `skills/receiving-code-review`, MIT):** Cataloged as an opt-in, harness-neutral skill covering code-review _reception_ (anti-sycophancy technical verification, YAGNI checks, clarifying all unclear multi-item feedback before partial edits, and GitHub inline review thread replies), complementing authored `critic` (giving review) and `builder` (implementing agreed contracts).
