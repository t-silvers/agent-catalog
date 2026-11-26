# Proposal

## Why

`skills/my-skill-creator/` is supposed to be our opinionated, repo-aware skill-creator—combining the best authoring practices from `agentskills.io` and OpenAI's `skill-creator` with this catalog's actual infrastructure—but it currently lags behind what we just built and proved on `mise-usage` and `taskfile-authoring`:

1. **Missing opinionated infrastructure & funnel rules:** `SKILL.md` omits the single-funnel no-bypass rule (never dropping unreviewed public GitHub skill URLs or `npx skills add` directly into a consumer project's `apm.yml`), topic-split upstream docs (`scripts/update.sh` + `task update` + root-relative link rewriting + `biome.json` snapshot exclusions), excluding frontmatter-bearing `SKILL.md` from Biome formatting while linting it with `skills-ref`/`check-skill.py`/`skill-scanner`, symmetric soft handoffs between sibling skills, imperative cues for bundled `assets/`, OpenSpec + live A/B iteration loops, and publisher-prefixed upstream naming conventions.
2. **Stale evaluation docs and missing upstream references:** `references/evaluation.md` still describes shell API credentials and `promptfoo view` instead of `task eval`, `task eval:validate`, `task eval:view`, `evals/cli-provider.sh` (Google Ultra `agy` / OpenAI Pro `codex`), `transformVars` raw-wrapping (`{{...}}`), and prose-safe `llm-rubric` checks. `my-skill-creator` also has no `scripts/update.sh` snapshotting official `agentskills.io` and OpenAI `skill-creator` reference guides.
3. **No A/B evaluation suite:** `evals/my-skill-creator/` has only a single `evals.json` case and no 2-arm Promptfoo A/B suite verifying baseline-vs-skill lift.

## What Changes

- **Rewrite `skills/my-skill-creator/SKILL.md`** to guide opinionated skill authoring on this repo's infrastructure:
  - Enforce the catalog funnel: custom reusable skills and reviewed public skills pass through `agent-skills` (`apm.yml` -> `task catalog:build` -> `marketplace.json`) before reaching consumer projects; never bypass the catalog with unreviewed public URLs or `npx skills add` unless explicitly overridden. Keep single-repo domain skills local to their repo until reused.
  - Bake in proven authoring discipline: calibrate degrees of freedom (prose vs. parameterized examples vs. checklists/scripts/assets), write imperative cues for bundled `assets/` and symmetric soft sibling handoffs, put all triggers and negative boundaries in frontmatter `description` (no body `"When to Use"` section), keep `references/` flat (1 level) with a task-to-doc routing table, and exclude auxiliary clutter (`README.md`, `CHANGELOG.md`, `agents/openai.yaml`, `evals/`) from `skills/<name>/`.
  - Integrate repo workflows: `task new` for base scaffolding (`SKILL.md` + `evals.json`), opt-in `assets/` templates for upstream updaters and A/B suites (zero overlap with `task new`), `task skill:check` / `task scan` / `task check` (linting `SKILL.md` via `skills-ref`, `evals/check-skill.py`, and `skill-scanner` while excluding frontmatter-bearing `SKILL.md` from Biome formatting), upstream SHA/license/publisher-prefix cataloging conventions, explicit user consent before mutating `~/.config/...`, and OpenSpec (`explore` -> `propose` -> `apply` -> on-demand `task eval` -> `archive` + `sync-specs`) for nontrivial changes.
- **Add `skills/my-skill-creator/scripts/update.sh`** fetching 6 official upstream docs into `skills/my-skill-creator/references/` (`specification.md`, `best-practices.md`, `evaluating-skills.md`, `optimizing-descriptions.md`, `using-scripts.md` from `agentskills/agentskills`, rewriting root-relative links to `https://agentskills.io/...`, plus `openai-skill-creator.md` from `openai/skills` framed to defer Codex-specific steps to our harness-neutral workflow). Update hand-authored `skills/my-skill-creator/references/evaluation.md` and exclude fetched snapshots in `biome.json` while keeping `references/evaluation.md` and `assets/promptfooconfig.yaml` checked.
- **Bundle opt-in starter assets** (`skills/my-skill-creator/assets/update.sh` and `skills/my-skill-creator/assets/promptfooconfig.yaml`) cleanly separated from `task new`.
- **Add a 6-trap 2-arm Promptfoo A/B suite** (`evals/my-skill-creator/promptfooconfig.yaml`) and refreshed `evals/my-skill-creator/evals.json` covering source-vs-deployed review, clean harness-neutral bundles, no-catalog-bypass + upstream hygiene, topic-split `update.sh` + link rewrite + Biome excludes, soft sibling handoffs + A/B evals, and doc-routing selectivity.
- **Sync `openspec/specs/skill-authoring/spec.md`** so `On-demand Promptfoo evaluation` reflects the repo's current `task eval`, `task eval:validate`, `task eval:view`, and subscription-CLI (`evals/cli-provider.sh`) setup.

## Capabilities

### New Capabilities

- `my-skill-creator-skill`: Behavioral contract for the `my-skill-creator` Agent Skill covering catalog-funnel enforcement, opinionated harness-neutral authoring discipline, opt-in starter assets, topic-routed upstream + repo references, OpenSpec + on-demand A/B iteration workflow, and A/B evaluation coverage.

### Modified Capabilities

- `skill-authoring`: Update `On-demand Promptfoo evaluation` to reflect `task eval`, `task eval:validate`, `task eval:view`, and `evals/cli-provider.sh` subscription-CLI defaults alongside `task eval:run` and `task eval:triggers`.

## Impact

- `skills/my-skill-creator/SKILL.md`, `skills/my-skill-creator/scripts/update.sh`, `skills/my-skill-creator/references/*` (6 upstream snapshots + updated `evaluation.md`), `skills/my-skill-creator/assets/{update.sh,promptfooconfig.yaml}`
- `evals/my-skill-creator/promptfooconfig.yaml`, `evals/my-skill-creator/evals.json`
- `biome.json` (exclude fetched snapshots under `skills/my-skill-creator/references/*.md`, retain `references/evaluation.md`, include `assets/promptfooconfig.yaml`), `apm.lock.yaml` / `.agents/skills/my-skill-creator/` (via `task dev:install NAME=my-skill-creator`)
