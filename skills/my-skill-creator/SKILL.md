---
name: my-skill-creator
description: Use when creating, updating, reviewing, or evaluating Agent Skills in the agent-skills catalog, or adding reviewed upstream skills to its APM marketplace. Do not use for unrelated project code outside skill authoring.
metadata:
  author: t-silvers
  version: "0.4.0"
---

# Skill authoring & catalog workflow

Author, refine, review, catalog, and evaluate Agent Skills using the `agent-skills` repository infrastructure.

## Single-Funnel Catalog Flow (Enforced)

All reusable skills—whether custom or public—must enter through `agent-skills` before reaching consumer projects:
`(custom skills/ + evals/ | reviewed public skills | curated plugins/*/apm.yml meta-bundles) -> agent-skills/apm.yml -> marketplace.json (task catalog:build) -> consumer project apm.yml (marketplace: agent-skills) -> apm.lock.yaml + .agents/skills/`.

- **Personal GUI plugins vs. APM catalog:** Reserve global GUI harness plugins for personal hosted or OAuth MCP integrations (such as `parallel`, or `notion` toggled on demand). Route reusable project-scoped skills and curated `plugins/` meta-bundles through `agent-skills` so unrelated skills do not bloat global context.
- **Public base vs. private packages:** Keep `agent-skills` strictly public; declare any private org or harness packages separately in the consuming repo's `apm.yml` (authenticated Git subdirs or pre-publish sibling paths, zero embedded tokens).

Check whether the current Git root's `apm.yml` declares `name: agent-skills`:

- **Inside `agent-skills`:** run the catalog `task` workflows directly.
- **In a consumer project:**
  - **Never bypass the catalog** by adding unreviewed public GitHub skill URLs straight into a project's `apm.yml` or running `npx skills add` unless the user explicitly overrides this rule. Check the catalog first (`task -d "$AGENT_SKILLS_DIR" browse`), vet and catalog any new public or reusable skill in `agent-skills` first, then equip the project via `source: t-silvers/agent-skills` and `apm install`.
  - **Single-repo domain skill:** author directly in that project only when the knowledge is specific to that single repository; graduate it into `agent-skills/skills/<name>/` via `task skill:promote SRC=<path>` later if reused across 2+ projects (use `apm export-patch` for edits to already-cataloged skills; follow `skill-manager` for routine consumer `apm.yml` equipping).
  - **Targeting the catalog from another repo:** use `task -d "$AGENT_SKILLS_DIR" ...` when accessible, or ask for the `agent-skills` checkout path. Never edit or review a deployed copy under `.agents/skills/`.

## Authoring Discipline

1. **Calibrate degrees of freedom.** Use concise prose for flexible judgment calls, parameterized templates for preferred patterns, and explicit checklists, exact orderings, or executable `scripts/`/`assets/` for fragile invariants where agents drift.
2. **Front-load all triggers in frontmatter `description`.** Put `"Use when ..."` in the first ~60 characters plus a crisp `"Do not use for ..."` boundary. Never repeat a `"When to Use"` section in the body (the body loads only after triggering).
3. **Keep runtime bundles clean and harness-neutral.** Put only runtime files (`SKILL.md`, optional `references/`, `scripts/`, `assets/`) in `skills/<name>/`. Never place `evals/`, `README.md`, `CHANGELOG.md`, `INSTALLATION_GUIDE.md`, or Codex-specific `agents/openai.yaml` inside `skills/<name>/`. Avoid harness-specific syntax (`$skill`, `/skill`, editor-specific tool names) and keep internal links relative.
4. **Use imperative cues for bundled `assets/` and sibling handoffs.** Passive footers get ignored by agents. Always instruct imperatively: *"Start by copying and parameterizing `assets/<file>` instead of authoring from scratch."* For boundaries with sibling skills, use a symmetric soft handoff (*"Follow `<sibling-skill>` when available; otherwise fall back to ..."*)—never couple skills via HYBRID `apm.yml` transitive dependencies or duplicate sibling policy.
5. **Keep `references/` flat (1 level) with a task-to-doc routing table.** For fast-moving upstream tools, prefer topic-split 1:1 upstream doc snapshots over monolithic `llms.txt` dumps, and route each task class to a single reference file.
6. **Require explicit consent before mutating user-global config.** Any skill that touches `~/.config/...` must treat global config as read-only by default and require explicit user permission before editing it.
7. **Lint `SKILL.md` without Biome formatting it.** Always lint `SKILL.md` with `skills-ref validate`, `evals/check-skill.py`, and `skill-scanner` (`task skill:check` / `task scan`—0 High/Critical, never suppress core rules). Exclude frontmatter-bearing `SKILL.md` from `biome.json` because Biome 2's Markdown formatter flattens nested YAML frontmatter.

## Create or Upgrade a Catalog Skill

For nontrivial new skills or upgrades, use the OpenSpec workflow (`openspec-explore` -> `openspec-propose` -> `openspec-apply-change` -> live on-demand `task eval` -> `openspec-archive-change` + `openspec-sync-specs`). Keep trivial tweaks lightweight.

