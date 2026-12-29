# agent-catalog

[Agent Package Manager (APM)](https://github.com/microsoft/apm) catalog of authored [Agent Skills](https://agentskills.io), pinned upstream skills, and curated bundles.

## Installation

Add `t-silvers/agent-catalog` to `apm.yml`:

```yaml
name: my-project
version: 0.1.0
# Choose the coding-agent harnesses your team uses
targets: [claude, codex]
marketplaces:
  - name: agent-catalog
    source: t-silvers/agent-catalog
dependencies:
  apm:
    - { name: dev-baseline, marketplace: agent-catalog }
    - { name: astral, marketplace: agent-catalog }
    # Or install an individual skill:
    # - { name: modal, marketplace: agent-catalog }
```

Install from the project root:

```sh
apm install
```

Restore locked versions on a fresh clone:

```sh
apm install --frozen
```

Browse from the CLI:

```sh
apm marketplace add t-silvers/agent-catalog
apm marketplace browse agent-catalog
```

## Bundles

Bundles group related skills so you can equip a stack in one line. Every bundle under `plugins/` is public, hook-free, and works across any APM target.

| Bundle                                                         | Included scope                                                                                         |
| -------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| [dev-baseline](plugins/dev-baseline/apm.yml)                   | Everyday project baseline (`mise`, `taskfile`, `test-and-ci-scoping`).                                 |
| [astral](plugins/astral/apm.yml)                               | Astral Python toolchain skills (`astral-uv`, `astral-ty`).                                             |
| [roles](plugins/roles/apm.yml)                                 | Portable engineering roles (`architect`, `builder`, `simplifier`, `critic`, `verifier`, `operator`).   |
| [docs](plugins/docs/apm.yml)                                   | Documentation skills for internal or personal repos (`technical-docs`, `getsentry-agents-md`).         |
| [oss-docs](plugins/oss-docs/apm.yml)                           | Public open-source docs and community health (`technical-docs`, `oss-community-docs`, `AGENTS.md`).    |
| [dbt](plugins/dbt/apm.yml)                                     | Core dbt analytics engineering skills (modeling, unit tests, CLI execution, documentation).            |
| [dbt-platform](plugins/dbt-platform/apm.yml)                   | dbt platform and operations skills (semantic layer, MCP server, info schema, job triage, state).       |
| [dlt-mcp](plugins/dlt-mcp/apm.yml)                             | Read-only OSS `dlt` and DuckDB inspection MCP server paired with the `dlt` skill.                      |
| [docker](plugins/docker/apm.yml)                               | Core Docker authoring and safety skills (foundations, build strategies, Compose, guardrails).          |
| [docker-agent](plugins/docker-agent/apm.yml)                   | Docker Agent workflow skills (configuration, local execution, deployment).                             |
| [docker-sandboxes](plugins/docker-sandboxes/apm.yml)           | Docker Sandboxes workflow skills (lifecycle, network credentials, sandbox kit v3).                     |
| [lean](plugins/lean/apm.yml)                                   | Core Lean 4 development skills (`lean-setup`, `lean-proof`, `lean-mwe`, `lean-bisect`).                |
| [mathlib](plugins/mathlib/apm.yml)                             | Mathlib and upstream Lean contribution skills (build, PR workflow, review, Lean PRs, nightly testing). |
| [scientific-literature](plugins/scientific-literature/apm.yml) | Curated scientific literature, clinical trials, and FDA skills (`google-deepmind/science-skills`).     |
| [genomics](plugins/genomics/apm.yml)                           | Curated AlphaGenome and human genetics database skills (`google-deepmind/science-skills`).             |

Standalone upstream skills (`colima`, `dagster-expert`, `modal`, `receiving-code-review`) can be installed directly by name. See [apm.yml](apm.yml) or [marketplace.json](marketplace.json) for the complete package index and pinned upstream commits.

## Authored skills

First-party skills maintained in this repository. Each can be installed directly or through the bundles above.

| Skill                                                                 | What it helps with                                                                                                        |
| --------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| [agent-catalog-manager](.apm/skills/agent-catalog-manager/SKILL.md)   | Equip consumer projects and user scope with skills, bundles, and MCP servers from this catalog.                           |
| [agent-references](.apm/skills/agent-references/SKILL.md)             | Query local textbooks, bibliography notes, prerequisite chains, and topic guides in an `agent-references` bundle.         |
| [architect](.apm/skills/architect/SKILL.md)                           | Decompose open-ended features, boundaries, and migrations into read-only implementation contracts before coding.          |
| [bats](.apm/skills/bats/SKILL.md)                                     | Write, review, and lint modern `bats-core` shell and CLI test suites with `shellcheck` and `shfmt -ln bats`.              |
| [blind-funnel-review](.apm/skills/blind-funnel-review/SKILL.md)       | Run multi-round, workspace-blind panel reviews with progressive constraint layering and contamination audits.             |
| [builder](.apm/skills/builder/SKILL.md)                               | Implement specified features, bugfixes, and migrations across source code and tests against an agreed contract.           |
| [critic](.apm/skills/critic/SKILL.md)                                 | Perform independent, read-only adversarial review of diffs, plans, proofs, notebooks, and analytical reports.             |
| [dagster](.apm/skills/dagster/SKILL.md)                               | Author and validate lightweight Dagster asset graphs, `dagster-dbt` integrations, and `dg.Config` schemas.                |
| [dbt-duckdb](.apm/skills/dbt-duckdb/SKILL.md)                         | Build portable `dbt-duckdb` staging and mart layers over DuckDB, DuckLake, and MotherDuck.                                |
| [dlt](.apm/skills/dlt/SKILL.md)                                       | Build, refactor, and debug idiomatic OSS `dlt` extract-load pipelines with clean environments and storage hygiene.        |
| [mise](.apm/skills/mise/SKILL.md)                                     | Configure tools, versions, and environment variables with `mise-en-place`.                                                |
| [notion-stream](.apm/skills/notion-stream/SKILL.md)                   | Discover Notion Stream cards, preflight active repos offline, log work/handoffs, and sweep comments via `notion-manager`. |
| [operator](.apm/skills/operator/SKILL.md)                             | Dogfood built CLIs, binaries, libraries, and artifacts cold through their public surface without reading source.          |
| [oss-community-docs](.apm/skills/oss-community-docs/SKILL.md)         | Author and audit public open-source community, governance, and repository health files.                                   |
| [project-kickoff](.apm/skills/project-kickoff/SKILL.md)               | Bootstrap new repositories from project templates, attach OpenSpec, and record initial architecture decisions.            |
| [python-clean-contracts](.apm/skills/python-clean-contracts/SKILL.md) | Design clean Python data contracts, serialization boundaries, freeze-locks, and reproducible analytical reports.          |
| [quarto-manuscript](.apm/skills/quarto-manuscript/SKILL.md)           | Author reproducible Quarto manuscripts, BibTeX/LaTeX PDF pipelines, declarative evidence locks, and Marimo decks.         |
| [simplifier](.apm/skills/simplifier/SKILL.md)                         | Simplify, deduplicate, and reduce structural complexity after tests pass without changing observable behavior.            |
| [skill-authoring](.apm/skills/skill-authoring/SKILL.md)               | Create, update, review, and catalog Agent Skills in this repository.                                                      |
| [taskfile](.apm/skills/taskfile/SKILL.md)                             | Write, review, and lint Go Task `Taskfile.yml` workflows.                                                                 |
| [technical-docs](.apm/skills/technical-docs/SKILL.md)                 | Author, audit, rewrite, and reconstruct user- and developer-facing technical documentation.                               |
| [test-and-ci-scoping](.apm/skills/test-and-ci-scoping/SKILL.md)       | Audit and harden test suites, verification tiers, and CI gates.                                                           |
| [tool-radar](.apm/skills/tool-radar/SKILL.md)                         | Maintain a local developer-tool radar, decision log, observations, and usage footprints with the `radar` CLI.             |
| [verifier](.apm/skills/verifier/SKILL.md)                             | Run deterministic verification checks and empirical probes, classifying pass, domain, and environment failures.           |

## Development

This repository uses [mise](https://mise.jdx.dev/) and [uv](https://docs.astral.sh/uv/) to manage its local toolchain (see [mise.toml](mise.toml) and [pyproject.toml](pyproject.toml)).

### Setup

```sh
mise trust
mise install
uv sync --locked
task apm:install
task doctor
```

### Common tasks

| Task               | Command            | Purpose                                                                                                               |
| ------------------ | ------------------ | --------------------------------------------------------------------------------------------------------------------- |
| Format             | `task format`      | Format tracked files with Biome, Python with Ruff, and `mise.toml`                                                    |
| Lint               | `task lint`        | Run Biome, Taskfile/Renovate JSON schemas, `shellcheck`, `mise fmt --check`, Ruff, `ty`, and `scripts/lint_skills.py` |
| Full offline check | `task check`       | Run `lint` and `openspec validate --all --strict`                                                                     |
| Toolchain check    | `task doctor`      | Verify installed `mise` tools, `mise.lock`, and local APM state                                                       |
| Pack marketplace   | `task pack`        | Regenerate `marketplace.json` from `apm.yml` (`apm pack --strict-metadata`, requires network)                         |
| Verify marketplace | `task pack:check`  | Verify `marketplace.json` matches `apm.yml` (`apm pack --check-clean`, requires network)                              |
| Restore APM deps   | `task apm:install` | Restore locked APM dependencies (`apm install --frozen`)                                                              |
| Audit APM state    | `task apm:check`   | Verify local APM state and run `apm audit --ci`                                                                       |

For step-by-step instructions on adding skills, previewing local catalog edits, and cutting releases, see [docs/workflow-reference.md](docs/workflow-reference.md).

## Documentation

- [docs/workflow-reference.md](docs/workflow-reference.md) — Installing and updating skills, MCP approval, local previews, sandboxes, and catalog maintenance.
- [docs/upstream-notes.md](docs/upstream-notes.md) — Rationale for curated upstream inclusions, exclusions, and runtime caveats.

## License

Released under the [MIT License](LICENSE). Vendored documentation snapshots and adapted patterns retain their original upstream copyrights and licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
