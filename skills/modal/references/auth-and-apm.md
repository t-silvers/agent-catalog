# Modal Auth & APM Catalog Addendum

Repo-owned guardrails that complement the upstream Modal CLI `SKILL.md` distributed by `agent-skills`.

## Authentication (`fnox` + Keychain over `~/.modal.toml`)

Modal reads `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` directly from the process environment, overriding `~/.modal.toml`.

- **Default to env-injected secrets:** Prefer storing `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` in the OS keychain via `fnox` and exposing them through `mise` (`[secrets.fnox]` / `mise exec --`) or CI secret injection rather than writing plaintext tokens into `~/.modal.toml`.
- **Configuring `mise` + `fnox`:** Follow the `mise-usage` skill when available; otherwise configure `fnox` with the keychain provider so secret values never land in `mise.toml`, `.env`, or tracked files.
- **Avoid unrequested `~/.modal.toml` writes:** Do not run `modal token new` or `modal token set` unless the user explicitly chooses a `~/.modal.toml` profile, and confirm before modifying any file under `~/` or `~/.config/`.

## APM Lifecycle & Authoring Guardrails

This skill is packaged and pinned through the `agent-skills` APM marketplace (`{ name: modal, marketplace: agent-skills }`).

- **Override upstream `modal skills update`:** Upstream Modal's raw `SKILL.md` advises running `modal skills update` when `metadata.version` differs from `modal --version`; `skills/modal/scripts/update.sh` rewrites that line for APM repositories. Do **not** run `modal skills update` or `modal skills install` inside an APM-managed consumer repository—mutating `.agents/skills/modal/` directly creates lockfile drift and breaks `apm audit --ci`.
- **How to refresh or edit this skill:** Perform updates only in the `agent-skills` repository:
  1. Run `task update` (executes `skills/modal/scripts/update.sh`, staging `uvx --from modal modal skills install --yes --no-docs` in a temporary directory and re-attaching the addendum pointer without touching this file).
  2. Keep any local policy edits in this file (`references/auth-and-apm.md`) rather than hand-editing upstream sections of `SKILL.md` that `task update` overwrites.
  3. Validate with `task skill:check NAME=modal` and `task check`, then publish and refresh consumer repos with `apm update` / `apm install`.
- **Docs without vendoring:** This bundle intentionally uses `--no-docs` so downstream repos stay lean and pass `skill-scanner` with zero suppressions. Use `https://modal.com/llms.txt` (fetching individual pages with `.md`), `modal [command] --help`, and `modal changelog` for up-to-date SDK and guide references.
