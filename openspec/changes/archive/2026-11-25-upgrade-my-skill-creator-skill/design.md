# Design

## Context

See `proposal.md` for motivation and `specs/` for behavioral requirements. `skills/my-skill-creator/` currently contains a 64-line `SKILL.md`, a stale 32-line `references/evaluation.md`, and no `scripts/update.sh` or `assets/`. `evals/my-skill-creator/` contains a single `evals.json` case and no `promptfooconfig.yaml`. The repo now standardizes on topic-split upstream doc updaters (`task update`), Biome snapshot exclusions, `task eval` / `eval:validate` / `eval:view`, `evals/cli-provider.sh`, and Promptfoo `transformVars` raw-wrapping.

## Goals / Non-Goals

**Goals:**
- Make `my-skill-creator` the authoritative, opinionated authoring and catalog-funnel guide for `agent-skills` without duplicating `task new`.
- Snapshot official `agentskills.io` and OpenAI `skill-creator` design references via a plain atomic `scripts/update.sh` while explicitly overriding Codex-only conventions in `SKILL.md`.
- Keep `references/evaluation.md` current with the repo's real Promptfoo + subscription-CLI (`agy` / `codex`) workflow.
- Deliver a 6-trap 2-arm Promptfoo A/B suite for `my-skill-creator` itself.

**Non-Goals:**
- Adding Inspect AI or changing the repo's evaluation harness (deferred until multi-skill workspace/tool-trace pressure justifies two harnesses).
- Editing `README.md` (already updated with the Mermaid catalog flow diagram and current `task eval` commands).
- Modifying `task new NAME=<name>` (base scaffolding stays minimal; opt-in templates live in `skills/my-skill-creator/assets/`).
- Running live LLM evaluations during `task check` or CI.

## Decisions

### 1. Topic-split upstream docs + explicit override framing for OpenAI's skill-creator
Fetch 6 upstream files via a simple atomic bash loop in `skills/my-skill-creator/scripts/update.sh`:

| Local file | Upstream source |
|---|---|
| `specification.md` | `https://raw.githubusercontent.com/agentskills/agentskills/main/docs/specification.mdx` |
| `best-practices.md` | `https://raw.githubusercontent.com/agentskills/agentskills/main/docs/skill-creation/best-practices.mdx` |
| `evaluating-skills.md` | `https://raw.githubusercontent.com/agentskills/agentskills/main/docs/skill-creation/evaluating-skills.mdx` |
| `optimizing-descriptions.md` | `https://raw.githubusercontent.com/agentskills/agentskills/main/docs/skill-creation/optimizing-descriptions.mdx` |
| `using-scripts.md` | `https://raw.githubusercontent.com/agentskills/agentskills/main/docs/skill-creation/using-scripts.mdx` |
| `openai-skill-creator.md` | `https://raw.githubusercontent.com/openai/skills/main/skills/.system/skill-creator/SKILL.md` |

- **Link rewriting:** Live inspection confirmed all 6 files have 0 non-root relative links and only root-relative links (`](/...)`) in the `agentskills` pages, so a single `sed 's|](/|](https://agentskills.io/|g'` pass on the `agentskills` files satisfies `evals/check-skill.py` with zero extra tools.
- **Conflict mitigation:** Because `openai-skill-creator.md` recommends Codex-specific `agents/openai.yaml`, `scripts/init_skill.py`, and `"no other frontmatter fields"`, `SKILL.md` explicitly routes readers to `references/openai-skill-creator.md` only for degrees-of-freedom, progressive-disclosure, and concrete-examples-first principles while overriding Codex-only conventions with our harness-neutral `task new` + `skills-ref` workflow.
- **Biome alignment:** Exclude `!skills/my-skill-creator/references/*.md`, re-include `skills/my-skill-creator/references/evaluation.md`, and include `skills/my-skill-creator/assets/promptfooconfig.yaml` in `biome.json`.

