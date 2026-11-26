# my-skill-creator-skill Specification

## Purpose

Define the opinionated skill-authoring, catalog-funnel enforcement, offline documentation, opt-in starter asset, OpenSpec lifecycle, and evaluation contract for the `my-skill-creator` Agent Skill.

## Requirements

### Requirement: Single-funnel catalog enforcement

`skills/my-skill-creator/SKILL.md` SHALL enforce the single-funnel flow (`(custom | public) skills -> agent-skills/apm.yml -> marketplace.json -> consumer projects`). Agents SHALL NOT bypass the catalog by adding unreviewed public GitHub skill URLs or running `npx skills add` directly in a consumer project unless explicitly overridden by the user. Single-repo domain skills SHALL live in that project directly and graduate into `agent-skills` only if reused across projects.

#### Scenario: Consumer project asks to add a public upstream skill

- **WHEN** an agent is asked to add an existing public skill to a consumer project
- **THEN** it checks the `agent-skills` catalog first, vets and catalogs the upstream skill in `agent-skills/apm.yml` (40-char commit SHA, `license`, publisher-prefixed name if generic) via `task catalog:add` + `task catalog:build`, and equips the project from `marketplace: agent-skills` rather than adding an unreviewed URL directly.

### Requirement: Opinionated harness-neutral authoring discipline

`skills/my-skill-creator/SKILL.md` SHALL enforce calibrated degrees of freedom, imperative wording for `assets/` and soft sibling handoffs, frontmatter-only triggers, flat 1-level `references/` routing, clean runtime bundles (no `evals/`, `README.md`, `CHANGELOG.md`, or `agents/openai.yaml`), user consent before mutating `~/.config/`, and linting `SKILL.md` via `skills-ref`, `evals/check-skill.py`, and `skill-scanner` while excluding `SKILL.md` from Biome formatting.

#### Scenario: Author a new reusable skill with sibling handoffs

- **WHEN** an agent creates a new skill that shares a boundary with an existing skill and ships a copyable template
- **THEN** it uses `task new NAME=<name>`, keeps `skills/<name>/` free of harness-specific or eval files, writes an imperative instruction to start from `assets/` and a symmetric soft handoff to the sibling skill (not HYBRID `apm.yml` coupling), and keeps `skills/*/SKILL.md` excluded from Biome formatting.

### Requirement: Opt-in starter assets without overlapping task new

`skills/my-skill-creator/assets/` SHALL bundle opt-in starter templates `update.sh` (atomic topic-split upstream doc fetcher with root-relative link rewriting) and `promptfooconfig.yaml` (2-arm baseline-vs-skill A/B skeleton with `transformVars` raw-wrapping `SKILL.md`). `SKILL.md` SHALL keep base scaffolding on `task new NAME=<name>` and instruct agents imperatively to copy from `assets/` only when a skill opts into upstream doc snapshots or Promptfoo A/B evaluation.

#### Scenario: Add upstream doc snapshots and A/B evals to a skill

- **WHEN** an agent upgrades a skill that tracks fast-moving upstream docs and needs behavioral A/B coverage
- **THEN** it starts from `skills/my-skill-creator/assets/update.sh` (excluding fetched snapshots in `biome.json`) and `skills/my-skill-creator/assets/promptfooconfig.yaml` instead of authoring either boilerplate from scratch.

### Requirement: OpenSpec and on-demand A/B iteration workflow

`skills/my-skill-creator/SKILL.md` SHALL recommend OpenSpec (`explore` -> `propose` -> `apply` -> on-demand `task eval` -> `archive` + `sync-specs`) for nontrivial skill changes while keeping routine tweaks lightweight. `references/evaluation.md` SHALL document `task eval`, `eval:run`, `eval:triggers`, `eval:validate`, `eval:view`, `cli-provider.sh` (`agy`/`codex`), `transformVars` raw-wrapping, and prose-safe `llm-rubric` assertions.

