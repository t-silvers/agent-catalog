# Spec Delta

## ADDED Requirements

### Requirement: Curate documentation skills and posture-scoped meta-bundles

`apm.yml` SHALL catalog authored skills `technical-docs`, `oss-community-docs`, and `legacy-codebase-docs`, plus pinned upstream skills `wshobson-adr` (`wshobson/agents`, `c96b5f6552dba32e4492307493ee613581430715`, `MIT`) and `getsentry-agents-md` (`getsentry/skills`, `a582c51ee29d0f35e6ac321340796f77d43da733`, `Apache-2.0`), exposing pure meta-bundles `plugins/docs/apm.yml` (4 personal/internal skills) and `plugins/oss-docs/apm.yml` (all 5 skills including `oss-community-docs`).

#### Scenario: Install personal documentation bundle without OSS community boilerplate

- **WHEN** a downstream project with the `agent-skills` marketplace alias installs `{ name: docs, marketplace: agent-skills }`
- **THEN** APM resolves `technical-docs`, `legacy-codebase-docs`, `wshobson-adr`, and `getsentry-agents-md` under `.agents/skills/` without installing `oss-community-docs` or any hook files

#### Scenario: Install public open-source documentation bundle or cherry-pick one skill

- **WHEN** a public repository installs `{ name: oss-docs, marketplace: agent-skills }` or cherry-picks `{ name: technical-docs, marketplace: agent-skills }`
- **THEN** APM resolves all five documentation skills for `oss-docs` (or only `technical-docs` when cherry-picked) from single-source `apm.yml` and `marketplace.json` definitions with deterministic `apm install --frozen` hashes

### Requirement: Remove deprecated openai-harness-engineer from catalog

The catalog SHALL remove `openai-harness-engineer` from `skills/`, `evals/`, `apm.yml`, `marketplace.json`, `apm.lock.yaml`, `skills/README.md`, and `evals/triggers.promptfoo.yaml`, and update `skills/test-and-ci-scoping/SKILL.md` so no authored skill or catalog artifact references `openai-harness-engineer`.

#### Scenario: Catalog verification after removing openai-harness-engineer

- **WHEN** the maintainer runs `task catalog:build` and `task check`
- **THEN** `marketplace.json`, `apm.yml`, `apm.lock.yaml`, `evals/triggers.promptfoo.yaml`, and `skills/` contain zero references to `openai-harness-engineer`, and `task check` exits zero offline