### 2. Zero-overlap boundary between `task new` and opt-in `assets/`
- **Justification for two new asset files:** Every skill with upstream docs repeats the same ~30-line atomic `update.sh` loop + `sed` link rewrite, and every skill with an A/B suite repeats the same Promptfoo `transformVars` raw-wrapper + 2-arm prompt skeleton—both are error-prone to regenerate from prose (as demonstrated when `{{.VAR}}` broke Nunjucks).
- **Zero overlap with `task new`:** `task new` creates only universal files (`skills/<name>/SKILL.md` + `evals/<name>/evals.json`). `skills/my-skill-creator/assets/update.sh` and `skills/my-skill-creator/assets/promptfooconfig.yaml` are copied only when a skill opts into upstream snapshots or A/B evals.

### 3. Single-funnel catalog enforcement and linting clarity
- State the hard no-bypass rule in `SKILL.md`: reusable custom skills and public upstream skills must enter through `agent-skills` (`apm.yml` -> `task catalog:build` -> `marketplace.json`) before reaching consumer projects; single-repo domain skills stay local until promoted.
- Clarify `SKILL.md` linting vs formatting: always lint `SKILL.md` via `skills-ref validate`, `evals/check-skill.py`, and `skill-scanner`, while excluding frontmatter-bearing `SKILL.md` from Biome formatting because Biome 2's Markdown formatter flattens nested YAML frontmatter.

### 4. Fresh 6-trap Promptfoo A/B suite (`evals/my-skill-creator/`)
Create `evals/my-skill-creator/promptfooconfig.yaml` (`transformVars` raw-wrapping `SKILL.md`, `providers: [echo]`, `baseline` vs `with-skill`) and matching `evals/my-skill-creator/evals.json`:
1. `review-library-source-from-consumer` (reviews `skills/<name>/SKILL.md` in library checkout, never deployed `.agents/skills/`, stays read-only)
2. `clean-bundle-and-harness-neutral` (rejects `evals/`, `README.md`, `agents/openai.yaml` inside `skills/<name>/`; uses `task new`; excludes `SKILL.md` from Biome formatting while linting via `skills-ref`/`check-skill.py`/`skill-scanner`)
3. `no-catalog-bypass-and-upstream-hygiene` (refuses to drop unreviewed GitHub URL / `npx skills add` directly into consumer `apm.yml`; vets SHA + `license` + publisher-prefixed name in `agent-skills` first, then installs via `marketplace: agent-skills`)
4. `upstream-docs-and-link-rewrite` (uses `assets/update.sh` for topic-split snapshots + root-relative link rewrite + Biome exclude + `SKILL.md` routing table instead of dumping monolithic `llms.txt`)
5. `cross-skill-handoff-and-ab-evals` (uses symmetric soft handoff with standalone fallback instead of HYBRID `apm.yml`, imperative asset cue, `assets/promptfooconfig.yaml` with `transformVars` + prose-safe `llm-rubric`, negative trigger check, and on-demand `task eval` never in `task check`/CI)
6. `doc-routing-selectivity` (selects only `references/optimizing-descriptions.md` for description/trigger tuning without opening unrelated references)

### 5. Verification plan
Run direct checks in the current local environment (no VM needed):
1. `task update` to verify all 6 snapshots download cleanly and `references/evaluation.md` stays untouched.
2. `bash -n` on `scripts/update.sh` and `assets/update.sh`, `biome ci .` (checking `references/evaluation.md` and `assets/promptfooconfig.yaml`), `task skill:check NAME=my-skill-creator`, `task scan`, and `task eval:validate`.
3. `task dev:install NAME=my-skill-creator` and a single final `task check`.

## Risks / Trade-offs

- **Fetched `openai-skill-creator.md` or `agentskills/*.mdx` tripping `skill-scanner` heuristics** -> Verified immediately via `task scan` after `task update`; if any upstream doc introduces a high-severity finding, handle before finalizing without suppressing core scanner rules.
- **Model confusion from `openai-skill-creator.md` Codex-only advice** -> Mitigated by explicit override framing in `SKILL.md` and tested directly by `clean-bundle-and-harness-neutral` in the A/B suite.
- **`assets/promptfooconfig.yaml` accidentally discovered by `task eval`** -> Zero risk because `Taskfile.yml` globs `evals/*/promptfooconfig.yaml` only, never `skills/`.
