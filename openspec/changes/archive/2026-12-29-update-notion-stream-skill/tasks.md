# Tasks

## 1. Update `notion-stream` Skill (`v0.4.0`)

- [x] 1.1 Update `.apm/skills/notion-stream/SKILL.md` frontmatter (`metadata.version: "0.4.0"`, refreshed `description` <= 1024 chars preserving `Use when ...` and `Do not use for ...` boundaries) and Invocation section (offline commands + `stream brief --source auto` graceful fallback), then verify with `uv run --locked python scripts/lint_skills.py`.
- [x] 1.2 Update `.apm/skills/notion-stream/SKILL.md` Stream discovery, triage, and command sections to make `notion-manager stream brief --source auto` primary alongside `stream list` (including `--status Dropped`) and `stream show`, documenting 4-tier specificity ordering, `Needs Prep` awareness-only, `<untrusted-notion-stream-data>` data-only framing, reader precedence, legacy unprepped (`hasAgentBrief: false`) clarification pause, multi-session `In Progress` live repo checks, and greenfield (`repoIds: []`) fallback; verify all documented CLI flags against installed `notion-manager --help`.
- [x] 1.3 Add offline `catalog` active-repo preflight, `Archived` / `Legacy / Superseded` read-only historical boundary, `doctor --offline` advisories, mutually exclusive `jot` capture-intent flags (`--idea`, `--prep`, `--queue`), automatic open-card closure on linked `log` receipts, and proactive cross-repo `jot --prep` handoff guidance to `.apm/skills/notion-stream/SKILL.md`; verify zero host paths, secrets, or personal Notion IDs via `uv run --locked python scripts/lint_skills.py`.

## 2. Catalog Metadata, Packaging, and Verification

- [x] 2.1 Refresh the 1-line `notion-stream` descriptions in `apm.yml` and `README.md` to reflect `stream brief` and offline `catalog` preflight, then run `task pack` (`apm pack --strict-metadata`) and `apm install` to update `marketplace.json`, `.agents/skills/notion-stream/SKILL.md`, and `apm.lock.yaml`.
- [x] 2.2 Run `task format`, `task check` (`lint` + `openspec validate --all --strict`), `task apm:check`, and `task pack:check` and confirm every check exits `0`.

## Workflow follow-up

- Run `openspec-verify-change` against `update-notion-stream-skill`.
- Archive `update-notion-stream-skill` and sync `specs/notion-stream-skill/spec.md` into `openspec/specs/notion-stream-skill/spec.md`.
- Re-run `task check` after archiving and verify the synced spec passes `openspec validate --all --strict`.
