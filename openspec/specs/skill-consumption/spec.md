# skill-consumption Specification

## Purpose

Equip downstream projects with authored and reviewed upstream skills from this APM marketplace with portable, reproducible frozen restores.

## Requirements

### Requirement: Publish a portable marketplace catalog

`apm.yml` SHALL declare all qualified local skills (including `modal` at `./skills/modal`), local pure meta-bundles (`./plugins/<bundle>`), and reviewed upstream skills (with repository, subdirectory, full commit SHA, and license) under `marketplace.packages`. `task catalog:build` SHALL run `apm pack` to generate root `marketplace.json` so downstream projects can declare `t-silvers/agent-skills` as a Git-backed marketplace and restore selections portably with `apm install --frozen`.

#### Scenario: Equip a project from the published marketplace

- **WHEN** a project declares `t-silvers/agent-skills` under `marketplaces` and selects skills under `dependencies.apm`
- **THEN** `apm install` deploys only runtime files under `.agents/skills/` and records Git-resolvable entries in `apm.lock.yaml` so `apm install --frozen` succeeds on fresh clones without a local copy of this repository.

#### Scenario: Downstream benchmark or lab repository consumes `modal` from `agent-skills`

- **WHEN** a sibling repository such as `agent-lab` or `agent-bench` lists `{ name: modal, marketplace: agent-skills }` in `apm.yml` and runs `apm install`
- **THEN** APM installs only `skills/modal/` runtime files into `.agents/skills/modal/` and records a reproducible lockfile entry without invoking `modal skills install` in the downstream repo.

### Requirement: Manage and browse catalog entries

The library SHALL expose `task catalog:browse` (alias `browse`) to list `apm.yml` entries, `task marketplace:browse NAME=<alias>` to inspect a registered marketplace, and `task catalog:add` / `task catalog:remove` to manage upstream entries without mutating library dev deployments.

#### Scenario: Preview local catalog edits

- **WHEN** the maintainer edits `apm.yml` and runs `task browse`
- **THEN** the listing reflects the checkout's current `marketplace.packages` immediately without requiring user-level registration.

### Requirement: Install or uninstall a skill into a selected project

The library SHALL expose `task project:install` (alias `install`) and `task project:uninstall` (alias `uninstall`) accepting `NAME` and `PROJECT`, forwarding extra arguments after `--` to APM.

#### Scenario: Install and remove one skill in a sibling project

- **WHEN** the maintainer runs `task install NAME=<skill> PROJECT=<dir>` and later `task uninstall NAME=<skill> PROJECT=<dir>`
- **THEN** APM operates in `<dir>` and updates only that project's manifest, lockfile, and deployments.

### Requirement: Check and refresh downstream consumer repositories

The library SHALL expose `task project:check`, `task project:inventory`, `task project:outdated`, and `task project:update` backed by `scripts/sync-consumers.py` (discovering consumers via `source:` or `marketplace:` alias without committing local paths or private consumer lists). `project:check` SHALL run read-only `apm update --dry-run` even on dirty repos, `project:inventory` SHALL support local and optional `gh search code` discovery, and `project:update` SHALL skip dirty repos by default.

#### Scenario: Refresh clean downstream repos after pushing the catalog

- **WHEN** the maintainer runs `task project:update ROOTS=<dir>` (or configures `APM_CONSUMER_ROOTS` in gitignored `Taskfile.local.yml`) after pushing `agent-skills`
- **THEN** `scripts/sync-consumers.py` discovers downstream repos whose `apm.yml` references this catalog by `source:` or `marketplace:` alias (excluding the catalog checkout itself and nested vendor directories), skips any repo with uncommitted Git changes with a warning, and runs `apm update --yes` (or `apm install` for an unbootstrapped repo) in each clean consumer.

#### Scenario: Check downstream consumers and inventory blast radius read-only

