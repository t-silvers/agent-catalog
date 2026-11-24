# Workflow reference

[Back to README](../README.md)

## Local preview and registration

For normal project installs, declare `source: t-silvers/agent-skills` in the project's `apm.yml` so APM locks portable Git revisions from `marketplace.json`.

To test unreleased local edits from this checkout before pushing, either point a temporary project's `marketplaces` entry at this checkout's `apm.yml` or register it in your user-level APM registry:

```sh
apm marketplace add ./apm.yml --name agent-skills --offline
```

When a project omits `marketplaces`, APM falls back to your user-level registry. When a project declares `agent-skills` explicitly, that declaration takes precedence.

## Personal vs project scopes

- **APM guide (`apm-usage` skill + Codex `apm-expert` agent):** For user-level use, declare `microsoft/apm/packages/apm-guide#v0.37.0` in `~/.apm/apm.yml` (or `$APM_HOME/apm.yml`) and run `apm install -g --target codex`. For project-level use, declare it in the project's `apm.yml` (this repo tracks it under `devDependencies.apm`).
- **OpenSpec workflows:** Store your global profile in `~/.config/openspec/config.json` (`openspec config profile`). Run `openspec init --tools codex --scope global` for personal workflows, or use project scope in shared repos.
- **Scope boundary:** APM policy governs packages installed through APM. Harnesses may still load global skills from `~/.agents/skills/` or `~/.codex/skills/`, and OS/sandbox permissions govern filesystem access.

## OpenSpec workflow ownership

Choose **one** installer for `.agents/skills/openspec-*/` in any given project:

| Installer        | Setup                                                                                                           | Refresh                                                     |
| ---------------- | --------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------- |
| **OpenSpec CLI** | Run `openspec init --tools codex --scope project` and commit the generated workflows. Use APM for other skills. | Run `openspec update` and commit the changes.               |
| **APM bundle**   | Run `openspec init --tools none`, install an OpenSpec bundle via APM, and commit `apm.yml` + `apm.lock.yaml`.   | Run `apm update <bundle>@agent-skills` and review the lock. |

Mixing both installers can cause `openspec update` to remove workflow files still tracked in `apm.lock.yaml`.

## Cutting a tagged release

1. Ensure the working tree is clean, `marketplace.json` is current (`task catalog:build`), and `task check` passes.
2. Update `version:` in `apm.yml`, commit, and push `main`.
3. Tag and create a GitHub release:

```sh
git tag -a v0.1.0 -m "Release v0.1.0"
git push origin refs/tags/v0.1.0
gh release create v0.1.0 --verify-tag --generate-notes
```

To repair Git hooks or clear pre-commit caches locally, run `mise exec -- pre-commit install` or `mise exec -- pre-commit clean`.
