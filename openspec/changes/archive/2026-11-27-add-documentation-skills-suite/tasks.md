# Tasks

## 1. Deprecate and remove `openai-harness-engineer`

- [x] 1.1 Delete `skills/openai-harness-engineer/` and `evals/openai-harness-engineer/`, remove `openai-harness-engineer` from `apm.yml` (`devDependencies.apm` and `marketplace.packages`), `skills/README.md`, and `evals/triggers.promptfoo.yaml`, and update the soft-handoff line in `skills/test-and-ci-scoping/SKILL.md` to reference repository conventions / `getsentry-agents-md`; verify `rg "openai-harness-engineer" skills/ evals/ apm.yml` returns no matches and `task skill:check NAME=test-and-ci-scoping` passes.

## 2. Author `technical-docs` skill and evaluation suite

- [x] 2.1 Scaffold `skills/technical-docs/` and `evals/technical-docs/` via `task new NAME=technical-docs`, author `skills/technical-docs/SKILL.md` and flat `references/page-templates.md`, `references/style-and-grounding.md`, and `references/audit-and-ia.md` covering posture detection (personal vs. OSS), Diátaxis IA, distilled MIT-0 TGDP templates + Keep a Changelog, Google Style Guide 80/20 + truth grounding, conditional OpenSpec boundaries, and symmetric sibling handoffs; verify `skills-ref validate skills/technical-docs` passes.
- [x] 2.2 Author `evals/technical-docs/evals.json` and `evals/technical-docs/promptfooconfig.yaml` (preserving `transformVars` raw-wrapper for `SKILL.md` and covering personal-vs-OSS pruning, Diátaxis splitting, code-first truth + OpenSpec boundaries, TGDP procedure/troubleshooting structure, and paraphrased `doc-routing-selectivity`), and add positive/near-miss routing cases to `evals/triggers.promptfoo.yaml`; verify `task skill:check NAME=technical-docs` and `task eval:validate` pass offline.

## 3. Author `oss-community-docs` skill and evaluation suite

- [x] 3.1 Scaffold `skills/oss-community-docs/` and `evals/oss-community-docs/` via `task new NAME=oss-community-docs`, author `skills/oss-community-docs/SKILL.md` and flat `references/community-templates.md` and `references/governance-and-security.md` covering public-OSS gating, scale calibration, distilled MIT-0 TGDP community artifacts (`CONTRIBUTING.md`, bug/issue & PR templates, `SUPPORT.md`, `CODE_OF_CONDUCT.md` + optional response/incident/remediation records), `SECURITY.md`, `GOVERNANCE.md`, SPDX license hygiene, non-fabrication contact rules, conditional OpenSpec boundaries, and sibling handoffs; verify `skills-ref validate skills/oss-community-docs` passes.
- [x] 3.2 Author `evals/oss-community-docs/evals.json` and `evals/oss-community-docs/promptfooconfig.yaml` (covering scale calibration, non-fabrication of maintainer contacts/commands, personal-vs-OSS gating, and paraphrased `doc-routing-selectivity`), and add positive/near-miss routing cases to `evals/triggers.promptfoo.yaml`; verify `task skill:check NAME=oss-community-docs` and `task eval:validate` pass offline.

## 4. Author `legacy-codebase-docs` skill and evaluation suite

- [x] 4.1 Scaffold `skills/legacy-codebase-docs/` and `evals/legacy-codebase-docs/` via `task new NAME=legacy-codebase-docs`, author standalone `skills/legacy-codebase-docs/SKILL.md` and flat `references/survey-and-evidence.md` and `references/coverage-ledger.md` covering survey-first inventory, depth-per-surface budgeting, code-over-spec evidence hierarchy with OpenSpec drift reporting, dead/dormant/live verification, quirks-vs-docs separation, coverage ledger with `[source wanted: ...]` markers, and symmetric handoff to `technical-docs`; verify `skills-ref validate skills/legacy-codebase-docs` passes.
- [x] 4.2 Author `evals/legacy-codebase-docs/evals.json` and `evals/legacy-codebase-docs/promptfooconfig.yaml` (covering survey-first planning, code-over-spec drift surfacing, dead-vs-dormant classification with quirks separation, coverage-ledger gap markers, and paraphrased `doc-routing-selectivity`), and add positive/near-miss routing cases to `evals/triggers.promptfoo.yaml`; verify `task skill:check NAME=legacy-codebase-docs` and `task eval:validate` pass offline.

## 5. Catalog upstream specialists, publish meta-bundles, and update docs

- [x] 5.1 Register `technical-docs`, `oss-community-docs`, and `legacy-codebase-docs` under `marketplace.packages` and `devDependencies.apm` in `apm.yml`, catalog pinned upstream entries `wshobson-adr` (`https://github.com/wshobson/agents`, `subdir: plugins/documentation-generation/skills/architecture-decision-records`, `ref: c96b5f6552dba32e4492307493ee613581430715`, `license: MIT`) and `getsentry-agents-md` (`https://github.com/getsentry/skills`, `subdir: skills/agents-md`, `ref: a582c51ee29d0f35e6ac321340796f77d43da733`, `license: Apache-2.0`), and update `skills/README.md` with the three new authored skills; verify `task browse` lists all five documentation skills and excludes `openai-harness-engineer`.
- [x] 5.2 Create pure, hook-free meta-bundles `plugins/docs/apm.yml` (4 skills: `technical-docs`, `legacy-codebase-docs`, `wshobson-adr`, `getsentry-agents-md`) and `plugins/oss-docs/apm.yml` (the 4 skills plus `oss-community-docs`), register both under `marketplace.packages` in `apm.yml`, run `task catalog:build` to regenerate `marketplace.json`, and refresh local dev deployments (`apm install` / `task dev:install`) so `apm.lock.yaml` and `.agents/skills/` drop `openai-harness-engineer` and install the three new authored skills; verify `marketplace.json` and `apm.lock.yaml` contain zero `openai-harness-engineer` entries.

## 6. Integration verification

- [x] 6.1 Run `task format`, `task scan` (confirming zero `high`-severity findings and zero trigger-overlap warnings across all authored skills), `task eval:validate`, and `task check` (Biome, catalog checks, all skill checks, `skill-scanner`, `openspec validate --all --strict`, `apm audit --ci`), verifying every offline check passes with zero model calls and zero VM creation.

## Workflow follow-up

- Run live on-demand Promptfoo A/B and cross-skill trigger evaluations (`task eval:run NAME=<skill>` and `task eval:triggers`) only when explicitly requested by the maintainer.
- Archive the change (`openspec archive`) and sync delta specs after implementation and review are complete.
- Push `agent-skills` and refresh any downstream consumer repositories (`task project:outdated` / `task project:update`) that previously installed `openai-harness-engineer` or want `plugins/docs` / `plugins/oss-docs`.