- **WHEN** the maintainer runs `task project:check ROOTS=<dir>` or `task project:inventory ROOTS=<dir> GITHUB_OWNER=<owner> QUERY=<skill>`
- **THEN** `project:check` runs read-only `apm update --dry-run` across both clean and dirty locked consumers (failing loudly on removed skills or broken lockfile provenance), and `project:inventory` lists local consumers and GitHub `apm.yml` matches without modifying any repository.

### Requirement: Publish pure meta-bundles under plugins/

Curated skill groups SHALL live under `plugins/<bundle>/apm.yml` as public-only, hook-free, target-agnostic APM meta-bundles (no `SKILL.md`, no `.apm/` hooks/primitives, and no private repo URLs or sibling paths), referencing cataloged public skills solely via `{ name: <skill>, marketplace: agent-skills }` without duplicating SHAs. `catalog:check` SHALL validate local skills or pure meta-bundles offline, and `biome.json` SHALL include `plugins/*/apm.yml`.

#### Scenario: Install a curated meta-bundle in a consumer project

- **WHEN** a downstream project declares `targets: [antigravity, codex]`, configures the `agent-skills` marketplace alias, and depends on `{ name: scientific-literature, marketplace: agent-skills }` or `{ name: genomics, marketplace: agent-skills }`
- **THEN** `apm install` transitively resolves every member skill through `marketplace.json`, deploys their runtime files cleanly under `.agents/skills/` with zero hook leakage into `.codex/hooks.json`, and records deterministic lockfile hashes for `apm install --frozen`.

#### Scenario: Validate local meta-bundle entries offline

- **WHEN** the maintainer, standalone CI, or umbrella `task repos:verify` runs `task check` without an external OpenSpec store registered
- **THEN** `biome ci .` validates `plugins/*/apm.yml` formatting and duplicate-key hygiene and `catalog:check` accepts local `source: ./plugins/<bundle>` entries with `apm.yml` (and no `SKILL.md` or `.apm/` directory) strictly offline with zero model calls, VMs, or keychain secrets.

### Requirement: Curate domain science skills without colliding helpers

`apm.yml` SHALL catalog the 22 curated domain skills from `google-deepmind/science-skills` pinned to an exact 40-character commit SHA with `Apache-2.0` license and `science-` name prefix, exposing `plugins/scientific-literature/apm.yml` (7 literature, clinical trials, and FDA skills, excluding ancient-epigraphy `science-predictingthepast`) and `plugins/genomics/apm.yml` (15 skills) while excluding colliding helper skills (`uv`, `credentials`, `workflow_skill_creator`).

#### Scenario: Install curated scientific-literature bundle

- **WHEN** a downstream project installs `{ name: scientific-literature, marketplace: agent-skills }`
- **THEN** APM installs the 7 curated literature, clinical trials, and FDA skills (`science-clinical-trials-database`, `science-literature-search-arxiv`, `science-literature-search-biorxiv`, `science-literature-search-europepmc`, `science-literature-search-openalex`, `science-openfda-database`, `science-pubmed-database`) and installs none of `science-predictingthepast`, `uv`, `credentials`, or `workflow_skill_creator`

#### Scenario: Install curated genomics bundle or cherry-pick one skill

- **WHEN** a downstream project installs `{ name: genomics, marketplace: agent-skills }` or cherry-picks an individual entry such as `{ name: science-clinvar-database, marketplace: agent-skills }`
- **THEN** APM resolves the 15 curated genomics skills (or only the single selected skill) from the same single-source pinned `apm.yml` -> `marketplace.json` definitions without deploying colliding helper skills

### Requirement: Curate documentation skills and posture-scoped meta-bundles

`apm.yml` SHALL catalog authored skills `technical-docs`, `oss-community-docs`, and `legacy-codebase-docs`, plus pinned upstream skill `getsentry-agents-md` (`getsentry/skills`, `a582c51ee29d0f35e6ac321340796f77d43da733`, `Apache-2.0`), exposing pure meta-bundles `plugins/docs/apm.yml` (3 personal/internal skills, excluding `wshobson-adr`) and `plugins/oss-docs/apm.yml` (all 4 skills including `oss-community-docs`).

#### Scenario: Install personal documentation bundle without OSS community boilerplate

