## ADDED Requirements

### Requirement: Graduate repo-local skills into the catalog via task skill:promote

`Taskfile.yml` SHALL expose pure Go Task target `skill:promote` accepting `SRC=<path>` (and optional kebab-case `NAME`) that validates `<SRC>` with `skills-ref validate`, copies only clean runtime files (`SKILL.md` and optional `references/`, `scripts/`, `assets/`) into `skills/<name>/` without overwriting an existing skill, scaffolds `evals/<name>/evals.json` via `new:eval`, runs `skill:check` and `scan`, and prints follow-up catalog steps.

#### Scenario: Promote a valid repo-local skill into agent-skills

- **WHEN** the maintainer runs `task skill:promote SRC=/path/to/local-skill` against a directory containing a valid `SKILL.md`
- **THEN** Task validates the source bundle, copies only clean runtime files into `skills/<name>/`, creates starter `evals/<name>/evals.json`, passes `task skill:check NAME=<name>` and `task scan`, and prints the `apm.yml` + `task catalog:build` next steps

#### Scenario: Refuse to overwrite an existing catalog skill or promote missing SKILL.md

- **WHEN** `task skill:promote` is called with a `SRC` lacking `SKILL.md` or a `NAME` that already exists under `skills/<name>/SKILL.md`
- **THEN** Task fails in preconditions before modifying `skills/` or `evals/`
