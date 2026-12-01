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

The library SHALL provide Promptfoo via `mise.toml`, `task eval`, `task eval:run NAME=<name>`, `task eval:triggers`, `task eval:validate`, `task eval:view` (`interactive: true`), optional `agent-models/v1` resolution via `evals/resolve-models.py`, and hermetic CLI execution via `evals/cli-provider.sh` (`<cli>[:<model>][@<effort>]`). Setup, pre-commit hooks, `task check`, and CI SHALL make zero model calls and require zero external model config.

#### Scenario: Run an explicit A/B or trigger evaluation

- **WHEN** the maintainer runs `task eval`, `task eval:run NAME=<name>`, or `task eval:triggers` using an optional `agent-models/v1` profile (`PROFILE`) or explicit `PROVIDER` / `GRADER` overrides
- **THEN** Promptfoo executes only the selected suite(s) hermetically against the resolved provider(s) with effort flags and subscription API-key scrubbing applied, without running model calls during `task check` or CI.

### Requirement: Skill-owned offline reference updates

`task update` SHALL discover `skills/*/scripts/update.sh` and execute each updater from its skill directory. Each skill updater SHALL fetch its upstream documentation snapshots atomically, rewrite root-relative documentation links to canonical upstream HTTPS URLs so local relative-link validation passes, and preserve previous snapshots if a download fails.

#### Scenario: Refresh the mise offline reference

- **WHEN** the maintainer runs `task update`
- **THEN** `skills/mise-usage/scripts/update.sh` fetches the configured upstream `jdx/mise/main/docs/*.md` topic pages into `skills/mise-usage/references/` atomically, rewrites VitePress root-relative links (`](/...)`) to `](https://mise.jdx.dev/...)`, and preserves previous snapshots if any download fails.

### Requirement: Sandboxed worktree A/B skill evaluation

The library SHALL provide a `nono` (`v0.82.0`) worktree A/B harness under `evals/worktree_ab/` with starter positive and negative-control fixtures for core authored skills. Generated profiles SHALL extend `default`, exclude `system_write_macos`, isolate per-session `TMPDIR`, mount hidden oracles as sibling `:ro` paths (denied during agent edits), scrub API keys via `environment.allow_vars`, and block network offline. `task check` SHALL run `task eval:worktree:check` offline.

#### Scenario: Offline fixture, oracle, and sandbox verification during `task check`

- **WHEN** the maintainer or CI runs `task eval:worktree:check` (or `task check`)
- **THEN** the harness makes zero live LLM calls, validates generated `nono` profiles, confirms sibling `:ro` oracle immutability and hidden-oracle agent denial, verifies every starter fixture (`taskfile-authoring`, `mise-usage`, `test-and-ci-scoping`, `agent-references`, plus negative controls) fails its oracle in the initial unfixed state and passes with its deterministic reference fix, and exits zero only when all fixtures and integrity checks pass.

### Requirement: Worktree A/B skill retirement rule

`task eval:worktree:run` SHALL score paired Condition A (bare baseline) versus Condition B (`.agents/skills/<name>` excluded from diff metrics) runs deterministically using hidden sibling `:ro` oracles (pass/fail, wall time, diff size), supporting `--dry-run`, `--oracle-only`, `--runner fake`, and on-demand coding CLIs (`nono run`). It SHALL flag `RETIRE_CANDIDATE` when bare baseline matches Condition B across all positive fixtures and fail (`REGRESSING`) on any regression.

#### Scenario: Paired A/B run triggers retirement signal or regression failure

- **WHEN** the maintainer runs `task eval:worktree:run` (using `--runner fake`, `--dry-run`, or an explicit on-demand coding CLI runner) and bare baseline already passes every positive fixture passed by Condition B (0% lift) with zero regressions
- **THEN** the report records per-arm oracle pass/fail, wall time, and diff size (excluding `.agents/`), marks the skill `RETIRE_CANDIDATE` (`retire_candidate: true`) so the skill can be retired/demoted or its fixtures hardened, and exits non-zero whenever Condition B regresses on any positive or negative-control fixture.

### Requirement: Graduate repo-local skills into the catalog via task skill:promote

`Taskfile.yml` SHALL expose `skill:promote` (`SRC=<path>`, optional kebab-case `NAME`) that rejects existing `skills/<name>`, canonicalizes `SRC` vs `<repo>/skills` to reject self-copy, rejects symlinks and forbidden non-runtime artifacts (top-level or nested), stages clean runtime files into `$TMPDIR/<name>` (with cleanup trap) to run `skills-ref validate` before copying into `skills/<name>/`, scaffolds `evals/<name>/evals.json`, and rolls back atomically if `skill:check` or `scan` fails.

#### Scenario: Promote a valid repo-local skill into agent-skills (including NAME override)

- **WHEN** the maintainer runs `task skill:promote SRC=/path/to/local-draft NAME=<name>` against a clean directory whose `SKILL.md` frontmatter `name` matches `<name>`
- **THEN** Task stages only clean runtime files into `$TMPDIR/.../<name>`, validates the staged directory with `skills-ref validate` before writing to `skills/<name>/`, copies the validated bundle into `skills/<name>/`, creates starter `evals/<name>/evals.json`, passes `task skill:check NAME=<name>` and `task scan`, cleans up the staging directory, and prints the `apm.yml` + `task catalog:build` next steps

#### Scenario: Refuse existing target, self-copy, or forbidden non-runtime artifacts

- **WHEN** `task skill:promote` is called with a `SRC` lacking `SKILL.md`, a `NAME` that already exists at `skills/<name>`, a `SRC` that resolves inside `<repo>/skills/`, or a `SRC` containing any forbidden non-runtime artifact (`apm.yml`, `.apm`, `evals`, `README.md`, `CHANGELOG.md`, `INSTALLATION_GUIDE.md`, `agents/openai.yaml`) at top level or nested inside `references/`/`scripts/`/`assets/`
- **THEN** Task fails loudly before modifying `skills/` or `evals/` and cleans up any temporary staging directory
