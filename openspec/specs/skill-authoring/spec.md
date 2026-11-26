# skill-authoring Specification

## Purpose

Maintain portable, clean Agent Skills in `skills/` with separate behavioral evaluations in `evals/` and deterministic, model-free verification gates.

## Requirements

### Requirement: Clean runtime skill bundles

Authored skills under `skills/<name>/` SHALL contain only runtime bundle files (`SKILL.md` and optional `references/`, `scripts/`, and `assets/`). Evaluation datasets, fixtures, and Promptfoo configs SHALL live under `evals/<name>/` so downstream installs do not deploy test artifacts.

#### Scenario: Scaffold a new skill

- **WHEN** the maintainer runs `task new NAME=<name>`
- **THEN** Task creates a starter `skills/<name>/SKILL.md` and an empty `evals/<name>/evals.json` without modifying `apm.yml`, `apm.lock.yaml`, or `.agents/skills/`.

### Requirement: Model-free validation and security checks

`task skill:check NAME=<name>` SHALL run `skills-ref validate`, relative Markdown link checks, and `evals/<name>/evals.json` validation. `task check` SHALL run Biome, catalog checks, per-skill checks, `skill-scanner` (failing on `high` severity without suppressing core security rules), strict OpenSpec validation, and `apm audit --ci`. Pre-commit hooks SHALL run `mise exec -- task scan` on staged `skills/` edits.

#### Scenario: Broken relative link fails focused check

- **WHEN** an authored `SKILL.md` links to a missing local reference file
- **THEN** `task skill:check NAME=<name>` fails and names the file, line, and broken target.

### Requirement: On-demand Promptfoo evaluation

The library SHALL provide Promptfoo via `mise.toml`, `task eval` as the unified live entrypoint, `task eval:run NAME=<name>` for per-skill A/B suites, `task eval:triggers` for cross-skill trigger routing, `task eval:validate` for offline schema checks, `task eval:view` (`interactive: true`) for results inspection, and `evals/cli-provider.sh` for hermetic subscription-CLI execution (`agy` / `codex`). Setup, pre-commit hooks, `task check`, and CI SHALL make zero model calls.

#### Scenario: Run an explicit A/B or trigger evaluation

- **WHEN** the maintainer runs `task eval`, `task eval:run NAME=<name>`, or `task eval:triggers` (using default subscription CLI providers or explicit `PROVIDER` / `GRADER` overrides)
- **THEN** Promptfoo executes only the selected suite(s) hermetically against the chosen provider without running model calls during `task check` or CI.

### Requirement: Skill-owned offline reference updates

`task update` SHALL discover `skills/*/scripts/update.sh` and execute each updater from its skill directory. Each skill updater SHALL fetch its upstream documentation snapshots atomically, rewrite root-relative documentation links to canonical upstream HTTPS URLs so local relative-link validation passes, and preserve previous snapshots if a download fails.

#### Scenario: Refresh the mise offline reference

- **WHEN** the maintainer runs `task update`
- **THEN** `skills/mise-usage/scripts/update.sh` fetches the configured upstream `jdx/mise/main/docs/*.md` topic pages into `skills/mise-usage/references/` atomically, rewrites VitePress root-relative links (`](/...)`) to `](https://mise.jdx.dev/...)`, and preserves previous snapshots if any download fails.
