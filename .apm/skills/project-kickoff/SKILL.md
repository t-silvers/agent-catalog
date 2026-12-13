---
name: project-kickoff
description: Use when bootstrapping a new greenfield repository from project-templates, selecting starter vs. Reference App stacks, attaching OpenSpec or an external OpenSpec Store on Day 0, or recording non-default Day-0 stack ADRs. Do not use for retrofitting existing legacy repos (use repo-doctor), Day-N feature specs after bootstrap (use openspec-propose), or editing template sources inside project-templates itself.
metadata:
  author: t-silvers
  version: "0.1.0"
---

# Project Kickoff (Layer 2 Day-0 Bootstrap)

Guide Day-0 repository selection and execute the deterministic bootstrap sequence cleanly—keeping starters minimal and tool-neutral while routing durable architectural choices to the right layer.

## 1. Stack & Footprint Judgment (Before Running Copier)

1. **Read authoritative routing sources first:** Inspect `project-templates/catalog.yaml` (`when_to_use`, `when_not_to_use`, `alternatives`, and optional `reference_repos` when present) and standing portfolio stack ADRs (e.g., your portfolio's `docs/decisions/` or external OpenSpec Store when available). Never guess Copier flags or duplicate portfolio rationale into new repos.
2. **Choose Starter vs. Reference App cleanly:**
   - Use a `project-templates` starter (`python-base`, `python-pkg`, `dlt`, `dbt`, `report`, `jax`, `textual`, `shell`) when the stack matches its `when_to_use` cleanly and the target directory is empty or `.git/`-only.
   - For fast-churning or lower-frequency stacks without a starter (e.g., HTTP APIs, MLOps), start from `python-base` / `python-pkg` anchored to a live CI-tested Reference App (listed under optional `reference_repos` when configured) and its domain skill rather than inventing ad-hoc boilerplate.
   - **Never use Copier to merge shared files into an existing non-empty repo:** only the zero-collision `github` overlay applies to existing repos, and **only** after verifying every path in its `files_created` list is absent (otherwise merge manually; never pass `--overwrite` or `--skip-if-exists` over shared files).
3. **Confirm OpenSpec storage footprint & visibility:**
   - **Private or opted-in active repos:** attach OpenSpec in-repo via `openspec init` and customize `openspec/config.yaml` with real stack context and rules.
   - **Public repos preferring a minimal tracked tree:** attach an external OpenSpec Store (`openspec workset` / `store-only`) without committing private-store references into public files.
   - Never commit `AGENTS.md`, `ARCHITECTURE.md`, or `.beads/` stubs on Day 0 (`ARCHITECTURE.md` waits until Day-N ~3–5+ interacting modules; `beads` waits until multi-session dependency graphs earn it).
4. **Enforce the Agent Pivot Policy:** Once a core stack is chosen (e.g., `dlt` over `ingestr`, `dbt-duckdb` over raw SQL), never silently swap stacks mid-project; escalate a stack-pivot brief only upon hitting a structural wall (a `when_not_to_use` condition, ADR `## Revisit Trigger`, unsupported runtime capability, or fighting the framework's primary abstraction).

## 2. Deterministic Day-0 Bootstrap Sequence

Execute strictly in order (or invoke the workspace's deterministic Layer 2 bootstrap script when available):

1. **Preflight target directory:** Confirm the target directory is empty or contains only `.git/` (abort to `repo-doctor` / manual merge if project files already exist).
2. **Render starter:** Run `copier copy --defaults gh:t-silvers/project-templates <target-dir> -d template=<starter> -d project_name="<Name>"` (passing any required starter answers explicitly so Copier never blocks on interactive prompts).
3. **Optional `github` overlay:** If adding standard CI + `.gitattributes`, preflight every path in `catalog.yaml`'s `github.files_created` (`test ! -e`), then run `copier copy --defaults gh:t-silvers/project-templates <target-dir> -d template=github`.
4. **Initialize Git & toolchain:** Run `git init` (if `.git/` is absent), review `mise.toml`, then run `mise trust && mise install`.
5. **Lock & verify baseline:** If `pyproject.toml` exists, run `mise exec -- uv lock && mise exec -- uv sync --locked`; then run `mise exec -- task check` and any repo-applicable local invariant linters.
6. **Attach OpenSpec & optional APM:** Run `openspec init` (in-repo) or attach the external store (`openspec workset`). Equip stack-scoped skills via `apm.yml` (`agent-catalog-manager`) only when opted in; never install global roles or unrelated domain bundles.
7. **Commit clean baseline:** Verify `git status` has zero stray caches or personal paths and create the initial baseline commit.

## 3. Non-Default Day-0 Bets & Domain Handoff

- **Durable Day-0 bets only:** If the project deliberately deviates from or extends standing portfolio defaults (e.g., choosing an alternative library or storage layout), record a concise ADR via `adrs init && adrs new "<decision>"` (in `docs/decisions/` or the external OpenSpec Store)—never bury durable Day-0 trade-offs solely inside transient `openspec/changes/<id>/design.md`.
- **Hand off to domain authoring:** Once baseline checks are green, hand off to `openspec-propose` / `openspec-explore` for the first behavioral specification and to `architect` for initial module contracts.

## Boundaries & Sibling Handoffs

- Retrofitting existing or legacy repositories: follow `repo-doctor` when available.
- Equipping consumer `apm.yml` skill/MCP bundles: follow `agent-catalog-manager` when available.
- Authoring initial module boundaries and Day-N `ARCHITECTURE.md`: follow `architect` when available.
- Customizing `mise.toml` or `Taskfile.yml` beyond starter defaults: follow `mise` and `taskfile` when available.
