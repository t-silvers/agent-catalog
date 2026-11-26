# Spec Delta: `my-skill-creator-skill`

## ADDED Requirements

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
