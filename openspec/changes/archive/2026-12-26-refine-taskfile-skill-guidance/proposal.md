# Proposal

## Why

A real-world Taskfile refactor performed by an agent following `.apm/skills/taskfile/SKILL.md` exposed concrete authoring failures—most visibly heavy inline shell bloat (multi-line heredoc wrapper scripts, inline `mktemp`/`trap` sandboxes, and multi-line defensive `rm -rf` guards), network-dependent `npm ci` wired into `deps:` of offline verification tasks, fragile `generates:`/`run: once` caching, inaccurate destructive `prompt:`/`summary:` text, and unwrapped single-line `summary:` fields. Several of these defects trace directly to ambiguous or inverted phrasing in `SKILL.md` (such as framing script extraction as a last resort after "exhausting native primitives" and citing an install-to-check `deps:` pattern without an offline safety boundary), so we should tighten the skill now before further consumer repos adopt it.

## What Changes

- **Invert script-extraction framing and set a clear inline-shell ceiling**: Require extracting heredocs/file generators, stateful multi-step shell (`mktemp`/`trap` sandboxes, atomic temp-file-and-move installs), and non-trivial control-flow blocks into external `./scripts/` executables instead of embedding them in `Taskfile.yml`, while scoping native primitives (`deps:`, `dir:`, `env:`, `for:`, `if:`, `status:`) to eliminating simple boilerplate rather than wrapping trivial commands like `rm -rf`.
- **Add offline/read-only DAG and caching guardrails**: Forbid wiring network-requiring or environment-mutating install tasks (`npm ci`, `mise install`, etc.) into `deps:` of read-only or offline tasks (`lint`, `test`, `check`, `doctor`, `build`), warn against `.task/` checksum invalidation by `clean`, prefer offline-safe local binaries (`./node_modules/.bin/<tool>` or `npm exec --no`) and `mise exec --` after `mise install`, require concrete key outputs in `generates:` (paired with manifest `sources:` and stale-output cleanup) without `run: once` blocking rebuilds after `clean`, and clarify `status:` (with `label:` when looped) vs. `if:` vs. already-idempotent commands.
- **Tighten non-defensive posture, task API symmetry, and destructive-task hygiene**: Explicitly forbid `internal: true` + `requires.vars.enum` + `status:` + symlink-guard wrappers around static repo paths (noting root `vars:` are CLI-overridable anyway), keep standalone lint/diagnostic tasks public and consistently namespaced (`lint:*`), avoid duplicate compiler runs and redundant `- task:` calls, and require destructive `prompt:`/`summary:` text to list every deleted path accurately (including nested `- task:` targets and potentially tracked directories like `.agents/`).
- **Add `summary: |` formatting and newly surfaced semantic traps**: Require `summary:` fields to always use literal block scalar `summary: |` with wrapped prose lines (contrasted with unwrapped single-line shell `cmds:`), and add concise traps for `CLI_ARGS` + `default` dropping default file globs when flags are passed, `mvdan/sh` `trap EXIT` leaking temp dirs on `SIGINT`/`SIGTERM` (plus hermetic test env isolation), symlink-following `> target` overwrites, and unset `{{.HOME}}` in `dir:`/`rm`.
- **De-densify `.apm/skills/taskfile/SKILL.md` while preserving the `<= 160` line progressive-disclosure budget**: Split wall-of-text bullets, update the top idiomatic YAML example to model `summary: |`, bump `metadata.version` from `0.7.0` to `0.8.0`, and republish catalog artifacts (`marketplace.json`, `.agents/skills/taskfile/`, `apm.lock.yaml`).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taskfile-skill`: Update style, posture, DAG/offline-safety, caching, destructive-prompt accuracy, and semantic-trap requirements for `.apm/skills/taskfile/SKILL.md` while keeping the concise `<= 160` line progressive-disclosure craft bar.

## Impact

- **Skill source**: `.apm/skills/taskfile/SKILL.md` (existing multi-repo reusable skill; `metadata.version` `0.7.0` -> `0.8.0`; remains public-safe, hook-free, and target-agnostic).
- **Spec**: `openspec/specs/taskfile-skill/spec.md` (via delta spec in this change).
- **Generated catalog artifacts (during apply)**: `marketplace.json` (`task pack`), `.agents/skills/taskfile/SKILL.md`, and `apm.lock.yaml` (`apm install`).
- **No changes** to `.apm/skills/taskfile/references/`, `assets/`, `scripts/`, `apm.yml` package registration, or `plugins/` bundles.
