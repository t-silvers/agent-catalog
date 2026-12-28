# agent-catalog-manager-skill Specification

## Purpose

Define the compact, harness-neutral skill (`agent-catalog-manager`) for configuring consumer projects and user scope with skills, curated bundles, and MCP servers from `t-silvers/agent-catalog`, including executable approval, secret hygiene, scope boundaries, patch export, graduation, and handoff to `skill-authoring`.

## Requirements

### Requirement: Declarative consumer manifests and MCP approval

`.apm/skills/agent-catalog-manager/SKILL.md` SHALL guide agents to edit `apm.yml` declaratively (`marketplaces:` pointing to `t-silvers/agent-catalog`) and run bare `apm install` rather than positional `apm install <pkg>@agent-catalog`, distinguish direct vs. depth-2+ transitive MCP approval (`apm approve` and reinstall), and use portable restore and removal commands (`apm install --frozen`, `apm audit --ci`, `apm uninstall -g`).

#### Scenario: Equip a consumer project with skills and an MCP-bearing bundle

- **WHEN** an agent following `agent-catalog-manager` adds bundles or an MCP-bearing bundle (such as `dlt-mcp`) to a consumer project
- **THEN** it declares `t-silvers/agent-catalog` in `apm.yml`, runs bare `apm install`, explains how direct bundles vs. `executables.allow` pinning and `untrusted-transitive` parking work (preferring `apm approve <pkg>` over ephemeral `--trust-transitive-mcp`), and keeps user-scope removals on `apm uninstall -g` or `apm install -g` rather than `apm prune`.

### Requirement: Scope boundaries, secret hygiene, graduation, and handoff

`.apm/skills/agent-catalog-manager/SKILL.md` SHALL keep user-scope `~/.apm/apm.yml` limited to cross-repo utilities and shared read-only MCPs (keeping domain and role bundles project-scoped), require explicit consent before editing `~/.apm/` or `~/.config/`, resolve registry MCP secrets from the environment rather than committed config, document patch export and skill graduation, and hand off catalog authoring to `skill-authoring`.

#### Scenario: Protect global scope and hand off catalog authoring

- **WHEN** a user asks to install domain or role bundles globally, configure a secret-backed registry MCP, or author a skill inside `agent-catalog`
- **THEN** the agent keeps domain and role bundles project-scoped, asks consent before modifying user-global config, keeps credentials out of committed manifests and harness configs, routes graduation through `task pack`, `apm install`, and the catalog's verification tasks, and hands off catalog authoring or upstream vetting to `skill-authoring`.
