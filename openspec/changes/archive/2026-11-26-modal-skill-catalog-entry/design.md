# Design: `modal-skill-catalog-entry`

## Context

Downstream repositories (`agent-lab` and `agent-bench`) need Modal expertise for running cloud benchmark sandboxes (`dev` and `validation` suites). Modal `1.6.4` ships `modal skills install` (and `modal skills show` / `update`), which writes `SKILL.md` and `references/{api,guide,examples}/` directly into `.agents/skills/modal/`—bypassing `agent-skills`'s APM catalog, `apm.lock.yaml`, `skill-scanner`, and link/eval validation gates.

## Goals / Non-Goals

**Goals:**
- Package Modal's official CLI skill inside `skills/modal/` as a clean, reviewed runtime bundle distributed via `agent-skills`'s APM marketplace (`apm.yml` + generated `marketplace.json`).
- Provide a deterministic, atomic `skills/modal/scripts/update.sh` integrated with `task update` so upstream Modal skill snapshots can be refreshed safely without leaving partial state.
- Add concise behavioral evaluations in `evals/modal/evals.json` and trigger-routing coverage in `evals/triggers.promptfoo.yaml` that validate cleanly offline.

**Non-Goals:**
- Rewriting Modal's upstream skill prose from scratch (preserve upstream content, adding only minimal normalization needed for local link checks and `skill-scanner` compliance).
- Adding `modal` as an always-installed runtime dependency in `agent-skills/mise.toml` when `uvx --from modal modal` suffices on demand inside `update.sh`.
- Storing Modal credentials or running cloud sandboxes inside `agent-skills` tests.

## Decisions

### D1: Ingest via `skills/modal/scripts/update.sh` Wrapping `modal skills install --yes --no-docs`
Justified as a skill-owned updater matching `skills/mise-usage/scripts/update.sh` (existing `task update` discovery contract in `skill-authoring`):
1. Create a temporary directory (`mktemp -d`, cleaned up via `trap`).
2. Invoke `uvx --from modal modal skills install --yes --no-docs` with `cwd` set to the temporary directory (avoiding adding `modal` to `agent-skills/mise.toml` while reusing `uv`, which is already in `mise.toml`). Skipping vendored docs avoids 2.2 MB of web-scraped files, 16 broken local image references, and 14 `HIGH` `skill-scanner` findings (mostly regex false positives on `.exec(` and `curl | sh` examples) while keeping upstream `SKILL.md`'s built-in `https://modal.com/llms.txt` and `modal [command] --help` routing intact.
3. Verify `$tmpdir/.agents/skills/modal/SKILL.md` is non-empty and append a deterministic footer section linking `references/auth-and-apm.md`.
4. Atomically install staged `SKILL.md` into `skills/modal/SKILL.md` via `install -m 644` only after staging succeeds, preserving prior `SKILL.md` on failure and leaving hand-authored `references/auth-and-apm.md` untouched.

### D2: Repo-Owned Addendum (`references/auth-and-apm.md`) & Security Hygiene
- Keep upstream `SKILL.md` body verbatim (plus the deterministic bottom pointer appended by `update.sh`) so `task update` remains clean and idempotent.
- Maintain `skills/modal/references/auth-and-apm.md` (formatted by Biome) covering:
  - Preferring `fnox` + keychain-backed `MODAL_TOKEN_ID` / `MODAL_TOKEN_SECRET` (via `mise` `[secrets.fnox]`, handing off softly to `mise-usage` when available) over plaintext `~/.modal.toml`.
  - APM lifecycle guardrails: overriding upstream `SKILL.md`'s `modal skills update` step in APM-managed repositories (refresh via `task update` inside `agent-skills`, never by mutating deployed `.agents/skills/modal/`).
- Cover the same `fnox` auth and APM workflows in `evals/modal/evals.json`.

### D3: Catalog Registration & Verification Scope
- Register `modal` under `marketplace.packages` (`source: ./skills/modal`) and `devDependencies.apm` in `apm.yml`; regenerate `marketplace.json` via `task catalog:build` and enroll via `task dev:install NAME=modal`.
- Focused verification: `task skill:check NAME=modal`, `task eval:validate`, and once ready `task check` (Biome, catalog, all skills, `skill-scanner`, `openspec validate --all --strict`, `apm audit --ci`). Zero VM creation and zero live model calls during `task check`.

## Risks / Trade-offs

- **[Upstream `modal skills install` output layout changes]** Modal could change the default `.agents/skills/modal/` path in a future CLI release. → **Mitigation:** `update.sh` asserts `$tmpdir/.agents/skills/modal/SKILL.md` exists and exits non-zero before mutating `skills/modal/SKILL.md`, preserving existing snapshots.
- **[Online doc availability]** Using `--no-docs` omits the 2.2 MB vendored doc tree in favor of `https://modal.com/llms.txt` + `.md` fetches and `modal [command] --help`. → **Mitigation:** Modal's upstream `SKILL.md` explicitly requires internet access and documents `modal.com/llms.txt` and `--help` as primary references, while `references/auth-and-apm.md` keeps local `fnox` auth and APM guardrails offline-accessible.
