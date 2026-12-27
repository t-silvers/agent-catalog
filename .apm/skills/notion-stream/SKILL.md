---
name: notion-stream
description: Use when autonomously logging completed high-signal work (archived OpenSpec changes, merged PRs, shipped features or bug fixes, finished folio errands) to the user's Notion Raw Inbox -> Stream pipeline, capturing explicit mid-chat Raw Inbox jots when asked, or sweeping interactive !agy-i Notion comments via the notion-manager CLI. Do not use for durable Notion knowledge capture (wikis, how-to guides, FAQs, decision records, retrospectives), weekly status digests, database or tracker design, project or spec tracking, general workspace research, meeting prep (use vendor notion-* skills instead), or editing installed vendor Notion plugin files.
compatibility: Requires notion-manager (v0.2.0+) on PATH (installed via task install:bin in notion-manager), fnox with NOTION_MANAGER_TOKEN, and ~/.config/notion-manager/config.toml with raw_inbox and stream bound.
metadata:
  author: t-silvers
  version: "0.2.0"
---

# Notion Capture & Stream (`notion-manager jot` / `inbox`)

Low-friction, non-GUI interface to the user's **Notion Plus** `Raw Inbox -> Stream` pipeline and interactive comment inbox. `Raw Inbox` is strictly frozen and append-only; Pitchfork's background `poller` projects each entry into `Stream` linked to `Projects` and `GitHub Repos`.

## Invocation & Secret Boundary

Never export `NOTION_MANAGER_TOKEN` into ambient shell environments or hardcode Notion IDs, and never edit `~/.config/notion-manager/config.toml` without explicit user consent. `notion-manager` reads `NOTION_MANAGER_TOKEN` if present and otherwise lazily resolves it via `fnox --non-interactive get`. Prepend non-login `PATH` entries explicitly so both `notion-manager` and `fnox` are reachable:

```sh
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$HOME/.local/share/mise/shims:$PATH"
notion-manager --json <subcommand> [args...]
```

- If `~/.local/bin/notion-manager` is missing, tell the user to run `task install:bin` in `notion-manager`.
- **Exit codes:** `0` success; `2` config, validation, missing token, or not found (report the error in one line and stop); `3` Notion API, external command, or secret-leak rejection (report concisely and stop without retrying blindly).

## Signal Discipline & Workflow Modes

1. **Silent auto-log on completed high-signal work** (no prompt needed; fast ~300ms append projected asynchronously by Pitchfork `poller`):
   - Archived OpenSpec change (`openspec-archive-change`)
   - Merged PR or shipped feature / bug fix commit pushed to a repo
   - Completed `folio` / life / admin task or email workflow
   - **Skip:** routine Q&A, WIP commits, failed experiments, or trivial formatting edits.
2. **Explicit mid-chat capture** (ONLY when the user asks to jot, note, or save a quick idea/task to `Raw Inbox`):
   - Append the user's phrasing cleanly via `jot`; Pitchfork `poller` projects it into `Stream`.
3. **Interactive comment inbox** (when asked to check Notion comments or inbox; default trigger `!agy-i`, configurable via `config.toml` `[triggers]`):
   - Sweep, act interactively with the user, handle each discussion per the hygiene rules below, and acknowledge handled comment IDs.

## Commands

### 1. Append a frozen entry (`jot`)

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
notion-manager --json jot "Add Pitchfork to notion project"
```

- Always include the repo or project name in the headline when work belongs to one so `Stream Projector` links `Projects` and `Repos` accurately.
- Use clickable external markdown links (`[label](https://...)`) and 2-space nested bullets in body receipts; never paste secrets or local home directory paths.

### 2. Sweep & resolve interactive comments (`inbox`)

```sh
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$HOME/.local/share/mise/shims:$PATH"
notion-manager --json inbox
```

After handling a comment with the user:

- **Directive comments** (clear edit/action completed cleanly):
  - If Notion MCP is available in the current harness, resolve the discussion silently via `notion-set-discussion-resolved` (no noisy `[agy] Done` reply).
  - If Notion MCP is unavailable (e.g., headless or CLI-only harness), skip posting a `[agy] Done` reply and note in your response that the Notion comment thread remains open to click-resolve in the UI.
  - Always acknowledge locally via `notion-manager --json inbox --ack <commentId>` (`--ack` is repeatable).
- **Questions / real discussions:** reply in-thread via `notion-manager --json comment <pageId> "[agy] <response>" --discussion <discussionId>` (or Notion MCP) and leave open until settled.

## Boundaries

- **Never write to `Raw Inbox` via Notion MCP (`notion-create-pages`) directly** and **never mutate `Raw Inbox` rows** after creation; route all appends through `notion-manager --json jot` so its frozen schema, built-in icons, and secret-leak guards stay enforced (follow-ups are new `jot` appends that `Stream Projector` coalesces into the matching `Stream` row).
- **Built-in Notion icons only** (handled automatically by `notion-manager`); never insert emoji icons.
- **Follow vendor `notion-*` skills when available; otherwise use Notion MCP directly** for durable Notion knowledge capture (wikis, how-to guides, FAQs, decision records, retrospectives), weekly digests, database/tracker design, project/spec tracking, workspace research, and meeting prep.
