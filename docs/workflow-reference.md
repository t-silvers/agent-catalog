# Workflow reference

[Back to README](../README.md)

Practical guide for installing and updating skills from `agent-catalog`, approving MCP-bearing bundles, separating project and user scope, previewing local edits, and cutting catalog releases.

## Installing and updating skills

### Self-contained project manifests

Declare `t-silvers/agent-catalog` under `marketplaces:` in your project's `apm.yml` and list packages under `dependencies.apm` as `{ name: <pkg>, marketplace: agent-catalog }`, then run `apm install`.

Editing `apm.yml` directly (rather than running positional `apm install <pkg>@agent-catalog`) keeps the manifest self-contained: fresh clones and CI resolve packages from `marketplaces:` without requiring a separate `apm marketplace add` step, and `apm.yml` keeps readable marketplace references instead of resolved raw URLs.

### Reviewing updates intentionally

Skill updates change agent instructions, so it helps to review them deliberately rather than letting them drift mid-task:

```sh
apm update --dry-run
apm update <pkg>@agent-catalog
# Or refresh every declared dependency:
apm update --yes
```

### Fresh clones and isolated sandboxes

To reproduce locked revisions on a fresh clone and verify integrity:

```sh
apm install --frozen
apm audit --ci
```

For air-gapped sandboxes or evaluations, materialize locked skills into a target directory before cutting network access:

```sh
apm install --root <sandbox-dir> --frozen
```

APM coordinates state-changing commands with `~/.apm-local/.apm-lifecycle.lock`, so sandboxed environments running `apm install` or `apm audit` need write access to both `~/.apm` and `~/.apm-local`.

## MCP bundles and executable approval

Most bundles in `plugins/` contain skills only. Bundles that also declare a read-only stdio MCP server (such as `dlt-mcp`) follow APM's executable approval rules:

- **Default behavior (no `executables:` block):** When a project has no `executables:` block in `apm.yml`, `apm install` deploys direct MCP-bearing bundles right away.
- **Opting into pinned approval (`executables.allow`):** To pin executable primitives by SHA-256 digest, inspect pending entries with `apm approve --pending`, run `apm approve <pkg>` for every executable-bearing package the project uses (or `apm approve --user <pkg>` for a machine-local personal grant), and re-run `apm install`. Adding the first approval enables the default-deny `executables:` gate for the project, so approve all desired executable-bearing packages before reinstalling.
- **Transitive MCP servers:** Depth-2+ transitive self-defined MCP servers park as `untrusted-transitive` until approved with `apm approve <pkg>` and reinstalled. `--trust-transitive-mcp` applies to a single invocation only and fails `apm audit --ci`, so use `apm approve` for durable installs.
- **Secret-backed registry MCP servers:** If your own `apm.yml` adds registry MCP servers that require API keys, omit `env:` overrides on those entries so APM resolves credentials from your shell environment or secret manager at install time instead of writing literal keys or `"${VAR}"` placeholders into harness configs. Use object form with per-server `targets:` when one harness already connects through a native or OAuth integration.

## Project vs. user scope

- **Prefer project scope for domain skills and bundles:** Keeping bundles like `roles`, `dbt`, `docker`, or `lean` in each repository's `apm.yml` keeps unrelated sessions focused and gives every contributor the same setup.
- **Keep user scope (`~/.apm/apm.yml`) lean:** Reserve global installs (`apm install -g` / `apm uninstall -g`) for cross-repository utilities and shared read-only MCP servers.
- **GUI harness plugins vs. APM:** Hosted or OAuth MCP integrations fit naturally in harness-native plugins, while portable skills and project bundles are easier to share across harnesses through APM's `.agents/skills/` layout.
- **Scope boundary:** APM governs packages installed through APM. Individual harnesses may still load global skills from `~/.agents/skills/` or harness-specific directories, and OS or sandbox settings govern filesystem access.

## Curated bundles and private packages

Bundles under `plugins/<bundle>/apm.yml` are public, hook-free, target-agnostic manifests that reference cataloged skills via `{ name, marketplace: agent-catalog }` without duplicating commit SHAs. Any project installing a bundle should declare this catalog under the alias `agent-catalog` (`source: t-silvers/agent-catalog`).

If a project also needs private organization skills or internal MCP servers, keep them out of this public catalog and declare them directly in the consuming project's `apm.yml` using authenticated Git URLs or local paths (without embedded tokens).

See [upstream-notes.md](upstream-notes.md) for curation rationale, intentional upstream exclusions, and runtime caveats.

## Previewing local edits, adding skills, and releases

### Previewing unreleased catalog edits

To test local changes to `apm.yml`, `.apm/skills/`, or `plugins/` without overwriting your global `agent-catalog` registration, register this checkout's `apm.yml` under a temporary preview name:

```sh
apm marketplace add ./apm.yml --name agent-catalog-dev
apm marketplace browse agent-catalog-dev --offline
```

Alternatively, point a scratch project's `marketplaces:` entry at this checkout's `./apm.yml`. Keeping your global `agent-catalog` registration pointed at `t-silvers/agent-catalog` prevents origin mismatches when running `apm update` in other repositories.

### Adding or graduating a skill

1. If you refined a cataloged skill inside a consumer project, export your edits as a patch with `apm export-patch`.
2. Add the runtime skill directory under `.apm/skills/<name>/` containing `SKILL.md` plus any optional `references/`, `scripts/`, and `assets/` (leave out nested `apm.yml`, evaluation suites, or vendor-specific harness files).
3. Register `name`, `description`, and `source: ./.apm/skills/<name>` under `marketplace.packages` in [apm.yml](../apm.yml), and add a row to the Authored skills table in [README.md](../README.md).
4. Regenerate [marketplace.json](../marketplace.json), update [apm.lock.yaml](../apm.lock.yaml), and verify:

   ```sh
   task pack
   apm install
   task format
   task check
   task apm:check
   task pack:check
   ```

`biome.json` intentionally excludes `.apm/`, `openspec/`, `apm.lock.yaml`, and `marketplace.json` so YAML frontmatter and generated manifests are not reformatted. `task check` runs `scripts/lint_skills.py`, `shellcheck`, schema checks, and `openspec validate --all --strict` for the specs tracked under `openspec/specs/`.

### Cutting a tagged release

1. Confirm the working tree is clean and `task doctor`, `task check`, `task apm:check`, and `task pack:check` all pass.
2. Update `version:` in [apm.yml](../apm.yml), commit, and push `main`.
3. Create and publish the release tag:

   ```sh
   git tag -a v0.1.0 -m "Release v0.1.0"
   git push origin refs/tags/v0.1.0
   gh release create v0.1.0 --verify-tag --generate-notes
   ```
