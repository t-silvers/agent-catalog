# notion-stream-skill Specification

## Purpose

Define the public-safe, harness-neutral global control-plane Agent Skill (`notion-stream`) for append-only `Raw Inbox -> Stream` logging and multi-harness interactive Notion comment sweeping via the `notion-manager` CLI (`v0.2.0+`).

## Requirements

### Requirement: Harness-neutral frontmatter and catalog parity

`.apm/skills/notion-stream/SKILL.md` SHALL use `skill-authoring`-compliant, target-agnostic frontmatter (`name: notion-stream`, front-loaded `Use when ...` and `Do not use for ...` triggers free of harness-specific config paths, `compatibility:` naming `notion-manager` `v0.2.0+`, `fnox`, and `config.toml`, and `metadata.version: "0.2.0"`), and SHALL be registered as a standalone skill in `apm.yml` and `README.md` with zero personal paths, Notion IDs, tokens, hooks, or MCP servers.

#### Scenario: Validate graduated skill bundle hygiene and catalog registration

- **WHEN** `.apm/skills/notion-stream/SKILL.md` is authored and registered in `agent-catalog`
- **THEN** frontmatter `description:` leads with `Use when ...`, ends with a target-agnostic `Do not use for ...` boundary explicitly excluding durable knowledge capture (wikis, how-to guides, FAQs, decision records, retrospectives), weekly status digests, database/tracker design, project/spec tracking, workspace research, meeting prep, and editing installed vendor Notion plugin files (without mentioning `~/.gemini/config/plugins/notion/`), `compatibility:` specifies `notion-manager` `v0.2.0+`, the bundle contains only `SKILL.md` (no nested `apm.yml`, hooks, MCPs, secrets, Notion IDs, or host paths), and `notion-stream` is listed as a standalone package in `apm.yml` and `README.md` without joining any `plugins/` bundle.

### Requirement: Safe CLI invocation, secret boundary, and exit-code handling

`.apm/skills/notion-stream/SKILL.md` SHALL require prepending non-login `PATH` entries (`$HOME/.local/bin:/opt/homebrew/bin:$HOME/.local/share/mise/shims`) before invoking `notion-manager --json`, forbid exporting `NOTION_MANAGER_TOKEN` or mutating `~/.config/notion-manager/config.toml` without explicit user consent, and specify stopping cleanly on exit `2` (config/validation/token/not-found) and exit `3` (Notion API, external command, or secret-leak rejection).

#### Scenario: Invoke `notion-manager` safely in a non-login shell

- **WHEN** an agent invokes `notion-manager --json` from any repository or non-login shell
- **THEN** it prepends `$HOME/.local/bin:/opt/homebrew/bin:$HOME/.local/share/mise/shims` to `PATH`, relies on `notion-manager`'s lazy `fnox --non-interactive get` token resolution without exporting `NOTION_MANAGER_TOKEN`, and never hardcodes Notion IDs or tokens.

#### Scenario: Handle missing shims and exit `2` or `3` failures

- **WHEN** `~/.local/bin/notion-manager` is missing or `notion-manager` exits `2` or `3`
- **THEN** the agent tells the user to run `task install:bin` in `notion-manager` (if missing) or reports the exit `2`/`3` failure concisely and stops without retrying blindly or editing `~/.config/notion-manager/config.toml` without explicit user consent.

### Requirement: Append-only Raw Inbox jot workflow and signal discipline

`.apm/skills/notion-stream/SKILL.md` SHALL define signal discipline (auto-logging completed high-signal work, explicit mid-chat jots, skipping routine Q&A/WIP/trivial edits), require piping multiline `jot` payloads via `stdin` with the repo/project name in the headline and external markdown links in the body, and forbid direct Notion MCP writes to `Raw Inbox`, mutating `Raw Inbox` rows, emoji icons, or pasting secrets or local home paths.

#### Scenario: Auto-log completed high-signal work via stdin

- **WHEN** an agent finishes high-signal work (such as archiving an OpenSpec change, merging a PR, shipping a feature/fix commit, or completing a folio errand) or receives an explicit user request to jot a note
- **THEN** it pipes multiline text via `stdin` into `notion-manager --json jot` (first non-empty line as `Raw` title including the repo/project name; remaining lines with clickable external markdown links and 2-space nested bullets as frozen body) without pasting secrets or local home directory paths.

#### Scenario: Preserve Raw Inbox immutability and vendor Notion boundaries

- **WHEN** an agent considers creating or updating `Raw Inbox` entries via Notion MCP (`notion-create-pages`), using emoji icons, or drafting durable Notion wikis, how-to guides, decision records, digests, trackers, workspace research, or meeting prep
- **THEN** it routes all `Raw Inbox` appends strictly through `notion-manager --json jot` (never `notion-create-pages` MCP), treats `Raw Inbox` as append-only without emoji icons, and defers durable Notion authoring, digests, trackers, research, and meeting prep to vendor `notion-*` skills or Notion MCP.

### Requirement: Multi-harness interactive comment inbox workflow

`.apm/skills/notion-stream/SKILL.md` SHALL document sweeping comments via `notion-manager --json inbox` (`!agy-i` default trigger configurable in `config.toml` `[triggers]`), replying to open questions via `comment --discussion`, resolving completed directive comments via Notion MCP or noting UI click-resolution when MCP is unavailable, and acknowledging IDs via repeatable `inbox --ack`.

#### Scenario: Handle a completed directive comment with or without Notion MCP

- **WHEN** an agent completes a directive comment swept by `notion-manager --json inbox`
- **THEN** it resolves the thread silently via `notion-set-discussion-resolved` when Notion MCP is available (never posting a noisy `[agy] Done` reply), or skips the reply and tells the user the thread remains open to click-resolve in Notion UI when running in a headless/no-MCP harness, and in both cases acknowledges the comment locally via repeatable `notion-manager --json inbox --ack <commentId>`.

#### Scenario: Reply in-thread to an open question

- **WHEN** a swept Notion comment is a question or ongoing discussion rather than a completed directive
- **THEN** the agent replies in-thread via `notion-manager --json comment <pageId> "[agy] <response>" --discussion <discussionId>` (or Notion MCP) and leaves the discussion open until settled.
