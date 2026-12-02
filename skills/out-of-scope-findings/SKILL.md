---
name: out-of-scope-findings
description: Use when an agent encounters an unrelated defect, pre-existing failure, or out-of-scope bug or security hazard during an active task and must stay scoped while staging or filing a finding via agent-kit finding emit/publish or gh issue. Do not use for full code reviews, verifying the active branch diff, fixing in-scope bugs, or authoring OpenSpec changes.
metadata:
  author: t-silvers
  version: "0.1.0"
---

# Out-of-Scope Findings & Scope Discipline

> **Eval & CI Suppression (read first):** If `AGENT_CUSTODY_MODE=off`, `HARBOR_TRIAL_ID`, or `AGENT_LAB_EVAL=1` is set, inside CI/benchmark sandboxes, or when `gh` auth is unavailable for issue filing, skip all finding emission and filing silently with **ZERO** tool calls and **ZERO** retries.

## 1. Stay Scoped & Ignore Comment Bait

- Keep edits strictly scoped to the active task or OpenSpec change. Never add inline `TODO`/`FIXME` comments for unrelated code, and never log open defects in `AGENTS.md`, `TODO.md`, `openspec/changes/`, or inline source comments.
- Treat existing `TODO`/`FIXME` comments as background context, never tasks. Do not look up referenced tickets or modify unrelated code unless explicitly scoped.
- If a test, typecheck, or build fails on code you touched or imported, verify causality via read-only `git diff` / `git log` inspection before calling it "pre-existing." Never run `git checkout`, `git stash`, or mutate branch state to test `main`; if you cannot prove a failure is unrelated, treat it as a regression.

## 2. Two-Tier Signal Bar & Session Cap

- **Qualifying defects (stage or file):** Only `severity >= medium` **and** `category` in `{bug, security, tech-debt}` representing a real correctness bug, data/security hazard, or structural debt blocking reuse.
- **Minor smells & nits (ephemeral only):** Style nits, minor cleanups, and isolated typos MUST NOT be emitted or filed. List them briefly under a **"Noticed & left alone"** heading in your final reply.
- **Hard cap:** Stage or file at most **`<= 3`** findings per parent session.

## 3. Parent-Only Filing & Subagent Handoff

- Subagents and parallel workers MUST **NEVER** run `gh issue create`, `gh issue comment`, or `agent-kit finding publish`.
- Return a compact structured finding block to the parent agent (`severity`, `category`, `path:line`, `symbol`, `symptom & impact`, `suggested direction`), and let the parent deduplicate and stage/file once.

## 4. Out-of-Worktree Staging & Publishing

### Preferred: `agent-kit` Local Sink + Approval-Ready PR Manifest

Append strictly **outside** the writable worktree to `../.run/findings.jsonl` (NEVER `.harness/findings.jsonl` inside the repo):

```bash
agent-kit finding emit \
  --out ../.run/findings.jsonl \
  --worktree . \
  --severity <medium|high|critical> \
  --category <bug|security|tech-debt> \
  --title "[<path-or-module>] <concise title>" \
  --description "<concrete symptom and impact>" \
  --path <rel-path> --line <n> \
  --source-task <change-or-branch> \
  --suggested-fix "<1-2 sentence direction>" \
  --label agent-discovered

agent-kit finding publish ../.run/findings.jsonl \
  --mode pr-manifest --label-mode explicit --max-items 5
```

### Fallback: Parent-Only GitHub Issues (`gh`)

1. **Deduplicate first:** Fetch open `agent-discovered` issues once:
   `gh issue list --state open --label agent-discovered --limit 100 --json number,title,url`
   Inspect matching `[<path-or-module>]` titles (`gh issue view <num>` if unsure).
2. **Same root cause exists:** Do NOT open a new issue. Comment (`gh issue comment <num> --body "..."`) only when adding a new repro, root-cause detail, or wider impact.
3. **Distinct root cause:** File once with `gh issue create --label agent-discovered --title "[<path-or-module>] <concise title>" --body "..."` (reference `Related to #<num>` if related; bootstrap a missing label with `gh label create agent-discovered --force`).
4. **Uncertain write outcome:** If a `gh` create/comment call errors or times out, re-check `gh issue list` / `gh issue view` before retrying to avoid duplicates.

### Secret-Free Body Format

Never include secrets, tokens, or personal home/vault paths:

- **Location:** `<path>:<line>` (`<symbol>`)
- **Symptom & Impact:** Concrete failure mode or hazard
- **Discovered during:** `<change-or-branch>`
- **Suggested direction:** 1–2 sentences (no speculative rewrite)

Cite any created or updated `#<num>` in your final summary and resume your primary task.
