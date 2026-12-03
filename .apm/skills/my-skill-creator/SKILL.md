---
name: my-skill-creator
description: Use when creating, updating, or reviewing Agent Skills in the agent-skills catalog, or adding reviewed upstream skills to its APM marketplace. Do not use for unrelated project code outside skill authoring.
metadata:
  author: t-silvers
  version: "0.5.0"
---

# Skill authoring & catalog workflow

Author, refine, review, and catalog Agent Skills in the `agent-skills` repository.

## Single-Funnel Catalog Flow (Enforced)

All reusable skills—whether custom or public—must enter through `agent-skills` before reaching consumer projects:
`(custom .apm/skills/ | reviewed public skills | curated plugins/*/apm.yml meta-bundles) -> agent-skills/apm.yml -> marketplace.json (apm pack --force) -> consumer project apm.yml (marketplace: agent-skills) -> apm.lock.yaml + .agents/skills/`.

- **Personal GUI plugins vs. APM catalog:** Reserve global GUI harness plugins for personal hosted or OAuth MCP integrations (such as `parallel`, or `notion` toggled on demand). Route reusable project-scoped skills and curated `plugins/` meta-bundles through `agent-skills` so unrelated skills do not bloat global context.
- **Public-safe base vs. private packages:** Keep `plugins/` and `marketplace.json` strictly public-safe and hook-free; declare any private org or harness packages separately in the consuming repo's `apm.yml` (authenticated Git subdirs or pre-publish sibling paths, zero embedded tokens).

Check whether the current Git root's `apm.yml` declares `name: agent-skills`:

- **Inside `agent-skills`:** run `apm` and `task` workflows directly.
- **In a consumer project:**
  - **Never bypass the catalog** by adding unreviewed public GitHub skill URLs straight into a project's `apm.yml` or running `npx skills add` unless the user explicitly overrides this rule. Inspect `agent-skills/marketplace.json` or `agent-skills/apm.yml` first, vet and catalog any new public or reusable skill in `agent-skills`, then equip the project via `source: t-silvers/agent-skills` and `apm install`.
  - **Single-repo domain skill:** author directly in that project only when the knowledge is specific to that single repository; graduate it into `agent-skills/.apm/skills/<name>/` later if reused across 2+ projects (use `apm export-patch` for edits to already-cataloged skills; follow `skill-manager` for routine consumer `apm.yml` equipping).
  - **Targeting the catalog from another repo:** edit the `agent-skills` checkout directly or ask for its path. Never edit or review a deployed copy under `.agents/skills/`.

## Authoring Discipline

1. **Calibrate degrees of freedom.** Use concise prose for flexible judgment calls, parameterized templates for preferred patterns, and explicit checklists, exact orderings, or executable `scripts/`/`assets/` for fragile invariants where agents drift.
2. **Front-load all triggers in frontmatter `description`.** Put `"Use when ..."` in the first ~60 characters plus a crisp `"Do not use for ..."` boundary. Never repeat a `"When to Use"` section in the body (the body loads only after triggering).
3. **Keep runtime bundles clean and harness-neutral.** Put only runtime files (`SKILL.md`, optional `references/`, `scripts/`, `assets/`) in `.apm/skills/<name>/`. Never place `evals/`, `README.md`, `CHANGELOG.md`, `INSTALLATION_GUIDE.md`, or Codex-specific `agents/openai.yaml` inside `.apm/skills/<name>/`. Avoid harness-specific syntax (`$skill`, `/skill`, editor-specific tool names) and keep internal links relative.
4. **Use imperative cues for bundled `assets/` and sibling handoffs.** Passive footers get ignored by agents. Always instruct imperatively: *"Start by copying and parameterizing `assets/<file>` instead of authoring from scratch."* For boundaries with sibling skills, use a symmetric soft handoff (*"Follow `<sibling-skill>` when available; otherwise fall back to ..."*)—never couple skills via HYBRID `apm.yml` transitive dependencies or duplicate sibling policy.
5. **Keep `references/` flat (1 level) with a task-to-doc routing table.** For fast-moving upstream tools, prefer topic-split 1:1 upstream doc snapshots over monolithic `llms.txt` dumps, and route each task class to a single reference file.
6. **Require explicit consent before mutating user-global config.** Any skill that touches `~/.config/...` must treat global config as read-only by default and require explicit user permission before editing it.
7. **Keep `.apm/` excluded from Biome formatting.** Validate `SKILL.md` with `skills-ref validate` / `skill-scanner` when installed, and keep `.apm/` excluded from `biome.json` because Biome 2's Markdown formatter flattens nested YAML frontmatter.

