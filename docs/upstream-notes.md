# Upstream curation notes

[Back to README](../README.md)

Curation notes for upstream Agent Package Manager (APM) catalog entries: why selected skills are included or excluded, Model Context Protocol (MCP) boundaries, portability caveats, and runtime prerequisites. See [apm.yml](../apm.yml) for exact pinned commits and SPDX licenses, and [workflow-reference.md](workflow-reference.md) for catalog workflows.

## Dagster and dlt

- **`dagster-io/skills` (`dagster-expert` — cataloged):**
  - Upstream merged `dg` and `dagster-integrations` into `dagster-expert`, made `dignified-python` private, and left `plugins/dagster-expert/` as a deprecated stub.
  - This catalog pins `plugins/dagster/skills/dagster-expert` directly from `dagster-io/skills` (see [apm.yml](../apm.yml) for the pinned commit) and leaves out the bundled OAuth Dagster+ MCP server (`https://mcp.agent.dagster.cloud/mcp` for US; `https://mcp.agent.eu.dagster.cloud/mcp` for EU) so hosted OAuth setup stays per-harness.
  - When Dagster+ MCP is connected separately, `dagster-expert` detects its tools automatically and falls back to `dg api` otherwise.
- **`untitled-data-company/data-skills` (`dlt-skill`, `dlt-dagster` — excluded):**
  1. Prescribes `pip install "dlt[<destination>,workspace]"` and `python scripts/install_packages.py` inside `uv`-managed (`uv.lock`) repos, conflicting with `astral-uv`.
  2. Prescribes storing plaintext credentials in `.dlt/secrets.toml` (and bundles a template for it) instead of resolving secrets from environment variables or a secret manager.
  3. References the retired `dagster-integrations` skill name (now part of `dagster-expert`) and `npx skills add`.

## Python best practices (`ludo-technologies/python-best-practices`)

- **`ludo-python-*` (excluded):**
  1. `testing/SKILL.md` prescribes `unittest.mock.patch` and `pytest-mock` (`mocker.patch(..., autospec=True)`), conflicting with test suites that prefer real collaborators, `monkeypatch`, or lightweight I/O fakes.
  2. Uses harness-specific `paths:` frontmatter globs and embeds relative cross-skill links that break when sibling skills are not co-installed.
  3. Overlaps with first-party `astral-ty` and `astral-uv` (plus Ruff CLI checks) and authored `test-and-ci-scoping`.

## DuckDB skills (`duckdb/duckdb-skills`)

- **`duckdb-*` (excluded):** Structured as single-harness slash-command plugins (`argument-hint:`, `allowed-tools: Bash`, positional `$0`/`$@` templates, `/duckdb-skills:*` invocations) with no cross-CLI fallback, and encourages persistent `.duckdb-skills/state.sql` files that clash with ephemeral or single-writer DuckDB setups.

## Skill authoring (`openai/skills`)

- **`openai-skill-creator` (excluded):** Covered by authored `skill-authoring` (which ships a distilled reference snapshot at `.apm/skills/skill-authoring/references/openai-skill-creator.md`). Upstream prescribes vendor-specific `agents/openai.yaml` metadata, `scripts/init_skill.py`, and frontmatter rules that clash with this catalog's harness-neutral `.apm/skills/` layout.

## Google DeepMind science skills (`google-deepmind/science-skills`)

- **Excluded upstream skills:**
  - `skills/uv`: overlaps with `astral-uv` and recommends `curl | sh` over `mise`.
  - `skills/credentials`: instructs appending plaintext API keys to `~/.env`.
  - `skills/workflow_skill_creator`: overlaps with `skill-authoring`.
  - `skills/predictingthepast`: ancient Greek/Latin epigraphy restoration rather than general scientific literature search.
  - Structural-biology and chemistry subsets (outside the current bundle scope).
- **Runtime prerequisites and secrets:** Ensure `uv` is on `PATH` (for example via `mise`). Most databases work without keys at lower rate limits; pass optional or required API keys (`ALPHAGENOME_API_KEY`, `NCBI_API_KEY`, `OPENALEX_API_KEY`, `OPENFDA_API_KEY`, `USER_EMAIL`) through environment variables (via a secret manager or a gitignored project `.env`) rather than appending them to `~/.env`.

## Documentation specialists

- **`getsentry/skills` (`getsentry-agents-md` — cataloged):** Bundled alongside authored `technical-docs` and `oss-community-docs` in `plugins/docs` and `plugins/oss-docs`.
- **`wshobson/agents` (`architecture-decision-records` — excluded):** Prescribes `brew install adr-tools` outside `mise` and heavyweight multi-team sign-off checklists unsuitable for lean repositories.
- **Other excluded docs skills:**
  - `riekelt/technical-writer` specialists depend on a broad catch-all `technical-writing` base skill (its MIT truth-grounding and legacy-survey patterns are adapted into `technical-docs`).
  - `wondelai/skills` `technical-documentation` has broad trigger overlap with `technical-docs`.

## Modal (`modal-labs/modal-client`)

- **`modal` (`py/modal/skills/modal`, Apache-2.0 — cataloged):**
  - Pinned directly from upstream Git rather than vendoring the 2.2 MB CLI-generated doc dump (`modal skills install`).
  - Upstream `SKILL.md` mentions `modal skills update` when `metadata.version` differs from `modal --version`. In APM-managed repos, refresh via `apm update` instead of `modal skills update` or `modal skills install` so `.agents/skills/modal/` stays in sync with `apm.lock.yaml`.
  - Provide `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` through environment variables or a secret manager rather than `~/.modal.toml`.

## Code review and refactoring

- **`github/awesome-copilot` (`review-and-refactor`, `code-exemplars-blueprint-generator` — excluded):** `review-and-refactor` overlaps with authored `critic` and `simplifier`; `code-exemplars-blueprint-generator` is a Copilot-specific prompt template rather than a harness-neutral Agent Skill.
- **`obra/superpowers` (`receiving-code-review`, MIT — cataloged):** Opt-in, harness-neutral skill covering code-review reception (technical verification, YAGNI checks, clarifying multi-item feedback before partial edits, and GitHub inline review replies), complementing authored `critic` and `builder`.

## Testing, MCP, and evaluation exclusions

- **`HypothesisWorks/hypothesis` (`.claude/commands/hypothesis.md` — excluded):** Packaged as a Claude Code slash command under MPL-2.0 rather than a harness-neutral `SKILL.md` bundle.
- **`motherduckdb/mcp-server-motherduck` (not bundled in `plugins/`):** Requires a project-specific `--db-path /path/to/file.duckdb` or a `MOTHERDUCK_TOKEN` (`--db-path md:`), so it belongs in per-project configuration rather than a shared, credential-free `plugins/*-mcp/` bundle. [plugins/dlt-mcp/apm.yml](../plugins/dlt-mcp/apm.yml) stays pinned directly to upstream `dlt-mcp[duckdb]`.
- **`wshobson/agents` (`PluginEval` LLM/Monte-Carlo layers — excluded):** Upstream notes that its LLM-judge and Monte-Carlo layers are unvalidated against human labels; catalog verification relies on deterministic static checks (`scripts/lint_skills.py`, `shellcheck`, and `apm audit --ci`).
