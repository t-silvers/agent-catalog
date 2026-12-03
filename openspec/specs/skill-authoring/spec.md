# skill-authoring Specification

## Purpose

Maintain portable, clean Agent Skills in `.apm/skills/` and glob-scoped instructions in `.apm/instructions/` with native APM verification gates.

## Requirements

### Requirement: Native APM runtime bundles

Authored skills under `.apm/skills/<name>/` SHALL contain only runtime bundle files (`SKILL.md` and optional `references/`, `scripts/`, and `assets/`). Glob-scoped instructions SHALL live under `.apm/instructions/*.instructions.md`.

#### Scenario: Author a new skill

- **WHEN** the maintainer creates `.apm/skills/<name>/SKILL.md` and registers `source: ./.apm/skills/<name>` in `apm.yml`
- **THEN** `apm install` deploys it via `includes: auto` into `.agents/skills/` and `apm pack --force` (`task pack`) publishes it in `marketplace.json`.

### Requirement: Model-free repository verification

`task check` SHALL run Biome linting, Taskfile schema validation, `apm install --frozen`, `apm audit --ci`, `apm pack --check-clean`, and `openspec validate --all --strict`. `.apm/` SHALL remain excluded in `biome.json` so frontmatter Markdown is never reformatted.

#### Scenario: Run repository checks

- **WHEN** the maintainer or CI runs `task check`
- **THEN** formatting, schema validation, APM lock/audit/clean-pack checks, and strict OpenSpec validation all pass with zero model calls.

### Requirement: Skill-owned offline reference updates

Skills that track external docs SHALL keep any bundled `scripts/update.sh` script inside `.apm/skills/<name>/scripts/` atomic, rewriting root-relative links to canonical upstream HTTPS URLs and preserving previous snapshots if a download fails.

#### Scenario: Refresh the mise offline reference

- **WHEN** the maintainer executes `.apm/skills/mise-usage/scripts/update.sh`
- **THEN** it fetches the configured upstream `jdx/mise/main/docs/*.md` topic pages into `.apm/skills/mise-usage/references/` atomically, rewrites VitePress root-relative links (`](/...)`) to `](https://mise.jdx.dev/...)`, and preserves previous snapshots if any download fails.
