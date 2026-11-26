# Design: `science-skills-and-plugin-bundles`

## Context

See `proposal.md` for motivation and scope, and `specs/skill-consumption/spec.md` and `specs/my-skill-creator-skill/spec.md` for behavioral contracts.

Currently, `agent-skills` catalogs two kinds of entries under `marketplace.packages` in root `apm.yml`: local runtime skills (`source: ./skills/<name>`) and reviewed upstream Git subdirectories (`source: https://github.com/...`, `subdir`, 40-char `ref`, `license`). `Taskfile.yml` (`catalog:check`) enforces `test -f <source>/SKILL.md` for every local `source`, and `biome.json` formats tracked YAML/JSON/Markdown files via an explicit `files.includes` allowlist.

Live verification against `apm 0.38.1` confirmed that a thin local bundle at `plugins/<bundle>/apm.yml` (registered as `source: ./plugins/<bundle>` in root `apm.yml`) transitively resolves `{ name: ..., marketplace: agent-skills }` entries (`depth: 2`), deploys every member into `.agents/skills/`, and locks exact commits/hashes in `apm.lock.yaml` for deterministic `apm install --frozen` replay. `agent-skills` remains standalone-first and store-optional—it must keep passing standalone clones, GitHub Actions CI (`task check` + `apm pack --check-clean`), and umbrella `task repos:verify` without `agent-stack-specs` registered—while honoring the `agent-stack-specs` constraints (`skill-distribution-contract` for public-only layering, target-isolated materialization, and frozen consumption; `shared-runtime-and-secrets` for `fnox`/Keychain secret hygiene).

## Goals / Non-Goals

**Goals:**

- Pin each upstream `google-deepmind/science-skills` entry **once** in root `apm.yml` -> `marketplace.json`, with zero SHA duplication in meta-bundles.
- Support both granular skill selection and one-line domain bundle installs through `marketplace: agent-skills` with clean target-isolated materialization on `targets: [antigravity, codex]`.
- Extend catalog validation and formatting using existing repo tools (`Taskfile.yml`, `biome.json`, `apm`) with zero new dependencies or custom helper scripts, staying offline and store-optional.
- Establish a clear, standalone-first documented split between personal GUI/OAuth MCP plugins, public `agent-skills` catalog skills/bundles, and separately declared private harness packages.

**Non-Goals:**

- Adding helper scripts or third-party linters to cross-check bundle membership (settled directly by `apm install` verification and `task check`).
- Modifying `openspec/agent-stack-specs/` or downstream sibling repos (`agent-ops`, `agent-bench`, `agent-lab`).
- Creating a shared Python/harness base bundle in this change (deferred to a separate change after the `plugins/` pattern lands).
- Vendoring upstream `google-deepmind/science-skills` files into `skills/`.
- Cataloging `structural-biology` or `chemistry` skills from `google-deepmind/science-skills`.
- Editing user-global harness configs (`~/.gemini/`, `~/.codex/`) as part of applying this change.

## Decisions

### 1. Pure, public-only, hook-free meta-bundles at `plugins/<bundle>/apm.yml`

Create two new local bundle manifests—`plugins/scientific-literature/apm.yml` and `plugins/genomics/apm.yml`—containing only `name`, `version`, `description`, and `dependencies.apm` entries of the form `{ name: <catalog-skill>, marketplace: agent-skills }`. Neither directory contains a `SKILL.md` or `.apm/` primitives/hooks.

- **Public-only one-way layering (`agent-skills` is the base layer):** `plugins/` bundles and root `marketplace.json` MUST reference only reviewed public skills in this catalog—never private `agent-ops` packages (`packages/dev-harness/`, `packages/codex-hooks/`), private repo URLs, or `../agent-ops/...` sibling paths.
- **Hook-free and target-agnostic (`targets: [antigravity, codex]`):** Because APM `0.38.1` fans hook files out to every effective target, public `plugins/` skill bundles stay strictly hook-free so they materialize cleanly into `.agents/skills/` without colliding or leaking hooks into `.codex/hooks.json` (Codex-only hooks belong in a separate `targets: [codex]` package outside public `plugins/`).
- **Why new files are required:** APM needs a directory containing an `apm.yml` as the local `source:` target of a cataloged meta-package. Co-locating it inside `skills/<name>/` would create a HYBRID skill package, which `my-skill-creator` explicitly forbids to avoid coupling standalone skills.
- **Root `apm.yml` placement:** Register `genomics` (`source: ./plugins/genomics`) and `scientific-literature` (`source: ./plugins/scientific-literature`) right after the local `./skills/*` entries (before the alphabetically sorted upstream Git entries), and insert the 23 `science-*` entries in alphabetical order among the upstream entries.
- **Alternatives considered:**
  - *Duplicating Git URLs and 40-char SHAs inside each `plugins/*/apm.yml`*: rejected because bumping upstream pins would require editing two places and breaks single-source-of-truth licensing/provenance.
  - *Referencing the whole `google-deepmind/science-skills` repo directly*: rejected because it pulls in colliding helper skills (`uv`, `credentials`, `workflow_skill_creator`) plus unrelated chemistry and structural-biology skills.