- **WHEN** a downstream project with the `agent-skills` marketplace alias installs `{ name: docs, marketplace: agent-skills }`
- **THEN** APM resolves `technical-docs`, `legacy-codebase-docs`, and `getsentry-agents-md` under `.agents/skills/` without installing `wshobson-adr`, `oss-community-docs`, or any hook files

#### Scenario: Install public open-source documentation bundle or cherry-pick one skill

- **WHEN** a public repository installs `{ name: oss-docs, marketplace: agent-skills }` or cherry-picks `{ name: technical-docs, marketplace: agent-skills }`
- **THEN** APM resolves all four documentation skills for `oss-docs` (or only `technical-docs` when cherry-picked) from single-source `apm.yml` and `marketplace.json` definitions with deterministic `apm install --frozen` hashes

### Requirement: Prune conflicting and non-portable upstream skills from catalog

After coordinated downstream consumer `apm.yml` trims confirm zero remaining references, the catalog SHALL remove all 5 `ludo-python-*` entries, all 9 `duckdb-*` entries, `openai-skill-creator`, `wshobson-adr`, and `science-predictingthepast` from `apm.yml`, affected `plugins/*/apm.yml` bundles, and `marketplace.json`. Any retained `untitled-data-dlt*` entry SHALL remain opt-in with its `uv`/`fnox` caveats documented in `docs/upstream-notes.md`.

#### Scenario: Catalog build and verification after pruning conflicting upstream entries

- **WHEN** downstream consumers (`agent-references`, `agent-ops`, `agent-lab`, `agent-bench`) trim pruned entries and the maintainer removes `ludo-python-*`, `duckdb-*`, `openai-skill-creator`, `wshobson-adr`, and `science-predictingthepast` from `apm.yml` and `plugins/*/apm.yml` and runs `task catalog:build` and `task check`
- **THEN** `marketplace.json` contains zero removed entries and `task check` exits `0` offline

### Requirement: Deterministic semantic linting of deployed consumer skills

The library SHALL ship stdlib Python CLI `scripts/skill_lint.py` wired to `task skill:lint` (`PROJECT=.`, `MAX_SKILLS=5`) checking deployed `.agents/skills/*/SKILL.md` against repo manifests for active-skill cap and bundle-expansion warnings, non-portable harness syntax, Ruff `TID251` banned-API conflicts, `uv`/`fnox`/`modal` conflicts, and compatibility frontmatter while honoring `.agents/skill-overrides.md` waivers.

#### Scenario: Linting a consumer repository with conflicting deployed skills

- **WHEN** the maintainer runs `task skill:lint PROJECT=<repo>` against a `uv.lock` Python repository banning `unittest.mock` via Ruff `TID251` that deploys `ludo-python-testing`, `duckdb-query`, `untitled-data-dlt`, or more than `MAX_SKILLS` skills without waivers
- **THEN** `scripts/skill_lint.py` reports the soft cap warning, non-portable slash/argument syntax errors, banned-API conflict, and `uv`/`pip` conflict read-only without mutating `<repo>` and exits non-zero

#### Scenario: Reporting coarse bundle expansion in skill-count-cap warnings

- **WHEN** a project's `apm.yml` declares fewer entries than the deployed skill count under `.agents/skills/` (for example, 2 bundles expanding to 7 skills against default `MAX_SKILLS=5`)
- **THEN** `scripts/skill_lint.py` emits a `skill-count-cap` warning noting that `apm.yml` entries expanded via meta-bundles beyond `MAX_SKILLS=5` and recommending trimming bundles or cherry-picking individual skills

#### Scenario: Honoring explicit waivers in .agents/skill-overrides.md

- **WHEN** a target repository declares explicit `waive: <rule> <skill>` entries in `.agents/skill-overrides.md`
- **THEN** `task skill:lint PROJECT=<repo>` marks matching findings as waived and exits `0` when zero unwaived errors remain

### Requirement: Remove deprecated openai-harness-engineer from catalog

