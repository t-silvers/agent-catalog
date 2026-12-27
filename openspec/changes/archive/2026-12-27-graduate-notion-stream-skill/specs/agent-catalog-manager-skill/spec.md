# Spec Delta

## MODIFIED Requirements

### Requirement: Catalog routing, global scope isolation, graduation, and skill-authoring handoff

`.apm/skills/agent-catalog-manager/SKILL.md` SHALL list available `plugins/` skill and read-only MCP bundles plus opt-in skills, keep `~/.apm/apm.yml` free of `roles` and domain bundles (requiring consent before mutating `~/.apm/` or `~/.config/`), document `fnox exec --redact -- apm install -g` for secret-backed registry MCPs, route graduation through `task pack && apm install && task apm:check`, and hand off catalog authoring to `skill-authoring`.

#### Scenario: Protect global scope and hand off catalog authoring to skill-authoring

- **WHEN** a user asks to install `roles` globally via APM or asks to author or review a skill inside `agent-catalog`
- **THEN** `agent-catalog-manager` keeps global `~/.apm/apm.yml` restricted to global control-plane skills (`agent-catalog-manager`, `tool-radar`, `notion-stream`) and shared read-only registry MCPs (avoiding duplicate role loading) and hands off catalog skill authoring/review/upstream vetting cleanly to `skill-authoring`.
