---
name: my-skill-creator
description: Use when creating, updating, reviewing, or evaluating Agent Skills in the agent-skills catalog, or adding reviewed upstream skills to its APM marketplace. Do not use for unrelated project code outside skill authoring.
metadata:
  author: t-silvers
---

# Skill authoring & catalog workflow

Create, refine, review, and evaluate Agent Skills—either in the `agent-skills` catalog or directly inside another project.

## Where to work

Check whether the current Git root's `apm.yml` declares `name: agent-skills`:

- **Inside `agent-skills`:** run the catalog `task` workflow below directly.
- **In another project:**
  - **Equipping this project:** add `source: t-silvers/agent-skills` under `marketplaces` in the project's `apm.yml`, declare the desired skills under `dependencies.apm`, and run `apm install`.
  - **Project-specific skill:** author it directly in the current repo using the authoring principles below (no `agent-skills` checkout needed).
  - **Reusable catalog skill:** target `$AGENT_SKILLS_DIR` if set and accessible (using `task -d "$AGENT_SKILLS_DIR" ...`), otherwise ask for the `agent-skills` checkout path or ask the user to open it. Never edit a deployed copy under `.agents/skills/`.

## Catalog layout (`agent-skills`)

- `skills/<name>/` — **runtime bundle only** (deployed to consumers via APM):
  - `SKILL.md` (required)
  - `references/` (optional deeper docs loaded on demand)
  - `scripts/` (optional helper scripts)
  - `assets/` (optional static files used in output)
- `evals/<name>/` — **non-runtime evaluation files** (kept out of consumer installs):
  - `evals.json` (behavioral cases)
  - `files/` (optional fixture inputs)
  - `promptfooconfig.yaml` (optional on-demand Promptfoo A/B suite)
- `evals/triggers.promptfoo.yaml` — cross-skill trigger-routing suite.
- `apm.yml` & `marketplace.json` — catalog manifest and generated marketplace index.

## Authoring principles

1. **Concise is key.** Assume the agent is capable; include only non-obvious workflows, invariants, pitfalls, and exact commands that change behavior.
2. **Front-load triggers.** Put "Use when …" in the first ~60 characters of `description` (some harnesses truncate long descriptions) and add a crisp "Do not use for …" boundary.
3. **Standard, harness-neutral bundles.** Use Agent Skills frontmatter (`name`, `description`, optional `compatibility` and `metadata`). Avoid harness-specific syntax (`$skill`, `/skill`, or editor-specific tool names) and keep supporting links relative (`references/...`).
4. **Progressive disclosure.** Keep `SKILL.md` short and move detailed references, schemas, or large snapshots into `references/` with explicit cues telling the agent when to read them.
5. **Keep runtime bundles clean.** Never place eval fixtures, graders, or scratch files inside `skills/<name>/`; put them under `evals/<name>/`.

## Create or update a catalog skill

Run these commands in the `agent-skills` checkout (or via `task -d "$AGENT_SKILLS_DIR" ...`):

1. **Scaffold or open.** Run `task new NAME=<name>` to create `skills/<name>/SKILL.md` and `evals/<name>/evals.json` (or open existing files for an update).
2. **Write the skill and cases.** Draft `skills/<name>/SKILL.md` and any `references/`/`scripts/`. Add realistic behavioral cases to `evals/<name>/evals.json` when ready (empty `"evals": []` passes validation so drafts are not blocked).
3. **Run focused checks.** Run `task skill:check NAME=<name>` (validates frontmatter with `skills-ref`, checks relative Markdown links, and validates `evals/<name>/evals.json` and declared fixture paths).
4. **Catalog and enroll when ready.**
   - Add `- name: <name>` / `source: ./skills/<name>` under `marketplace.packages` in `apm.yml`, then run `task catalog:build` to refresh `marketplace.json`.
   - If `agent-skills` uses the skill during development, run `task dev:install NAME=<name>` to update `.agents/skills/` and `apm.lock.yaml`.
5. **Verify before committing.** Run `task format` and `task check` once for final integration.

To discover upstream skills, search with `skills find` (from the `mise`-installed `skills` CLI), then confirm the publisher, subdirectory, exact 40-character commit SHA, and license before cataloging with `task catalog:add -- <repo> --name <name> --subdir <path> --ref <sha>`, recording `license` in `apm.yml`, and running `task catalog:build`.

## Review sources

Use read-only inspection against `skills/<name>/` in the `agent-skills` checkout (never review a stale installed copy under `.agents/skills/`). Check frontmatter, trigger clarity, negative boundaries, relative links, bloat/redundancy, and alignment with `evals/<name>/`. Report concrete findings with file paths and suggested edits.

## Evaluate on demand

Read [the evaluation guide](references/evaluation.md) before authoring or running a Promptfoo suite. Never run model evaluations automatically during routine edits, hooks, or CI; run them only when explicitly requested.
