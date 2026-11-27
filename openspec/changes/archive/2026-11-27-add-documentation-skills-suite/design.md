# Design: `add-documentation-skills-suite`

## Context

See [proposal.md](proposal.md) for motivation and scope. `agent-skills` distributes runtime bundles under `skills/<name>/`, keeps evaluations strictly under `evals/<name>/`, publishes pinned upstream skills and pure hook-free meta-bundles (`plugins/<bundle>/apm.yml`) via root `apm.yml` -> `marketplace.json` (`task catalog:build`), and verifies everything offline via `task check` with zero model calls or VMs.

Existing authored skills (`mise-usage`, `modal`, `my-skill-creator`, `taskfile-authoring`, `test-and-ci-scoping`) rely on crisp, non-overlapping trigger descriptions enforced by `evals/triggers.promptfoo.yaml` and `skill-scanner --check-overlap`. `openai-harness-engineer` currently violates that boundary by claiming broad repository docs, linters, and verification work that collides with `test-and-ci-scoping` and documentation tasks.

## Goals / Non-Goals

**Goals:**

- Deliver three standalone, harness-neutral custom documentation skills (`technical-docs`, `oss-community-docs`, `legacy-codebase-docs`) with zero trigger overlap among themselves, existing catalog skills, or OpenSpec workflows.
- Make personal-versus-public-OSS repository posture first-class so personal repos stay free of OSS governance boilerplate while public OSS repos can opt in cleanly.
- Synthesize Diátaxis information architecture, distilled MIT-0 templates from The Good Docs Project (`gitlab.com/tgdp/templates`), Google Developer Documentation Style Guide 80/20 rules, Keep a Changelog, and code-first truth/survey discipline (inspired by MIT `riekelt/technical-writer`) without inheriting upstream cross-skill coupling or boilerplate bloat.
- Catalog two standalone reviewed upstream specialists (`wshobson-adr`, `getsentry-agents-md`) and expose two flat, pure meta-bundles (`plugins/docs/apm.yml`, `plugins/oss-docs/apm.yml`).
- Cleanly remove deprecated `openai-harness-engineer` and all references to it in the same change.

**Non-Goals:**

- Replacing residual `openai-harness-engineer` topics (layered domain boundary linters, per-worktree app observability, or Symphony `WORKFLOW.md` orchestration) with new skills.
- Adding `scripts/update.sh` raw-snapshot fetchers for TGDP templates or introducing any new CLI dependencies or helper scripts.
- Modifying downstream consumer repositories or external OpenSpec stores.

## Decisions

### 1. Three custom skills partitioned by job & trigger boundary (plus two standalone upstream skills)

- **Decision:** Split custom authoring into `technical-docs` (everyday authoring/auditing/rewriting), `oss-community-docs` (public OSS community/governance/security files), and `legacy-codebase-docs` (repo-wide documentation reconstruction from code), paired with cataloged upstream `wshobson-adr` (MIT, `c96b5f6552dba32e4492307493ee613581430715`) and `getsentry-agents-md` (Apache-2.0, `a582c51ee29d0f35e6ac321340796f77d43da733`).
- **Rationale:**
  - Combining templates, Diátaxis IA, and Google style inside `technical-docs` prevents two general docs skills from fighting over every *"write or improve docs"* prompt.
  - Separating `oss-community-docs` aligns with APM's per-repo installation model: personal/internal repos never load OSS governance context, while `technical-docs` stays posture-aware for shared files like `README.md`.
  - Separating `legacy-codebase-docs` isolates the multi-surface survey/evidence/ledger campaign from single-page authoring.
  - `wshobson-adr` and `getsentry-agents-md` are genuinely standalone, permissively licensed, narrow-trigger upstream skills.
- **Alternatives considered:**
  - *Cataloging `riekelt/technical-writer` specialists directly:* Rejected because every specialist in that repo declares `REQUIRED BACKGROUND: technical-writing` and cross-references `references/truth.md` in its base skill, whose broad trigger and `writing-design-docs`/`writing-issues` routing collide with OpenSpec and `technical-docs`. Instead, its MIT truth-grounding and legacy-survey concepts are adapted cleanly into standalone skills.
  - *Cataloging `wondelai/skills@technical-documentation` alongside a custom TGDP skill:* Rejected because its 21.5 KB catch-all *"any documentation work"* trigger would directly collide with `technical-docs`.
  - *Splitting `technical-docs` into separate structure and style skills:* Rejected due to trigger ambiguity on prompts requiring both structure and prose polish.

