# Workflow reference

[Back to README](../README.md)

## Local preview and registration

For normal project installs, declare `source: t-silvers/agent-catalog` in the project's `apm.yml` so APM locks portable Git revisions from `marketplace.json`.

To test unreleased local edits from this checkout before pushing, declare a temporary `marketplaces:` entry in a scratch project's `apm.yml` pointing at this checkout's local `./apm.yml` (or use a throwaway alias—never overwrite your global `agent-catalog` alias in `~/.apm/marketplaces.json` with a local `file://` path).

When a project omits `marketplaces`, APM falls back to your user-level `~/.apm/marketplaces.json` (which should remain pointed at `t-silvers/agent-catalog`). When a project declares `agent-catalog` explicitly, that declaration takes precedence.

## Checking and refreshing consumer repos

- **Local consumer refresh:** Inside any consumer repo, run `apm update --dry-run` to preview updates or `apm update <pkg>@agent-catalog` / `apm update --yes` to update locked packages deliberately. Keeping skill lock refreshes intentional prevents unreviewed prompt drift across active projects or eval baselines.
- **Deterministic local & sandbox restores:** Run `apm install --frozen` and `apm audit --ci` in fresh clones. For isolated sandboxes or benchmark environments, materialize a locked bundle into a target root before dropping network egress:

```sh
apm install --root <sandbox-dir> --frozen
```

- **Sandbox write-root requirement (harness-agnostic):** APM `v0.39.x` writes its lifecycle lockfile under `~/.apm-local/.apm-lifecycle.lock` (with no environment-variable override). Any sandboxed harness executing `apm install` or `apm audit` should grant write access to both `~/.apm` and `~/.apm-local` in its sandbox policy.

- **CI posture:** Skills are a local/eval runtime artifact rather than a code test dependency—consumer repos using `t-silvers/github-actions/.github/workflows/reusable-ci.yml` (`v0.4.0`+) do not run an `apm-check` gate or require APM CI secrets.

## User vs project scopes

- **Global control plane (`agent-catalog-manager`, `tool-radar`, `notion-stream`):** Keep `~/.apm/marketplaces.json` pointing to `t-silvers/agent-catalog` (not a local `file://` path) and restrict `~/.apm/apm.yml` to global control-plane skills (`agent-catalog-manager`, `tool-radar`, `notion-stream`) and shared read-only registry MCPs (installed via `fnox exec --redact -- apm install -g`; use object-form per-server `targets:` without `env:` overrides when scoping an MCP away from a harness that uses a native/OAuth plugin). Never install `roles` or domain bundles globally via APM—if you want portable role skills globally, wire them via harness-level skill directories/configuration rather than `~/.apm/apm.yml`.
- **GUI plugins vs. APM catalog:** Keep hosted or OAuth MCP integrations in your GUI harness plugins. Manage reusable domain skills and `plugins/` meta-bundles per project through `agent-catalog` so unrelated skills do not bloat global context.
- **Promoting local skills & exporting patches:** Use native `apm export-patch` to export edits made to cataloged skills in a consumer project; copy a proven repo-local skill into `.apm/skills/<name>/`, register it in `apm.yml`, run `task pack && apm install`, and verify with `task format && task check && task apm:check && task pack:check`.
- **APM guide (`apm-usage` skill + `apm-expert` agent):** Keep `microsoft/apm/packages/apm-guide#v0.39.2` project-scoped under `devDependencies.apm` rather than installing it in `~/.apm/apm.yml`.
- **OpenSpec workflows:** Store your global profile in `~/.config/openspec/config.json` (`openspec config profile`). Run `openspec init --tools <harness> --scope global` for user-wide OpenSpec skills, or `--scope project` in shared repos—keep OpenSpec CLI as the sole installer for `openspec-*` skills so `openspec update` never conflicts with `apm.lock.yaml`.
- **Scope boundary:** APM policy governs packages installed through APM. Harnesses may still load global skills from `~/.agents/skills/` or harness-specific user directories, and OS/sandbox permissions govern filesystem access.

## Curated bundles and two-layer installs

- **Consumer `agent-catalog` alias requirement:** Curated bundles under `plugins/<bundle>/apm.yml` (skill bundles such as `scientific-literature` and `genomics`, plus pinned read-only MCP bundles such as `dlt-mcp`) contain no `SKILL.md` or `.apm/` hooks and reference cataloged public skills via `marketplace: agent-catalog` without duplicating commit SHAs. Any project installing a bundle must declare this catalog under the alias `agent-catalog` in its `apm.yml` `marketplaces:` block (`source: t-silvers/agent-catalog`). When opting into `executables:` pinning via `apm approve <pkg>`, approve every desired executable-bearing bundle in the project and re-run `apm install` (first approval activates the default-deny `executables:` gate).
- **Two-layer public + private installs:** Keep `plugins/` and `marketplace.json` strictly public-safe and hook-free so multi-target installs materialize cleanly under `.agents/skills/`. Consume private org or tool packages directly in the consuming project's `apm.yml` via authenticated Git subdirectory pins or local paths with zero embedded tokens.
- **Upstream curation and runtime notes:** See [upstream-notes.md](upstream-notes.md) for intentional upstream exclusions, overlapping skill guidance, MCP boundaries, and runtime prerequisites (including `science-*` environment variables and Dagster notes).

All single-repo skill and bundle specs live directly in `openspec/` with no external store dependency.

## Cutting a tagged release

1. Ensure the working tree is clean, `marketplace.json` is current (`task pack` / `task pack:check`), `task apm:check` passes, and `task check` passes.
2. Update `version:` in `apm.yml`, commit, and push `main`.
3. Tag and create a GitHub release:

```sh
git tag -a v0.1.0 -m "Release v0.1.0"
git push origin refs/tags/v0.1.0
gh release create v0.1.0 --verify-tag --generate-notes
```
