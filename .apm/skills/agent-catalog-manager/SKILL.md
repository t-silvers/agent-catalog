---
name: agent-catalog-manager
description: Use when equipping a consumer project or user scope with APM skills, meta-bundles, MCP servers, or bundled workflows from t-silvers/agent-catalog, editing apm.yml, running apm install/update/audit/export-patch (with fnox for secret-backed MCPs), or graduating a repo-local skill/workflow into the catalog. Do not use for authoring, reviewing, or evaluating skills inside agent-catalog itself.
metadata:
  author: t-silvers
  version: "0.4.0"
---

# Agent Catalog Manager (APM Consumer Workflow)

Equip consumer repositories—and, when explicitly approved, user scope—with vetted skills, meta-bundles, declarative MCP servers, and bundled agent workflows from `t-silvers/agent-catalog`, keeping lockfiles portable and context scoped to the repository's actual stack.

## Declarative Project Installs (Skills, Bundles, & MCPs)

1. **Edit `apm.yml` directly**, declaring your harness `targets:` (e.g., `[antigravity, codex]`), the `agent-catalog` marketplace (`source: t-silvers/agent-catalog`), `dependencies.apm` entries as `{ name: <skill-or-bundle>, marketplace: agent-catalog }`, and any direct registry MCPs under `dependencies.mcp`.
2. **Run bare `apm install`** in the project root, then commit `apm.yml` and `apm.lock.yaml`.
   - When adding a catalog bundle that ships a transitive stdio MCP server (`dlt-mcp`, `duckdb-mcp`), run `apm install --trust-transitive-mcp` (or persist consent via `apm approve <pkg>`).
   - An info notice about unpinned marketplace bundles in `apm.yml` is expected—exact commit SHAs are locked in `apm.lock.yaml` so `apm install --frozen` remains deterministic while `apm update` works cleanly.
3. **Never run positional `apm install <pkg>@agent-catalog`:** APM `v0.39.2` omits `marketplaces:` and writes resolved raw or machine-local `file://` URLs into `apm.yml`, breaking fresh clones and sandboxes.
4. **Restore and verify deterministically:** Use `apm install --frozen` (adding `--trust-transitive-mcp` if the repo declares transitive MCP bundles) and `apm audit --ci` in fresh clones (or `apm install --root <dir> --frozen` for isolated sandboxes/evals). Before refreshing after a catalog removal or rename, run `apm prune` before `apm update --yes`.
5. **Never bypass APM or mutate `.agents/skills/`:** Do not drop unreviewed public GitHub skill URLs into project `apm.yml` or run tool-native skill installers/updaters (`npx skills add`, `modal skills update`, etc.) inside an APM-managed repository—they drift against `apm.lock.yaml` and break `apm audit --ci`; refresh via `apm update` instead unless the user explicitly overrides this rule.

## Stack, MCP, & Workflow Catalog

Prefer `plugins/` meta-bundles over listing individual skills one by one, keeping installed skills and MCPs scoped to the repository's actual stack and domain:

- **Core, Roles & Docs:** `dev-baseline` (`mise`, `taskfile`, `test-and-ci-scoping`), `astral` (`astral-uv`, `astral-ty`), `roles` (`architect`, `builder`, `simplifier`, `critic`, `verifier`), `docs` (`technical-docs`, `getsentry-agents-md`), `oss-docs` (`technical-docs`, `oss-community-docs`, `getsentry-agents-md`).
- **Data & Containers:** `dbt` (4), `dbt-platform` (5), `docker` (4), `docker-sandboxes` (3), `docker-agent` (3).
- **Read-Only MCP Bundles (`--trust-transitive-mcp`):**
  - `dlt-mcp`: read-only `dlt-mcp[duckdb]` + `dlt` skill for inspecting live `dlt` pipelines and DuckDB schemas/state.
  - `duckdb-mcp`: read-only `mcp-server-motherduck` for local DuckDB/Parquet SQL inspection.
- **Registry MCPs with Secrets (`dependencies.mcp` + `fnox`):**
  - Declare env placeholders (`"${CONTEXT7_API_KEY}"`) in `apm.yml`—never commit literal API keys into `apm.yml`, `.codex/config.toml`, or `mcp_config.json`.
  - Resolve secrets at install time with `fnox exec --redact -- apm install -g` (or `task apm:install:global` in `agent-catalog`).
  - If Codex reports a conflicting native MCP connection in `~/.codex/config.toml`, remove or rename the manual entry first—APM's `--force` intentionally never overwrites pre-existing native user connections.
- **Formal & Science:** `lean` (4), `mathlib` (5), `scientific-literature` (7), `genomics` (15).
- **Opt-in individual skills & bundled workflows:** Cherry-pick standalone specialists only when needed (`dlt`, `dbt-duckdb`, `dagster`, `phased-refactor` [bundles `assets/workflow.lobster` + `assets/workflow.prose.md`], `bats`, `repo-doctor`, `blind-funnel-review`, `modal`, `receiving-code-review`, `colima`, `dagster-expert`).

## Global Scope & Zero Duplicate Roles

- Keep `~/.apm/apm.yml` restricted to global control-plane skills (`agent-catalog-manager`, optionally `phased-refactor`) and shared read-only registry MCPs (such as `io.github.upstash/context7`).
- **Never install `roles` or domain bundles globally via APM:** keep domain bundles project-scoped so unrelated sessions stay focused; reserve GUI harness plugins for hosted/OAuth MCP integrations.
- Treat `~/.apm/` and `~/.config/` as read-only unless the user explicitly consents before any global edit.

## Local Patches, Graduation & Handoffs

- **Export edits to cataloged skills:** Run `apm export-patch` from the project root instead of maintaining ad-hoc edits inside `.agents/skills/`.
- **Graduate a proven repo-local skill or workflow:** Copy the validated skill directory (including any `assets/`, `references/`, or `scripts/`) into `<agent-catalog>/.apm/skills/<name>/`, add it to `agent-catalog/apm.yml` under `marketplace.packages`, and run `apm pack --force` (`task pack`).
- **Author, review, or vet upstream skills inside `agent-catalog`:** Follow `skill-authoring` when available; otherwise follow `agent-catalog/README.md`.
