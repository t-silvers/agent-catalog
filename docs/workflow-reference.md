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

- **GUI plugins vs. APM catalog:** Keep personal hosted or OAuth MCP integrations in your GUI harness plugins—for example, keep zero-skill MCPs like `parallel` always enabled and toggle OAuth/skill-heavy plugins like `notion` on demand. Manage all reusable domain skills and `plugins/` meta-bundles per project via `agent-skills` so non-relevant skills do not bloat global context.
- **APM guide (`apm-usage` skill + Codex `apm-expert` agent):** For user-level use, declare `microsoft/apm/packages/apm-guide#v0.37.0` in `~/.apm/apm.yml` (or `$APM_HOME/apm.yml`) and run `apm install -g --target codex`. For project-level use, declare it in the project's `apm.yml` (this repo tracks it under `devDependencies.apm`).
- **OpenSpec workflows:** Store your global profile in `~/.config/openspec/config.json` (`openspec config profile`). Run `openspec init --tools codex --scope global` for personal workflows, or use project scope in shared repos.
- **Scope boundary:** APM policy governs packages installed through APM. Harnesses may still load global skills from `~/.agents/skills/` or `~/.codex/skills/`, and OS/sandbox permissions govern filesystem access.

## Curated meta-bundles and two-layer installs

- **Consumer `agent-skills` alias requirement:** Meta-bundles under `plugins/<bundle>/apm.yml` (such as `scientific-literature` and `genomics`) contain no `SKILL.md` or `.apm/` hooks and reference cataloged public skills via `marketplace: agent-skills` without duplicating commit SHAs. Any project installing a meta-bundle must register this catalog under the alias `agent-skills` (in its `apm.yml` `marketplaces:` block or via `apm marketplace add ... --name agent-skills`).
- **Two-layer public + private installs:** Keep `plugins/` and `marketplace.json` strictly public and hook-free so multi-target `targets: [antigravity, codex]` installs materialize cleanly under `.agents/skills/`. Consume private org or harness packages (such as private harness skills or separate `targets: [codex]` hook packages) directly in the consuming project's `apm.yml` via authenticated Git subdirectory pins or pre-publish sibling local paths (`../<private-repo>/packages/...`) with zero embedded tokens.
- **Science skill runtime notes:** The curated `science-*` entries from `google-deepmind/science-skills` intentionally exclude upstream `uv`, `credentials`, and `workflow_skill_creator` to avoid colliding with `astral-uv`, `my-skill-creator`, and Keychain-backed secret management. Ensure `uv` is available on `PATH` (for example via `mise`). Most databases work keyless at lower rate limits; when an API key is needed (`ALPHAGENOME_API_KEY`, `NCBI_API_KEY`, `OPENALEX_API_KEY`, `OPENFDA_API_KEY`, `USER_EMAIL`), supply it via standard environment variables (such as `fnox`/`mise` grants or a gitignored project `.env`) rather than appending plaintext keys to `~/.env`.

## OpenSpec workflow ownership

Choose **one** installer for `.agents/skills/openspec-*/` in any given project:

| Installer        | Setup                                                                                                           | Refresh                                                     |
| ---------------- | --------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------- |
| **OpenSpec CLI** | Run `openspec init --tools codex --scope project` and commit the generated workflows. Use APM for other skills. | Run `openspec update` and commit the changes.               |
| **APM bundle**   | Run `openspec init --tools none`, install an OpenSpec bundle via APM, and commit `apm.yml` + `apm.lock.yaml`.   | Run `apm update <bundle>@agent-skills` and review the lock. |

Mixing both installers can cause `openspec update` to remove workflow files still tracked in `apm.lock.yaml`.

In this repository, `openspec/config.yaml` optionally references `agent-stack-specs` for cross-repo contracts, while all single-repo skill and bundle specs live in `openspec/`. Standalone clones and CI stay store-optional and validate without any external store registered.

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
