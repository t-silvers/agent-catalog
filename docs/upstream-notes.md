# Upstream curation notes

[Back to README](../README.md)

Exception-only reference notes for upstream Agent Package Manager (APM) catalog entries: intentional exclusions, overlapping skills, Model Context Protocol (MCP) boundaries, verified semantic/portability hazards, rejected alternatives, and runtime caveats. Check [apm.yml](../apm.yml) for pinned commits and licenses and [workflow-reference.md](workflow-reference.md) for catalog mechanics.

## Dagster and dlt

- **`dagster-io/skills` (`dagster-expert`):** Upstream merged `dg` and `dagster-integrations` into `dagster-expert`, moved `dignified-python` private, and left `plugins/dagster-expert/` as a deprecated migration stub. This catalog pins `plugins/dagster/skills/dagster-expert` from `release-stable` (`v1.13.31`) and omits the bundled OAuth Dagster+ MCP server (`https://mcp.agent.dagster.cloud/mcp` for US or `https://mcp.agent.eu.dagster.cloud/mcp` for EU) so hosted OAuth MCP configuration stays per-harness. If you connect Dagster+ MCP separately, `dagster-expert` detects its tools automatically and falls back to `dg api` otherwise.
- **`untitled-data-company/data-skills` (`dlt-skill`, `dlt-dagster` — excluded):** Excluded due to verified semantic hazards:
  1. Prescribes `pip install "dlt[<destination>,workspace]"` and `python scripts/install_packages.py` inside `uv`-managed (`uv.lock`) repositories, contradicting `astral-uv`.
  2. Prescribes storing credentials in plaintext `.dlt/secrets.toml` and bundles `assets/templates/.dlt/secrets.toml`, contradicting keychain-backed `fnox` secret injection (`fnox.toml` / `mise` `[secrets.fnox]`).
  3. References the retired `dagster-integrations` skill name (now part of `dagster-expert`) and `npx skills add`.

## Python best practices (`ludo-technologies/python-best-practices`)

- **`ludo-python-*` (excluded):** Excluded due to verified hazards in `testing/SKILL.md`:
  1. Affirmatively prescribes `unittest.mock.patch` and `pytest-mock` (`mocker.patch(..., autospec=True)`), directly conflicting with repositories that ban `unittest.mock` via Ruff `TID251` in favor of real collaborators, `monkeypatch`, or explicit I/O fakes.
  2. Uses harness-specific `paths:` frontmatter globs and embeds broken cross-skill relative links whenever sibling skills are not co-installed.
  3. Overlaps with first-party `astral-ty` and `astral-uv` (plus mechanical Ruff CLI enforcement) and authored `test-and-ci-scoping`.

## DuckDB skills (`duckdb/duckdb-skills`)

- **`duckdb-*` (excluded):** Excluded because upstream skills are structured as single-harness slash-command plugins (`argument-hint:`, `allowed-tools: Bash`, positional `$0`/`$@` templates, `/duckdb-skills:*` invocations) with no cross-CLI fallback, and encourage persistent `.duckdb-skills/state.sql` state conflicting with ephemeral or single-writer DuckDB architectures.

## Skill authoring (`openai/skills`)

- **`openai-skill-creator` (excluded):** Superseded by authored `skill-authoring` (which includes a distilled reference snapshot at `.apm/skills/skill-authoring/references/openai-skill-creator.md`). Upstream `openai-skill-creator` prescribes vendor-specific `agents/openai.yaml` metadata, `scripts/init_skill.py`, and restrictive frontmatter rules colliding with this catalog's harness-neutral `.apm/skills/` workflow.

## Google DeepMind science skills

