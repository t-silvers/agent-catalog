---
name: taskfile-authoring
description: Use when writing, reviewing, refactoring, or linting Go Task Taskfiles (Taskfile.yml). Do not use for Make, Just, mise tasks, or migrating other task runners unless explicitly asked.
metadata:
  author: t-silvers
  tags: go-task
---

# Taskfile authoring

## Purpose

Go Task is a task runner for composing multi-step project workflows—not necessarily a repository's sole command entrypoint. Respect existing interfaces (`Makefile`, `package.json`, `cargo`, `mise` tasks, CI steps) on routine edits; only introduce or consolidate workflows into `Taskfile.yml` when asked or when the repo already uses Task for that workflow.

Start with Task's declarative features (`for`, `if`, `preconditions`, `sources`, `generates`, `status`, `requires.vars`) and Slim-Sprig templates. Keep commands short and direct; move substantial multiline logic into a dedicated script instead of cramming bash programs into YAML.

## Instructions

1. **Read before editing.** Inspect the root `Taskfile.yml`, any `includes`, and callers (`README.md`, hooks, CI). Preserve public task names, working directories, and behavior unless asked to change the interface. Consult [the schema field guide](references/schema.md) when choosing ordering, freshness, or conditions.
2. **Apply the [official Task Style Guide](https://taskfile.dev/docs/styleguide):**
   - Indent 2 spaces per level; separate root sections and tasks with blank lines.
   - Order root sections: `version`, `includes`, optional settings, `vars`, `env`/`dotenv`, `tasks`.
   - Give every public task a short verb name and `desc:` (so `task --list` stays clean); mark helpers `internal: true`.
   - Use `kebab-case` task names and `namespace:task` for related groups.
   - Use `UPPERCASE` names for custom variables, compact simple templates (`{{.TARGET}}`), and Go template syntax for environment variables (`{{.HOME}}` rather than `$HOME`).
   - Quote YAML strings consistently (single quotes for literals like `version: '3'` and template strings).
   - Call native tools directly; extract multi-step shell logic into a script file once it outgrows a few lines.
3. **Lint and verify with the project's existing setup.**
   - **Routine edit:** Run the project's existing lint and check commands (`mise exec -- ...` if tools are off `PATH`). If the project already uses `biome` or `yamllint`, keep using it.
   - **New Taskfile or adopting Task:** Prefer **Biome** for YAML formatting and duplicate-key linting (2-space indent, single quotes, `nursery.noDuplicateMapKeys: "error"`). Declare `task` and `biome` in `mise.toml` (matching the project's version policy), include `Taskfile.yml` and any included Taskfiles in `biome.json`, and wire `biome ci` into the project check and CI before running Task.
   - **Independent CI enforcement:** Read [independent lint enforcement](references/lint-enforcement.md) if the user asks for a gate that candidate PR changes cannot weaken or suppress.
   - Run the affected tasks directly (not just lint) to confirm execution order and behavior.

## Examples

### Minimal Biome config for Taskfiles

```json
{
  "files": {
    "includes": ["Taskfile.yml", "tasks/**/*.yml", "biome.json"]
  },
  "formatter": {
    "indentStyle": "space",
    "indentWidth": 2
  },
  "yaml": {
    "formatter": {
      "quoteStyle": "single"
    }
  },
  "linter": {
    "rules": {
      "nursery": {
        "noDuplicateMapKeys": "error"
      }
    }
  }
}
```

Check without writing, then fix formatting:

```sh
biome ci Taskfile.yml
biome format --write Taskfile.yml
```

### Declarative task composition

```yaml
version: '3'

tasks:
  check-inputs:
    desc: Verify required project files exist
    vars:
      INPUTS:
        - { path: README.md, required: true }
        - { path: NOTES.md, required: false }
    cmds:
      - for: { var: INPUTS }
        if: '{{.ITEM.required}}'
        cmd: test -f {{.ITEM.path | shellQuote}}
```

## Troubleshooting

- If `task` fails to parse YAML, run `biome ci Taskfile.yml` (or the project's linter) directly to pinpoint syntax, indentation, or duplicate-key errors.
- If no linter is installed and installing one is not permitted, apply the style checklist above manually and report that mechanical linting did not run.

## Limitations

Biome checks YAML syntax, indentation, quoting, and duplicate keys; it does not enforce Task-specific naming, root section order, or command semantics. Always combine linting with the style checklist and run the modified tasks.