### 2. Distilled, posture-aware TGDP references over raw `scripts/update.sh` snapshots

- **Decision:** Author concise, flat 1-level `references/*.md` files distilled from TGDP's MIT-0 templates/guides rather than fetching raw TGDP files with `scripts/update.sh`.
- **Rationale:** Raw TGDP templates (60–150 lines of `{curly-bracket}` prompts) and guides (150–300 lines of human prose) assume public OSS defaults and encourage verbose LLM padding. Documentation structures evolve slowly compared to CLI tools like `mise` or Go Task, so curated, pruned references avoid unnecessary updater scripts (preferring existing tools over new helper scripts) and keep runtime token footprint small. Each reference notes its upstream MIT-0 / MIT source attribution for future manual refreshes.
- **Alternatives considered:** Copying `assets/update.sh` from `my-skill-creator` to fetch raw GitLab markdown snapshots — rejected due to boilerplate drag, OSS bias in raw README/changelog templates, and link-rewriting maintenance across 28 upstream folders.

### 3. Conditional OpenSpec boundary rules (portable, standalone-first)

- **Decision:** Encode lightweight conditional rules (*"When `openspec/` is present in the target repository..."*) inside all three custom skills: never edit `openspec/`, never create competing planning trees (`docs/product-specs/`, `docs/specs/`, `docs/rfcs/`, `docs/exec-plans/`), never copy `SHALL`/`WHEN-THEN` boilerplate into user prose, treat running code/tests as higher truth than `openspec/specs/` while surfacing drift, exclude unshipped `openspec/changes/` from current-behavior docs, and keep change-scoped `design.md` distinct from durable ADRs (`wshobson-adr`).
- **Rationale:** Protects OpenSpec repositories from duplicate trees and stale/unshipped leaks while keeping all skills strictly portable to non-OpenSpec repos and free of hardcoded private paths.

### 4. Flat 1-level bundle layouts & reference routing

Each custom skill uses a lean `SKILL.md` plus 2–3 flat `references/*.md` files routed by a single task-to-doc table:

- `skills/technical-docs/`:
  - `SKILL.md` — posture detection, Diátaxis compass, authoring/audit workflow, OpenSpec boundaries, symmetric soft handoffs, routing table.
  - `references/page-templates.md` — distilled personal-vs-OSS README, quickstart, tutorial, how-to (`Overview`, `Before you start`, verb-led steps <= 10/section, `See also`), concept, table-first reference, `Symptom`/`Cause`/`Solution` troubleshooting, runbook, release notes, and Keep a Changelog.
  - `references/style-and-grounding.md` — distilled Google Style Guide 80/20 (second person, active voice, present tense, condition-before-action, sentence case, first-use acronyms, kebab-case filenames, anti-LLM-filler rules) and code-first truth/sourcing rules.
  - `references/audit-and-ia.md` — Diátaxis anti-mixing audit, splitting tangled docs, categorized `docs/` tree (`docs/concepts/`, `docs/how-to/`, `docs/reference/`, `docs/troubleshooting.md`), and mechanical link/format hygiene.
- `skills/oss-community-docs/`:
  - `SKILL.md` — public-OSS gating, scale calibration, non-fabrication contact/workflow rules, OpenSpec boundary, symmetric soft handoffs, routing table.
  - `references/community-templates.md` — distilled TGDP MIT-0 `CONTRIBUTING.md`, bug-report/issue & PR templates, `SUPPORT.md`.
  - `references/governance-and-security.md` — `SECURITY.md`, `CODE_OF_CONDUCT.md` (+ optional TGDP response/incident/remediation records), `GOVERNANCE.md`, SPDX license and attribution hygiene.
