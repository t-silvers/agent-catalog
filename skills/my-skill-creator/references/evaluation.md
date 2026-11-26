# Behavioral evaluation with Promptfoo

Keep each skill's cases, fixtures, and Promptfoo suites under `evals/<name>/` (outside `skills/<name>/` so consumer installs stay lean). Start new suites by copying [../assets/promptfooconfig.yaml](../assets/promptfooconfig.yaml). Run live model evaluations **only when explicitly requested**—never during setup, pre-commit hooks, `task check`, or CI.

## Rules for good Promptfoo skill evals

1. **Always include two prompt arms (`prompts:` list).**
   - Compare `[baseline, with-skill]` to prove the skill adds real lift, or `[current SKILL.md, proposed SKILL.md]` when comparing rewrites.
   - If the baseline arm already passes a case, the trap is too easy—harden or replace it.
2. **Test traps and doc-routing selectivity, not reading comprehension.**
   - Design prompts where a capable base model defaults to the wrong pattern without the skill (deprecated backends, bypassing the catalog, wrong task field order, silent global-config edits).
   - For skills with `references/`, include a `doc-routing-selectivity` test asking for _only_ the relative reference path(s) needed for a targeted task, asserting the right file is named and unrelated references are omitted.
3. **Wrap `SKILL.md` in Nunjucks `{% raw %}` via `transformVars`.**
   - Promptfoo recursively runs Nunjucks on `file://` variables, which crashes on Go Task `{{.VAR}}` syntax and silently blanks mise `{{cwd}}` expressions.
   - Use the `transformVars` raw-wrapper from `assets/promptfooconfig.yaml` to load `SKILL.md` verbatim, and wrap any literal `{{...}}` examples inside `llm-rubric` strings in `{% raw %}...{% endraw %}`.
4. **Keep assertions prose-safe.**
   - Use deterministic assertions (`equals`, `icontains`, `not-icontains`, `javascript`) for **hard invariants** on tightly constrained outputs (routing labels, `doc-routing-selectivity`, required keywords/flags).
   - Put negative config requirements (e.g., _"do not use `ubi:` or `>-` in the proposed config"_) inside **`llm-rubric`** rather than raw `not-icontains`—a compliant model often mentions the forbidden token in prose while explaining what it avoided or replaced.
5. **Use hermetic subscription-CLI execution and never start VMs implicitly.**
   - `mise.toml` defaults `EVAL_PROVIDER` and `EVAL_GRADER` to `agy:gemini-3.8-flash-medium` (Google Ultra), and `evals/cli-provider.sh` supports `agy[:model]` and `codex[:model]` (OpenAI Pro).
   - `evals/cli-provider.sh` isolates each CLI in an empty `mktemp -d` directory (preventing `.agents/skills/` and `AGENTS.md` from contaminating the Baseline arm), unsets API-key env vars so runs never hit billed token endpoints, forces plain-text-only output, and retries once on transient `agy` concurrency blips.
   - Never create or start a VM or container without explicit per-task user approval.

## Commands

```sh
# Validate all Promptfoo configs offline (zero model calls)
task eval:validate

# Run cross-skill trigger routing plus all skill A/B suites
task eval

# Run one skill's A/B suite or trigger routing individually
task eval:run NAME=mise-usage
task eval:triggers

# Override provider/grader (e.g., OpenAI Pro via codex)
task eval:run NAME=taskfile-authoring PROVIDER=codex GRADER=codex

# Inspect baseline vs with-skill outputs interactively (interactive: true)
task eval:view
```

Also add at least one positive and one negative routing check in `evals/triggers.promptfoo.yaml` whenever adding or significantly changing a skill's `description`. Report observed baseline-vs-skill lift, failures, and suggested wording tightenings; modify skill sources only when asked.
