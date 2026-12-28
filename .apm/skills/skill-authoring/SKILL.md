---
name: skill-authoring
description: Use when creating, updating, or reviewing Agent Skills in the agent-catalog, or adding reviewed upstream skills to its APM marketplace. Do not use for routine consumer project installation or unrelated project code outside skill authoring.
metadata:
  author: t-silvers
  version: "0.6.1"
---

# Skill Authoring & Catalog Workflow

Author, refine, review, and catalog Agent Skills in the `agent-catalog` repository.

## Single-Funnel Catalog Flow

All reusable skills—whether custom or public—pass through `agent-catalog` before reaching consumer projects:
`(custom .apm/skills/ | reviewed public skills | curated plugins/*/apm.yml bundles) -> agent-catalog/apm.yml -> marketplace.json (apm pack --strict-metadata) -> consumer project apm.yml (marketplace: agent-catalog) -> apm.lock.yaml + .agents/skills/`.

- **GUI plugins vs. APM catalog:** Reserve global GUI harness plugins for hosted or OAuth MCP integrations. Route reusable project-scoped skills and curated `plugins/` meta-bundles through `agent-catalog` so unrelated domain skills do not bloat global context.
- **Public catalog vs. private packages:** Keep `agent-catalog`, `plugins/`, and `marketplace.json` strictly public-safe and hook-free; declare any private org or tool packages separately in the consuming repo's `apm.yml` (authenticated Git subdirs or local paths, zero embedded tokens).
- **Consumer equipping vs. catalog authoring:** Follow `agent-catalog-manager` for routine consumer `apm.yml` equipping (skills, bundles, MCPs) and `apm export-patch`. Author repo-specific skills directly in a consumer project and graduate them into `agent-catalog/.apm/skills/<name>/` only when reused across 2+ projects. Never edit or review a deployed copy under `.agents/skills/`.

## Authoring Discipline

1. **Calibrate degrees of freedom.** Use concise prose for flexible judgment calls, parameterized templates for preferred patterns, and explicit checklists, exact orderings, or executable `scripts/`/`assets/` for fragile invariants where agents drift.
2. **Front-load all triggers in frontmatter `description`.** Put `"Use when ..."` in the first ~60 characters plus a crisp `"Do not use for ..."` boundary. Never repeat a `"When to Use"` section in the body (the body loads only after triggering).
3. **Keep runtime bundles clean and harness-neutral.** Put only runtime files (`SKILL.md`, optional `references/`, `scripts/`, `assets/`) in `.apm/skills/<name>/`. Never place `evals/`, `README.md`, `CHANGELOG.md`, `INSTALLATION_GUIDE.md`, or vendor-specific files like `agents/openai.yaml` inside `.apm/skills/<name>/`. Avoid harness-specific syntax (`$skill`, `/skill`, editor-specific tool names) and keep internal links relative.
4. **Use imperative cues for bundled `assets/` and sibling handoffs.** Passive footers get ignored by agents. Always instruct imperatively: *"Start by copying and parameterizing `assets/<file>` instead of authoring from scratch."* For boundaries with sibling skills, use a symmetric soft handoff (*"Follow `<sibling-skill>` when available; otherwise fall back to ..."*)—never couple skills via HYBRID `apm.yml` transitive dependencies or duplicate sibling policy.
5. **Keep `references/` flat (1 level) with a task-to-doc routing table.** For fast-moving upstream tools, prefer topic-split 1:1 upstream doc snapshots over monolithic `llms.txt` dumps, and route each task class to a single reference file. Preserve upstream license/copyright attributions in `THIRD_PARTY_NOTICES.md` whenever vendoring third-party files.
6. **Require explicit consent before mutating user-global config.** Any skill that touches `~/.config/...` must treat global config as read-only by default and require explicit user permission before editing it.
7. **Keep `.apm/` excluded from Biome formatting.** Validate skills via `task check` (`scripts/lint_skills.py` and `shellcheck -x -S style`, plus `skills-ref validate` if installed), and keep `.apm/` excluded from `biome.json` because Biome 2's Markdown formatter flattens nested YAML frontmatter.

## Create or Upgrade a Catalog Skill

For nontrivial new skills or upgrades, use the OpenSpec workflow (`openspec-explore` -> `openspec-propose` -> `openspec-apply-change` -> `openspec-archive-change` + `openspec-sync-specs`). Keep trivial tweaks lightweight.

