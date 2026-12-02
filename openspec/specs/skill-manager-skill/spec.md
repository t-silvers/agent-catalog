# skill-manager-skill Specification

## Purpose

Define the compact, harness-neutral global control-plane skill (`skill-manager`) for declarative consumer `apm.yml` authoring, coarse bundle selection under `MAX_SKILLS=5`, global scope isolation, local patch export, repo-local skill promotion, and handoff to `my-skill-creator`.

## Requirements

### Requirement: Narrow global skill-manager guidance with declarative apm.yml workflow

`skills/skill-manager/SKILL.md` SHALL be a compact (~45–55 lines), harness-neutral global control-plane skill with zero heavy `references/` that guides agents to equip consumer projects via declarative `apm.yml` authoring (`marketplaces:` pointing to `t-silvers/agent-skills` + `{ name, marketplace: agent-skills }`) followed by bare `apm install`, explicitly forbidding positional `apm install <pkg>@agent-skills`.

#### Scenario: Equip a consumer project declaratively without positional @agent-skills installs

- **WHEN** an agent following `skill-manager` is asked to install a skill or bundle into a consumer project
- **THEN** it edits `apm.yml` to declare the `agent-skills` marketplace (`t-silvers/agent-skills`) and `{ name, marketplace: agent-skills }` entries, runs bare `apm install` (and `apm install --frozen` + `apm audit --ci` in CI/clones), and refuses positional `apm install <pkg>@agent-skills`

### Requirement: Bundle selection, global scope isolation, graduation, and my-skill-creator handoff

`skills/skill-manager/SKILL.md` SHALL list available coarse `plugins/` meta-bundles with `MAX_SKILLS=5` awareness, prohibit installing `roles` or domain bundles globally in `~/.apm/apm.yml` (requiring explicit user consent before mutating `~/.apm/` or `~/.config/`), direct local edits to `apm export-patch` and local skill graduation to `task skill:promote SRC=<path>`, and hand off authoring/review/cataloging inside `agent-skills` to `my-skill-creator`.

#### Scenario: Protect global scope and hand off catalog authoring to my-skill-creator

- **WHEN** a user asks to install `roles` globally via APM or asks to author or review a skill inside `agent-skills`
- **THEN** `skill-manager` keeps global `~/.apm/apm.yml` restricted to day-0 control-plane skills (`skill-manager` and `project-kickoff`, avoiding duplicate role loading with Antigravity plugins and Codex symlinks) and hands off catalog skill authoring/review/upstream vetting cleanly to `my-skill-creator`
