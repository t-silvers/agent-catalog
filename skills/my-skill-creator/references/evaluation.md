# Behavioral evaluation with Promptfoo

Keep each skill's cases and fixtures under `evals/<name>/` (outside `skills/<name>/` so consumer installs stay lean). Run model evaluations **only when explicitly requested**—never during setup, pre-commit hooks, `task check`, or CI.

## Rules for good Promptfoo skill evals

1. **Always include two prompt arms (`prompts:` list).**
   - Compare `[no-skill baseline, with skill]` to prove the skill adds real lift, or `[current SKILL.md, proposed SKILL.md]` for wording comparisons.
   - If the baseline arm already passes a case, the case is too easy—harden it or replace it.
2. **Test traps, not reading comprehension.**
   - Avoid pasting tiny files and asking "which file says what?".
   - Design prompts where a capable base model defaults to the _wrong_ action without the skill (e.g., creating `docs/product-specs/` in an OpenSpec repo, rewriting an existing `Makefile` CI gate during a routine Taskfile edit, or triggering the wrong skill).
3. **Match assertion type to output type.**
   - Use deterministic assertions (`not-contains`, `contains`, `is-valid-yaml`, `javascript`, narrow `regex`) for **hard invariants** (forbidden paths, valid YAML/JSON, exact CLI flags, routing labels).
   - Use **`llm-rubric`** for semantic prose judgment. Never write brittle English-sentence regexes that reject valid rephrasing or Markdown formatting.
4. **Never spin up VMs, containers, or custom sandbox harnesses.**
   - Text/config/decision evals and trigger-routing evals need only a standard LLM provider.
   - If an eval explicitly tests a coding-agent CLI provider, run it against a plain `mktemp -d` copy of the fixture on the current host. Never create or start a VM or container without explicit per-task user approval.

## Run a suite on demand

Supply your provider ID and credentials in the shell:

```sh
# Evaluate one skill's A/B suite
task eval:run NAME=openai-harness-engineer -- --providers '<provider-id>'

# Evaluate cross-skill trigger routing across all authored skills
task eval:triggers -- --providers '<provider-id>'
```

Inspect results interactively with `promptfoo view` when comparing arms. Report observed lift, failures, and any suggested edits; modify skill sources only when asked.
