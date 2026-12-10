---
name: skill-manager
description: Use when equipping a consumer project with APM skills or meta-bundles from t-silvers/agent-catalog, editing project apm.yml, running apm install/update/audit/export-patch, or graduating a repo-local skill into the catalog. Do not use for authoring, reviewing, or evaluating skills inside agent-catalog itself.
metadata:
  author: t-silvers
  version: "0.3.0"
---

# Skill Manager (APM Consumer Workflow)

Equip consumer repositories with vetted skills and meta-bundles from `t-silvers/agent-catalog` declaratively, keeping lockfiles portable and project context scoped to the repository's actual stack.

## Declarative Project Installs

1. **Edit `apm.yml` directly**, declaring your harness `targets:` (e.g., `[antigravity, codex]`), the `agent-catalog` marketplace (`source: t-silvers/agent-catalog`), and `dependencies.apm` entries as `{ name: <skill-or-bundle>, marketplace: agent-catalog }`.
2. **Run bare `apm install`** in the project root, then commit `apm.yml` and `apm.lock.yaml`. (An info notice about unpinned marketplace bundles in `apm.yml` is expected—exact commit SHAs are locked in `apm.lock.yaml` so `apm install --frozen` remains deterministic while `apm update` works cleanly.)
3. **Never run positional `apm install <pkg>@agent-catalog`:** APM `v0.39.2` omits `marketplaces:` and writes resolved raw or machine-local `file://` URLs into `apm.yml`, breaking fresh clones and sandboxes.
4. **Restore and verify deterministically:** Use `apm install --frozen` and `apm audit --ci` in fresh clones (or `apm install --root <dir> --frozen` for isolated sandboxes/evals). Before refreshing after a catalog removal, run `apm prune` before `apm update --yes`.
5. **Never bypass APM or mutate `.agents/skills/`:** Do not drop unreviewed public GitHub skill URLs into project `apm.yml` or run tool-native skill installers/updaters (`npx skills add`, `modal skills update`, etc.) inside an APM-managed repository—they drift against `apm.lock.yaml` and break `apm audit --ci`; refresh via `apm update` instead unless the user explicitly overrides this rule.

## Stack & Domain Bundles

Prefer `plugins/` meta-bundles over listing individual skills one by one, keeping installed skills scoped to the repository's actual stack and domain:

- **Core, Roles & Docs:** `dev-baseline` (`mise`, `taskfile`, `test-and-ci-scoping`), `astral` (`astral-uv`, `astral-ty`), `roles` (`architect`, `builder`, `simplifier`, `critic`, `verifier`), `docs` (`technical-docs`, `getsentry-agents-md`), `oss-docs` (`technical-docs`, `oss-community-docs`, `getsentry-agents-md`).
- **Data & Containers:** `dbt` (4), `dbt-platform` (5), `docker` (4), `docker-sandboxes` (3), `docker-agent` (3).
- **Read-Only MCP Bundles:** `dlt-mcp` (read-only `dlt-mcp[duckdb]` + `dlt` skill), `duckdb-mcp` (read-only `mcp-server-motherduck` for local DuckDB/Parquet SQL). Because these ship self-defined stdio MCPs transitively, install with `apm install --trust-transitive-mcp` (or persist consent via `apm approve <pkg>`).
- **Formal & Science:** `lean` (4), `mathlib` (5), `scientific-literature` (7), `genomics` (15).
- **Opt-in individual skills:** Cherry-pick standalone specialists only when needed (`bats` for shell/CLI test suites, `repo-doctor` for legacy repo retrofits, `blind-funnel-review`, `modal`, `receiving-code-review`, `colima`, `dagster-expert`).

## Global Scope & Zero Duplicate Roles

- Keep `~/.apm/apm.yml` restricted to global control-plane skills (such as `skill-manager`).
- **Never install `roles` or domain bundles globally via APM:** load universal role skills via harness-level configuration/symlinks if desired globally, and keep domain bundles project-scoped so unrelated sessions stay focused; hosted/OAuth MCP integrations belong in harness plugins.
- Treat `~/.apm/` and `~/.config/` as read-only unless the user explicitly consents before any global edit.

## Local Patches, Graduation & Handoffs

- **Export edits to cataloged skills:** Run `apm export-patch` from the project root instead of maintaining ad-hoc edits inside `.agents/skills/`.
- **Graduate a proven repo-local skill:** Copy the validated skill directory into `<agent-catalog>/.apm/skills/<name>/`, add it to `agent-catalog/apm.yml` under `marketplace.packages`, and run `apm pack --force` (`task pack`).
- **Author, review, or vet upstream skills inside `agent-catalog`:** Follow `skill-authoring` when available; otherwise follow `agent-catalog/README.md`.
