# agent-skills

Personal [APM](https://github.com/microsoft/apm) catalog for authored [Agent Skills](https://agentskills.io) and reviewed upstream skills (`t-silvers/agent-skills`, private).

## Catalog flow

All reusable skills—whether custom or public—pass through this catalog before reaching consumer projects. Never drop unreviewed upstream GitHub skill URLs directly into a project's `apm.yml`; review and pin them here first so every downstream project consumes a vetted, locked marketplace entry. Curated domain groups live under `plugins/<bundle>/apm.yml` as public-only, hook-free, target-agnostic meta-bundles that reference cataloged skills by `{ name, marketplace: agent-skills }` without duplicating commit SHAs. Single-repo domain skills live directly inside that project and graduate into `.apm/skills/` only if reused.

```mermaid
flowchart LR
  custom["Authored skills (.apm/skills/)"]
  public["Public skills (SHA & license review)"]
  bundles["Curated meta-bundles (plugins/*/apm.yml)"]
  manifest["Catalog apm.yml"]
  index["marketplace.json (task pack)"]
  proj["Project apm.yml (marketplace: agent-skills)"]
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

| Skill                                                             | Purpose                                                                                                                                  |
| ----------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| [agent-references](.apm/skills/agent-references/SKILL.md)         | Query local Zotero offline via `agent-references` CLI/MCP, packs, fail-fast fidelity, `verify-lineage`, drafts, and milestone `harvest`. |
| [architect](.apm/skills/architect/SKILL.md)                       | Decompose open-ended features, boundaries, and migrations into read-only implementation contracts before editing code.                   |
| [blind-funnel-review](.apm/skills/blind-funnel-review/SKILL.md)   | Run multi-round, workspace-blind panel reviews with progressive constraint layering, contamination audits, and two-track synthesis.      |
| [builder](.apm/skills/builder/SKILL.md)                           | Implement specified features, bugfixes, and migrations across code and tests without escape hatches.                                     |
| [critic](.apm/skills/critic/SKILL.md)                             | Perform independent, strictly read-only adversarial review of diffs, formal proofs, notebooks, and reports.                              |
| [legacy-codebase-docs](.apm/skills/legacy-codebase-docs/SKILL.md) | Survey and reconstruct missing or stale codebase docs from code evidence and a coverage ledger.                                          |
| [mise-usage](.apm/skills/mise-usage/SKILL.md)                     | Configure tools, versions, and environment variables with `mise`.                                                                        |
| [modal](.apm/skills/modal/SKILL.md)                               | Run cloud compute, GPUs, and sandboxes with Modal (`fnox` + APM).                                                                        |
| [my-skill-creator](.apm/skills/my-skill-creator/SKILL.md)         | Author, review, and catalog skills in this repository.                                                                                   |
| [oss-community-docs](.apm/skills/oss-community-docs/SKILL.md)     | Author and audit public open-source community, governance, and repository health files.                                                  |
| [simplifier](.apm/skills/simplifier/SKILL.md)                     | Simplify, deduplicate, and reduce branch-diff complexity after tests pass without changing observable behavior.                          |
| [skill-manager](.apm/skills/skill-manager/SKILL.md)               | Equip consumer repos declaratively via `apm.yml`, coarse meta-bundles, and `apm export-patch`.                                           |
| [taskfile-authoring](.apm/skills/taskfile-authoring/SKILL.md)     | Write, review, and lint Go Task `Taskfile.yml` workflows.                                                                                |
| [technical-docs](.apm/skills/technical-docs/SKILL.md)             | Author, structure, audit, and rewrite posture-aware technical docs (Diátaxis, TGDP, Google style).                                       |
| [test-and-ci-scoping](.apm/skills/test-and-ci-scoping/SKILL.md)   | Audit and harden test suites, check tiers, and CI gates.                                                                                 |
| [verifier](.apm/skills/verifier/SKILL.md)                         | Run deterministic verification checks and health ratchets, classifying `0`/`1`/`2` receipts cleanly.                                     |

Glob-scoped instructions live in `.apm/instructions/` (`lean.instructions.md`, `notebooks.instructions.md`, `reports.instructions.md`).

## Equip a project with skills

In your target project's root, declare this GitHub repository as a marketplace under the alias `agent-skills` in `apm.yml` and list coarse `plugins/` meta-bundles (`dev-baseline`, `astral`, `dbt`, `dbt-platform`, `docker`, `docker-sandboxes`, `docker-agent`, `lean`, `mathlib`, `docs`, `oss-docs`, `roles`, `scientific-literature`, `genomics`) or individual skills, then run bare `apm install`. Avoid positional `apm install <pkg>@agent-skills` (APM `v0.39.2` omits `marketplaces:` and writes raw or `file://` URLs into `apm.yml`). APM reads the committed `marketplace.json`, resolves bundle members transitively, and locks exact Git revisions so `apm install --frozen` works on any machine or CI runner—even after you continue editing this library.

```yaml
name: my-project
version: 0.1.0
targets: [antigravity, codex]
marketplaces:
  - name: agent-skills
    source: t-silvers/agent-skills
dependencies:
  apm:
    # Install coarse stack bundles (<= 5 skills each; keep total deployed skills lean):
    - { name: dev-baseline, marketplace: agent-skills }
    - { name: astral, marketplace: agent-skills }
    # Other stack bundles: dbt, dbt-platform, docker, docker-sandboxes, docker-agent,
    # lean, mathlib, docs, oss-docs, roles, scientific-literature, genomics.
    # Or cherry-pick individual skills:
    # - { name: modal, marketplace: agent-skills }
```

### Public-safe base catalog vs. private packages & GUI plugins

- **Two-layer project installs (public-safe catalog + private packages):** `plugins/` and `marketplace.json` remain strictly public-safe (even while `t-silvers/agent-skills` itself is private)—never publish private repository URLs, tokens, or sibling local paths in `plugins/` or `marketplace.json`. When a project also consumes private org or harness packages, declare those separately in the consuming project's `apm.yml` via authenticated direct Git subdirectory pins (or pre-publish sibling local paths) with zero embedded tokens.
- **GUI harness plugins vs. `agent-skills` catalog:** Reserve global GUI plugins (e.g., Antigravity Plugins Manager) for personal hosted or OAuth MCP integrations (`parallel` always on; `notion` toggled on demand). Manage all reusable domain skills and `plugins/` meta-bundles per project through `agent-skills` so `.agents/skills/` stays shared across Antigravity and Codex without bloating unrelated sessions.

Install from your project root, then commit `apm.yml`, `apm.lock.yaml`, and `.gitignore`:

```sh
apm install
```

On a fresh clone or in CI, restore the locked skills deterministically:

```sh
apm install --frozen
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

3. Format and run the full check suite before committing:

   ```sh
   task format
   task check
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
# Format tracked files with Biome
task format

# Regenerate marketplace.json from apm.yml (apm pack --force)
task pack

# Run full check suite (biome ci, check-jsonschema, apm install --frozen, apm audit --ci, apm pack --check-clean, openspec validate --all --strict)
task check
```

See [docs/workflow-reference.md](docs/workflow-reference.md) for local registration, OpenSpec workflow ownership, user vs project scopes, and cutting tagged releases, and [docs/upstream-notes.md](docs/upstream-notes.md) for upstream curation notes, exclusions, and runtime caveats.