- **`google-deepmind/science-skills` (`science-*`, `genomics`, `scientific-literature`):** This catalog excludes upstream `skills/uv` (collides with `astral-uv` and recommends `curl | sh` over `mise`), `skills/credentials` (instructs appending plaintext API keys to `~/.env`), `skills/workflow_skill_creator` (collides with `skill-authoring`), `skills/predictingthepast` (ancient Greek/Latin epigraphy restoration rather than general scientific literature search), and the structural-biology and chemistry subsets.
- **Runtime prerequisites and secrets:** Ensure `uv` is available on `PATH` (for example via `mise`). Most databases work keyless at lower rate limits. When a skill requires an API key (`ALPHAGENOME_API_KEY`, `NCBI_API_KEY`, `OPENALEX_API_KEY`, `OPENFDA_API_KEY`, `USER_EMAIL`), supply it through standard environment variables (such as `fnox`/`mise` grants or a gitignored project `.env`) rather than `~/.env`.

## Documentation specialists

- **`getsentry/skills` (`getsentry-agents-md`) and `wshobson/agents` (`architecture-decision-records`, excluded):** `getsentry-agents-md` is cataloged alongside authored `technical-docs` (which includes legacy codebase reconstruction) and `oss-community-docs` in `plugins/docs` and `plugins/oss-docs`. Upstream `wshobson/agents` ADR skill is excluded because it prescribes `brew install adr-tools` outside `mise` and heavyweight multi-team sign-off checklists unsuitable for lean repositories.
- **Rejected alternatives:** Excludes `riekelt/technical-writer` specialists because they depend on a broad catch-all `technical-writing` base skill (its MIT truth-grounding and legacy-survey patterns are adapted directly into `technical-docs`). Also excludes `wondelai/skills` `technical-documentation` due to broad trigger overlap with `technical-docs`.

## Modal (`modal-labs/modal-client`)

- **`modal` (`py/modal/skills/modal`, Apache-2.0):** Pinned directly from upstream Git without vendoring the 2.2 MB CLI-generated doc dump (`modal skills install`). Upstream `SKILL.md` mentions running `modal skills update` when `metadata.version` differs from `modal --version`; in APM-managed repositories, never run `modal skills update` or `modal skills install` (refresh via `apm update` instead so `.agents/skills/modal/` stays locked). Supply `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` through environment variables (`fnox`/`mise`) rather than `~/.modal.toml`.

## Code review and refactoring

- **`github/awesome-copilot` (`review-and-refactor`, `code-exemplars-blueprint-generator`, excluded):** `review-and-refactor` is superseded by authored `critic` and `simplifier`; `code-exemplars-blueprint-generator` is a Copilot-specific pseudo-templated prompt string rather than a harness-neutral Agent Skill (superseded by matklad `ARCHITECTURE.md` and live CI-tested Reference Apps).
- **`receiving-code-review` (`obra/superpowers`, `skills/receiving-code-review`, MIT):** Cataloged as an opt-in, harness-neutral skill covering code-review _reception_ (anti-sycophancy technical verification, YAGNI checks, clarifying multi-item feedback before partial edits, and GitHub inline review thread replies), complementing authored `critic` (giving review) and `builder` (implementing agreed contracts).

## Testing, MCP & evaluation exclusions

- **`HypothesisWorks/hypothesis` (`.claude/commands/hypothesis.md`, excluded):** Packaged as a Claude Code slash command under MPL-2.0 rather than a harness-neutral `SKILL.md` Agent Skill bundle; revisit if upstream publishes an official Agent Skill or author a standalone MIT property-testing skill once reused across ≥2 projects.
- **`motherduckdb/mcp-server-motherduck` (not bundled in `plugins/`):** Requires either a project-specific `--db-path /path/to/file.duckdb` or a credentialed `MOTHERDUCK_TOKEN` (`--db-path md:`), so it belongs in per-project config (injected via `fnox` read-scaling tokens) rather than a public credential-free `plugins/*-mcp/` bundle. Keep `plugins/dlt-mcp/` pinned to upstream `dlt-mcp[duckdb]==0.3.0` without forking.
- **`wshobson/agents` (`PluginEval` LLM/Monte-Carlo layers, excluded):** Upstream's own docs disclose that its LLM-judge and Monte-Carlo layers are unvalidated against human labels; keep skill verification anchored to deterministic static checks (`skills-ref validate`, `apm audit --ci`, and frontmatter/link lint).
