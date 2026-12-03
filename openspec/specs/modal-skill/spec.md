# modal-skill Specification

## Purpose

Defines the ingestion, offline reference refresh, and validation contract for packaging Modal's official CLI skill (`modal skills install`) inside the `agent-skills` catalog.

## Requirements

### Requirement: Clean Modal runtime skill bundle

The catalog SHALL ship a `.apm/skills/modal/` runtime bundle containing `SKILL.md`, the repo-owned `references/auth-and-apm.md` addendum (covering `fnox` keychain-backed auth and APM lifecycle guardrails), and `scripts/update.sh`, with zero evaluation datasets, test fixtures, or vendored web-scraped doc dumps inside `.apm/skills/modal/`.

#### Scenario: Runtime bundle contains only deployable skill files

- **WHEN** `task check` runs `apm install --frozen` and `apm audit --ci` across `.apm/skills/modal/`
- **THEN** deployment and integrity checks pass cleanly with zero stray test files.

### Requirement: Atomic upstream refresh via `modal skills install`

`.apm/skills/modal/scripts/update.sh` SHALL stage `modal skills install --yes --no-docs` in an isolated temp directory, rewrite the upstream `modal skills update` line so `SKILL.md` never contradicts APM policy (exiting non-zero if an affirmative instruction remains), append the `references/auth-and-apm.md` pointer, and replace `SKILL.md` atomically while preserving `references/auth-and-apm.md`.

#### Scenario: Refreshing Modal skill snapshots via update script

- **WHEN** the maintainer runs `(cd .apm/skills/modal && ./scripts/update.sh)` with network access enabled
- **THEN** `.apm/skills/modal/scripts/update.sh` stages `modal skills install --yes --no-docs` in a temporary directory, rewrites the upstream `modal skills update` instruction for APM repositories, appends the `references/auth-and-apm.md` pointer, writes the updated `SKILL.md` into `.apm/skills/modal/` without touching `references/auth-and-apm.md`, and leaves zero temporary files behind.

#### Scenario: Preserving prior snapshots when upstream refresh fails

- **WHEN** `modal skills install` fails due to network outage or CLI error during `.apm/skills/modal/scripts/update.sh`
- **THEN** the updater exits non-zero without deleting or corrupting existing `.apm/skills/modal/SKILL.md` or `.apm/skills/modal/references/auth-and-apm.md`.
