---
name: mise-usage
description: Use when configuring, installing, pinning, updating, or debugging tools and environment variables with mise-en-place (mise). Do not use for unrelated package managers or language-specific lockfiles outside mise.
compatibility: Requires mise-en-place (`mise`).
metadata:
  author: t-silvers
  version: "0.3.0"
---

# mise usage

Manage project tool versions, environment settings, secrets, and lightweight scaffolds consistently across shells, editors, and CI.

## Core Model and Boundaries

1. **Treat global config as a read-only superset.** `~/.config/mise/config.toml` is the machine-wide / multi-repo superset; each repository's `mise.toml` duplicates only the subset it needs so the repo stays portable while sharing cached tool installs on disk.
   - **Never modify `~/.config/mise/config.toml` or `~/.config/mise/tasks/` without explicit user permission.** If a project needs a tool, version, backend, or scaffold missing from global config, ask permission before editing anything under `~/.config/mise/`.
2. **Seed from global config or `.tool-versions`, then prune.**
   - Inspect active config first with `mise config ls`.
   - When authoring a project `mise.toml`, read `~/.config/mise/config.toml` (or convert an `asdf`-style `.tool-versions` via `mise generate config -t .tool-versions`), match global versions and backends so local tool caches stay lean, and prune tools unused by the repository.
   - Pin core runtimes (`python`, `node`, etc.) and tools with breaking churn; default stable utilities to `"latest"` unless the repository already uses a stricter pinning convention.
3. **Prefer mise registry defaults for backends.**
   - Omit explicit backend prefixes when a tool uses mise's registry default.
   - Specify an explicit backend only when (a) the tool's developers explicitly recommend a non-default backend, or (b) the tool is absent from the registry—in which case follow mise's current resolution order (`packslip:` -> `aqua:` -> `github:`/`gitlab:`/`forgejo:` -> `http:`/`s3:` -> `conda:` -> language backends such as `pypi:`/`npm:`/`cargo:` -> `vfox:`/`asdf:`) and agree with global config.
   - Avoid deprecated `ubi:` and legacy `[settings.pipx]` / `pipx:` defaults where `pypi:` applies (`pypi:` uses `uv` automatically when `uv` is installed).
   - For Python + `uv` projects, configure `python.uv_venv_auto = "source"` or `"create|source"` under `[settings]` (never the deprecated boolean `true` or `virtualenv = ".venv"` tool option).
4. **Separate non-secret config from secrets.**
   - Use `[env]` (`mise set --file mise.toml KEY=value`) or dotenv files (`_.file = ".env"`) for lightweight non-secret settings.
   - Default to **`fnox` + keychain** (`[secrets.fnox]`, task-level `secrets = [...]`, `mise x --secrets`) for secrets unless the repository already configures another secret provider. Never write secret values into committed plaintext config or command output.
5. **Respect task-runner boundaries and use scaffolds cleanly.**
   - Prefer **Go Task (`Taskfile.yml`)** for multi-step project workflows (follow `taskfile-authoring` when available). Lightweight `[tasks]` in `mise.toml` are acceptable where sensible; keep inherited dev chores and `scaffold:*` presets in global `~/.config/mise/tasks/`.
   - For new Python projects, run `mise run scaffold:python` if `~/.config/mise/tasks/scaffold/python` exists; otherwise ask explicit permission before installing [assets/scaffolds/python](assets/scaffolds/python) into `~/.config/mise/tasks/scaffold/python`.
6. **Verify outside an activated shell and keep CI lean.**
   - Use `mise use --dry-run --path mise.toml ...` to preview edits and `mise unuse --path mise.toml --no-prune <tool>` to remove declarations without deleting cached copies used by other repos.
   - Verify resolved tools and commands with `mise trust` (after reviewing a fresh checkout), `mise current` / `mise which <tool>`, and `mise exec -- <cmd>`.
   - In CI, use `jdx/mise-action` and exclude local-only dev tools via `MISE_DISABLE_TOOLS` instead of introducing a second tool installer.

## Reference Routing

Consult **only** the reference file relevant to your task—do not read unrelated files:

| When working on... | Read only |
|---|---|
| Config hierarchy, `mise.toml` / `mise.local.toml`, `[env]`, dotenv, `mise generate config` | [references/configuration.md](references/configuration.md) |
| Tool backends, resolution order, registry vs explicit prefixes, deprecated `ubi:` | [references/backends.md](references/backends.md) |
| Python versions, `uv_venv_auto`, `_.python.venv`, `UV_PYTHON`, deprecated forms | [references/python-uv.md](references/python-uv.md) |
| `pypi:` backend, `uvx` integration, extras and package options | [references/pypi.md](references/pypi.md) |
| Mise secrets overview, task `secrets = [...]`, redaction | [references/secrets.md](references/secrets.md) |
| `[secrets.fnox]`, keychain integration, `mise x --secrets` | [references/fnox.md](references/fnox.md) |
| Global `#MISE dir="{{cwd}}"` / `#USAGE` project scaffolding presets | [references/presets.md](references/presets.md) |
| `[tasks]`, file tasks, global `~/.config/mise/tasks/` discovery | [references/task-discovery.md](references/task-discovery.md) |
| CI setup (`jdx/mise-action`), `MISE_DISABLE_TOOLS`, caching | [references/ci.md](references/ci.md) |
| Running mise reliably in coding-agent environments (`mise exec`, `mise trust`, shims) | [references/agents.md](references/agents.md) |

## Examples

Seed a project `mise.toml` from `.tool-versions`, preview an addition, and verify in a clean process:

```sh
mise generate config -t .tool-versions
mise use --dry-run --path mise.toml python@3.14 uv@latest
mise set --file mise.toml APP_MODE=development
mise exec -- sh -c 'printf "%s\n" "$APP_MODE"'
```
