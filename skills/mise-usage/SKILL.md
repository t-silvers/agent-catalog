---
name: mise-usage
description: Use when configuring, installing, pinning, updating, or debugging tools and environment variables with mise-en-place (mise). Do not use for unrelated package managers or language-specific lockfiles outside mise.
compatibility: Requires mise-en-place (`mise`).
metadata:
  author: t-silvers
  version: "0.5.1"
---

# mise usage

Manage project tool versions, environment settings, secrets, and lightweight scaffolds consistently across shells, editors, and CI.

## Core Model and Boundaries

1. **Treat global config as a read-only superset.** `~/.config/mise/config.toml` is the machine-wide / multi-repo superset; each repository's `mise.toml` duplicates only the subset it needs so the repo stays portable while sharing cached tool installs on disk.
   - **Never modify `~/.config/mise/config.toml` or `~/.config/mise/tasks/` without explicit user permission.** If a project needs a tool, version, backend, or scaffold missing from global config, ask permission before editing anything under `~/.config/mise/`.
2. **Seed from global config or `.tool-versions`, then prune.**
   - Inspect active config first with `mise config ls`.
   - When authoring a project `mise.toml`, read `~/.config/mise/config.toml` (or convert an `asdf`-style `.tool-versions` via `mise generate config -t .tool-versions`), match global versions and backends so local tool caches stay lean, and prune tools unused by the repository.
   - Pin core runtimes (`python`, `node`, etc.) and tools with known breaking pins; keep other tools aligned with global `"latest"` so local caches stay shared, and **commit `mise.lock`** (`mise lock --platform ...`) **plus any generated `.mise/locks/` sidecars** (list them with `mise lock --sidecars`, which is read-only) with `[tool_config] locked = true` in `mise.toml` whenever CI gates on mise-managed tools (especially pre-1.0 evaluators/formatters like `cue` or `biome`). Using `[tool_config] locked = true` lets local `mise install` enforce `mise.lock` strictly for the project root without failing on unlocked tools in `~/.config/mise/config.toml` (unlike bare `mise install --locked`, whose default `locked_scopes` includes global config), while `jdx/mise-action@v5` automatically passes `--locked` in CI whenever `mise.lock` exists instead of drifting on cache misses or its 30-day `cache_max_age_days` rotation (unlike local `mise install`, which retains already-installed `"latest"` versions). Fall back to minor-pinning in `mise.toml` only in repos that opt out of `mise.lock`.
   - **Bootstrap `mise.lock` before enabling `[tool_config] locked = true`.** When `mise.toml` declares `pypi:`/`pipx:` tools, run `mise lock --platform ...` (with `uv` installed) *before* adding `[tool_config] locked = true`, inspect generated sidecars with `mise lock --sidecars`, then add `[tool_config] locked = true` and verify offline with `mise lock --check` (requires `mise >= 2026.11.14`, checking platform URLs, checksums, and `.mise/locks/` sidecars) and plain `mise install`. Enabling `tool_config.locked = true` before `mise.lock` exists blocks the unlocked `uv` shim during locking and leaves missing `uv` dependency graphs.
   - **Watch for sdist-only `pypi:` blockers.** `mise lock` resolves `pypi:`/`pipx:` dependency graphs universally across all OSes via `uv lock --no-build`—setting `os = ["macos", "linux"]` on the tool does *not* narrow `uv`'s cross-OS resolution. If any transitive dependency lacks a published wheel (even a Windows-only sdist), `mise lock` writes a version-only entry that fails `mise lock --check`, `[tool_config] locked = true`, and `jdx/mise-action@v5`'s auto-`--locked` CI install. Do not commit a broken partial `mise.lock`: either pin that tool via a git tag URL (`pypi:git+...`, which uses version-only locking cleanly under `--check`/`--locked`), or opt the repo out of `mise.lock` and use minor-pinning in `mise.toml`.
3. **Prefer mise registry defaults for backends.**
   - Omit explicit backend prefixes when a tool uses mise's registry default (verify unfamiliar short names with `mise registry <name>` so you do not assume an absent shorthand or collide with a different tool sharing that name).
   - Specify an explicit backend only when (a) the tool's developers explicitly recommend a non-default backend, or (b) the tool is absent from the registry—in which case follow mise's current resolution order (`packslip:` -> `aqua:` -> `github:`/`gitlab:`/`forgejo:` -> `http:`/`s3:` -> `conda:` -> language backends such as `pypi:`/`npm:`/`cargo:` -> `vfox:`/`asdf:`) and agree with global config.
   - Avoid deprecated `ubi:` and legacy `[settings.pipx]` / `pipx:` defaults where `pypi:` applies (`pypi:` uses `uv` automatically when `uv` is installed).
   - For Python + `uv` projects, configure `python.uv_venv_auto = "source"` or `"create|source"` under `[settings]` (never the deprecated boolean `true` or `virtualenv = ".venv"` tool option).
