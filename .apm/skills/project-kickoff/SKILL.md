---
name: project-kickoff
description: Use when bootstrapping a new greenfield repository from project-templates, selecting starter vs. Reference App stacks, attaching OpenSpec or an external OpenSpec Store on Day 0, or recording non-default Day-0 stack ADRs. Do not use for retrofitting existing legacy repos (use repo-doctor), Day-N feature specs after bootstrap (use openspec-propose), or editing template sources inside project-templates itself.
metadata:
  author: t-silvers
  version: "0.2.0"
---

# Project Kickoff (Day-0 Bootstrap)

Guide Day-0 repository selection and execute the deterministic bootstrap sequence cleanly—keeping starters minimal and tool-neutral while routing durable architectural choices to the right layer.

## 1. Stack & Footprint Judgment (Before Running Copier)

1. **Read authoritative routing sources first:** Inspect `project-templates/catalog.yaml` (`when_to_use`, `when_not_to_use`, and `alternatives`) and standing portfolio stack ADRs (e.g., your portfolio's `docs/decisions/` or external OpenSpec Store when available). Never guess Copier flags or duplicate portfolio rationale into new repos.
2. **Choose Starter vs. Reference App cleanly:**
   - Use a `project-templates` starter (e.g., Python, data/report, Rust, Go, or shell starters listed in `catalog.yaml`) when the stack matches its `when_to_use` cleanly and the target directory is empty or `.git/`-only.
   - For fast-churning or lower-frequency stacks without a starter (e.g., HTTP APIs, MLOps), start from `python-base` / `python-pkg` anchored to a live CI-tested Reference App and its domain skill rather than inventing ad-hoc boilerplate.
   - **Never use Copier to merge shared files into an existing non-empty repo:** only the zero-collision `github` overlay applies to existing repos, and **only** after verifying every path in its `files_created` list is absent (otherwise merge manually; never pass `--overwrite` or `--skip-if-exists` over shared files).
3. **Confirm Day-0 workflow state (Stealth Beads & OpenSpec):**
   - **Stealth Beads everywhere:** Initialize local stealth Beads on Day 0 (`bd init --stealth --init-if-missing --skip-agents --skip-hooks --non-interactive`) when `bd` is installed. Stealth mode keeps `.beads/` in `.git/info/exclude` (zero Git tracking pollution) while immediately giving multi-phase agent runs human-escalation gates, `upstream-request` tracking, and non-blocking nit logs.
   - **OpenSpec (opt-in agent-governed change lifecycle):** Attach OpenSpec in-repo via `openspec init` for active/private repos (customizing `openspec/config.yaml` with real stack context), or attach an external OpenSpec Store (`openspec workset` / `store-only`) for public repos preferring a minimal tracked tree.
   - Avoid committing premature `AGENTS.md` or `ARCHITECTURE.md` stubs on Day 0 (`ARCHITECTURE.md` waits until ~3–5+ interacting modules earn it).
4. **Enforce the Agent Pivot Policy:** Once a core stack is chosen (e.g., `dlt` over `ingestr`, `dbt-duckdb` over raw SQL), never silently swap stacks mid-project; escalate a stack-pivot brief only upon hitting a structural wall (a `when_not_to_use` condition, ADR `## Revisit Trigger`, unsupported runtime capability, or fighting the framework's primary abstraction).

## 2. Deterministic Day-0 Bootstrap Sequence

Execute strictly in order (or invoke the workspace's deterministic bootstrap script when available):

1. **Preflight target directory:** Confirm the target directory is empty or contains only `.git/` (abort to `repo-doctor` / manual merge if project files already exist).
2. **Render starter:** Run `copier copy --defaults gh:t-silvers/project-templates <target-dir> -d template=<starter> -d project_name="<Name>"`, passing any required starter answers or structural flags from `copier.yml` explicitly (e.g., `-d is_cli=true` on `python-base`, `-d crate_kind=bin|lib` on `rust`, `-d go_module=<path>` on `go`) so Copier never blocks on interactive prompts.
3. **Optional `github` overlay:** If adding standard CI + `.gitattributes`, preflight every path in `catalog.yaml`'s `github.files_created` (`test ! -e`), then run `copier copy --defaults gh:t-silvers/project-templates <target-dir> -d template=github`.
4. **Initialize Git, stealth Beads & toolchain:** Run `git init` (if `.git/` is absent), initialize stealth Beads when `bd` is installed (`bd init --stealth --init-if-missing --skip-agents --skip-hooks --non-interactive`), review `mise.toml`, then run `mise trust && mise install`.
5. **Compose project tools & dependencies natively:** Layer approved project-specific tools and dependencies via native CLIs (`mise use --path mise.toml <tool>@<ver>`, `mise exec -- uv add <pkg>`, `mise exec -- cargo add <crate>`, `mise exec -- go get <mod>`) rather than expecting Jinja feature menus inside `project-templates`.
6. **Lock & verify baseline:** Generate or refresh the ecosystem lockfile before checks (`mise exec -- uv lock && mise exec -- uv sync --locked` for Python, `mise exec -- cargo test` or `mise exec -- cargo generate-lockfile` for Rust binaries—libraries gitignore `Cargo.lock`, `mise exec -- go mod tidy` for Go), then run `mise exec -- task check` and any repo-applicable local invariant linters.
7. **Optional OpenSpec & APM:** Attach OpenSpec (`openspec init` or `openspec workset`)—optionally linking a shared OpenSpec roles preset (`openspec preset add <name> <preset-source>`, OpenSpec `2.4+`)—and/or add stack-scoped skills via `apm.yml` (`agent-catalog-manager`); never install global roles or unrelated domain bundles.
8. **Commit clean baseline:** Verify `git status` has zero stray caches, tracked `.beads/` files, or personal paths and create the initial baseline commit.

## 3. Non-Default Day-0 Bets & Domain Handoff

- **Durable Day-0 bets only:** If the project deliberately deviates from or extends standing portfolio defaults (e.g., choosing an alternative library or storage layout), record a concise ADR via `adrs --ng init docs/decisions && adrs --ng new --format madr --no-edit "<decision>"` (in `docs/decisions/` or the external OpenSpec Store)—never bury durable Day-0 trade-offs solely inside transient `openspec/changes/<id>/design.md`.
- **Hand off to domain authoring:** Once baseline checks are green, hand off to `openspec-propose` / `openspec-explore` for the first behavioral specification and to `architect` for initial module contracts.

## Boundaries & Sibling Handoffs

- Retrofitting existing or legacy repositories: follow `repo-doctor` when available.
- Equipping consumer `apm.yml` skill/MCP bundles: follow `agent-catalog-manager` when available.
- Authoring initial module boundaries and Day-N `ARCHITECTURE.md`: follow `architect` when available.
- Customizing `mise.toml` or `Taskfile.yml` beyond starter defaults: follow `mise` and `taskfile` when available.