### 2. Curated `google-deepmind/science-skills` inventory and exclusions

Pin all 23 curated skills to `https://github.com/google-deepmind/science-skills` at commit `370f8f33e5bb27dffe8289ea9bdec436686613ce` (`Science Skills v1.4.0`, `license: Apache-2.0`) with the `science-` publisher prefix:

| Bundle | Catalog `name` | Upstream `subdir` |
| --- | --- | --- |
| `scientific-literature` | `science-clinical-trials-database` | `skills/clinical_trials_database` |
| `scientific-literature` | `science-literature-search-arxiv` | `skills/literature_search_arxiv` |
| `scientific-literature` | `science-literature-search-biorxiv` | `skills/literature_search_biorxiv` |
| `scientific-literature` | `science-literature-search-europepmc` | `skills/literature_search_europepmc` |
| `scientific-literature` | `science-literature-search-openalex` | `skills/literature_search_openalex` |
| `scientific-literature` | `science-openfda-database` | `skills/openfda_database` |
| `scientific-literature` | `science-predictingthepast` | `skills/predictingthepast` |
| `scientific-literature` | `science-pubmed-database` | `skills/pubmed_database` |
| `genomics` | `science-alphagenome-atlas-website-links` | `skills/alphagenome_atlas_website_links` |
| `genomics` | `science-alphagenome-single-variant-analysis` | `skills/alphagenome_single_variant_analysis` |
| `genomics` | `science-alphagenome-variant-impact-score` | `skills/alphagenome_variant_impact_score` |
| `genomics` | `science-clinvar-database` | `skills/clinvar_database` |
| `genomics` | `science-dbsnp-database` | `skills/dbsnp_database` |
| `genomics` | `science-embl-ebi-ols` | `skills/embl_ebi_ols` |
| `genomics` | `science-encode-ccres-database` | `skills/encode_ccres_database` |
| `genomics` | `science-ensembl-database` | `skills/ensembl_database` |
| `genomics` | `science-gnomad-database` | `skills/gnomad_database` |
| `genomics` | `science-gtex-database` | `skills/gtex_database` |
| `genomics` | `science-jaspar-database` | `skills/jaspar_database` |
| `genomics` | `science-opentargets-database` | `skills/opentargets_database` |
| `genomics` | `science-quickgo-database` | `skills/quickgo_database` |
| `genomics` | `science-ucsc-conservation-and-tfbs` | `skills/ucsc_conservation_and_tfbs` |
| `genomics` | `science-unibind-database` | `skills/unibind_database` |

Intentionally excluded upstream skills:

- `skills/uv`: collides with cataloged `astral-uv` and prescribes `curl | sh` installation rather than declarative `mise`-managed `uv`.
- `skills/credentials`: instructs appending plaintext API keys to `~/.env`, conflicting with `agent-stack`'s `shared-runtime-and-secrets` Keychain/`fnox` contract.
- `skills/workflow_skill_creator`: collides with authored `my-skill-creator` (and `openai-skill-creator`).

### 3. Minimal `Taskfile.yml` and `biome.json` updates

- In `Taskfile.yml` (`catalog:check`), broaden the local-source existence check on line 152 to a single line accepting either a runtime skill or a pure, hook-free meta-bundle:
  `test -f {{printf "%s/SKILL.md" (trim .ITEM.source) | shellQuote}} || (test -f {{printf "%s/apm.yml" (trim .ITEM.source) | shellQuote}} && test ! -e {{printf "%s/SKILL.md" (trim .ITEM.source) | shellQuote}} && test ! -d {{printf "%s/.apm" (trim .ITEM.source) | shellQuote}})`.
- In `biome.json`, add `"plugins/*/apm.yml"` to `files.includes` so Biome formats and enforces `noDuplicateMapKeys` on every bundle manifest.
- Keep `task check` (called by standalone CI and umbrella `task repos:verify`) and `apm pack --check-clean` strictly offline, model-free, zero-VM, zero-keychain-secret, and store-optional (independent of `agent-stack-specs`).
- **Verification strategy (smallest check that settles the change, zero VMs, zero model calls):**
  1. Run `task catalog:build` to regenerate `marketplace.json` and confirm `apm pack --check-clean` passes.
  2. Exercise transitive resolution directly in a temporary directory outside the repo by configuring a temp `apm.yml` declaring `targets: [antigravity, codex]` and pointing `marketplaces` (`name: agent-skills`) at this checkout's `./apm.yml`, installing `scientific-literature` and `genomics`, verifying all 8 + 15 expected skills materialize under `.agents/skills/` (with none of `uv`, `credentials`, or `workflow_skill_creator`, and zero hook files emitted under `.codex/`), and verifying `apm install --frozen` replays cleanly after wiping `.agents/` and `apm_modules/`.
  3. Refresh `my-skill-creator` (`task dev:install NAME=my-skill-creator`), run `task skill:check NAME=my-skill-creator`, then run `task format` and `task check` once for final integration.

