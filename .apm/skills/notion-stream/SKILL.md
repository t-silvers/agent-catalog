---
name: notion-stream
description: Use when inspecting open Notion Stream cards and Agent Briefs for the current repository (`notion-manager stream list/show`), autonomously logging completed high-signal work (archived OpenSpec changes, merged PRs, shipped features or bug fixes) to the Notion Raw Inbox -> Stream pipeline (`jot`), capturing explicit mid-chat Raw Inbox jots when asked, or sweeping interactive !agy-i Notion comments (`inbox`). Do not use for durable Notion knowledge capture (wikis, how-to guides, FAQs, decision records, retrospectives), weekly status digests, database or tracker design, creating or editing Notion project specs, general workspace research, meeting prep (use vendor notion-* skills instead), or editing installed vendor Notion plugin files.
compatibility: Requires notion-manager (v0.2.0+) on PATH (installed via task install:bin in notion-manager), fnox with NOTION_MANAGER_TOKEN, and ~/.config/notion-manager/config.toml with raw_inbox and stream bound.
metadata:
  author: t-silvers
  version: "0.3.0"
---

# Notion Capture & Stream (`notion-manager jot` / `stream` / `inbox`)

CLI interface to a **Notion Plus** `Raw Inbox -> Stream` workflow and interactive comment inbox. `Raw Inbox` is append-only; Pitchfork's background `poller` projects entries into `Stream` linked to `Projects` and `GitHub Repos`, and the Notion Executive Assistant (`EA`) maintains `## Agent Brief` on `Stream` cards.

## Invocation & Secret Boundary

Never export `NOTION_MANAGER_TOKEN` into ambient shell environments, hardcode Notion IDs, or edit `~/.config/notion-manager/config.toml` without explicit user consent. `notion-manager` reads `NOTION_MANAGER_TOKEN` if present and otherwise resolves it lazily via `fnox --non-interactive get`. Prepend non-login `PATH` entries so both `notion-manager` and `fnox` are reachable:

```sh
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$HOME/.local/share/mise/shims:$PATH"
notion-manager --json <subcommand> [args...]
```

- If `~/.local/bin/notion-manager` is missing, tell the user to run `task install:bin` in `notion-manager`.
- **Exit codes:** `0` success; `2` config, validation, missing token, or not found (report in one line and stop); `3` Notion API, external command, or secret-leak rejection (report concisely and stop without retrying blindly).

## Workflow Modes & Signal Discipline

1. **Read-only `Stream` ticket discovery** (when starting work in a repo or checking open Notion tickets/briefs):
   - Use `stream list` and `stream show` to read repo-scoped cards, `## Agent Brief` sections, and unresolved comments without mutating Notion.
   - Report shipped receipts via `jot` and send sprint handbacks or partial-wrap follow-ups for `EA` via `comment` (`@ea ...`) rather than rewriting `Stream` card bodies directly.
2. **Silent auto-log on completed high-signal work** (no prompt needed; fast append projected asynchronously by Pitchfork `poller`):
   - Archived OpenSpec change (`openspec-archive-change`)
   - Merged PR or shipped feature / bug fix commit pushed to a repo
   - Completed admin/life workflow tracked in Notion
   - **Skip:** routine Q&A, WIP commits, failed experiments, or trivial formatting edits.
3. **Explicit mid-chat capture** (ONLY when the user asks to jot, note, or save a quick idea/task to `Raw Inbox`):
   - Append the user's phrasing via `jot`; Pitchfork `poller` projects it into `Stream`.
4. **Interactive comment inbox** (when asked to check Notion comments or inbox; default trigger `!agy-i`, configurable via `config.toml` `[triggers]`):
   - Sweep, act interactively with the user, follow the Notion Plus comment hygiene below, and acknowledge handled comment IDs.

## Commands

### 1. Inspect open `Stream` cards (`stream list` / `stream show`)

Strictly read-only (zero Notion writes). `stream list` auto-detects the current Git repo (via `origin` remote or repo root) and returns actionable cards (`In Progress`, `Queued`, `Needs Prep`) matched via `Repos` or linked `Projects`:

```sh
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$HOME/.local/share/mise/shims:$PATH"
notion-manager --json stream list
notion-manager --json stream list --repo <name> --include-ideas
notion-manager --json stream list --all --status Done --limit 20
notion-manager --json stream show <page-id-or-url>
notion-manager --json stream show <page-id-or-url> --no-comments
```

- Useful flags on `stream list`: `--repo <name>`, `--project <name-or-id>`, `--all`, `--status <name>`, `--include-ideas`, `--all-statuses`, `--limit <n>`.
- Pass sprint handbacks or follow-up requests to `EA` via `comment`:

```sh
notion-manager --json comment <page-id-or-url> "@ea Shipped X; deferred Y to follow-up."
```

### 2. Append a frozen entry (`jot`)

Always pipe multiline text via `stdin` (first non-empty line becomes `Raw` title; remaining lines become the frozen page body). This avoids shell escaping and leading-hyphen flag parsing issues with markdown bullets (`- ...`):

```sh
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$HOME/.local/share/mise/shims:$PATH"
printf '%s\n\n%s\n%s\n' \
  'Shipped <change> in <repo>' \
  '- Commit/PR: [<repo>@<sha>](https://github.com/<owner>/<repo>/commit/<sha>)' \
  '- Verified: <concise test/check receipt>' \
  | notion-manager --json jot
```

For a bare 1-liner:

```sh
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$HOME/.local/share/mise/shims:$PATH"
notion-manager --json jot "Investigate retry timeout in api-client"
```

- Include the repo or project name in the headline when work belongs to one so `Stream Projector` links `Projects` and `Repos` accurately.
- Use clickable external markdown links (`[label](https://...)`) and 2-space nested bullets in body receipts; never paste secrets or local home directory paths.

### 3. Sweep interactive comments (`inbox`)

```sh
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$HOME/.local/share/mise/shims:$PATH"
notion-manager --json inbox
```

Notion Business+ comment tools (`notion-set-discussion-resolved`, `notion-set-comment-reaction`) return `entitlement_required` on Notion Plus—never call them. After handling a comment with the user:

- **Directive comments** (clear edit/action completed cleanly):
  - Optionally leave a terse 1-line in-thread closing reply via `notion-manager --json comment <pageId> "[agy] Done — <brief receipt>. Ready to resolve." --discussion <discussionId>` (or skip if the user is resolving live in the same session and note that the thread is ready to click-resolve in Notion UI).
  - Always acknowledge locally via `notion-manager --json inbox --ack <commentId>` (`--ack` is repeatable).
- **Questions / ongoing discussions:** reply in-thread via `notion-manager --json comment <pageId> "[agy] <response>" --discussion <discussionId>` and leave open until settled.

## Boundaries

- **Never write to `Raw Inbox` via Notion MCP (`notion-create-pages`) directly** and **never mutate `Raw Inbox` rows** after creation; route all appends through `notion-manager --json jot` so its frozen schema, built-in icons, and secret-leak guards stay enforced (follow-ups are new `jot` appends that `Stream Projector` coalesces into the matching `Stream` row).
- **Keep `Stream` read-only from interactive sessions:** read cards via `stream list`/`stream show`, log completions via `jot`, and coordinate status or brief changes via `comment` (`@ea ...`).
- **Built-in Notion icons only** (handled automatically by `notion-manager`); never insert emoji icons.
- **Follow vendor `notion-*` skills when available; otherwise use Notion MCP directly** for durable Notion knowledge capture (wikis, how-to guides, FAQs, decision records, retrospectives), weekly digests, database/tracker design, project/spec tracking, workspace research, and meeting prep.
