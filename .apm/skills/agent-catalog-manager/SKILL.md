---
name: agent-catalog-manager
description: Use when equipping a consumer project or user scope with APM skills, meta-bundles, or MCP servers from t-silvers/agent-catalog, editing apm.yml, running apm install/approve/update/audit/export-patch (with fnox for secret-backed MCPs), or graduating a repo-local skill into the catalog. Do not use for authoring, reviewing, or evaluating skills inside agent-catalog itself.
metadata:
  author: t-silvers
  version: "0.4.9"
---

# Agent Catalog Manager (APM Consumer Workflow)

Equip consumer repositories—and, when explicitly approved, user scope—with vetted skills, curated bundles, and declarative MCP servers from `t-silvers/agent-catalog`, keeping lockfiles portable and context scoped to the repository's actual stack.

## Declarative Project Installs (Skills, Bundles, & MCPs)

1. **Edit `apm.yml` directly**, declaring your harness `targets:` (e.g., `[antigravity, codex]`), the `agent-catalog` marketplace (`source: t-silvers/agent-catalog`), `dependencies.apm` entries as `{ name: <skill-or-bundle>, marketplace: agent-catalog }`, and any direct registry MCPs under `dependencies.mcp`.
2. **Run bare `apm install`** in the project root to fetch packages and write `apm.lock.yaml`. (An info notice about unpinned marketplace bundles in `apm.yml` is expected—exact commit SHAs are locked in `apm.lock.yaml` so `apm install --frozen` remains deterministic while `apm update` works cleanly.)
3. **Understand APM `v0.39.2` MCP approval (`executables:` gate vs. transitive parking):**
   - **Direct MCP-bearing bundles** (declared directly in project `apm.yml`, e.g., `dlt-mcp`): when the repo has no `executables:` block yet, bare `apm install` deploys the MCP immediately (`[deployed: no executables policy]`). To opt into pinned `sha256:` verification (`executables.allow`), inspect via `apm approve --pending`, run `apm approve <pkg>` for **every** desired executable-bearing package (note: approving one package enables the repo's default-deny `executables:` gate and parks any other unapproved package on the next install), then re-run bare `apm install` to reconcile `apm.lock.yaml`.
   - **Depth-2+ transitive MCP servers** (pulled in indirectly by another dependency): parked automatically as `untrusted-transitive` until approved via `apm approve <pkg>` and re-installed. Avoid `--trust-transitive-mcp` for durable installs—it is ephemeral for a single run only (stripped on the next bare `apm install`) and fails `apm audit --ci`.
   - Commit both `apm.yml` and `apm.lock.yaml`.
4. **Never run positional `apm install <pkg>@agent-catalog`:** APM `v0.39.2` omits `marketplaces:` and writes resolved raw or machine-local `file://` URLs into `apm.yml`, breaking fresh clones and sandboxes.
5. **Restore, remove, and verify deterministically:** Use `apm install --frozen` and `apm audit --ci` in fresh clones (or `apm install --root <dir> --frozen` for isolated sandboxes/evals).
   - **Project scope removals/renames:** Edit `apm.yml` (or run `apm uninstall <old-pkg>`) first, then run `apm prune` if stale `apm_modules/` directories remain, followed by `apm update --yes`.
   - **User scope removals/renames:** Run `apm uninstall -g <old-pkg>`, or edit `~/.apm/apm.yml` and run `apm install -g` (never run `cd ~/.apm && apm prune`—`apm prune` has no `-g` flag and resolves project-scope paths relative to `cwd`).
6. **Never bypass APM or mutate `.agents/skills/`:** Do not drop unreviewed public GitHub skill URLs into project `apm.yml` or run tool-native skill installers/updaters (`npx skills add`, `modal skills update`, etc.) inside an APM-managed repository—they drift against `apm.lock.yaml` and break `apm audit --ci`; refresh via `apm update` instead unless the user explicitly overrides this rule.

## Stack & MCP Catalog

Prefer `plugins/` bundles over listing individual skills one by one, keeping installed skills and MCPs scoped to the repository's actual stack and domain. Inspect `marketplace.json` or `plugins/*/apm.yml` for current bundle membership, versions, and descriptions:

- **Core, Roles & Docs:** `dev-baseline`, `astral`, `roles`, `docs`, `oss-docs`.
- **Data & Containers:** `dbt`, `dbt-platform`, `docker`, `docker-sandboxes`, `docker-agent`.
- **Read-Only MCP Bundles:**
  - `dlt-mcp`: pinned read-only `dlt-mcp[duckdb]` + `dlt` skill for inspecting live `dlt` pipelines and DuckDB schemas/state (see `plugins/dlt-mcp/apm.yml` for the current pin).
- **Registry MCPs with Secrets (`dependencies.mcp` + `fnox`):**
  - Omit `env:` overrides on registry MCP entries in `apm.yml` so APM resolves required env vars from the shell environment rather than writing literal `"${VAR}"` strings; never commit literal API keys into `apm.yml`, `.codex/config.toml`, or `mcp_config.json`. Use bare registry IDs (e.g., `- io.github.upstash/context7`) when every manifest target should receive the server, or object form with per-server `targets:` (e.g., `{ name: io.github.upstash/context7, targets: [codex] }`) when another harness uses a native/OAuth plugin—narrowing `targets:` prunes dropped harnesses automatically on `apm install -g` / `task apm:install:global`.
  - Resolve secrets at install time with `fnox exec --redact -- apm install -g` (or `task apm:install:global` inside `agent-catalog`).
  - If Codex reports a conflicting native MCP connection in `~/.codex/config.toml`, remove or rename the manual entry first—APM's `--force` intentionally never overwrites pre-existing native user connections.
- **Formal & Science:** `lean`, `mathlib`, `scientific-literature`, `genomics`.
- **Opt-in individual skills:** Cherry-pick standalone specialists only when needed (e.g., `python-clean-contracts`, `quarto-manuscript`, `project-kickoff`, `dlt`, `dbt-duckdb`, `dagster`, `bats`, `repo-doctor`, `blind-funnel-review`, `modal`, `receiving-code-review`, `colima`, `dagster-expert`—see `marketplace.json` for the complete list).

## Global Scope & Zero Duplicate Roles

- Keep `~/.apm/apm.yml` restricted to global control-plane skills (`agent-catalog-manager`, `tool-radar`, `notion-stream`) and shared read-only registry MCPs (such as `io.github.upstash/context7`).
- **Never install `roles` or domain bundles globally via APM:** keep domain bundles project-scoped so unrelated sessions stay focused; reserve GUI harness plugins for hosted/OAuth MCP integrations.
- Treat `~/.apm/` and `~/.config/` as read-only unless the user explicitly consents before any global edit.

## Local Patches, Graduation & Handoffs

- **Export edits to cataloged skills:** Run `apm export-patch` from the project root instead of maintaining ad-hoc edits inside `.agents/skills/`.
- **Graduate a proven repo-local skill:** Copy the validated skill directory (including any `assets/`, `references/`, or `scripts/`) into `<agent-catalog>/.apm/skills/<name>/`, add it to `agent-catalog/apm.yml` under `marketplace.packages`, run `task pack && apm install`, and verify with `task format && task check && task apm:check && task pack:check`.
- **Author, review, or vet upstream skills inside `agent-catalog`:** Follow `skill-authoring` when available; otherwise follow `agent-catalog/README.md`.
