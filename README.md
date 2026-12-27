# agent-catalog

Public [APM](https://github.com/microsoft/apm) catalog for authored [Agent Skills](https://agentskills.io) and reviewed upstream skills (`t-silvers/agent-catalog`, MIT licensed; see [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).

## Catalog flow

All reusable skills—whether custom or public—pass through this catalog before reaching consumer projects. Never drop unreviewed upstream GitHub skill URLs directly into a project's `apm.yml`; review and pin them here first so every downstream project consumes a vetted, locked marketplace entry. Curated domain groups and credential-free read-only MCP bundles live under `plugins/<bundle>/apm.yml` as public-only, hook-free, target-agnostic bundles referencing cataloged skills by `{ name, marketplace: agent-catalog }` without duplicating commit SHAs. Single-repo domain skills live directly inside that project and graduate into `.apm/skills/` only if reused.

```mermaid
flowchart LR
  custom["Authored skills (.apm/skills/)"]
  public["Public skills (SHA & license review)"]
  bundles["Curated bundles (plugins/*/apm.yml)"]
  manifest["Catalog apm.yml"]
  index["marketplace.json (task pack)"]
  proj["Project apm.yml (marketplace: agent-catalog)"]
  deployed["apm.lock.yaml + .agents/skills/"]
  local["Project-specific skills (single-repo domain)"]

  custom --> manifest
  public --> manifest
  bundles --> manifest
  manifest --> index
  index -->|"apm install"| proj
  proj -->|"apm install --frozen"| deployed
  local --> proj
  local -. "promote if reused" .-> custom
```

## Authored skills (`.apm/skills/`)

| Skill                                                                 | Purpose                                                                                                                                                         |
| --------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [agent-catalog-manager](.apm/skills/agent-catalog-manager/SKILL.md)   | Equip consumer repos and user scope declaratively with skills, meta-bundles, and MCPs (`fnox`).                                                                 |
| [agent-references](.apm/skills/agent-references/SKILL.md)             | Query, pack prerequisite chains, and compare cross-book formula conventions over a local materialized `agent-references` bundle.                                |
| [architect](.apm/skills/architect/SKILL.md)                           | Decompose open-ended features, boundaries, and migrations into read-only implementation contracts before editing code.                                          |
| [bats](.apm/skills/bats/SKILL.md)                                     | Write, review, and lint modern `bats-core` shell and CLI test suites with `shellcheck` and `shfmt -ln bats`.                                                    |
| [blind-funnel-review](.apm/skills/blind-funnel-review/SKILL.md)       | Run multi-round, workspace-blind panel reviews with progressive constraint layering, contamination audits, and two-track synthesis.                             |
| [builder](.apm/skills/builder/SKILL.md)                               | Implement specified features, bugfixes, and migrations across code and tests without escape hatches.                                                            |
| [critic](.apm/skills/critic/SKILL.md)                                 | Perform independent, strictly read-only adversarial review of diffs, formal proofs, notebooks, and reports.                                                     |
| [dagster](.apm/skills/dagster/SKILL.md)                               | Author and validate thin, deterministic Dagster asset graphs, `dagster-dbt` integrations, and `dg.Config` schemas.                                              |
| [dbt-duckdb](.apm/skills/dbt-duckdb/SKILL.md)                         | Build portable `dbt-duckdb` staging and mart layers over DuckDB, DuckLake (persisted catalog), and MotherDuck.                                                  |
| [dlt](.apm/skills/dlt/SKILL.md)                                       | Build, refactor, and debug idiomatic OSS `dlt` extract-load pipelines with `mise` environments and GC hygiene.                                                  |
| [mise](.apm/skills/mise/SKILL.md)                                     | Configure tools, versions, and environment variables with `mise`.                                                                                               |
| [notion-stream](.apm/skills/notion-stream/SKILL.md)                   | Inspect open Notion `Stream` cards (read-only), log high-signal work to `Raw Inbox -> Stream`, and sweep interactive comments via `notion-manager` (`v0.2.0+`). |
| [operator](.apm/skills/operator/SKILL.md)                             | Dogfood built CLIs, binaries, libraries, and artifacts cold through their public surface without reading source or tests.                                       |
| [oss-community-docs](.apm/skills/oss-community-docs/SKILL.md)         | Author and audit public open-source community, governance, and repository health files.                                                                         |
| [project-kickoff](.apm/skills/project-kickoff/SKILL.md)               | Bootstrap greenfield repos from `project-templates`, choose starter vs. Reference App stacks, attach OpenSpec, and record Day-0 ADRs.                           |
| [python-clean-contracts](.apm/skills/python-clean-contracts/SKILL.md) | Design and refactor Python data contracts, Single-Hop Scientific Integrity checks, declarative freeze-locks, and 3-stage Quarto/Marimo reports.                 |
| [quarto-manuscript](.apm/skills/quarto-manuscript/SKILL.md)           | Author reproducible Quarto manuscripts, BibTeX/TinyTeX PDF and Texifier-ready LaTeX pipelines, `evidence.lock.json`, and thin Marimo vignettes.                 |
| [repo-doctor](.apm/skills/repo-doctor/SKILL.md)                       | Audit and retrofit existing or legacy repositories onto the modern `mise`, `uv`, `ruff`, `ty`, Go Task, and reusable-CI foundation.                             |
| [simplifier](.apm/skills/simplifier/SKILL.md)                         | Simplify, deduplicate, and reduce branch-diff, target-module, or whole-repo complexity after tests pass without changing observable behavior.                   |
| [skill-authoring](.apm/skills/skill-authoring/SKILL.md)               | Author, review, and catalog skills in this repository.                                                                                                          |
| [taskfile](.apm/skills/taskfile/SKILL.md)                             | Write, review, and lint Go Task `Taskfile.yml` workflows.                                                                                                       |
| [technical-docs](.apm/skills/technical-docs/SKILL.md)                 | Author, structure, audit, rewrite, and reconstruct technical docs (Diátaxis, TGDP, Google style, code-first coverage ledgers).                                  |
| [test-and-ci-scoping](.apm/skills/test-and-ci-scoping/SKILL.md)       | Audit and harden test suites, check tiers, and CI gates.                                                                                                        |
| [tool-radar](.apm/skills/tool-radar/SKILL.md)                         | Consult and maintain a local developer-tool decision log, observations, and usage footprints with `radar` (`v0.7.0+`).                                          |
| [verifier](.apm/skills/verifier/SKILL.md)                             | Run deterministic verification checks and empirical probes, classifying `0`/`1`/`2` receipts cleanly.                                                           |

## Equip a project with skills

In your target project's root, declare this GitHub repository as a marketplace under the alias `agent-catalog` in `apm.yml` and list `plugins/` bundles (`dev-baseline`, `astral`, `dbt`, `dbt-platform`, `dlt-mcp`, `docker`, `docker-sandboxes`, `docker-agent`, `lean`, `mathlib`, `docs`, `oss-docs`, `roles`, `scientific-literature`, `genomics`) or individual skills, then run bare `apm install`. For direct MCP-bearing bundles (`dlt-mcp`), bare `apm install` deploys immediately when no `executables:` block exists; to enable pinned `sha256:` enforcement (`executables.allow`), run `apm approve <pkg>` for every desired executable-bearing bundle (`apm approve --pending` lists keys) and re-run bare `apm install` (depth-2+ transitive MCP servers park automatically as `untrusted-transitive` until approved; `--trust-transitive-mcp` is ephemeral for one run only and fails `apm audit --ci`). Avoid positional `apm install <pkg>@agent-catalog` (APM `v0.39.2` omits `marketplaces:` and writes raw or `file://` URLs into `apm.yml`). APM reads the committed `marketplace.json`, resolves bundle members transitively, and locks exact Git revisions so `apm install --frozen` works on any machine or sandbox—even after you continue editing this catalog.

```yaml
name: my-project
version: 0.1.0
# Adjust targets to match your coding-agent harnesses
targets: [antigravity, codex]
marketplaces:
  - name: agent-catalog
    source: t-silvers/agent-catalog
dependencies:
  apm:
    # Install stack/domain bundles scoped to this repository:
    - { name: dev-baseline, marketplace: agent-catalog }
    - { name: astral, marketplace: agent-catalog }
    # Other skill bundles: dbt, dbt-platform, docker, docker-sandboxes, docker-agent,
    # lean, mathlib, docs, oss-docs, roles, scientific-literature, genomics.
    # Read-only MCP bundle: dlt-mcp (optionally pin via `apm approve dlt-mcp` + `apm install`).
    # Or cherry-pick standalone skills:
    # - { name: modal, marketplace: agent-catalog }
```

### Public catalog vs. private packages & GUI plugins

- **Two-layer project installs (public catalog + private packages):** `plugins/` and `marketplace.json` remain strictly public-safe and hook-free—never publish private repository URLs, tokens, or sibling local paths in `plugins/` or `marketplace.json`. When a project also consumes private org or tool packages, declare those separately in the consuming project's `apm.yml` via authenticated direct Git subdirectory pins (or local paths) with zero embedded tokens.
- **GUI harness plugins vs. `agent-catalog` catalog:** Reserve global GUI harness plugins for hosted or OAuth MCP integrations. Manage reusable domain skills and `plugins/` meta-bundles per project through `agent-catalog` so `.agents/skills/` stays shared across harnesses without bloating unrelated sessions.

Install from your project root, then commit `apm.yml`, `apm.lock.yaml`, and `.gitignore`:

```sh
apm install
```

On a fresh clone, restore the locked skills deterministically:

```sh
apm install --frozen
```

For isolated sandboxes or benchmark workspaces, materialize locked skills into a target root before dropping network egress:

```sh
apm install --root <sandbox-dir> --frozen
```

For previewing unreleased local edits in a scratch project before pushing, point a temporary project `marketplaces:` entry at your local `./apm.yml` without modifying `~/.apm/marketplaces.json` (see [docs/workflow-reference.md](docs/workflow-reference.md#local-preview-and-registration)).

## Author a library skill

1. Create the runtime bundle in `.apm/skills/<name>/SKILL.md` (keeping runtime bundles clean—only `SKILL.md`, `references/`, `scripts/`, `assets/`).

2. Publish it in the catalog by adding it under `marketplace.packages` in `apm.yml` and regenerating `marketplace.json`:

   ```yaml
   - name: my-skill
     source: ./.apm/skills/my-skill
   ```

   ```sh
   task pack
   apm install
   ```

3. Format and run checks before committing:

   ```sh
   task format
   task check
   task apm:check
   task pack:check
   ```

## Maintain the library

### Setup in a fresh clone

Install and activate [mise](https://mise.jdx.dev/), then run:

```sh
mise trust
mise install
apm install --frozen
```

### Common tasks

```sh
# Format tracked files and mise.toml
task format

# Regenerate marketplace.json from apm.yml (apm pack --force)
task pack

# Verify marketplace.json matches apm.yml (requires network)
task pack:check

# Run full offline checks (Biome, JSON schemas, mise, skill lint, openspec validate --all --strict)
task check

# Verify APM lockfile and run APM audit locally
task apm:check

# Install or update user-scope (~/.apm/apm.yml) skills and secret-backed MCPs via fnox
task apm:install:global
task apm:update:global
```

### Invariants

- Keep `t-silvers/agent-catalog`, `plugins/`, and `marketplace.json` strictly public-safe and hook-free (no private repo URLs, personal filesystem paths, or tokens).
- Never place `apm.yml` inside `.apm/skills/<name>/` or `SKILL.md` inside `plugins/<bundle>/`.
- Keep `.apm/` and `openspec/` excluded from `biome.json` so frontmatter Markdown is never reformatted.
- Preserve upstream license/copyright attributions in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) whenever vendoring third-party documentation or skills.

See [docs/workflow-reference.md](docs/workflow-reference.md) for local registration, OpenSpec workflow ownership, user vs project scopes, and cutting tagged releases, and [docs/upstream-notes.md](docs/upstream-notes.md) for upstream curation notes, exclusions, and runtime caveats.
