# skill-manager-skill Specification

## Purpose

Define the compact, harness-neutral global control-plane skill (`skill-manager`) for declarative consumer `apm.yml` authoring, stack/domain bundle selection, global scope isolation, local patch export, repo-local skill graduation, and handoff to `skill-authoring`.

## Requirements

### Requirement: Narrow global skill-manager guidance with declarative apm.yml workflow

`.apm/skills/skill-manager/SKILL.md` SHALL be a compact (~40 lines), harness-neutral global control-plane skill with zero heavy `references/` that guides agents to equip consumer projects via declarative `apm.yml` authoring (`marketplaces:` pointing to `t-silvers/agent-catalog` + `{ name, marketplace: agent-catalog }`) followed by bare `apm install`, explicitly forbidding positional `apm install <pkg>@agent-catalog`.

#### Scenario: Equip a consumer project declaratively without positional @agent-catalog installs

- **WHEN** an agent following `skill-manager` is asked to install a skill or bundle into a consumer project
- **THEN** it edits `apm.yml` to declare the `agent-catalog` marketplace (`t-silvers/agent-catalog`) and `{ name, marketplace: agent-catalog }` entries, runs bare `apm install` (and `apm install --frozen` + `apm audit --ci` in fresh clones or `apm install --root <dir> --frozen` in sandboxes), and refuses positional `apm install <pkg>@agent-catalog`.

### Requirement: Bundle selection, global scope isolation, graduation, and skill-authoring handoff

`.apm/skills/skill-manager/SKILL.md` SHALL list available `plugins/` meta-bundles and standalone opt-in skills scoped to each repo's stack, prohibit installing `roles` or domain bundles globally in `~/.apm/apm.yml` (requiring consent before mutating `~/.apm/` or `~/.config/`), direct edits to `apm export-patch` and graduation to `.apm/skills/<name>/` + `apm pack --force`, and hand off catalog authoring to `skill-authoring`.

#### Scenario: Protect global scope and hand off catalog authoring to skill-authoring

- **WHEN** a user asks to install `roles` globally via APM or asks to author or review a skill inside `agent-catalog`
- **THEN** `skill-manager` keeps global `~/.apm/apm.yml` restricted to global control-plane skills (`skill-manager`, avoiding duplicate role loading) and hands off catalog skill authoring/review/upstream vetting cleanly to `skill-authoring`.