4. **Separate non-secret config from secrets.**
   - Use `[env]` (`mise set --file mise.toml KEY=value`) or dotenv files (`_.file = ".env"`) for lightweight non-secret settings.
   - Default to **`fnox` + keychain** (`min_version = "2026.10.4"`, `[settings] experimental = true`, `[secrets.fnox]`) unless the repository already configures another secret provider. Never write secret values into committed plaintext config or command output.
   - Match the grant surface to the caller: declare `secrets = [...]` (or `env.VAR = "...{{ secrets.KEY }}..."`) on dedicated secret-bearing tasks; for dual-mode tasks whose offline/local runs should not touch the keychain, grant on demand with `mise run --secrets KEY[,KEY] <task>` or `mise run --secrets-all <task>` (**flags before the task name**)—**never wrap `mise run` inside `mise x --secrets`**, because nested `mise run` tasks and dependencies intentionally do not inherit outer grants.
   - Reserve `mise x --secrets KEY -- <cmd>` (or `--secrets-all`) for raw non-`mise` commands, and note that `mise x` **never redacts output** and cannot pass `as_file = true` secrets (use a `mise` task or `fnox exec --redact -- <cmd>` instead). In `fnox.toml`, prefer `env = "exec"` on keys (keeps ambient `fnox activate` shells clean while remaining injectable by `mise` and `fnox exec`), enable `redact_exec = true` when using `fnox exec`, and verify wiring with `mise secrets ls` / `mise tasks validate`.
5. **Respect task-runner boundaries and use scaffolds cleanly.**
   - Prefer **Go Task (`Taskfile.yml`)** for multi-step project workflows (follow `taskfile-authoring` when available). Lightweight `[tasks]` in `mise.toml` are acceptable where sensible; keep inherited dev chores and `scaffold:*` presets in global `~/.config/mise/tasks/`.
   - For new Python projects, run `mise run scaffold:python` if `~/.config/mise/tasks/scaffold/python` exists; otherwise ask explicit permission before installing [assets/scaffolds/python](assets/scaffolds/python) into `~/.config/mise/tasks/scaffold/python`.
6. **Verify outside an activated shell and keep CI lean.**
   - Use `mise use --dry-run --path mise.toml ...` to preview edits and `mise unuse --path mise.toml --no-prune <tool>` to remove declarations without deleting cached copies used by other repos.
   - Verify resolved tools and commands with `mise trust` (after reviewing a fresh checkout), `mise current` / `mise which <tool>`, and `mise exec -- <cmd>`. If a non-interactive shell hits `No version is set for shim` for a transitive helper tool, scope the command with `mise x <tool>@<ver> -- <cmd>` instead of mutating `~/.config/mise/config.toml` without permission.
   - In CI, use `jdx/mise-action@v5` and exclude local-only dev tools via job-level `env: MISE_DISABLE_TOOLS` (supports backend-qualified names such as `github:owner/repo`) instead of introducing a second tool installer—**never rely on `install_args:` alone** when later steps call `mise exec`, because `install_args:` only scopes the action's initial install and `mise exec` will auto-install omitted tools uncached.
   - In Python + `uv` CI jobs, `jdx/mise-action` exports `[env]` and tool `PATH` before `uv sync --locked` creates `.venv`; run subsequent commands via `uv run --no-sync <cmd>` (or `mise exec --no-deps -- <cmd>` when job-level `MISE_DISABLE_TOOLS` is set) so `.venv` activates without triggering extra `mise` installs or `[deps.uv]`'s non-locked `uv sync`.
   - Keep pre-commit hooks and push/PR CI jobs locked/offline (run `mise lock --check` offline to catch `mise.toml`/`mise.lock` drift)—never run `mise upgrade` or `mise lock --bump` inside them. Advance `mise.lock` intentionally via an explicit local `update` task (`mise lock --bump && mise install`) or a dedicated scheduled GitHub Actions workflow (`MISE_SAFE=1 mise lock --bump --minimum-release-age 24h`, opening a PR or running a read-only compatibility check).

## Reference Routing

Consult **only** the reference file relevant to your task—do not read unrelated files:

| When working on... | Read only |
|---|---|
| Config hierarchy, `mise.toml` / `mise.local.toml`, `[env]`, dotenv, `mise generate config` | [references/configuration.md](references/configuration.md) |
| Lockfiles (`mise.lock`, `mise lock --platform` / `--bump` / `--check`, `[tool_config] locked`) | [references/mise-lock.md](references/mise-lock.md) |
| Project dependencies (`[deps.*]`, `mise deps`, `auto = true`, `--no-deps`) | [references/deps.md](references/deps.md) |
| Tool backends, resolution order, registry vs explicit prefixes, deprecated `ubi:` | [references/backends.md](references/backends.md) |
| Python versions, `uv_venv_auto`, `_.python.venv`, `UV_PYTHON`, deprecated forms | [references/python-uv.md](references/python-uv.md) |
| `pypi:` backend, `uvx` integration, extras and package options | [references/pypi.md](references/pypi.md) |
| Mise secrets overview, task `secrets = [...]`, redaction | [references/secrets.md](references/secrets.md) |
| `[secrets.fnox]`, keychain integration, `mise run --secrets` / `--secrets-all`, `mise x --secrets` | [references/fnox.md](references/fnox.md) |
| Global `#MISE dir="{{cwd}}"` / `#USAGE` project scaffolding presets | [references/presets.md](references/presets.md) |
| `[tasks]`, file tasks, global `~/.config/mise/tasks/` discovery | [references/task-discovery.md](references/task-discovery.md) |
| CI setup (`jdx/mise-action`), `MISE_DISABLE_TOOLS`, caching | [references/ci.md](references/ci.md) |
| Running mise reliably in coding-agent environments (`mise exec`, `mise trust`, `No version is set for shim`) | [references/agents.md](references/agents.md) |

## Examples

Seed a project `mise.toml` from `.tool-versions`, preview an addition, and verify in a clean process:

```sh
mise generate config -t .tool-versions
mise use --dry-run --path mise.toml python@3.14 uv@latest
mise set --file mise.toml APP_MODE=development
mise exec -- sh -c 'printf "%s\n" "$APP_MODE"'
```
