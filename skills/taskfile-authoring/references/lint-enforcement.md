# Independent lint enforcement

Project-owned checks provide day-to-day feedback. When the user requests enforcement outside a proposed change's control:

1. Keep the CI workflow, linter and schema-validator binaries (`biome` or `yamllint`, plus `check-jsonschema`), config file, and target file list under separate trusted control (for example, checked out from the protected default branch rather than the PR head).
2. Read candidate Taskfiles strictly as data (`biome ci --config-path <trusted-dir> -- Taskfile.yml ...` and `check-jsonschema -v --builtin-schema vendor.taskfile Taskfile.yml ...`), keeping candidate `Taskfile.yml` and `mise.toml` out of the check's execution path.
3. Reject unreviewed inline suppression comments (`biome-ignore` or `yamllint disable*`) in candidate Taskfiles before linting.
4. Make that external check a required status check on the protected branch.
