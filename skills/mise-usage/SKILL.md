---
name: mise-usage
description: Use when configuring, installing, pinning, updating, or debugging tools and environment variables with mise-en-place (mise). Do not use for unrelated package managers or language-specific lockfiles outside mise.
compatibility: Requires mise-en-place (`mise`).
metadata:
  author: t-silvers
  version: "0.2.0"
---

# mise usage

Manage project tool versions and environment settings consistently across shells, editors, and CI. Consult [the offline mise documentation](references/docs.md) for command flags, tool backends/scopes, configuration hierarchy, tasks, and troubleshooting.

## Workflow

1. **Inspect active config first.** Run `mise config ls` from the project root to see loaded files in precedence order (`~/.config/mise/config.toml` -> parent `mise.toml` -> project `mise.toml` -> `mise.local.toml`). Match the repository's existing pinning convention (exact versions, major/minor ranges, or `latest`).
2. **Manage tool versions cleanly.**
   - Run `mise install` to restore declared tools.
   - Use `mise use --path <file> <tool>@<version>` (preview with `--dry-run`) to write to a specific config file (`mise.toml` for shared defaults, `mise.local.toml` for personal overrides, `-g` only when asked for a global default).
   - Use `mise unuse --path <file> --no-prune <tool>` to drop a declaration without deleting cached copies needed by other projects.
3. **Manage environment variables safely.**
   - Use `mise set --file <file> KEY=value` and `mise unset --file <file> KEY` for non-secret settings.
   - Never write secrets into plaintext config or command output; follow the project's existing secret provider (`.env` gitignored, `mise.local.toml`, or external secret plugin).
4. **Verify outside an activated shell.**
   - Review the config and lock diff (`mise.lock` if present).
   - Check resolved binaries with `mise current` or `mise which <tool>`.
   - Verify commands in a clean environment with `mise exec -- <cmd>` (and `mise trust` first in a reviewed fresh checkout).

## Boundaries

- Respect existing task runners (`Taskfile.yml`, `Makefile`, `package.json`); do not migrate tasks into `[tasks]` in `mise.toml` unless asked.
- Follow the repository's existing CI setup (e.g., `jdx/mise-action`) rather than introducing a second tool installer.

## Examples

Preview a Node request before writing `mise.toml`:

```sh
mise use --dry-run --path mise.toml node@lts
```

Persist a non-secret environment variable in the shared project config and verify it in a fresh process:

```sh
mise set --file mise.toml BUILD_PROFILE=ci
mise exec -- sh -c 'printf "%s\n" "$BUILD_PROFILE"'
```
