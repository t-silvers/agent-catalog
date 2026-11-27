# Proposal: `add-documentation-skills-suite`

## Why

The catalog currently has no reusable skills for writing, structuring, or auditing software documentation, while `openai-harness-engineer` — written as an early development stub — triggers too broadly across unrelated documentation, testing, and repository tasks and collides with other skills. Adding a cohesive, collision-free suite of documentation skills built on Diátaxis, distilled MIT-0 templates from The Good Docs Project (TGDP), Google Developer Documentation Style Guide principles, and code-grounded survey workflows — while deprecating `openai-harness-engineer` — gives personal and public open-source projects sharp, composable documentation coverage without global context bloat or trigger collisions.

## What Changes

- **Add three custom, non-colliding documentation skills under `skills/` (with paired `evals/<name>/` datasets and 2-arm Promptfoo A/B suites):**
  - `technical-docs`: Posture-aware (personal/internal vs. public OSS) authoring, structuring, auditing, and rewriting of human-facing software documentation (`README`, quickstart, tutorial, how-to, concept/explanation, reference, troubleshooting, runbook, and optional changelog/release notes), synthesizing Diátaxis information architecture, distilled MIT-0 TGDP page patterns, Google Developer Documentation Style Guide 80/20 rules, Keep a Changelog, code-first truth/grounding rules, and conditional OpenSpec boundary rules.
  - `oss-community-docs`: Opt-in skill for public open-source repositories covering TGDP's MIT-0 community pack and standard OSS repository health files (`CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` plus response/incident/remediation records, `SECURITY.md`, `SUPPORT.md`, issue/bug-report and PR templates, `GOVERNANCE.md`, and SPDX license/attribution hygiene), keeping OSS boilerplate out of personal repositories.
  - `legacy-codebase-docs`: Code-first survey and reconstruction workflow for undocumented, stale, or untrusted repositories (survey-first inventory, code-over-prose evidence hierarchy including OpenSpec drift detection, dead-vs-dormant-vs-live verification, quirks/defects separation, and a coverage ledger that hands off page craft to `technical-docs`).
- **Catalog two reviewed upstream specialist skills in `apm.yml` (pinned to exact 40-character commit SHAs with SPDX licenses):**
  - `wshobson-adr`: `wshobson/agents` (`plugins/documentation-generation/skills/architecture-decision-records`, commit `c96b5f6552dba32e4492307493ee613581430715`, `MIT`) for Architecture Decision Records (ADRs) and deprecation RFCs.
  - `getsentry-agents-md`: `getsentry/skills` (`skills/agents-md`, commit `a582c51ee29d0f35e6ac321340796f77d43da733`, `Apache-2.0`) for concise `AGENTS.md` / `CLAUDE.md` maintenance.
- **Publish two pure, public-only, hook-free meta-bundles under `plugins/`:**
  - `plugins/docs/apm.yml`: Personal/internal repository documentation bundle (`technical-docs`, `legacy-codebase-docs`, `wshobson-adr`, `getsentry-agents-md`).
  - `plugins/oss-docs/apm.yml`: Public open-source repository documentation bundle (the four skills above plus `oss-community-docs`).
- **BREAKING — Deprecate and remove `openai-harness-engineer`:** Remove `skills/openai-harness-engineer/`, `evals/openai-harness-engineer/`, its `apm.yml` (`devDependencies.apm` and `marketplace.packages`), `marketplace.json`, `apm.lock.yaml`, `.agents/skills/openai-harness-engineer/`, `skills/README.md`, and `evals/triggers.promptfoo.yaml` entries, and update the soft-handoff line in `skills/test-and-ci-scoping/SKILL.md` to reference repository conventions / `getsentry-agents-md` instead.
- **Refresh cross-skill routing evals and catalog artifacts:** Update `evals/triggers.promptfoo.yaml` with positive and near-miss trigger cases for `technical-docs`, `oss-community-docs`, and `legacy-codebase-docs` (removing `openai-harness-engineer`), regenerate `marketplace.json` via `task catalog:build`, enroll the three new authored skills in `devDependencies.apm` via `task dev:install`, and update `skills/README.md`.

## Capabilities

### New Capabilities

- `technical-docs-skill`: Posture-aware (personal/internal vs. public OSS) technical documentation authoring, Diátaxis information architecture, distilled TGDP page conventions, Google editorial style, code-first truth grounding, conditional OpenSpec boundaries, and Promptfoo A/B evaluation contract for `technical-docs`.
- `oss-community-docs-skill`: Opt-in public open-source repository community, governance, security, and template authoring workflow (TGDP community pack, OSS health files, SPDX hygiene, and sibling handoffs) and Promptfoo A/B evaluation contract for `oss-community-docs`.
- `legacy-codebase-docs-skill`: Code-first documentation archaeology workflow (survey inventory, evidence hierarchy with OpenSpec drift surfacing, dead-vs-live verification, coverage ledger, and sibling handoff to `technical-docs`) and Promptfoo A/B evaluation contract for `legacy-codebase-docs`.

### Modified Capabilities

- `skill-consumption`: Catalog `technical-docs`, `oss-community-docs`, `legacy-codebase-docs`, `wshobson-adr`, `getsentry-agents-md`, and pure meta-bundles `plugins/docs/apm.yml` and `plugins/oss-docs/apm.yml`, while removing deprecated `openai-harness-engineer` from the published marketplace.

## Impact

- **Files added:**
  - `skills/technical-docs/` (`SKILL.md`, flat `references/*.md`), `evals/technical-docs/` (`evals.json`, `promptfooconfig.yaml`)
  - `skills/oss-community-docs/` (`SKILL.md`, flat `references/*.md`), `evals/oss-community-docs/` (`evals.json`, `promptfooconfig.yaml`)
  - `skills/legacy-codebase-docs/` (`SKILL.md`, flat `references/*.md`), `evals/legacy-codebase-docs/` (`evals.json`, `promptfooconfig.yaml`)
  - `plugins/docs/apm.yml`, `plugins/oss-docs/apm.yml`
- **Files removed:**
  - `skills/openai-harness-engineer/`
  - `evals/openai-harness-engineer/`
- **Files modified:**
  - `apm.yml`, `marketplace.json` (generated via `task catalog:build`), `apm.lock.yaml` (updated via `apm install` / `task dev:install`)
  - `skills/README.md`, `skills/test-and-ci-scoping/SKILL.md`
  - `evals/triggers.promptfoo.yaml`
- **Downstream consumers:** Repositories currently referencing `openai-harness-engineer` must remove it and may replace it with `getsentry-agents-md`, `technical-docs`, or the `docs` / `oss-docs` meta-bundles. Projects declaring the `agent-skills` marketplace alias can install individual skills or `plugins/docs` / `plugins/oss-docs` with deterministic `apm install --frozen`.
- **Out of scope:** Migrating residual `openai-harness-engineer` items (layered domain linters, per-worktree app observability, or Symphony `WORKFLOW.md` orchestration) into new skills; modifying downstream consumer repositories or external OpenSpec stores; fetching raw unpruned TGDP markdown snapshots via `scripts/update.sh`.
