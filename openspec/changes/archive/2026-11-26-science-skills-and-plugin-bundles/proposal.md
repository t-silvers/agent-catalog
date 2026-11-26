# Proposal: `science-skills-and-plugin-bundles`

## Why

Global Antigravity GUI science plugins (`genomics`, `scientific-literature`, and `science-overview`) inject 30 skills into every session regardless of project domain, and bundle colliding helper skills (`uv`, `credentials`, `workflow_skill_creator`) that conflict with `agent-skills` conventions (`astral-uv`, `my-skill-creator`) and `agent-stack`'s `fnox`/Keychain secret policy. Cataloging the curated `google-deepmind/science-skills` domain skills in `agent-skills` and exposing thin `plugins/<bundle>/apm.yml` meta-bundles lets downstream projects install either individual skills or whole domain groups on demand with deterministic `apm install --frozen` lockfiles, while keeping global AGY GUI plugins reserved for personal hosted/OAuth MCP integrations (such as `parallel` and `notion`).

## What Changes

- **Catalog 23 reviewed domain skills from `google-deepmind/science-skills` in `apm.yml`:** Pin each skill to the exact 40-character commit SHA (`370f8f33e5bb27dffe8289ea9bdec436686613ce`, `Science Skills v1.4.0`) with SPDX license `Apache-2.0` and `science-` publisher prefix, intentionally excluding colliding helper skills (`skills/uv`, `skills/credentials`, `skills/workflow_skill_creator`):
  - **Scientific literature (8 skills):** `science-clinical-trials-database`, `science-literature-search-arxiv`, `science-literature-search-biorxiv`, `science-literature-search-europepmc`, `science-literature-search-openalex`, `science-openfda-database`, `science-predictingthepast`, and `science-pubmed-database`.
  - **Genomics (15 skills):** `science-alphagenome-atlas-website-links`, `science-alphagenome-single-variant-analysis`, `science-alphagenome-variant-impact-score`, `science-clinvar-database`, `science-dbsnp-database`, `science-embl-ebi-ols`, `science-encode-ccres-database`, `science-ensembl-database`, `science-gnomad-database`, `science-gtex-database`, `science-jaspar-database`, `science-opentargets-database`, `science-quickgo-database`, `science-ucsc-conservation-and-tfbs`, and `science-unibind-database`.
- **Add thin pure meta-bundles under `plugins/<bundle>/apm.yml`:** Create public-only, hook-free, target-agnostic manifests `plugins/scientific-literature/apm.yml` (8 members) and `plugins/genomics/apm.yml` (15 members) referencing reviewed public catalog entries solely by `{ name: <skill>, marketplace: agent-skills }` (zero duplicated commit SHAs, no `SKILL.md`, no `.apm/` hooks, and no private package references), register both as local packages (`source: ./plugins/<bundle>`) in root `apm.yml`, and regenerate `marketplace.json` via `task catalog:build`.
- **Broaden catalog validation and formatting:** Update `catalog:check` in `Taskfile.yml` so local `marketplace.packages` sources accept either `<source>/SKILL.md` (runtime skill) or a pure hook-free meta-bundle (`<source>/apm.yml` with no `SKILL.md` and no `.apm/`), staying strictly offline and store-optional, and include `plugins/*/apm.yml` in `biome.json`.
- **Codify the GUI Plugins vs. APM Catalog boundary, two-layer model, and meta-bundle convention:** Update `README.md` (including the Mermaid catalog flow diagram), `docs/workflow-reference.md`, `AGENTS.md`, and `skills/my-skill-creator/SKILL.md` (plus dev-install refresh via `task dev:install NAME=my-skill-creator`) to distinguish personal hosted/OAuth GUI MCP plugins from project-scoped APM catalog skills and `plugins/` meta-bundles, document the two-layer public-bundle + private-package consumption pattern and optional `agent-stack-specs` OpenSpec reference while keeping docs standalone-first (no hardcoded `agent-stack/` paths), and preserve the ban on HYBRID `apm.yml` coupling inside `skills/<name>/`.

## Capabilities

### New Capabilities

*(None — extends existing catalog consumption and `my-skill-creator` contracts.)*

### Modified Capabilities

- `skill-consumption`: Support pure `plugins/<bundle>/apm.yml` meta-bundles that transitively resolve cataloged `marketplace: agent-skills` packages, catalog the 23 curated `google-deepmind/science-skills` entries plus the `scientific-literature` (including `science-predictingthepast`) and `genomics` meta-bundles, and validate `plugins/*/apm.yml` in `catalog:check` and Biome.
- `my-skill-creator-skill`: Document pure `plugins/<bundle>/apm.yml` meta-bundles as the catalog-approved grouping mechanism (distinct from forbidden HYBRID `apm.yml` coupling inside `skills/<name>/`) and codify the boundary between personal GUI/hosted OAuth MCP plugins and the `agent-skills` APM catalog.

## Impact

- **Files added:** `plugins/scientific-literature/apm.yml`, `plugins/genomics/apm.yml`.
- **Files updated:** `apm.yml`, `marketplace.json` (generated via `task catalog:build`), `apm.lock.yaml` (via `task dev:install NAME=my-skill-creator`), `Taskfile.yml`, `biome.json`, `README.md`, `docs/workflow-reference.md`, `AGENTS.md`, and `skills/my-skill-creator/SKILL.md`.
- **Downstream consumers:** Projects declaring the `agent-skills` marketplace alias can install individual `science-*` skills or whole curated bundles (`{ name: scientific-literature, marketplace: agent-skills }`, `{ name: genomics, marketplace: agent-skills }`) and restore them deterministically with `apm install --frozen`.
- **Manual post-apply user action (out of repo scope):** Disabling/uninstalling the global Antigravity GUI plugins `genomics`, `scientific-literature`, and `science-overview` (dropping 30 global skills) while keeping `parallel` (always on) and `notion` (toggled on demand).
- **Out of scope:** Modifying `openspec/agent-stack-specs/` or downstream sibling repos (`agent-ops`, `agent-bench`, `agent-lab`), adding a shared Python/harness base bundle (deferred to a separate change), cataloging `structural-biology` / `chemistry` skills from `google-deepmind/science-skills`, mutating `~/.gemini/` or `~/.codex/` user config files, or adding API credentials.
