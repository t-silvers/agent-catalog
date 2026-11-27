# Upstream curation notes

[Back to README](../README.md)

Exception-only reference notes for upstream Agent Package Manager (APM) catalog entries: intentional exclusions, overlapping skills, Model Context Protocol (MCP) boundaries, rejected alternatives, and runtime caveats. Check [apm.yml](../apm.yml) for pinned commits and licenses, and [workflow-reference.md](workflow-reference.md) for catalog mechanics.

## Dagster and dlt

- **`dagster-io/skills` (`dagster-expert`):** Upstream merged `dg` and `dagster-integrations` into `dagster-expert`, moved `dignified-python` private, and left `plugins/dagster-expert/` as a deprecated migration stub. This catalog pins `plugins/dagster/skills/dagster-expert` from `release-stable` (`v1.13.31`) and omits the bundled OAuth Dagster+ MCP server (`https://mcp.agent.dagster.cloud/mcp` for US or `https://mcp.agent.eu.dagster.cloud/mcp` for EU) so hosted OAuth MCP configuration stays per-harness. If you connect Dagster+ MCP separately, `dagster-expert` detects its tools automatically and falls back to `dg api` otherwise.
- **`untitled-data-company/data-skills` (`untitled-data-dlt`, `untitled-data-dlt-dagster`):** Cataloged alongside `dagster-expert` because `dagster-expert`'s `references/integrations/dagster-dlt/INDEX.md` is a link stub to Dagster docs, whereas `untitled-data-dlt-dagster` covers Component (`defs.yaml` and `loads.py`), Pythonic (`@dlt_assets`), secrets, incremental loading, backfills, and parallelization. Pair `untitled-data-dlt`, `untitled-data-dlt-dagster`, and `dagster-expert` in `dlt`-on-Dagster projects. Two caveats apply: `untitled-data-dlt-dagster` still directs external-compute tasks to the retired `dagster-integrations` skill name (now part of `dagster-expert`) and suggests `npx skills add` for companion skills (install from `agent-skills` via APM instead). This catalog excludes upstream `skills/uv` in favor of `astral-uv`.

## Google DeepMind science skills

- **`google-deepmind/science-skills` (`science-*`, `genomics`, `scientific-literature`):** This catalog excludes upstream `skills/uv` (collides with `astral-uv` and recommends `curl | sh` over `mise`), `skills/credentials` (instructs appending plaintext API keys to `~/.env`), `skills/workflow_skill_creator` (collides with `my-skill-creator` and `openai-skill-creator`), and the structural-biology and chemistry subsets.
- **Runtime prerequisites and secrets:** Ensure `uv` is available on `PATH` (for example via `mise`). Most databases work keyless at lower rate limits. When a skill requires an API key (`ALPHAGENOME_API_KEY`, `NCBI_API_KEY`, `OPENALEX_API_KEY`, `OPENFDA_API_KEY`, `USER_EMAIL`), supply it through standard environment variables (such as `fnox`/`mise` grants or a gitignored project `.env`) rather than `~/.env`.

## Documentation specialists

- **`wshobson/agents` (`wshobson-adr`) and `getsentry/skills` (`getsentry-agents-md`):** Cataloged as standalone, narrow-trigger specialists alongside authored `technical-docs`, `oss-community-docs`, and `legacy-codebase-docs` (grouped in `plugins/docs` and `plugins/oss-docs`).
- **Rejected alternatives:** This catalog excludes `riekelt/technical-writer` specialists because they depend on a shared `technical-writing` base skill whose broad trigger and design-doc/issue routing collide with `technical-docs` and OpenSpec (its MIT truth-grounding and legacy-survey patterns are adapted directly into `technical-docs` and `legacy-codebase-docs`). It also excludes `wondelai/skills` `technical-documentation` because its catch-all documentation trigger collides with `technical-docs`.
