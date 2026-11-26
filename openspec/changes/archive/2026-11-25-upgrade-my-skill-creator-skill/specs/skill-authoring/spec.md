# Spec Delta

## MODIFIED Requirements

### Requirement: On-demand Promptfoo evaluation

The library SHALL provide Promptfoo via `mise.toml`, `task eval` as the unified live entrypoint, `task eval:run NAME=<name>` for per-skill A/B suites, `task eval:triggers` for cross-skill trigger routing, `task eval:validate` for offline schema checks, `task eval:view` (`interactive: true`) for results inspection, and `evals/cli-provider.sh` for hermetic subscription-CLI execution (`agy` / `codex`). Setup, pre-commit hooks, `task check`, and CI SHALL make zero model calls.

#### Scenario: Run an explicit A/B or trigger evaluation

- **WHEN** the maintainer runs `task eval`, `task eval:run NAME=<name>`, or `task eval:triggers` (using default subscription CLI providers or explicit `PROVIDER` / `GRADER` overrides)
- **THEN** Promptfoo executes only the selected suite(s) hermetically against the chosen provider without running model calls during `task check` or CI.