1. **Create the skill bundle:** Create `.apm/skills/<name>/SKILL.md` (with optional `references/`, `scripts/`, `assets/`).
2. **Opt-in upstream docs updater (when tracking external docs):** Start by copying and adapting [assets/update.sh](assets/update.sh) into `.apm/skills/<name>/scripts/update.sh` (atomic temp-dir fetch + root-relative `sed` link rewrite), verify syntax with `bash -n`, make executable (`chmod +x`), and run it directly.
3. **Verify bundle hygiene:** Confirm executable permissions (`test -x`) on bundled scripts and run `task check` (`scripts/lint_skills.py` validates frontmatter, relative links, catalog/README parity, and host paths; `shellcheck -x -S style` checks bundled shell scripts).
4. **Catalog and install locally:** Add `- name: <name>`, `description: ...`, and `source: ./.apm/skills/<name>` under `marketplace.packages` in `apm.yml`, add the skill row to the `README.md` Authored skills table, run `apm pack --strict-metadata` (`task pack`) to regenerate `marketplace.json`, and run `apm install` (since `includes: auto` deploys `.apm/skills/` automatically into `.agents/skills/` and updates `apm.lock.yaml`).
5. **Format and verify:** Run `task format`, `task check`, `task apm:check`, and `task pack:check`.

## Catalog a Reviewed Upstream Skill

1. Discover upstream candidate repositories (via GitHub search, `apm search`, or official vendor skill repos).
2. Review the upstream source for safety, harness neutrality, absence of conflicting rules, and license compatibility before cataloging.
3. Confirm the repository URL, subdirectory, exact **40-character commit SHA** (never a floating branch like `main`), and SPDX `license`. Use a publisher-prefixed name in `apm.yml` whenever the upstream skill name is generic (e.g., `astral-uv`).
4. Add the entry under `marketplace.packages` in `apm.yml` with `source:`, `subdir:`, `ref:`, and `license:` (plus a concise 1-line `description:` for standalone upstream skills not grouped in a `plugins/` bundle), then run `task pack` (`apm pack --strict-metadata`) to regenerate `marketplace.json`.

## Publish a Curated Bundle (`plugins/<bundle>/apm.yml`)

Use `plugins/<bundle>/apm.yml` to group already-cataloged public skills (and, for `plugins/*-mcp/`, pinned read-only stdio MCP servers) for ergonomic one-line consumer installs—never add an `apm.yml` inside `.apm/skills/<name>/` (HYBRID skill coupling remains forbidden):

1. Keep the bundle **public-only, hook-free, and target-agnostic**: include only `name`, `version`, `description`, `dependencies.apm` entries referencing cataloged public skills via `{ name: <skill>, marketplace: agent-catalog }` (zero duplicated commit SHAs), and—for dedicated read-only MCP bundles (`plugins/*-mcp/apm.yml`)—credential-free, version-pinned stdio `dependencies.mcp` declarations with no harness-specific unknown keys. Never add `SKILL.md`, `.apm/` hooks or primitives, hardcoded secrets, private repo URLs, or sibling paths.
2. Register `- name: <bundle>`, `description: ...`, and `source: ./plugins/<bundle>` under `marketplace.packages` in root `apm.yml` (keeping `description` identical between `plugins/<bundle>/apm.yml` and root `apm.yml`) and run `task pack`.
3. Consumers installing the bundle must register this catalog under the alias `agent-catalog`.

## Review Sources (Read-Only)

Always inspect `.apm/skills/<name>/` in the `agent-catalog` checkout—never review a deployed copy under `.agents/skills/`. Check frontmatter, trigger clarity and negative boundaries, relative links, bloat/redundancy, third-party notices, and imperative asset/handoff cues. Report concrete findings with file paths and suggested edits without modifying files during review.

## Reference Routing

Consult **only** the reference file matching your task—do not read unrelated files:

| When working on... | Read only |
|---|---|
| Official Agent Skills `SKILL.md` frontmatter and bundle schema | [references/specification.md](references/specification.md) |
| Official authoring best practices and concise instruction design | [references/best-practices.md](references/best-practices.md) |
| Optimizing `description` wording for trigger precision and recall | [references/optimizing-descriptions.md](references/optimizing-descriptions.md) |
| Designing and executing bundled `scripts/` cleanly | [references/using-scripts.md](references/using-scripts.md) |
| General skill evaluation design principles | [references/evaluating-skills.md](references/evaluating-skills.md) |
| Degrees of freedom, progressive-disclosure patterns, concrete-examples-first *(ignore vendor-specific `agents/openai.yaml`, `init_skill.py`, and frontmatter restrictions—follow this repo's harness-neutral `.apm/skills/` workflow)* | [references/openai-skill-creator.md](references/openai-skill-creator.md) |
