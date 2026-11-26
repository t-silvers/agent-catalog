# Tasks: `science-skills-and-plugin-bundles`

## 1. Catalog Validation & Formatting Support for `plugins/`

- [x] 1.1 Update `catalog:check` in `Taskfile.yml` so local `marketplace.packages` entries pass when either `<source>/SKILL.md` exists or (`<source>/apm.yml` exists with neither `<source>/SKILL.md` nor `<source>/.apm`), keeping the check on a single offline, store-optional line per `taskfile-authoring`, and verify `biome ci Taskfile.yml` passes.
- [x] 1.2 Add `plugins/*/apm.yml` to `files.includes` in `biome.json`, and verify `biome ci biome.json` passes.

## 2. Science Skill Catalog Entries & Pure Meta-Bundles

- [x] 2.1 Add the 23 curated `google-deepmind/science-skills` entries listed in `design.md` (8 literature/trials/FDA/epigraphy skills including `science-predictingthepast`, plus 15 genomics skills; pinned to `370f8f33e5bb27dffe8289ea9bdec436686613ce`, `license: Apache-2.0`, excluding `uv`, `credentials`, and `workflow_skill_creator`) in alphabetical order under `marketplace.packages` in `apm.yml`, and verify `task browse` lists all 23 `science-*` names.
- [x] 2.2 Create pure, public-only, hook-free, target-agnostic meta-bundles `plugins/scientific-literature/apm.yml` (8 `marketplace: agent-skills` dependencies) and `plugins/genomics/apm.yml` (15 `marketplace: agent-skills` dependencies) with no `SKILL.md` or `.apm/` directories, register `genomics` (`source: ./plugins/genomics`) and `scientific-literature` (`source: ./plugins/scientific-literature`) in root `apm.yml`, run `task catalog:build` to regenerate `marketplace.json`, and verify `biome ci apm.yml plugins/*/apm.yml` and `apm pack --offline --dry-run` pass.
- [x] 2.3 Verify transitive bundle resolution directly in an isolated temporary directory outside the repo by configuring `targets: [antigravity, codex]` and `marketplaces` (`name: agent-skills`) against this checkout's `./apm.yml`, running `apm install` for `scientific-literature` and `genomics`, confirming all 8 + 15 expected skills deploy cleanly under `.agents/skills/` (with none of `uv`, `credentials`, or `workflow_skill_creator`, and zero hook files emitted under `.codex/`), and confirming `apm install --frozen` replays cleanly after clearing `.agents/` and `apm_modules/`.

## 3. Documentation & `my-skill-creator` Boundary Updates

- [x] 3.1 Update `README.md` (standalone-first with no hardcoded `agent-stack/` paths: Mermaid `Catalog flow` diagram, bundle installation example, two-layer public-bundle + private-package model with zero embedded tokens, and AGY GUI Plugins vs. `agent-skills` Catalog boundary), `docs/workflow-reference.md` (consumer `agent-skills` alias requirement, two-layer public + private pattern, personal GUI plugin guidance for `parallel`/`notion`, `uv`/env-var notes for science skills, and brief store-optional note on `openspec/config.yaml` referencing `agent-stack-specs`), and `AGENTS.md` (add `plugins/<name>/` to Repository Map), and verify `biome ci README.md docs/workflow-reference.md AGENTS.md` passes.
- [x] 3.2 Update `skills/my-skill-creator/SKILL.md` to document pure, public-only, hook-free, target-agnostic `plugins/<bundle>/apm.yml` meta-bundles (contrasting them with forbidden HYBRID `apm.yml` coupling inside `skills/<name>/`) and the personal GUI MCP plugins vs. `agent-skills` catalog boundary; run `task dev:install NAME=my-skill-creator` to sync `.agents/skills/my-skill-creator/` and `apm.lock.yaml`, and verify `task skill:check NAME=my-skill-creator` and `task scan` pass.

## 4. Final Integration Verification

- [x] 4.1 Run `task format`, `task check` (Biome, `catalog:check`, all skill checks, `skill-scanner`, `openspec validate --all --strict`, `apm audit --ci`), and `apm pack --check-clean`, confirming everything exits zero strictly offline with zero model calls, zero VMs, zero keychain secrets, and no external OpenSpec store dependency.

## Workflow follow-up

- Push `main` once committed so remote `source: t-silvers/agent-skills` consumers can resolve the new entries and meta-bundles.
- Summarize the final `plugins/` bundle names and manifest format after apply so `skill-distribution-contract` in `agent-stack-specs` and any downstream stack adoption can be updated separately.
- Manually disable or uninstall the global Antigravity GUI plugins `genomics`, `scientific-literature`, and `science-overview` (dropping 30 global skills) while keeping `parallel` always on and `notion` toggled on demand.
- Archive `science-skills-and-plugin-bundles` and sync delta specs (`openspec-archive-change`) once implementation is verified.
