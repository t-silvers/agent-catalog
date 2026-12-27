# Tasks

## 1. Author `notion-stream` Skill and Catalog Metadata

- [x] 1.1 Create `.apm/skills/notion-stream/SKILL.md` (`version: "0.2.0"`) from the verified `t-silvers/notion-manager@f9fed8d` hand-off payload with all `skill-authoring` and overlap refinements applied (target-agnostic `Do not use for ...` boundary with no `~/.gemini/` path and explicit exclusions for durable knowledge capture/wikis/how-to guides/FAQs/decision records/retrospectives, weekly digests, database/tracker design, project/spec tracking, workspace research, and meeting prep; `notion-manager (v0.2.0+)` in `compatibility:`; non-login `PATH` prefix; lazy `fnox` secret boundary; explicit no-edit consent guard for `~/.config/notion-manager/config.toml`; exit `2` and exit `3` handling; `stdin`-first `jot` guidance; headless/no-MCP directive fallback; configurable `!agy-i` trigger; repeatable `--ack`; and append-only/no-direct-MCP-`Raw Inbox`-writes/no-emoji/vendor-plugin boundaries); verify `skills-ref validate .apm/skills/notion-stream` (if installed) and zero secrets, Notion IDs, or host paths.
- [x] 1.2 Register `notion-stream` alphabetically as a standalone skill under `marketplace.packages` in `apm.yml` (`source: ./.apm/skills/notion-stream`) and in the authored skills table of `README.md`; verify `./.github/scripts/lint-skills.py` passes with 0 parity or public-safety errors.
- [x] 1.3 Add `notion-stream` to the global control-plane skill lists in `.apm/skills/agent-catalog-manager/SKILL.md` (bumping `metadata.version` from `"0.4.8"` to `"0.4.9"`) and `docs/workflow-reference.md`; verify both files reference `agent-catalog-manager`, `tool-radar`, and `notion-stream` consistently.

## 2. Republish Catalog Artifacts and Verify End-to-End

- [x] 2.1 Run `task pack` and `apm install` to regenerate `marketplace.json`, deploy `.apm/skills/notion-stream/SKILL.md` and `.apm/skills/agent-catalog-manager/SKILL.md` to `.agents/skills/`, and update `apm.lock.yaml`; verify `diff -u` parity for both deployed `SKILL.md` files and confirm `notion-stream` appears in `marketplace.json`.
- [x] 2.2 Run `task format`, `task check`, `task apm:check`, and `task pack:check` (including `./.github/scripts/lint-skills.py` and `openspec validate --all --strict`); verify all commands exit 0 with zero schema, Biome, APM audit, or parity errors.

## Workflow follow-up

- Archive `graduate-notion-stream-skill` and sync its specs into `openspec/specs/notion-stream-skill/spec.md` and `openspec/specs/agent-catalog-manager-skill/spec.md` after verification, then commit and push `agent-catalog`.
- With explicit user confirmation before mutating `~/.apm/` or `~/.gemini/`: remove the dev symlink (`rm ~/.gemini/config/skills/notion-stream`), add `{ name: notion-stream, marketplace: agent-catalog }` to `~/.apm/apm.yml`, run `task apm:install:global` (`fnox exec --redact -- apm install -g`), and verify deployment to both Antigravity and Codex targets.
- After global deployment lands, delete `skills/notion-stream/` in `t-silvers/notion-manager` and update `notion-manager/AGENTS.md` and `README.md` to reference `notion-stream` via `t-silvers/agent-catalog`.
