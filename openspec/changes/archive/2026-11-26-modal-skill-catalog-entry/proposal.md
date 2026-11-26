# Proposal: `modal-skill-catalog-entry`

## Why

Downstream repositories (`agent-lab` and `agent-bench`) are adopting Modal for scalable cloud sandbox execution (`dev` and `validation` benchmark suites). Modal's CLI (`modal >= 1.6.4`) ships an official agent skill via `modal skills install` (including generated SDK API references, guides, and examples), but running `modal skills install` ad hoc in each downstream repo bypasses APM lockfile reproducibility, `skill-scanner` security auditing, and clean separation of runtime skill bundles from behavioral evaluations. Packaging Modal's official skill into `agent-skills` provides a single reviewed, lockfile-pinnable APM catalog entry with repeatable offline reference refreshes via `task update`.

## What Changes

- **Add `skills/modal/` runtime bundle:** Ingest the official Modal CLI skill (`SKILL.md`) via a skill-owned `skills/modal/scripts/update.sh` script that invokes `modal skills install --yes --no-docs` into an isolated temporary staging directory, appends a deterministic link to the repo-owned `references/auth-and-apm.md` addendum, and atomically replaces `skills/modal/SKILL.md` while preserving prior snapshots and `references/auth-and-apm.md` on failure. Online documentation stays routed through upstream `SKILL.md`'s `https://modal.com/llms.txt` and `modal [command] --help` instructions without vendoring 2.2 MB of web-scraped docs.
- **Keep runtime bundle compliant with `skill-authoring` gates:** Ensure `skills/modal/` contains only runtime bundle files (`SKILL.md`, `references/auth-and-apm.md`, `scripts/update.sh`), passes `skills-ref validate`, relative Markdown link checks, Biome formatting, and `skill-scanner` with zero `high`-severity findings (no core security rule suppressions).
- **Add behavioral & trigger evaluations (`evals/modal/`):** Add `evals/modal/evals.json` covering Modal CLI/SDK workflows (`modal token`, sandboxes, `MODAL_TOKEN_ID`/`MODAL_TOKEN_SECRET` via `fnox` vs plaintext `~/.modal.toml`, container images/volumes) and add positive/negative routing cases to `evals/triggers.promptfoo.yaml` (confirming Modal questions trigger `modal` while local Docker/Colima-only prompts do not).
- **Register in APM catalog (`apm.yml` & `marketplace.json`):** Add `modal` under `marketplace.packages` (and `devDependencies.apm`) in `apm.yml`, regenerate `marketplace.json` via `task catalog:build`, and enroll locally via `task dev:install NAME=modal` so downstream repos (`agent-lab`, `agent-bench`) can consume `{ name: modal, marketplace: agent-skills }` portably with `apm install --frozen`.

## Capabilities

### New Capabilities

- `modal-skill`: Contract for ingesting, refreshing, validating, security-scanning, and evaluating the Modal CLI agent skill (`skills/modal/` + `evals/modal/`) via `modal skills install` and `task update`.

### Modified Capabilities

- `skill-consumption`: Register `modal` in the published `agent-skills` APM marketplace catalog so downstream projects (`agent-lab`, `agent-bench`) can install and lock it via `apm install --frozen`.

## Impact

- **Files added/updated in `agent-skills`:** `skills/modal/{SKILL.md,references/auth-and-apm.md,scripts/update.sh}`, `evals/modal/evals.json`, `evals/triggers.promptfoo.yaml`, `apm.yml`, `marketplace.json`, and `apm.lock.yaml` (invoking `uvx --from modal modal` on demand inside `update.sh` without adding `modal` to `mise.toml`).
- **Downstream consumers:** Unblocks `agent-bench` (`live-agent-ops-adapter-and-modal`) and `agent-lab` (`live-modal-fnox-and-experiment-readiness`) to add `{ name: modal, marketplace: agent-skills }` to their `apm.yml`.
- **Out of scope:** Authoring custom Modal application code or storing Modal API credentials in `agent-skills`.
