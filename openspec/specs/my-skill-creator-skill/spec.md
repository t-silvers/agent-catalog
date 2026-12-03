# my-skill-creator-skill Specification

## Purpose

Define the opinionated skill-authoring, catalog-funnel enforcement, offline documentation, opt-in starter asset, and OpenSpec lifecycle contract for the `my-skill-creator` Agent Skill.

## Requirements

### Requirement: Single-funnel catalog enforcement

`.apm/skills/my-skill-creator/SKILL.md` SHALL enforce the single-funnel flow (`(custom | public) skills -> agent-skills/apm.yml -> marketplace.json -> consumer projects`) and forbid unreviewed URLs or `npx skills add` unless overridden. Single-repo skills SHALL graduate into `.apm/skills/<name>/` only when reused across 2+ projects, edits to cataloged skills SHALL use `apm export-patch`, and routine consumer `apm.yml` equipping SHALL hand off to `skill-manager`.

#### Scenario: Consumer project asks to add a public upstream skill

- **WHEN** an agent is asked to add an existing public skill to a consumer project
- **THEN** it checks the `agent-skills` catalog first, vets and catalogs the upstream skill in `agent-skills/apm.yml` (40-char commit SHA, `license`, publisher-prefixed name if generic) + `task pack`, and equips the project from `marketplace: agent-skills` rather than adding an unreviewed URL directly.

### Requirement: Opinionated harness-neutral authoring discipline

`.apm/skills/my-skill-creator/SKILL.md` SHALL enforce calibrated degrees of freedom, imperative wording for `assets/` and soft sibling handoffs, frontmatter-only triggers, flat 1-level `references/` routing, clean runtime bundles (no `evals/`, `README.md`, `CHANGELOG.md`, or `agents/openai.yaml`), user consent before mutating `~/.config/`, and keeping `.apm/` excluded from Biome formatting.

#### Scenario: Author a new reusable skill with sibling handoffs

- **WHEN** an agent creates a new skill that shares a boundary with an existing skill and ships a copyable template
- **THEN** it keeps `.apm/skills/<name>/` free of harness-specific or eval files, writes an imperative instruction to start from `assets/` and a symmetric soft handoff to the sibling skill (not HYBRID `apm.yml` coupling), and keeps `.apm/` excluded from Biome formatting.

### Requirement: Topic-routed official and repo references with shell updater

`.apm/skills/my-skill-creator/scripts/update.sh` SHALL atomically fetch 5 `agentskills/agentskills` docs (rewriting root-relative links to `https://agentskills.io/...`) plus `openai-skill-creator.md` from `openai/skills` into `references/`. `SKILL.md` SHALL route each authoring topic to one reference file and override Codex-specific steps in `openai-skill-creator.md`.

#### Scenario: Refresh my-skill-creator offline references

- **WHEN** the maintainer runs `.apm/skills/my-skill-creator/scripts/update.sh`
- **THEN** it updates `specification.md`, `best-practices.md`, `evaluating-skills.md`, `optimizing-descriptions.md`, `using-scripts.md`, and `openai-skill-creator.md` atomically.

### Requirement: Pure plugin meta-bundles without hybrid skill coupling

`.apm/skills/my-skill-creator/SKILL.md` SHALL distinguish pure, public-safe, hook-free, target-agnostic `plugins/<bundle>/apm.yml` meta-bundles (no `SKILL.md`, no `.apm/` hooks, no private org/harness references, listing `{ name: <skill>, marketplace: agent-skills }` without duplicating SHAs) from individual `.apm/skills/<name>/` bundles, preserving the rule against HYBRID `apm.yml` coupling inside `.apm/skills/<name>/`.

#### Scenario: Grouping cataloged skills for one-line consumer install

- **WHEN** an agent is asked to expose a reusable multi-skill domain group in `agent-skills`
- **THEN** it creates a pure, public-safe, hook-free `plugins/<bundle>/apm.yml` referencing cataloged public skills by `{ name: <skill>, marketplace: agent-skills }`, registers `source: ./plugins/<bundle>` in root `apm.yml`, runs `task pack`, and does not add an `apm.yml` inside any `.apm/skills/<name>/` runtime bundle.

### Requirement: Personal GUI MCP plugins versus APM catalog boundary

`.apm/skills/my-skill-creator/SKILL.md` SHALL codify the boundary between global GUI harness plugins (reserved for personal hosted or OAuth MCP integrations) and the `agent-skills` APM catalog (authoritative source for reusable project-scoped skills and `plugins/` meta-bundles).

#### Scenario: Choosing between a GUI plugin and the APM catalog

- **WHEN** an agent evaluates where to manage a personal hosted/OAuth MCP integration versus a domain skill bundle
- **THEN** it keeps personal hosted/OAuth MCP integrations as GUI harness plugins and routes reusable domain skills and skill bundles through the `agent-skills` APM catalog so non-relevant skills do not bloat global agent context.