1. **Base scaffold (universal files only):** Run `task new NAME=<name>` to create `skills/<name>/SKILL.md` and `evals/<name>/evals.json`. Do not duplicate `task new` in custom templates.
2. **Opt-in upstream docs updater (when tracking external docs):** Start by copying and adapting [assets/update.sh](assets/update.sh) into `skills/<name>/scripts/update.sh` (atomic temp-dir fetch + root-relative `sed` link rewrite so `evals/check-skill.py` passes). Exclude fetched snapshots in root `biome.json` (`!skills/<name>/references/*.md`) while re-including any hand-authored reference files, verify syntax with `bash -n`, and run `task update`.
3. **Opt-in A/B evaluation suite:** Start by copying and adapting [assets/promptfooconfig.yaml](assets/promptfooconfig.yaml) into `evals/<name>/promptfooconfig.yaml` (preserving the `transformVars` raw-wrapper for `SKILL.md`) and mirror the trap cases in `evals/<name>/evals.json`. Add positive and negative routing cases to `evals/triggers.promptfoo.yaml`. Read [references/evaluation.md](references/evaluation.md) before authoring or running evals.
4. **Focused verification:** Run `task skill:check NAME=<name>`, `task scan`, and `task eval:validate` (offline, zero model calls). Syntax-check every bundled script (`bash -n`/`sh -n`) and confirm executable permissions (`test -x`).
5. **Catalog and dev-enroll:** Add `- name: <name>`, `description: ...`, and `source: ./skills/<name>` under `marketplace.packages` in `apm.yml`, run `task catalog:build` to regenerate `marketplace.json`, and run `task dev:install NAME=<name>` when the skill is enrolled in `devDependencies.apm`.
6. **Final gate and on-demand live eval:** Run `task format` and `task check`. Run live Promptfoo evals (`task eval`, `task eval:run NAME=<name>`, `task eval:triggers`, `task eval:view`) **only when explicitly requested**—never during setup, hooks, `task check`, or CI.

## Catalog a Reviewed Upstream Skill

1. Discover candidates with `skills find <query>`.
2. Review the upstream source for safety, quality, and license compatibility before cataloging.
3. Confirm the repository URL, subdirectory, exact **40-character commit SHA** (never a floating branch like `main`), and SPDX `license`. Use a publisher-prefixed name in `apm.yml` whenever the upstream skill name is generic (e.g., `astral-uv`, `ludo-python-testing`).
4. Add via `task catalog:add -- <repo> --name <name> --subdir <path> --ref <40-char-sha>`, record `license:` in `apm.yml`, and run `task catalog:build` without mutating library dev deployments.

## Publish a Curated Meta-Bundle (`plugins/<bundle>/apm.yml`)

Use `plugins/<bundle>/apm.yml` to group already-cataloged public skills for ergonomic one-line consumer installs—never add an `apm.yml` inside `skills/<name>/` (HYBRID skill coupling remains forbidden):

1. Keep the bundle **pure, public-only, hook-free, and target-agnostic**: include only `name`, `version`, `description`, and `dependencies.apm` entries referencing cataloged public skills via `{ name: <skill>, marketplace: agent-skills }` (zero duplicated commit SHAs, no `SKILL.md`, no `.apm/` hooks or primitives, and no private repo URLs or sibling paths).
2. Register `- name: <bundle>`, `description: ...`, and `source: ./plugins/<bundle>` under `marketplace.packages` in root `apm.yml` and run `task catalog:build`.
3. Consumers installing the bundle must register this catalog under the alias `agent-skills`.

## Review Sources (Read-Only)

Always inspect `skills/<name>/` in the `agent-skills` checkout—never review a deployed copy under `.agents/skills/`. Check frontmatter, trigger clarity and negative boundaries, relative links, bloat/redundancy, imperative asset/handoff cues, `skill-scanner` hygiene, and alignment with `evals/<name>/`. Report concrete findings with file paths and suggested edits without modifying files during review.

## Reference Routing

Consult **only** the reference file matching your task—do not read unrelated files:

| When working on... | Read only |
|---|---|
| Repo Promptfoo A/B rules, `task eval*`, `cli-provider.sh`, `transformVars`, rubrics | [references/evaluation.md](references/evaluation.md) |
| Official Agent Skills `SKILL.md` frontmatter and bundle schema | [references/specification.md](references/specification.md) |
| Official authoring best practices and concise instruction design | [references/best-practices.md](references/best-practices.md) |
| Optimizing `description` wording for trigger precision and recall | [references/optimizing-descriptions.md](references/optimizing-descriptions.md) |
| Designing and executing bundled `scripts/` cleanly | [references/using-scripts.md](references/using-scripts.md) |
| General skill evaluation design principles | [references/evaluating-skills.md](references/evaluating-skills.md) |
| Degrees of freedom, progressive-disclosure patterns, concrete-examples-first *(ignore Codex-only `agents/openai.yaml`, `init_skill.py`, and frontmatter restrictions—follow this repo's harness-neutral `task new` workflow)* | [references/openai-skill-creator.md](references/openai-skill-creator.md) |
