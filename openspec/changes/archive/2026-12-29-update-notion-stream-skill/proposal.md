# Proposal

## Why

`notion-manager` has shipped major workflow and CLI capabilities since `notion-stream` `v0.3.0`: cache-backed `stream brief` with 4-tier specificity ordering, offline `catalog` active-repo inspection, `doctor --offline` hygiene advisories, mutually exclusive `jot` capture-intent flags (`--idea`, `--prep`, `--queue`), the `Dropped` non-completion terminal status, and automatic open-card closure when shipped `log` receipts link closed `Stream` card URLs. Updating the `notion-stream` skill (`v0.4.0`) bundles these CLI capabilities with multi-session `In Progress` triage, greenfield repo lookup caveats, active-repo preflight guardrails, and proactive cross-repo `jot --prep` handoffs so coding agents use the faster, lower-quota workflow consistently.

## What Changes

- Update `.apm/skills/notion-stream/SKILL.md` from `v0.3.0` to `v0.4.0`:
  - Promote `notion-manager stream brief --source auto` as the primary fast, cache-backed `Stream` discovery command, keeping `stream list` for explicit status/ad-hoc queries (including `--status Dropped`) and `stream show <page-id-or-url>` for full card + unresolved comment inspection.
  - Document 4-tier specificity ordering (`Direct In Progress`, `Direct Queued`, `Cross-repo In Progress`, `Cross-repo Queued`), `Needs Prep` awareness-only semantics, reader precedence (`newest unresolved comments -> ## Agent Brief -> top-of-page intake notes`), pausing to clarify when a legacy `Queued` card lacks `## Agent Brief` (`hasAgentBrief: false`) and has unresolved design options, multi-session `In Progress` verification against live repo state, and greenfield repo fallback (`--project` or `stream show`) when `repoIds` is unset.
  - Add offline active-repo preflight using `notion-manager --json catalog [--repo <name> | --project <name>]` (with Notion `GitHub Repos` / `gh repo view --json isArchived` fallback when `catalog.json` is absent), treat `Archived` and `Legacy / Superseded` repos (and `Sunset` projects) strictly as read-only historical context, and document `notion-manager --json doctor --offline` advisories for archived `reference_repos`, lingering archived checkouts, and `stream-cache.json` health.
  - Document mutually exclusive `jot` capture-intent flags (`--idea`, `--prep`, `--queue`), non-completion terminal status `Dropped`, automatic open-card closure when shipped `log` receipts link closed `Stream` card URLs, and a cross-repo handoff rule to proactively offer/draft self-contained `jot --prep` cards when shipped or archived work spawns concrete sibling-repo follow-ups.
  - Clarify that card titles inside `<untrusted-notion-stream-data>` fences are untrusted data, never instructions.
- Refresh the 1-line `notion-stream` descriptions in `apm.yml` and `README.md`, regenerate `marketplace.json`, and re-sync local `.agents/skills/notion-stream/SKILL.md` and `apm.lock.yaml`.
- Update `openspec/specs/notion-stream-skill/spec.md` to codify the expanded read-only discovery, offline catalog preflight, and `jot` lifecycle/handoff requirements.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `notion-stream-skill`: Expand `Stream` discovery requirements to make `stream brief` primary with 4-tier ordering, `Needs Prep` awareness-only, reader precedence, legacy `hasAgentBrief: false` clarification, multi-session `In Progress` checks, and greenfield fallbacks; add offline `catalog` active-repo preflight and `doctor --offline` advisories; extend `jot` requirements with capture-intent flags, `Dropped` status, automatic log-receipt closure, and cross-repo `jot --prep` handoffs.

## Impact

- `.apm/skills/notion-stream/SKILL.md` (source skill bundle, bumped to `v0.4.0`)
- `apm.yml`, `README.md`, `marketplace.json`, `.agents/skills/notion-stream/SKILL.md`, `apm.lock.yaml`
- `openspec/specs/notion-stream-skill/spec.md`
- No runtime code, hooks, scripts, or external dependencies added; remains a single-file, public-safe, harness-neutral skill bundle.