The catalog SHALL remove `openai-harness-engineer` from `skills/`, `evals/`, `apm.yml`, `marketplace.json`, `apm.lock.yaml`, `skills/README.md`, and `evals/triggers.promptfoo.yaml`, and update `skills/test-and-ci-scoping/SKILL.md` so no authored skill or catalog artifact references `openai-harness-engineer`.

#### Scenario: Catalog verification after removing openai-harness-engineer

- **WHEN** the maintainer runs `task catalog:build` and `task check`
- **THEN** `marketplace.json`, `apm.yml`, `apm.lock.yaml`, `evals/triggers.promptfoo.yaml`, and `skills/` contain zero references to `openai-harness-engineer`, and `task check` exits zero offline

### Requirement: Portable role skills, artifact rules, dual-target Stop hooks, and native AGY plugin compilation

`apm.yml` SHALL catalog the 5 canonical role skills (`architect`, `builder`, `simplifier`, `critic`, `verifier`) and pure meta-bundle `plugins/roles/apm.yml`, while pruning `astral-ruff`. Separate `rules/` (`role-routing.md` portable, `agy-orchestration.md` AGY-only, and artifact glob rules) and dual-target `hooks/` SHALL feed `scripts/build_agy_plugin.py` to emit a strictly valid native AGY plugin with tool-restricted subagents (`critic`, `architect`, `verifier`).

#### Scenario: Compile and strictly validate native Antigravity role plugin offline

- **WHEN** the maintainer runs `task agy:plugin:check` (or `task check`)
- **THEN** `scripts/build_agy_plugin.py` compiles `.build/agy-plugins/agent-roles/` with `plugin.json`, root `hooks.json`, `rules/AGENTS.md` (verbatim from `role-routing.md`), `rules/orchestration.md` (`trigger: always_on` from `agy-orchestration.md`), glob rules (`lean`, `notebooks`, `reports`), all 5 verbatim role skills, and tool-restricted native subagents (`critic` `read_file`-only, `architect` `read_file` + `search_web`, `verifier` `read_file` + `run_command` with no edit/write), passing `agy plugin validate --strict` with zero errors or warnings

### Requirement: Coarse public stack meta-bundles under plugins/

`apm.yml` SHALL publish 9 additional pure, public-only, hook-free, target-agnostic meta-bundles under `plugins/<bundle>/apm.yml`—`dbt` (4), `dbt-platform` (5), `docker` (4), `docker-sandboxes` (3), `docker-agent` (3), `lean` (4), `mathlib` (5), `astral` (2), and `dev-baseline` (3)—each containing at most 5 skills referenced via `{ name, marketplace: agent-skills }`, while keeping niche and quarantined upstream skills (including `untitled-data-dlt*`) unbundled.

#### Scenario: Install a coarse stack bundle without quarantined upstream skills

- **WHEN** a consumer project declares `t-silvers/agent-skills` as `agent-skills` and adds `{ name: dbt, marketplace: agent-skills }` or `{ name: dev-baseline, marketplace: agent-skills }` in `apm.yml` and runs bare `apm install`
- **THEN** APM resolves only the bundle's `<= 5` member skills from `marketplace.json` with zero hooks and without deploying unbundled or quarantined skills such as `untitled-data-dlt`

#### Scenario: Validate all coarse stack bundles offline

- **WHEN** the maintainer or CI runs `task check`
- **THEN** `biome ci .` and `task catalog:check` validate every `plugins/*/apm.yml` offline, confirming each bundle declares only cataloged public skills via `marketplace: agent-skills` with no `SKILL.md` or `.apm/` directory

### Requirement: Global day-0 control-plane catalog entries without duplicate role loading

`apm.yml` SHALL catalog day-0 control-plane skills `skill-manager` (`./skills/skill-manager`) and `project-kickoff` (`./skills/project-kickoff`) for global installation (`~/.apm/apm.yml` with `apm install -g`) while keeping `roles` and domain bundles out of global APM installs so Antigravity's native `agent-roles` plugin and Codex `~/.agents/skills/` symlinks never double-load role skills.

#### Scenario: Equip global control plane with day-0 control-plane skills only