- `skills/legacy-codebase-docs/`:
  - `SKILL.md` — standalone survey-first workflow, evidence hierarchy, dead/dormant/live proofs, quirks separation, coverage ledger, symmetric handoff to `technical-docs`, routing table.
  - `references/survey-and-evidence.md` — surface inventory checklist, depth-per-surface tiers, evidence hierarchy + OpenSpec drift reporting, dead/dormant/live verification, quirks-vs-docs split.
  - `references/coverage-ledger.md` — coverage ledger format, `[source wanted: ...]` markers, drift anchors, and incremental reconstruction sequencing.

### 5. Flat, pure `plugins/` meta-bundles (`docs` and `oss-docs`)

- **Decision:** Add two pure, public-only, hook-free meta-bundles matching `plugins/genomics/apm.yml` and `plugins/scientific-literature/apm.yml`:
  - `plugins/docs/apm.yml`: `technical-docs`, `legacy-codebase-docs`, `wshobson-adr`, `getsentry-agents-md`.
  - `plugins/oss-docs/apm.yml`: `technical-docs`, `legacy-codebase-docs`, `wshobson-adr`, `getsentry-agents-md`, `oss-community-docs`.
- **Rationale:** Listing all 5 skills directly in `plugins/oss-docs/apm.yml` avoids nested meta-bundle resolution edge cases and directly matches the existing `skill-consumption` contract (`{ name: <skill>, marketplace: agent-skills }`, zero duplicated SHAs).

### 6. Verification strategy (smallest sufficient offline checks)

- During authoring of each custom skill: run `task skill:check NAME=<name>` (frontmatter, relative links, `evals.json`).
- After updating `evals/` and `plugins/` and removing `openai-harness-engineer`: run `task eval:validate`, `task scan` (specifically verifying `skill-scanner --check-overlap` reports zero trigger-overlap warnings across the new documentation skills and existing catalog skills), `task catalog:build`, `task format`, and a single final `task check` (covering Biome, catalog checks, all skills, `skill-scanner`, `openspec validate --all --strict`, and `apm audit --ci`).
- Zero VMs, zero network/keychain dependencies in checks, and zero live model calls unless explicitly requested post-apply via `task eval:run` / `task eval:triggers`.

## Risks / Trade-offs

- **Trigger boundary between `technical-docs`, `oss-community-docs`, and `legacy-codebase-docs`** -> Mitigated with front-loaded `"Use when ..."` / `"Do not use for ..."` descriptions, symmetric soft handoffs, `skill-scanner --check-overlap`, and explicit cross-skill routing assertions in `evals/triggers.promptfoo.yaml`.
- **Breaking removal of `openai-harness-engineer` for existing downstream lockfiles** -> Mitigated by noting the removal clearly in `proposal.md` and replacing the single internal soft-handoff in `skills/test-and-ci-scoping/SKILL.md`; downstream repos update cleanly via `task project:outdated` / manual `apm.yml` swap to `getsentry-agents-md` or `plugins/docs`.
- **Distilled TGDP references drifting from future upstream TGDP releases** -> Acceptable trade-off because core documentation structures change slowly; upstream source URLs and MIT-0 provenance are recorded in references for periodic manual review.

## Migration Plan

1. Remove `skills/openai-harness-engineer/` and `evals/openai-harness-engineer/`, remove `openai-harness-engineer` from `apm.yml`, `skills/README.md`, and `evals/triggers.promptfoo.yaml`, and update `skills/test-and-ci-scoping/SKILL.md` line 43.
2. Scaffold and author `technical-docs`, `oss-community-docs`, and `legacy-codebase-docs` (plus their `evals/<name>/` suites) using `task new NAME=<name>`.
3. Register the three authored skills, two pinned upstream skills (`wshobson-adr`, `getsentry-agents-md`), and two meta-bundles (`plugins/docs`, `plugins/oss-docs`) in `apm.yml`, then regenerate `marketplace.json` (`task catalog:build`) and refresh dev deployments (`apm install` / `task dev:install` — removing `.agents/skills/openai-harness-engineer/` cleanly via APM lock refresh).
4. Run `task format` and `task check` once for final offline verification; run on-demand live Promptfoo evals only when explicitly requested by the user.