#### Scenario: Finalize a nontrivial skill upgrade

- **WHEN** an agent finishes applying an OpenSpec skill upgrade and the user requests live evaluation
- **THEN** it runs `task eval:run NAME=<name>` and `task eval:triggers` on demand (never in `task check` or CI), checks baseline-vs-skill lift, tightens passive wording if `with-skill` slips, and preserves read-only source review against `skills/<name>/` rather than deployed `.agents/skills/<name>/`.

### Requirement: Topic-routed official and repo references with shell updater

`skills/my-skill-creator/scripts/update.sh` SHALL atomically fetch 5 `agentskills/agentskills` docs (rewriting root-relative links to `https://agentskills.io/...`) plus `openai-skill-creator.md` from `openai/skills` into `references/` while preserving `references/evaluation.md`. `SKILL.md` SHALL route each authoring topic to one reference file and override Codex-specific steps in `openai-skill-creator.md`.

#### Scenario: Refresh my-skill-creator offline references

- **WHEN** the maintainer runs `task update`
- **THEN** `skills/my-skill-creator/scripts/update.sh` updates `specification.md`, `best-practices.md`, `evaluating-skills.md`, `optimizing-descriptions.md`, `using-scripts.md`, and `openai-skill-creator.md` atomically without modifying `references/evaluation.md`, and `task skill:check NAME=my-skill-creator` passes all relative link checks.

### Requirement: Behavioral A/B evaluation coverage for my-skill-creator

`evals/my-skill-creator/` SHALL provide a 2-arm Promptfoo A/B suite (`promptfooconfig.yaml`) and matching `evals.json` covering 6 trap cases: source-vs-deployed review, clean harness-neutral bundles, no-catalog-bypass + upstream hygiene, topic-split `update.sh` + link rewrite + Biome excludes, soft sibling handoffs + A/B eval design, and doc-routing selectivity.

#### Scenario: Validate my-skill-creator evals offline

- **WHEN** the maintainer runs `task skill:check NAME=my-skill-creator` and `task eval:validate`
- **THEN** all frontmatter, relative link, eval dataset, and Promptfoo schema checks pass with zero model calls.

### Requirement: Pure plugin meta-bundles without hybrid skill coupling

`skills/my-skill-creator/SKILL.md` SHALL distinguish pure, public-only, hook-free, target-agnostic `plugins/<bundle>/apm.yml` meta-bundles (no `SKILL.md`, no `.apm/` hooks, no private org/harness references, listing `{ name: <skill>, marketplace: agent-skills }` without duplicating SHAs) from individual `skills/<name>/` bundles, preserving the rule against HYBRID `apm.yml` coupling inside `skills/<name>/`.

#### Scenario: Grouping cataloged skills for one-line consumer install

- **WHEN** an agent is asked to expose a reusable multi-skill domain group in `agent-skills`
- **THEN** it creates a pure, public-only, hook-free `plugins/<bundle>/apm.yml` referencing cataloged public skills by `{ name: <skill>, marketplace: agent-skills }`, registers `source: ./plugins/<bundle>` in root `apm.yml`, and does not add an `apm.yml` inside any `skills/<name>/` runtime bundle or mix in private harness packages or hooks.

### Requirement: Personal GUI MCP plugins versus APM catalog boundary

`skills/my-skill-creator/SKILL.md` SHALL codify the boundary between global GUI harness plugins (reserved for personal hosted or OAuth MCP integrations) and the `agent-skills` APM catalog (authoritative source for reusable project-scoped skills and `plugins/` meta-bundles).

#### Scenario: Choosing between a GUI plugin and the APM catalog

- **WHEN** an agent evaluates where to manage a personal hosted/OAuth MCP integration versus a domain skill bundle
- **THEN** it keeps personal hosted/OAuth MCP integrations as GUI harness plugins and routes reusable domain skills and skill bundles through the `agent-skills` APM catalog so non-relevant skills do not bloat global agent context.
