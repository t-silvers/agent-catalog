# Tasks

## 1. Topic-Split Official Documentation and Updater

- [x] 1.1 Create executable `skills/my-skill-creator/scripts/update.sh` as a simple atomic bash loop fetching the 5 `agentskills/agentskills` docs (`specification.md`, `best-practices.md`, `evaluating-skills.md`, `optimizing-descriptions.md`, `using-scripts.md`, rewriting `](/...)` -> `](https://agentskills.io/...)`) plus `openai-skill-creator.md` from `openai/skills` into `skills/my-skill-creator/references/` while preserving `references/evaluation.md`; run `bash -n` and `task update` to verify all 6 snapshots download cleanly with zero broken relative links.
- [x] 1.2 Update `biome.json` to exclude fetched snapshots (`!skills/my-skill-creator/references/*.md`), keep `skills/my-skill-creator/references/evaluation.md` included, and include `skills/my-skill-creator/assets/promptfooconfig.yaml`; verify `biome ci .` checks the hand-authored reference and ignores fetched upstream snapshots.

## 2. Opt-In Starter Assets, Updated Evaluation Guide, and Opinionated `SKILL.md`

- [x] 2.1 Create opt-in starter assets `skills/my-skill-creator/assets/update.sh` (executable atomic doc-updater template) and `skills/my-skill-creator/assets/promptfooconfig.yaml` (2-arm A/B skeleton with `transformVars` raw-wrapping `SKILL.md` and `providers: [echo]`); verify via `bash -n skills/my-skill-creator/assets/update.sh`, `test -x`, and `biome ci skills/my-skill-creator/assets/promptfooconfig.yaml`.
- [x] 2.2 Update `skills/my-skill-creator/references/evaluation.md` for `task eval`, `task eval:run`, `task eval:triggers`, `task eval:validate`, `task eval:view`, `evals/cli-provider.sh` subscription-CLI defaults (`agy` / `codex`), `transformVars` raw-wrapping, and prose-safe `llm-rubric` assertions; verify via `biome ci skills/my-skill-creator/references/evaluation.md`.
- [x] 2.3 Rewrite `skills/my-skill-creator/SKILL.md` with single-funnel catalog enforcement (no catalog bypass unless overridden), calibrated degrees of freedom, imperative cues for `assets/` and symmetric soft sibling handoffs, frontmatter-only triggers, flat 1-level `references/` routing table (explicitly overriding Codex-only rules in `openai-skill-creator.md`), `SKILL.md` linting vs Biome-formatting clarity, explicit consent before mutating `~/.config/...`, OpenSpec + on-demand A/B iteration loop, and upstream SHA/license/publisher-prefix rules; verify via `skills-ref validate skills/my-skill-creator`, `task skill:check NAME=my-skill-creator`, and `task scan`.

## 3. Behavioral A/B Evaluations

- [x] 3.1 Create `evals/my-skill-creator/promptfooconfig.yaml` (`transformVars` raw-wrapping `SKILL.md`, `baseline` vs `with-skill`, `providers: [echo]`) with the 6 trap cases (`review-library-source-from-consumer`, `clean-bundle-and-harness-neutral`, `no-catalog-bypass-and-upstream-hygiene`, `upstream-docs-and-link-rewrite`, `cross-skill-handoff-and-ab-evals`, `doc-routing-selectivity`), and verify offline with `task eval:validate` and `biome ci evals/my-skill-creator/promptfooconfig.yaml`.
- [x] 3.2 Update `evals/my-skill-creator/evals.json` to match all 6 trap cases and verify via `task skill:check NAME=my-skill-creator`.

## 4. Integration and Verification

- [x] 4.1 Refresh the dev deployment via `task dev:install NAME=my-skill-creator`, then run `task check` once to verify Biome, catalog, all skills, `skill-scanner`, `openspec validate --all --strict`, and `apm audit --ci` all pass.
