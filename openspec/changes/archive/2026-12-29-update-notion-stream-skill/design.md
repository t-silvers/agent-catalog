# Design

## Context

See `proposal.md` for motivation and scope. `.apm/skills/notion-stream/SKILL.md` is currently a 105-line single-file skill (`v0.3.0`) registered standalone in `apm.yml` and `README.md`, with a matching spec at `openspec/specs/notion-stream-skill/spec.md`.

All three planned skill updates (`stream brief` + `jot` lifecycle/handoffs, multi-session/greenfield triage, and offline `catalog` + `doctor --offline` preflight) target the same operational surface of `notion-stream` and reinforce one another (for example, cross-repo `jot --prep` handoffs depend on the offline `catalog` active-repo preflight, and `stream brief` discovery pairs directly with multi-session `In Progress` and greenfield caveats).

## Goals / Non-Goals

**Goals:**
- Consolidate all three overlapping updates into one coherent `v0.4.0` revision of `.apm/skills/notion-stream/SKILL.md` without bloating context or splitting into unnecessary `references/` files.
- Preserve strict public-safety and harness neutrality (zero host paths, zero workspace Notion IDs, zero secrets, zero harness hook configuration inside the skill).
- Keep the frontmatter `description` under 1024 characters with front-loaded `"Use when ..."` triggers and explicit `"Do not use for ..."` boundaries.
- Keep `apm.yml`, `README.md`, `marketplace.json`, `.agents/skills/notion-stream/SKILL.md`, `apm.lock.yaml`, and `openspec/specs/notion-stream-skill/spec.md` completely in sync.

**Non-Goals:**
- Do not wire `notion-manager docs lint` into `notion-stream` (tracked separately and outside `notion-stream`'s Notion `Docs` exclusion boundary).
- Do not bundle harness-specific `SessionStart` hook configurations (those belong in consumer dotfiles, not a harness-neutral skill).
- Do not add scripts, assets, or hybrid `apm.yml` files inside `.apm/skills/notion-stream/`.

## Decisions

1. **Single-file `SKILL.md` (~160–185 lines) instead of splitting into `references/`**
   - *Rationale:* Every added rule (`stream brief` default, `Needs Prep` awareness-only, multi-session `In Progress` safety, reader precedence, offline `catalog` preflight, `jot` intent flags and cross-repo handoffs) is high-value operational behavior or a concrete gotcha needed immediately when the skill triggers. Splitting core gotchas into a reference file risks agents missing them.
   - *Alternative considered:* Moving command flags or triage rules into `references/commands.md`. Rejected because `SKILL.md` stays well under the 500-line budget while remaining scannable.
2. **Promote `stream brief --source auto` as default discovery while showing both text and `--json` forms**
   - *Rationale:* `notion-manager stream brief --source auto` emits a compact, cache-backed, fenced `<untrusted-notion-stream-data>` index with passive framing and 4-tier ordering (fast and low-quota), while `--json` exposes structured `tier`, `stale`, `degraded`, and `needsPrep` fields. Keeping `stream list` directly beneath it as the explicit status/ad-hoc tool (`--status Dropped`, `--include-ideas`, `--all`) establishes a clear default with escape hatches rather than an ambiguous menu.
   - *Alternative considered:* Documenting only `--json stream brief`. Rejected because the human-readable output is specifically designed for compact agent reading with untrusted-data fencing, and `SessionStart` hooks inject the same format.
3. **Integrate `catalog` preflight directly into both Workflow Modes and Cross-Repo Handoffs**
   - *Rationale:* Pairing the active-repo preflight check directly with cross-repo `jot --prep` drafting prevents agents from targeting `Archived` or `Legacy / Superseded` repositories when proposing sibling follow-ups.
   - *Alternative considered:* Treating `catalog` only as a standalone command note. Rejected because passive notes are often skipped unless tied to an imperative workflow rule.
4. **Bump skill version to `0.4.0` while keeping `compatibility` at `notion-manager (v0.2.0+)`**
   - *Rationale:* The installed `notion-manager` CLI version string remains `v0.2.0` (`notion-manager --version`), while the skill's capability surface expands meaningfully from `0.3.0` to `0.4.0`.

## Risks / Trade-offs

- **Frontmatter description length growth** → Verify exact character count stays comfortably below `1024` (enforced by `scripts/lint_skills.py`) while keeping `"Use when ..."` in the first ~60 characters.
- **Over-prescriptive prose bloating `SKILL.md`** → Use tight bullet lists and concrete command/payload examples rather than repeating CLI flag prose verbatim.
- **Unintended private URL or host-path leakage in public catalog** → Use placeholder `<page-id>` / `https://app.notion.com/p/<id>` examples in all git-tracked files and verify with `task check` (`scripts/lint_skills.py` host-path check).
