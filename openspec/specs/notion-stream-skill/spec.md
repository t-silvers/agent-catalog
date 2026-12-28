# notion-stream-skill Specification

## Purpose

Define the public-safe, harness-neutral skill (`notion-stream`) for read-only Notion `Stream` inspection, append-only `Raw Inbox -> Stream` logging, and Notion Plus interactive comment sweeping via the `notion-manager` CLI.

## Requirements

### Requirement: Harness-neutral frontmatter and standalone catalog registration

`.apm/skills/notion-stream/SKILL.md` SHALL provide harness-neutral frontmatter (`name: notion-stream`, front-loaded `Use when ...` and `Do not use for ...` boundaries excluding durable Notion authoring, digests, trackers, specs, research, meeting prep, and editing vendor plugin files, plus `compatibility:` naming `notion-manager`) and SHALL ship as a standalone skill in `apm.yml` and `README.md` with zero personal paths, Notion IDs, tokens, hooks, or MCP servers.

#### Scenario: Validate bundle hygiene and standalone registration

- **WHEN** `task check` validates `.apm/skills/notion-stream/SKILL.md`
- **THEN** frontmatter triggers and boundaries are harness-neutral, the bundle contains only `SKILL.md` with zero leaked IDs, tokens, or host paths, and `notion-stream` is registered as a standalone skill in `apm.yml` and `README.md`.

### Requirement: Safe CLI invocation, secret boundary, and exit-code handling

`.apm/skills/notion-stream/SKILL.md` SHALL ensure `notion-manager --json` is reachable in non-login shells, forbid exporting `NOTION_MANAGER_TOKEN` or mutating `~/.config/notion-manager/config.toml` without explicit user consent, and instruct agents to stop cleanly on exit `2` (config/validation/token/not-found) and exit `3` (API, external command, or secret-leak rejection).

#### Scenario: Invoke notion-manager safely and handle errors cleanly

- **WHEN** an agent runs `notion-manager --json` from a non-login shell or encounters exit `2` or `3`
- **THEN** it ensures local CLI shims are on `PATH` without exporting `NOTION_MANAGER_TOKEN` or hardcoding Notion IDs, and stops concisely on exit `2`/`3` without retrying blindly or editing user config unasked.

### Requirement: Read-only Stream inspection and append-only jot workflow

`.apm/skills/notion-stream/SKILL.md` SHALL keep `Stream` inspection read-only (`stream list` and `stream show`), route sprint handbacks through `comment`, define signal discipline for logging completed high-signal work vs. skipping routine noise, require piping multiline `jot` payloads via `stdin` with external links and zero secrets or local paths, and forbid direct Notion MCP writes to `Raw Inbox` or emoji icons.

#### Scenario: Inspect Stream cards read-only and log shipped work via stdin

- **WHEN** an agent checks open repo tickets or logs completed high-signal work
- **THEN** it reads cards via `stream list`/`stream show` without mutating them, pipes multiline receipts via `stdin` to `notion-manager --json jot` (never `notion-create-pages` MCP or emoji icons), and defers durable Notion docs and trackers to vendor `notion-*` skills or Notion MCP.

### Requirement: Notion Plus interactive comment inbox workflow

`.apm/skills/notion-stream/SKILL.md` SHALL document sweeping comments via `notion-manager --json inbox`, avoid Notion Business-only comment tools (`notion-set-discussion-resolved`, `notion-set-comment-reaction`), acknowledge handled directives via repeatable `inbox --ack`, and reply to open discussions via `comment --discussion`.

#### Scenario: Handle completed directives and open questions on Notion Plus

- **WHEN** an agent handles comments returned by `notion-manager --json inbox`
- **THEN** it never invokes Notion Business-only resolution or reaction tools, acknowledges completed directives via `inbox --ack <commentId>`, and replies in-thread via `comment --discussion` for open questions.