- **WHEN** a workstation registers `t-silvers/agent-skills` in `~/.apm/marketplaces.json` and installs only `skill-manager` and `project-kickoff` via `~/.apm/apm.yml` and `apm install -g`
- **THEN** `skill-manager` and `project-kickoff` are available globally to guide day-0 project kickoff and declarative project `apm.yml` authoring while `roles` and domain bundles remain unmanaged by global APM

### Requirement: Cohesive portable role skills with Anthropic-modeled calibration and 4-gate defenses

`skills/{architect,builder,simplifier,critic,verifier}/SKILL.md` and `rules/role-routing.md` SHALL remain cohesive, single-voice, harness-neutral (`<= 60`L `critic`, `<= 55`L `architect`/`simplifier`, `<= 40`L `builder`/`verifier`, `<= 25`L `role-routing.md`) with zero AGY/model-tier coupling, structured on single production backbones and backed by failure-mode `evals.json` cases.

#### Scenario: Static critic filters low-confidence hunches, emits Checked proof, and hands probes to verifier

- **WHEN** `critic` (strictly read-only) reviews code, plans, skills, rules, proofs, notebooks, or reports with a bounded `review-bundle --role critic`, objective receipts, and a declared operating bar
- **THEN** `critic` stays within the supplied packet and direct callers/contracts (ignoring untouched pre-existing code, linter-catchable trivia, and unrelated manifests not in the diff), requires `>= 80` confidence for `blocking` findings (demoting unverifiable runtime/OS hypotheses to `advisory` with `1–3` `Verification Probes` stating command, hypothesis, and pass/fail criterion), emits a 1-line `Checked:` summary (including any out-of-scope items set aside), audits receipts/test diffs and Pass-2 fix regressions, emits an optional harness-neutral `Escalation:` line when warranted, and `verifier` (or a shell-capable caller) executes probes without mutating repo/git state (disposable `$TMPDIR` allowed) and reports outcomes separately from `0`/`1`/`2` suite receipts

#### Scenario: Architect, simplifier, and builder uphold decisive, balanced, and non-silent-fallback standards

- **WHEN** `architect`, `simplifier`, or `builder` operates on a repository task or is validated by `evals/<role>/evals.json`
- **THEN** `architect` grounds existing patterns in `file:line` references, commits decisively with explicit tradeoffs, and checks operational failure modes (runtime quirks, caller incentives, non-target-harness assumptions); `simplifier` preserves clarity over brevity (refusing dense one-liners, nested ternaries, or merging distinct concerns just to lower LOC); and `builder` avoids unrequested silent fallbacks while testing observable contracts and negative/boundary cases

### Requirement: Fail-safe AGY pro critic default with objective caller-side escalation rules

`rules/agy-orchestration.md` SHALL separate `/swarm` from `/teamwork` across the tier table and fan-out guidance, deduplicate universal packet fields from `rules/role-routing.md`, require lean AGY critic packets with inlined verified host facts, keep `agents/critic.md` frontmatter at `inherit` while directing `Model="pro"` by default on routine reviews, and define proactive plus 3 objective caller-side `Model="inherit"` escalation triggers (`<= 1` pass) with anti-shopping guardrails.

#### Scenario: Caller applies fail-safe Model="pro" default and objective escalation without verdict shopping

- **WHEN** an AGY main agent or subagent invokes `critic` via `invoke_subagent`
- **THEN** `rules/orchestration.md` directs `Model="pro"` by default on routine single-pass reviews and `Model="inherit"` up front on high-blast-radius kernels/contracts/proofs/trust boundaries, and escalates at most one fresh `Model="inherit"` pass only on (1) structural/factual breakdown (missing anchors, fabricated symbols, or `Checked:` omitting/contradicting receipts/checklist), (2) an explicit `critic` `Escalation:` flag, or (3) a Round-2 semantic tie-breaker on a `blocking` finding—forwarding verbatim `pro` findings plus counter-evidence neutrally without silently dropping unrefuted blockers or escalating isolated disproved routine probes
