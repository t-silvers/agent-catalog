---
name: skill-manager
description: Use when equipping a consumer project with APM skills or meta-bundles from t-silvers/agent-skills, editing project apm.yml, running apm install/update/audit/export-patch, or graduating a repo-local skill into the catalog. Do not use for authoring, reviewing, or evaluating skills inside agent-skills itself.
metadata:
  author: t-silvers
  version: "0.1.0"
---

# Skill Manager (APM Consumer Workflow)

Equip consumer repositories with vetted skills and meta-bundles from `t-silvers/agent-skills` declaratively, keeping lockfiles portable and global context lean.

## Declarative Project Installs

1. **Edit `apm.yml` directly**, declaring `targets: [antigravity, codex]`, the `agent-skills` marketplace (`source: t-silvers/agent-skills`), and `dependencies.apm` entries as `{ name: <skill-or-bundle>, marketplace: agent-skills }`.
2. **Run bare `apm install`** in the project root, then commit `apm.yml` and `apm.lock.yaml`.
3. **Never run positional `apm install <pkg>@agent-skills`:** APM `v0.39.2` omits `marketplaces:` and writes resolved raw or machine-local `file://` URLs into `apm.yml`, breaking CI and fresh clones.
4. **Restore and verify deterministically:** Use `apm install --frozen` and `apm audit --ci` in fresh clones and CI. Before refreshing after a catalog removal, run `apm prune` before `apm update --yes`.
5. **Never bypass the catalog:** Do not drop unreviewed public GitHub skill URLs into project `apm.yml` or run `npx skills add` unless the user explicitly overrides this rule.

## Coarse Stack Bundles (`MAX_SKILLS=5`)

Prefer coarse `plugins/` meta-bundles over listing skills one by one, while keeping total deployed `.agents/skills/` entries lean (check with `task -d <agent-skills> skill:lint PROJECT="$PWD"`, soft cap `MAX_SKILLS=5`):

- **Core & Python:** `dev-baseline` (for mise+Taskfile+CI repos: `mise-usage`, `taskfile-authoring`, `test-and-ci-scoping`), `astral` (`astral-uv`, `astral-ty`), `docs` (3), `oss-docs` (4).
- **Data & Containers:** `dbt` (4), `dbt-platform` (5), `docker` (4), `docker-sandboxes` (3), `docker-agent` (3).
- **Formal & Science:** `lean` (4), `mathlib` (5), `scientific-literature` (7), `genomics` (15).
- **Opt-in specialists only:** Keep niche or quarantined skills (`untitled-data-dlt*`, `colima`, `dagster-expert`, `docker-docs`) unbundled and cherry-picked only when needed.

## Global Scope & Zero Duplicate Roles

- Keep `~/.apm/apm.yml` restricted strictly to day-0 global control-plane skills (`skill-manager` and `project-kickoff`; bootstrap via `task skills:bootstrap` in `agent-stack`).
- **Never install `roles` or domain bundles globally via APM:** Antigravity loads roles via its native `agent-roles` plugin and Codex loads them via `~/.agents/skills/` symlinks; personal OAuth/hosted MCPs stay in GUI harness plugins.
- Treat `~/.apm/` and `~/.config/` as read-only unless the user explicitly consents before any global edit.

## Local Patches, Graduation & Handoffs

- **Export edits to cataloged skills:** Run `apm export-patch` from the project root instead of maintaining ad-hoc edits inside `.agents/skills/`.
- **Graduate a proven repo-local skill:** Run `task -d <agent-skills> skill:promote SRC="$PWD/.agents/skills/<name>"` (pass an absolute path when using `task -d`), then add it to `agent-skills/apm.yml` and run `task catalog:build`.
- **Author, review, evaluate, or vet upstream skills inside `agent-skills`:** Follow `my-skill-creator` when available; otherwise follow `agent-skills/README.md`.