### 4. Documentation and `my-skill-creator` boundary updates

- **Standalone-first docs:** Do not hardcode `agent-stack/` workspace paths or require `agent-stack-specs`; keep existing `../<project>` examples intact.
- **`README.md`**: Update the Mermaid `Catalog flow` diagram to include `plugins/<bundle>/apm.yml` feeding `Catalog apm.yml`, show a one-line bundle install example alongside granular skill installs, document the two-layer model (public base skills/bundles from `agent-skills` combined with separately declared private org/harness packages via authenticated direct Git subdirectory pins or pre-publish sibling local paths with zero embedded tokens), and add a concise subsection distinguishing AGY GUI Plugins (personal hosted/OAuth MCPs) from the `agent-skills` Catalog (reusable skills & curated `plugins/` meta-bundles).
- **`docs/workflow-reference.md`**: Document the consumer `agent-skills` alias requirement for meta-bundles, the two-layer public-bundle + private-package pattern (zero embedded tokens), the personal GUI plugin rule of thumb (`parallel` always on, `notion` toggled on demand vs. project-scoped APM skills), optional `uv`/env-var notes for science skills, and a brief note that `openspec/config.yaml` optionally references `agent-stack-specs` for cross-repo contracts while single-repo skill/bundle specs stay in `agent-skills/openspec/`.
- **`AGENTS.md`**: Add `plugins/<name>/` to the Repository Map.
- **`skills/my-skill-creator/SKILL.md`**: Add concise guidance under Single-Funnel Catalog Flow / Authoring Discipline for pure, public-only, hook-free, target-agnostic `plugins/<bundle>/apm.yml` meta-bundles (preserving the explicit ban on HYBRID `apm.yml` inside `skills/<name>/`) and the GUI MCP plugin vs. APM catalog boundary, keeping existing eval trap behaviors intact.

## Risks / Trade-offs

- **[Consumer alias coupling]** → Meta-bundles reference `marketplace: agent-skills`, so consumers installing a bundle MUST register this catalog under the alias `agent-skills` (matching `README.md` examples). Mitigation: Document this explicitly in `README.md` and `docs/workflow-reference.md`.
- **[Upstream `SKILL.md` mentions of excluded `credentials` / `uv` skills]** → Six cataloged science skills mention the `credentials` skill for optional/required API keys (`ALPHAGENOME_API_KEY`, `NCBI_API_KEY`, `OPENALEX_API_KEY`, `OPENFDA_API_KEY`, `USER_EMAIL`), and all 23 invoke `uv`. Mitigation: `uv` is managed via `mise`, and those scripts read standard environment variables (which can be injected via `fnox`/`mise` or project `.env`) or run keyless with lower rate limits; document this in `docs/workflow-reference.md`.
- **[Catalog name prefix vs. upstream `SKILL.md` frontmatter `name`]** → Catalog entries use `science-*` prefixes while upstream `SKILL.md` frontmatter keeps unprefixed names (e.g., `pubmed-database`, matching existing `astral-uv` / `ludo-python-*`). Mitigation: Verify deployed directory names and absence of collisions during the temp-project `apm install` check.
- **[Network access required for temp-project live bundle verification]** → Resolving GitHub subdirs from `google-deepmind/science-skills` during temp-project verification requires outbound GitHub access, whereas `task check` itself stays offline/model-free (`apm pack --offline --dry-run`). Mitigation: Keep `task check` fully offline; run the temp-project `apm install` check only once during apply to settle transitive bundle resolution.

## Migration Plan

1. Apply catalog entries, `plugins/*/apm.yml` meta-bundles, `Taskfile.yml`, `biome.json`, and documentation/`my-skill-creator` updates.
2. Run `task catalog:build`, `task dev:install NAME=my-skill-creator`, temp-project transitive `apm install` + `apm install --frozen` check, `task format`, `task check`, and `apm pack --check-clean`.
3. Push `main` so remote `source: t-silvers/agent-skills` consumers can resolve the new entries and bundles.
4. **Manual post-apply user step (outside repo):** Disable or uninstall the global Antigravity GUI plugins `genomics`, `scientific-literature`, and `science-overview` (removing 30 global skills) while keeping `parallel` and on-demand `notion`.
5. **Rollback:** Revert the commit; existing catalog consumers are unaffected until they opt into the new entries.
