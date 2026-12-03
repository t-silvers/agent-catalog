# Workflow reference

[Back to README](../README.md)

## Local preview and registration

For normal project installs, declare `source: t-silvers/agent-skills` in the project's `apm.yml` so APM locks portable Git revisions from `marketplace.json`.

To test unreleased local edits from this checkout before pushing, declare a temporary `marketplaces:` entry in a scratch project's `apm.yml` pointing at this checkout's local `./apm.yml` (or use a throwaway alias—never overwrite your global `agent-skills` alias in `~/.apm/marketplaces.json` with a local `file://` path).

When a project omits `marketplaces`, APM falls back to your user-level `~/.apm/marketplaces.json` (which should remain pointed at `t-silvers/agent-skills`). When a project declares `agent-skills` explicitly, that declaration takes precedence.

## Checking and refreshing consumer repos

- **Automated dependency PRs:** Consumer repositories use `renovate.json` extending `github>t-silvers/github-actions//renovate/base.json5` (with `t-silvers/repo-bot`) to keep `apm`, `mise`, `taskfiles`, and `github-actions` references up to date.
- **Standalone CI checks:** Consumers can enable `run_apm_check: true` in `t-silvers/github-actions/.github/workflows/reusable-check.yml@v1.0.0` (passing `apm_app_repositories: 'agent-skills'` and GitHub App secrets `apm_app_client_id` + `apm_app_private_key`, or `apm_token` fallback, while `t-silvers/agent-skills` is private):

```yaml
name: CI
'on':
  push:
    branches:
      - main
  pull_request: {}
permissions:
  contents: read
jobs:
  ci:
    uses: t-silvers/github-actions/.github/workflows/reusable-check.yml@70472ad48a171e790d5cf84e0c6e1ee067e5155a # v1.0.0
    with:
      run_apm_check: true
      apm_app_repositories: 'agent-skills'
    secrets:
      apm_app_client_id: ${{ secrets.APM_APP_CLIENT_ID }}
      apm_app_private_key: ${{ secrets.APM_APP_PRIVATE_KEY }}
```

- **Local consumer refresh:** Inside any consumer repo, run `apm update --dry-run` to preview updates or `apm update <pkg>@agent-skills` / `apm update --yes` to update locked packages.

## Personal vs project scopes

- **Global control plane (`skill-manager`):** Keep `~/.apm/marketplaces.json` pointing to `t-silvers/agent-skills` (not a local `file://` path) and restrict `~/.apm/apm.yml` to day-0 global control-plane skills (`skill-manager`). Never install `roles` or domain bundles globally via APM—load portable `roles` via global harness symlinks/config rather than `~/.apm/apm.yml`.
- **GUI plugins vs. APM catalog:** Keep personal hosted or OAuth MCP integrations in your GUI harness plugins—for example, keep zero-skill MCPs like `parallel` always enabled and toggle OAuth/skill-heavy plugins like `notion` on demand. Manage all reusable domain skills and `plugins/` meta-bundles per project via `agent-skills` so non-relevant skills do not bloat global context.
- **Promoting local skills & exporting patches:** Use native `apm export-patch` to export edits made to cataloged skills in a consumer project; copy a proven repo-local skill into `.apm/skills/<name>/`, register it in `apm.yml`, and run `task pack` (`apm pack --force`).
- **APM guide (`apm-usage` skill + Codex `apm-expert` agent):** Keep `microsoft/apm/packages/apm-guide#v0.39.2` project-scoped under `devDependencies.apm` rather than installing it in `~/.apm/apm.yml`.
- **OpenSpec workflows:** Store your global profile in `~/.config/openspec/config.json` (`openspec config profile`). Run `openspec init --tools codex --scope global` for personal workflows, or use project scope in shared repos.
- **Scope boundary:** APM policy governs packages installed through APM. Harnesses may still load global skills from `~/.agents/skills/` or `~/.codex/skills/`, and OS/sandbox permissions govern filesystem access.

## Curated meta-bundles and two-layer installs

- **Consumer `agent-skills` alias requirement:** Meta-bundles under `plugins/<bundle>/apm.yml` (such as `scientific-literature` and `genomics`) contain no `SKILL.md` or `.apm/` hooks and reference cataloged public skills via `marketplace: agent-skills` without duplicating commit SHAs. Any project installing a meta-bundle must declare this catalog under the alias `agent-skills` in its `apm.yml` `marketplaces:` block (`source: t-silvers/agent-skills`).
- **Two-layer public + private installs:** Keep `plugins/` and `marketplace.json` strictly public-safe and hook-free so multi-target `targets: [antigravity, codex]` installs materialize cleanly under `.agents/skills/`. Consume private org or harness packages directly in the consuming project's `apm.yml` via authenticated Git subdirectory pins or pre-publish sibling local paths with zero embedded tokens.
- **Upstream curation and runtime notes:** See [upstream-notes.md](upstream-notes.md) for intentional upstream exclusions, overlapping skill guidance, MCP boundaries, and runtime prerequisites (including `science-*` environment variables and Dagster/`dlt` notes).

## OpenSpec workflow ownership

Choose **one** installer for `.agents/skills/openspec-*/` in any given project:

| Installer        | Setup                                                                                                           | Refresh                                                     |
| ---------------- | --------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------- |
| **OpenSpec CLI** | Run `openspec init --tools codex --scope project` and commit the generated workflows. Use APM for other skills. | Run `openspec update` and commit the changes.               |
| **APM bundle**   | Run `openspec init --tools none`, install an OpenSpec bundle via APM, and commit `apm.yml` + `apm.lock.yaml`.   | Run `apm update <bundle>@agent-skills` and review the lock. |

Mixing both installers can cause `openspec update` to remove workflow files still tracked in `apm.lock.yaml`.

In this repository, `openspec/config.yaml` references store `specs` (`t-silvers/specs`), while all single-repo skill and bundle specs live in `openspec/`. Standalone clones and CI stay store-optional and validate without any external store registered.

## Cutting a tagged release

1. Ensure the working tree is clean, `marketplace.json` is current (`task pack`), and `task check` passes.
2. Update `version:` in `apm.yml`, commit, and push `main`.
3. Tag and create a GitHub release:

```sh
git tag -a v1.0.0 -m "Release v1.0.0"
git push origin refs/tags/v1.0.0
gh release create v1.0.0 --verify-tag --generate-notes
```
