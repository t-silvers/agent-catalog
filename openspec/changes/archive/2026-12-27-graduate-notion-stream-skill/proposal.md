# Proposal

## Why

The `notion-stream` skill—incubated in `t-silvers/notion-manager@f9fed8d` against the stabilized `notion-manager` (`v0.2.0`) CLI—is used across every repository to silently log completed high-signal work to the user's `Raw Inbox -> Stream` pipeline and sweep interactive Notion comments. Keeping it as a single-harness dev symlink (`~/.gemini/config/skills/notion-stream`) prevents declarative multi-harness deployment to both Antigravity and Codex via `~/.apm/apm.yml`, so graduating it into `t-silvers/agent-catalog` now aligns it with the catalog's single-funnel global control-plane posture alongside `agent-catalog-manager` and `tool-radar`.

## What Changes

- **Author and catalog `.apm/skills/notion-stream/SKILL.md` (`v0.2.0`)**: Graduate the incubated skill from `t-silvers/notion-manager@f9fed8d` as a standalone, harness-neutral, public-safe global control-plane skill (reused across 2+ repositories), incorporating:
  - Verified `notion-manager` (`v0.2.0+`) CLI contract (`--json jot`, `inbox`, `inbox --ack`, `comment`), non-login `PATH` prefix, lazy `fnox` secret resolution boundary, and exit-code handling (`0`, `2`, `3`).
  - Multi-harness refinements: headless/no-MCP fallback for resolving directive comments (acknowledge locally, skip noisy `[agy] Done` replies, notify the user to resolve in Notion UI) and explicit documentation that `!agy-i` is the default configurable trigger (`config.toml` `[triggers]`) and `--ack` is repeatable.
  - `skill-authoring` hygiene and overlap-prevention refinements: scrub the Antigravity-specific `~/.gemini/config/plugins/notion/` path from frontmatter `description:` (replacing with target-agnostic wording), widen `Do not use for ...` to explicitly exclude overlapping vendor Notion skills (durable knowledge capture/wikis/FAQs/decision records/retrospectives, weekly digests, database/tracker design, project/spec tracking, workspace research, and meeting prep), forbid direct Notion MCP (`notion-create-pages`) writes to `Raw Inbox`, declare `v0.2.0+` in `compatibility:`, and add an explicit read-only guard requiring user consent before mutating `~/.config/notion-manager/config.toml`.
- **Register in catalog manifests and docs**: Add `notion-stream` under `marketplace.packages` in `apm.yml` (standalone—no `plugins/` bundle membership) and add its row to the authored skills table in `README.md`.
- **Update global control-plane references**: Add `notion-stream` alongside `agent-catalog-manager` and `tool-radar` in `.apm/skills/agent-catalog-manager/SKILL.md` (`0.4.8` → `0.4.9`) and `docs/workflow-reference.md`.
- **Republish and validate catalog artifacts**: Regenerate `marketplace.json`, deploy to `.agents/skills/`, refresh `apm.lock.yaml`, and verify all offline and APM checks.
- **Keep out-of-repo steps gated as explicit follow-ups**: User-confirmed global deployment (`~/.apm/apm.yml`, removing the legacy dev symlink, running `task apm:install:global`) and downstream cleanup in `t-silvers/notion-manager` remain outside the repo-local implementation tasks.

## Capabilities

### New Capabilities

- `notion-stream-skill`: Defines the public-safe, harness-neutral global control-plane Agent Skill (`.apm/skills/notion-stream/SKILL.md`) for append-only `Raw Inbox -> Stream` logging and interactive comment sweeping via the `notion-manager` CLI (`v0.2.0+`).

### Modified Capabilities

- `agent-catalog-manager-skill`: Updates global control-plane skill guidance in `.apm/skills/agent-catalog-manager/SKILL.md` to include `notion-stream` alongside `agent-catalog-manager` and `tool-radar` for `~/.apm/apm.yml`.

## Impact

- **New skill source**: `.apm/skills/notion-stream/SKILL.md` (pure CLI skill, no `references/`, `scripts/`, `assets/`, hooks, MCP servers, tokens, Notion IDs, or host paths).
- **Updated catalog files**: `apm.yml`, `README.md`, `.apm/skills/agent-catalog-manager/SKILL.md`, `docs/workflow-reference.md`.
- **Generated catalog artifacts (during apply)**: `marketplace.json` (`task pack`), `.agents/skills/notion-stream/SKILL.md`, `.agents/skills/agent-catalog-manager/SKILL.md`, and `apm.lock.yaml` (`apm install`).
- **Specs**: New `openspec/specs/notion-stream-skill/spec.md` and updated `openspec/specs/agent-catalog-manager-skill/spec.md` upon archive.
- **No changes** to `plugins/` bundles or installed vendor Notion plugins.
