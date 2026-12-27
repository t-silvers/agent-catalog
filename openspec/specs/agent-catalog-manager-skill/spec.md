# agent-catalog-manager-skill Specification

## Purpose

Define the compact, harness-neutral global control-plane skill (`agent-catalog-manager`) for declarative consumer and user-scope `apm.yml` authoring, bundle and MCP selection, accurate APM `v0.39.2` `executables:` / transitive MCP approval, `fnox` secret resolution, global scope isolation, patch export, graduation, and handoff to `skill-authoring`.

## Requirements

### Requirement: Declarative consumer apm.yml and MCP approval workflow

`.apm/skills/agent-catalog-manager/SKILL.md` SHALL be a compact, harness-neutral control-plane skill with zero heavy `references/` that directs agents to edit `apm.yml` declaratively (`marketplaces:` pointing to `t-silvers/agent-catalog`), run bare `apm install`, distinguish direct vs. depth-2+ transitive MCP approval (`apm approve` + re-install), and reject positional `apm install <pkg>@agent-catalog`.

#### Scenario: Equip a consumer project declaratively including an MCP-bearing bundle

- **WHEN** an agent following `agent-catalog-manager` equips a consumer project with skills or an MCP-bearing bundle (`dlt-mcp`)
- **THEN** it edits `apm.yml` to declare `t-silvers/agent-catalog`, runs bare `apm install` (noting direct bundles deploy unpinned when no `executables:` block exists, whereas opting into `executables:` pinning requires `apm approve <pkg>` on all desired executable-bearing packages + re-running `apm install`, and depth-2+ transitive MCPs park as `untrusted-transitive` where `--trust-transitive-mcp` is one-run-only and fails `apm audit --ci`), uses `apm uninstall -g` or `apm install -g` for user-scope removals (never `cd ~/.apm && apm prune`), and refuses positional `apm install <pkg>@agent-catalog`.

### Requirement: Catalog routing, global scope isolation, graduation, and skill-authoring handoff

`.apm/skills/agent-catalog-manager/SKILL.md` SHALL list available `plugins/` skill and read-only MCP bundles plus opt-in skills, keep `~/.apm/apm.yml` free of `roles` and domain bundles (requiring consent before mutating `~/.apm/` or `~/.config/`), document `fnox exec --redact -- apm install -g` for secret-backed registry MCPs, route graduation through `task pack && apm install && task apm:check`, and hand off catalog authoring to `skill-authoring`.

#### Scenario: Protect global scope and hand off catalog authoring to skill-authoring

- **WHEN** a user asks to install `roles` globally via APM or asks to author or review a skill inside `agent-catalog`
- **THEN** `agent-catalog-manager` keeps global `~/.apm/apm.yml` restricted to global control-plane skills (`agent-catalog-manager`, `tool-radar`, `notion-stream`) and shared read-only registry MCPs (avoiding duplicate role loading) and hands off catalog skill authoring/review/upstream vetting cleanly to `skill-authoring`.