## Create or Upgrade a Catalog Skill

For nontrivial new skills or upgrades, use the OpenSpec workflow (`openspec-explore` -> `openspec-propose` -> `openspec-apply-change` -> `openspec-archive-change` + `openspec-sync-specs`). Keep trivial tweaks lightweight.

1. **Create the skill bundle:** Create `.apm/skills/<name>/SKILL.md` (with optional `references/`, `scripts/`, `assets/`).
2. **Opt-in upstream docs updater (when tracking external docs):** Start by copying and adapting [assets/update.sh](assets/update.sh) into `.apm/skills/<name>/scripts/update.sh` (atomic temp-dir fetch + root-relative `sed` link rewrite), verify syntax with `bash -n`, and run it directly.
3. **Verify bundle hygiene:** Run `skills-ref validate .apm/skills/<name>` (if installed), syntax-check every bundled script (`bash -n`/`sh -n`), and confirm executable permissions (`test -x`).
4. **Catalog and install locally:** Add `- name: <name>`, `description: ...`, and `source: ./.apm/skills/<name>` under `marketplace.packages` in `apm.yml`, run `apm pack --force` (`task pack`) to regenerate `marketplace.json`, and run `apm install` (since `includes: auto` deploys `.apm/skills/` automatically into `.agents/skills/` and updates `apm.lock.yaml`).
5. **Format and check:** Run `task format` and `task check`.

## Catalog a Reviewed Upstream Skill

1. Discover candidates with `skills find <query>`.
2. Review the upstream source for safety, quality, and license compatibility before cataloging.
3. Confirm the repository URL, subdirectory, exact **40-character commit SHA** (never a floating branch like `main`), and SPDX `license`. Use a publisher-prefixed name in `apm.yml` whenever the upstream skill name is generic (e.g., `astral-uv`).
4. Add the entry under `marketplace.packages` in `apm.yml` with `source:`, `subdir:`, `ref:`, and `license:`, then run `task pack` (`apm pack --force`) to regenerate `marketplace.json`.

## Publish a Curated Meta-Bundle (`plugins/<bundle>/apm.yml`)

Use `plugins/<bundle>/apm.yml` to group already-cataloged public skills for ergonomic one-line consumer installs—never add an `apm.yml` inside `.apm/skills/<name>/` (HYBRID skill coupling remains forbidden):

1. Keep the bundle **pure, public-only, hook-free, and target-agnostic**: include only `name`, `version`, `description`, and `dependencies.apm` entries referencing cataloged public skills via `{ name: <skill>, marketplace: agent-skills }` (zero duplicated commit SHAs, no `SKILL.md`, no `.apm/` hooks or primitives, and no private repo URLs or sibling paths).
2. Register `- name: <bundle>`, `description: ...`, and `source: ./plugins/<bundle>` under `marketplace.packages` in root `apm.yml` and run `task pack`.
3. Consumers installing the bundle must register this catalog under the alias `agent-skills`.

## Review Sources (Read-Only)

Always inspect `.apm/skills/<name>/` in the `agent-skills` checkout—never review a deployed copy under `.agents/skills/`. Check frontmatter, trigger clarity and negative boundaries, relative links, bloat/redundancy, and imperative asset/handoff cues. Report concrete findings with file paths and suggested edits without modifying files during review.

## Reference Routing

Consult **only** the reference file matching your task—do not read unrelated files:

| When working on... | Read only |
|---|---|
| Official Agent Skills `SKILL.md` frontmatter and bundle schema | [references/specification.md](references/specification.md) |
| Official authoring best practices and concise instruction design | [references/best-practices.md](references/best-practices.md) |
| Optimizing `description` wording for trigger precision and recall | [references/optimizing-descriptions.md](references/optimizing-descriptions.md) |
| Designing and executing bundled `scripts/` cleanly | [references/using-scripts.md](references/using-scripts.md) |
| General skill evaluation design principles | [references/evaluating-skills.md](references/evaluating-skills.md) |
| Degrees of freedom, progressive-disclosure patterns, concrete-examples-first *(ignore Codex-only `agents/openai.yaml`, `init_skill.py`, and frontmatter restrictions—follow this repo's harness-neutral `.apm/skills/` workflow)* | [references/openai-skill-creator.md](references/openai-skill-creator.md) |
