# modal-skill Specification

## Purpose

Defines the ingestion, offline reference refresh, validation, security-scanning, and behavioral evaluation contract for packaging Modal's official CLI skill (`modal skills install`) inside the `agent-skills` catalog.

## Requirements

### Requirement: Clean Modal runtime skill bundle

The catalog SHALL ship a `skills/modal/` runtime bundle containing `SKILL.md`, the repo-owned `references/auth-and-apm.md` addendum (covering `fnox` keychain-backed auth and APM lifecycle guardrails), and `scripts/update.sh`, with zero evaluation datasets, test fixtures, or vendored web-scraped doc dumps inside `skills/modal/`.

#### Scenario: Runtime bundle contains only deployable skill files

- **WHEN** `task skill:check NAME=modal` validates `skills/modal/`
- **THEN** `skills-ref validate`, relative Markdown link checks, and `evals/modal/evals.json` checks all pass with zero broken local links or stray test files

#### Scenario: Skill security scan passes cleanly

- **WHEN** `task check` runs `skill-scanner` across `skills/modal/`
- **THEN** the scan completes with zero `high`-severity findings and zero core security rule suppressions

### Requirement: Atomic upstream refresh via `modal skills install`

`skills/modal/scripts/update.sh` SHALL stage `modal skills install --yes --no-docs` in an isolated temp directory, rewrite the upstream `modal skills update` line so `SKILL.md` never contradicts APM policy (exiting non-zero if an affirmative instruction remains), append the `references/auth-and-apm.md` pointer, and replace `SKILL.md` atomically while preserving `references/auth-and-apm.md`.

#### Scenario: Refreshing Modal skill snapshots via `task update`

- **WHEN** the maintainer runs `task update` with network access enabled
- **THEN** `skills/modal/scripts/update.sh` stages `modal skills install --yes --no-docs` in a temporary directory, rewrites the upstream `modal skills update` instruction for APM repositories, appends the `references/auth-and-apm.md` pointer, writes the updated `SKILL.md` into `skills/modal/` without touching `references/auth-and-apm.md`, and leaves zero temporary files behind

#### Scenario: Preserving prior snapshots when upstream refresh fails

- **WHEN** `modal skills install` fails due to network outage or CLI error during `skills/modal/scripts/update.sh`
- **THEN** the updater exits non-zero without deleting or corrupting existing `skills/modal/SKILL.md` or `skills/modal/references/auth-and-apm.md`

### Requirement: Behavioral and trigger evaluation coverage for Modal

`evals/modal/evals.json` and `evals/modal/promptfooconfig.yaml` SHALL define offline-validatable behavioral A/B cases covering Modal SDK/CLI workflows, `fnox`-backed `MODAL_TOKEN_ID`/`MODAL_TOKEN_SECRET` authentication (avoiding plaintext `~/.modal.toml`), APM-managed update guardrails, and sandbox execution, and `evals/triggers.promptfoo.yaml` SHALL cover positive Modal and negative local-Docker trigger routing.

#### Scenario: Offline validation of Modal eval dataset, Promptfoo suite, and triggers

- **WHEN** the maintainer runs `task skill:check NAME=modal` and `task eval:validate`
- **THEN** `evals/modal/evals.json`, `evals/modal/promptfooconfig.yaml`, and `evals/triggers.promptfoo.yaml` validate cleanly with zero model calls

#### Scenario: Modal queries trigger `modal` without hijacking local Docker prompts

- **WHEN** trigger evaluation scores a Modal sandbox/token prompt alongside a local-only Colima/Docker prompt
- **THEN** the Modal prompt routes to `modal` while the local Docker prompt does not trigger `modal`
