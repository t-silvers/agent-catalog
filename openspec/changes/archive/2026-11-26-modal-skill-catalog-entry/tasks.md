# Tasks: `modal-skill-catalog-entry`

## 1. Upstream Ingestion & Runtime Bundle (`skills/modal/`)

- [x] 1.1 Create executable `skills/modal/scripts/update.sh` (bash with `set -euo pipefail`, `mktemp -d` + `trap` cleanup) invoking `uvx --from modal modal skills install --yes --no-docs` in the staging directory, verifying `$tmpdir/.agents/skills/modal/SKILL.md` is non-empty, appending a deterministic `references/auth-and-apm.md` pointer section, and atomically installing `SKILL.md` into `skills/modal/` while preserving prior snapshots and `references/auth-and-apm.md` on failure; author `skills/modal/references/auth-and-apm.md` covering `fnox` keychain-backed auth and APM lifecycle guardrails.
- [x] 1.2 Run `skills/modal/scripts/update.sh` to populate `skills/modal/SKILL.md`; review the generated bundle for runtime cleanliness (zero eval/test/cache files) and confirm `task skill:check NAME=modal` and `skill-scanner` report zero broken links and zero `high`-severity findings.

## 2. Behavioral & Trigger Evaluations (`evals/modal/`)

- [x] 2.1 Author `evals/modal/evals.json` covering core Modal CLI/SDK workflows, sandboxes, and `fnox` keychain-backed `MODAL_TOKEN_ID`/`MODAL_TOKEN_SECRET` authentication (preferring env grants over plaintext `~/.modal.toml`).
- [x] 2.2 Add positive Modal routing cases and negative local-Docker/Colima routing cases to `evals/triggers.promptfoo.yaml`; verify `task skill:check NAME=modal` and `task eval:validate` pass offline with zero model calls.

## 3. Catalog Registration & Verification

- [x] 3.1 Register `modal` (`source: ./skills/modal`) under `marketplace.packages` and `devDependencies.apm` in `apm.yml`, run `task catalog:build` to regenerate `marketplace.json`, and enroll locally via `task dev:install NAME=modal`.
- [x] 3.2 Run `task format` and `task check` (Biome, catalog validation, all skill checks, `skill-scanner`, `openspec validate --all --strict`, `apm audit --ci`) and confirm everything passes cleanly with zero model calls or VMs.
