# Spec Delta

## ADDED Requirements

### Requirement: Prune conflicting and non-portable upstream skills from catalog

After coordinated downstream consumer `apm.yml` trims confirm zero remaining references, the catalog SHALL remove all 5 `ludo-python-*` entries, all 9 `duckdb-*` entries, `openai-skill-creator`, `wshobson-adr`, and `science-predictingthepast` from `apm.yml`, affected `plugins/*/apm.yml` bundles, and `marketplace.json`. Any retained `untitled-data-dlt*` entry SHALL remain opt-in with its `uv`/`fnox` caveats documented in `docs/upstream-notes.md`.

#### Scenario: Catalog build and verification after pruning conflicting upstream entries

- **WHEN** downstream consumers (`agent-references`, `agent-ops`, `agent-lab`, `agent-bench`) trim pruned entries and the maintainer removes `ludo-python-*`, `duckdb-*`, `openai-skill-creator`, `wshobson-adr`, and `science-predictingthepast` from `apm.yml` and `plugins/*/apm.yml` and runs `task catalog:build` and `task check`
- **THEN** `marketplace.json` contains zero removed entries and `task check` exits `0` offline

### Requirement: Deterministic semantic linting of deployed consumer skills

The library SHALL ship a zero-model stdlib Python CLI `scripts/skill_lint.py` wired to `task skill:lint` (`PROJECT=.`, `MAX_SKILLS=5`) checking deployed `.agents/skills/*/SKILL.md` against repo manifests for active-skill cap warnings, non-portable harness syntax, Ruff `TID251` banned-API conflicts, `pip`/`uv.lock` and plaintext-secret/`fnox` conflicts, self-contradictory `modal skills update` instructions, and compatibility frontmatter while honoring `.agents/skill-overrides.md` waivers.

#### Scenario: Linting a consumer repository with conflicting deployed skills

- **WHEN** the maintainer runs `task skill:lint PROJECT=<repo>` against a `uv.lock` Python repository banning `unittest.mock` via Ruff `TID251` that deploys `ludo-python-testing`, `duckdb-query`, `untitled-data-dlt`, or more than `MAX_SKILLS` skills without waivers
- **THEN** `scripts/skill_lint.py` reports the soft cap warning, non-portable slash/argument syntax errors, banned-API conflict, and `uv`/`pip` conflict read-only without mutating `<repo>` and exits non-zero

#### Scenario: Honoring explicit waivers in .agents/skill-overrides.md

- **WHEN** a target repository declares explicit `waive: <rule> <skill>` entries in `.agents/skill-overrides.md`
- **THEN** `task skill:lint PROJECT=<repo>` marks matching findings as waived and exits `0` when zero unwaived errors remain

## MODIFIED Requirements

### Requirement: Curate domain science skills without colliding helpers

`apm.yml` SHALL catalog the 22 curated domain skills from `google-deepmind/science-skills` pinned to an exact 40-character commit SHA with `Apache-2.0` license and `science-` name prefix, exposing `plugins/scientific-literature/apm.yml` (7 literature, clinical trials, and FDA skills, excluding ancient-epigraphy `science-predictingthepast`) and `plugins/genomics/apm.yml` (15 skills) while excluding colliding helper skills (`uv`, `credentials`, `workflow_skill_creator`).

#### Scenario: Install curated scientific-literature bundle

- **WHEN** a downstream project installs `{ name: scientific-literature, marketplace: agent-skills }`
- **THEN** APM installs the 7 curated literature, clinical trials, and FDA skills (`science-clinical-trials-database`, `science-literature-search-arxiv`, `science-literature-search-biorxiv`, `science-literature-search-europepmc`, `science-literature-search-openalex`, `science-openfda-database`, `science-pubmed-database`) and installs none of `science-predictingthepast`, `uv`, `credentials`, or `workflow_skill_creator`

#### Scenario: Install curated genomics bundle or cherry-pick one skill

- **WHEN** a downstream project installs `{ name: genomics, marketplace: agent-skills }` or cherry-picks an individual entry such as `{ name: science-clinvar-database, marketplace: agent-skills }`
- **THEN** APM resolves the 15 curated genomics skills (or only the single selected skill) from the same single-source pinned `apm.yml` -> `marketplace.json` definitions without deploying colliding helper skills

### Requirement: Curate documentation skills and posture-scoped meta-bundles

`apm.yml` SHALL catalog authored skills `technical-docs`, `oss-community-docs`, and `legacy-codebase-docs`, plus pinned upstream skill `getsentry-agents-md` (`getsentry/skills`, `a582c51ee29d0f35e6ac321340796f77d43da733`, `Apache-2.0`), exposing pure meta-bundles `plugins/docs/apm.yml` (3 personal/internal skills, excluding `wshobson-adr`) and `plugins/oss-docs/apm.yml` (all 4 skills including `oss-community-docs`).

#### Scenario: Install personal documentation bundle without OSS community boilerplate

- **WHEN** a downstream project with the `agent-skills` marketplace alias installs `{ name: docs, marketplace: agent-skills }`
- **THEN** APM resolves `technical-docs`, `legacy-codebase-docs`, and `getsentry-agents-md` under `.agents/skills/` without installing `wshobson-adr`, `oss-community-docs`, or any hook files

#### Scenario: Install public open-source documentation bundle or cherry-pick one skill

- **WHEN** a public repository installs `{ name: oss-docs, marketplace: agent-skills }` or cherry-picks `{ name: technical-docs, marketplace: agent-skills }`
- **THEN** APM resolves all four documentation skills for `oss-docs` (or only `technical-docs` when cherry-picked) from single-source `apm.yml` and `marketplace.json` definitions with deterministic `apm install --frozen` hashes
