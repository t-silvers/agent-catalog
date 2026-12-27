# Design

## Context

See `proposal.md` for motivation and source skill provenance (`t-silvers/notion-manager@f9fed8d`, CLI `v0.2.0`). `agent-catalog` publishes authored skills under `.apm/skills/<name>/SKILL.md` and enforces 3-way parity across `.apm/skills/`, `apm.yml` (`marketplace.packages`), and `README.md` via `./.github/scripts/lint-skills.py`, plus `marketplace.json` / `.agents/skills/` / `apm.lock.yaml` reconciliation via `task pack && apm install`.

Standalone global control-plane skills (`agent-catalog-manager`, `tool-radar`) live in `.apm/skills/` without joining any `plugins/` bundle and are enumerated in `.apm/skills/agent-catalog-manager/SKILL.md` and `docs/workflow-reference.md`.

## Goals / Non-Goals

**Goals:**
- Graduate `notion-stream` (`v0.2.0`) into `.apm/skills/notion-stream/SKILL.md` as a compact, harness-neutral, public-safe pure-CLI global control-plane skill.
- Apply targeted `skill-authoring` refinements to the hand-off payload without losing any verified `notion-manager` (`v0.2.0`) contract detail.
- Register `notion-stream` across `apm.yml`, `README.md`, `.apm/skills/agent-catalog-manager/SKILL.md`, and `docs/workflow-reference.md`, and republish `marketplace.json` / `apm.lock.yaml`.
- Keep user-global `~/.apm/` edits and downstream `t-silvers/notion-manager` cleanup cleanly separated as explicit post-publish follow-ups.

**Non-Goals:**
- Adding `notion-stream` to any `plugins/` bundle or adding a Notion MCP server to `agent-catalog`.
- Editing `~/.apm/apm.yml`, removing `~/.gemini/config/skills/notion-stream`, or modifying `t-silvers/notion-manager` during repo-local apply (those require separate user confirmation and/or a separate repo).
- Bundling `references/`, `scripts/`, or `assets/` inside `.apm/skills/notion-stream/` (the entire CLI contract is compact and fits cleanly in a single ~85-line `SKILL.md`).

## Decisions

### 1. Targeted `skill-authoring` refinements over the incubated hand-off draft

Start from the hand-off's `v0.2.0` payload (which already includes the headless/no-MCP directive fallback and configurable `!agy-i` trigger / repeatable `--ack` notes) and apply five catalog-compliance and anti-overlap refinements:
1. **Scrub harness-specific path and tighten overlap exclusions in `description:`**: Replace `or for editing ~/.gemini/config/plugins/notion/.` with target-agnostic wording (`or for editing installed vendor Notion plugin files.`) and explicitly exclude overlapping vendor Notion skill surfaces—durable knowledge capture (wikis, how-to guides, FAQs, decision records, retrospectives), weekly status digests, database/tracker design, project/spec tracking, workspace research, and meeting prep—so `notion-stream` stays cleanly isolated in any harness where vendor Notion skills are installed.
2. **Enforce the reverse MCP write boundary in `Boundaries`**: Explicitly forbid creating `Raw Inbox` rows via Notion MCP (`notion-create-pages`) directly so agents never bypass `notion-manager`'s frozen schema, built-in icons, and secret-leak guards.
3. **Pin minimum CLI version in `compatibility:`**: State `notion-manager (v0.2.0+)` (matching `tool-radar`'s `radar CLI (v0.7.0+)` convention).
4. **Document exit code `3` alongside exit code `2`**: State both `exit 2` (config/validation/missing token/not found — report in one line and stop) and `exit 3` (Notion API, external command, or secret-leak rejection — report concisely and stop without retrying blindly).
5. **Explicit global-config consent guard**: Add that agents must never edit `~/.config/notion-manager/config.toml` without explicit user consent (`skill-authoring` rule #6).

**Alternatives considered:**
- *Keeping `~/.gemini/config/plugins/notion/` verbatim in `description:`*: Rejected because `agent-catalog` mandates harness-neutral published skills and Codex does not use `~/.gemini/`.
- *Creating a `references/` file for CLI command examples*: Rejected because the 4-command CLI surface is compact (~85 lines total) and splitting it would add unnecessary indirection.

### 2. Standalone global control-plane placement (no `plugins/` bundle)

Register `notion-stream` alphabetically under `marketplace.packages` in `apm.yml` (`source: ./.apm/skills/notion-stream`) and in `README.md`'s authored skills table, and add it to the global control-plane list in `.apm/skills/agent-catalog-manager/SKILL.md` (bumping `0.4.8` → `0.4.9`) and `docs/workflow-reference.md`. Do not add it to `dev-baseline` or any domain bundle so project `apm.yml` files stay stack-scoped while user scope (`~/.apm/apm.yml`) deploys it globally across all repos.

### 3. Strict separation of repo-local apply vs. global/downstream follow-ups

Tracked checkboxes in `tasks.md` cover only `agent-catalog` repo edits, catalog repacking, and verification checks (`task pack`, `apm install`, `task format`, `task check`, `task apm:check`, `task pack:check`). Removing the dev symlink (`~/.gemini/config/skills/notion-stream`), updating `~/.apm/apm.yml` + running `task apm:install:global` (with explicit user consent), and cleaning up `t-silvers/notion-manager` are recorded under `## Workflow follow-up`.

## Risks / Trade-offs

- **Harness-specific trigger strings (`!agy-i`, `[agy]`)** → Keep them documented as `notion-manager`'s configurable protocol defaults (`config.toml` `[triggers]`) rather than harness commands, and explicitly document the no-MCP fallback so Codex and CLI-only harnesses work smoothly.
- **Public-repo safety / leakage** → Keep all examples synthetic (`<owner>/<repo>`, `<change>`, `<pageId>`), verify zero Notion IDs, tokens, or host paths, and validate via `./.github/scripts/lint-skills.py` and `task check`.
- **Parity drift across `apm.yml`, `README.md`, `marketplace.json`, and `.agents/skills/`** → Mitigated by updating `apm.yml` and `README.md` in the same task group and running `task pack && apm install && task check && task apm:check && task pack:check`.
