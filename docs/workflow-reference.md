# Workflow reference

[Back to README](../README.md)

## Local preview and registration

For normal project installs, declare `source: t-silvers/agent-skills` in the project's `apm.yml` so APM locks portable Git revisions from `marketplace.json`.

To test unreleased local edits from this checkout before pushing, declare a temporary `marketplaces:` entry in a scratch project's `apm.yml` pointing at this checkout's local `./apm.yml` (or use a throwaway alias—never overwrite your global `agent-skills` alias in `~/.apm/marketplaces.json` with a local `file://` path).

When a project omits `marketplaces`, APM falls back to your user-level `~/.apm/marketplaces.json` (which should remain pointed at `t-silvers/agent-skills`). When a project declares `agent-skills` explicitly, that declaration takes precedence.

## Refreshing downstream consumer repos

Because consumer `apm.yml` files resolve `t-silvers/agent-skills` from GitHub, check and refresh downstream repositories **after** pushing a release to `agent-skills` (prefer refreshing on tagged releases rather than every unrelated `main` commit):

```sh
# Read-only health check using `apm update --dry-run` (works on dirty repos and catches removed skills)
task project:check ROOTS="$HOME/Developer/projects"

# Discover local consumers and/or GitHub-wide apm.yml matches (including uncloned repos & templates)
task project:inventory ROOTS="$HOME/Developer/projects" GITHUB_OWNER="<owner>"
task project:inventory GITHUB_OWNER="<owner>" QUERY="<skill-to-remove>"

# Legacy read-only outdated check (checks branch HEAD only; does not detect removed catalog entries)
task project:outdated ROOTS="$HOME/Developer/projects"

# Refresh clean local consumer repos (pass `-- <pkg>@agent-skills` to avoid updating unrelated deps)
task project:update ROOTS="$HOME/Developer/projects" -- --dry-run
task project:update PROJECT="../my-project"
```

- **Local discovery:** `scripts/sync-consumers.py` matches consumer `apm.yml` files referencing either `source: <owner>/<catalog>` or `marketplace: <catalog-alias>` (covering projects relying on user-level `~/.apm/marketplaces.json`), and skips dirty Git worktrees during `project:update` by default (pass `-- --allow-dirty` to override). Keep machine-local `APM_CONSUMER_ROOTS` and any post-push read-only check wrapper (`task check` -> `git push` -> `task project:check`) in gitignored `Taskfile.local.yml`, which `Taskfile.yml` includes automatically when present. Never run mutating `project:update` automatically inside `git push`.
- **Pre-removal blast-radius check:** Before removing or renaming a catalog skill, run `task project:inventory GITHUB_OWNER="<owner>" QUERY="<skill>"` (plus local `APM_CONSUMER_ROOTS`) to surface every consumer repo and nested bootstrap template that still references it.
- **Optional read-only CI check for standalone consumers:** Use the public reusable workflow `t-silvers/github-actions/.github/workflows/reusable-apm-check.yml@v0.2.2` (SHA-pinned; `permissions: contents: read`, default APM `0.39.2`, zero lockfile writes). The legacy `.github/workflows/check-apm-skills.yml` workflow was retired in `v0.4.0`. While `t-silvers/agent-skills` is private, prefer a read-only GitHub App (`Contents: Read` on `agent-skills`) via `with.apm_app_repositories: 'agent-skills'` and `secrets.apm_app_client_id` + `secrets.apm_app_private_key` (with `secrets.apm_token` available only as an optional fallback; omit auth secrets once the catalog is public):

```yaml
name: Check APM Skills
on:
  schedule:
    - cron: '0 9 * * 1'
  workflow_dispatch:
permissions:
  contents: read
jobs:
  check:
    uses: t-silvers/github-actions/.github/workflows/reusable-apm-check.yml@ddaec7689b5ba31db88ea852e7cc9262eec4d28b # v0.2.2
    with:
      apm_app_repositories: 'agent-skills'
    secrets:
      apm_app_client_id: ${{ secrets.APM_APP_CLIENT_ID }} # optional; preferred while catalog is private
      apm_app_private_key: ${{ secrets.APM_APP_PRIVATE_KEY }}
      # Optional fallback instead of GitHub App auth:
      # apm_token: ${{ secrets.APM_SKILLS_TOKEN }}
```

Keep two-layer repositories that mix private packages, sibling local paths, or executable/hook approvals on local `task project:check` / `task project:update` rather than public CI workflows.

## Personal vs project scopes

- **Global control plane (`skill-manager` and `project-kickoff` only):** Keep `~/.apm/marketplaces.json` pointing to `t-silvers/agent-skills` (not a local `file://` path) and restrict `~/.apm/apm.yml` strictly to day-0 control-plane skills (`skill-manager` and `project-kickoff`, bootstrapped opt-in via `task skills:bootstrap` in `agent-stack`). Never install `roles` or domain bundles globally via APM—Antigravity loads roles via its native `agent-roles` plugin (`task agy:plugin:install`) and Codex loads them via `~/.agents/skills/` symlinks.
- **GUI plugins vs. APM catalog:** Keep personal hosted or OAuth MCP integrations in your GUI harness plugins—for example, keep zero-skill MCPs like `parallel` always enabled and toggle OAuth/skill-heavy plugins like `notion` on demand. Manage all reusable domain skills and `plugins/` meta-bundles per project via `agent-skills` so non-relevant skills do not bloat global context.
- **Promoting local skills & exporting patches:** Use native `apm export-patch` to export edits made to cataloged skills in a consumer project; use `task skill:promote SRC=<path>` to graduate a proven repo-local skill into `skills/<name>/` and `evals/<name>/`.
- **APM guide (`apm-usage` skill + Codex `apm-expert` agent):** Keep `microsoft/apm/packages/apm-guide#v0.39.2` project-scoped rather than installing it in `~/.apm/apm.yml` (which stays restricted to `skill-manager` and `project-kickoff`). This repo tracks it under `devDependencies.apm`.
- **OpenSpec workflows:** Store your global profile in `~/.config/openspec/config.json` (`openspec config profile`). Run `openspec init --tools codex --scope global` for personal workflows, or use project scope in shared repos.
- **Scope boundary:** APM policy governs packages installed through APM. Harnesses may still load global skills from `~/.agents/skills/` or `~/.codex/skills/`, and OS/sandbox permissions govern filesystem access.

## Curated meta-bundles and two-layer installs

- **Consumer `agent-skills` alias requirement:** Meta-bundles under `plugins/<bundle>/apm.yml` (such as `scientific-literature` and `genomics`) contain no `SKILL.md` or `.apm/` hooks and reference cataloged public skills via `marketplace: agent-skills` without duplicating commit SHAs. Any project installing a meta-bundle must declare this catalog under the alias `agent-skills` in its `apm.yml` `marketplaces:` block (`source: t-silvers/agent-skills`).
- **Two-layer public + private installs:** Keep `plugins/` and `marketplace.json` strictly public and hook-free so multi-target `targets: [antigravity, codex]` installs materialize cleanly under `.agents/skills/`. Consume private org or harness packages (such as private harness skills or separate `targets: [codex]` hook packages) directly in the consuming project's `apm.yml` via authenticated Git subdirectory pins or pre-publish sibling local paths (`../<private-repo>/packages/...`) with zero embedded tokens.
- **Upstream curation and runtime notes:** See [upstream-notes.md](upstream-notes.md) for intentional upstream exclusions, overlapping skill guidance, MCP boundaries, and runtime prerequisites (including `science-*` environment variables and Dagster/`dlt` notes).

## OpenSpec workflow ownership

Choose **one** installer for `.agents/skills/openspec-*/` in any given project:

| Installer        | Setup                                                                                                           | Refresh                                                     |
| ---------------- | --------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------- |
| **OpenSpec CLI** | Run `openspec init --tools codex --scope project` and commit the generated workflows. Use APM for other skills. | Run `openspec update` and commit the changes.               |
| **APM bundle**   | Run `openspec init --tools none`, install an OpenSpec bundle via APM, and commit `apm.yml` + `apm.lock.yaml`.   | Run `apm update <bundle>@agent-skills` and review the lock. |

Mixing both installers can cause `openspec update` to remove workflow files still tracked in `apm.lock.yaml`.

In this repository, `openspec/config.yaml` optionally references `agent-stack-specs` for cross-repo contracts, while all single-repo skill and bundle specs live in `openspec/`. Standalone clones and CI stay store-optional and validate without any external store registered.

## Optional Promptfoo model configuration (`agent-models/v1`)

Live Promptfoo runs (`task eval`, `task eval:run`, `task eval:triggers`) keep personal subscription choices out of `mise.toml` and resolve model targets via `evals/resolve-models.py` using lowest-to-highest precedence:

1. User base: `${XDG_CONFIG_HOME:-~/.config}/agent-models/config.toml` (skipped when `AGENT_MODELS_NO_USER_CONFIG=1` or `--config-only` is set).
2. Repo-shared / repo-local overrides: `.agent-models.toml` and gitignored `.agent-models.local.toml`.
3. Explicit external overlay: `$AGENT_MODELS_CONFIG` (or `MODELS_CONFIG=<path>`).
4. Invocation overrides: `PROFILE=<name>` (default `skill-eval`), `PROVIDER=<spec>` / `EVAL_PROVIDER`, `GRADER=<spec>` / `EVAL_GRADER`, or direct `-- --providers <id>` passthrough.

Subscription CLI specs (`agy[:<model>][@<effort>]`, `codex[:<model>][@<effort>]`) run hermetically via `evals/cli-provider.sh`, unsetting API keys (`GEMINI_API_KEY`, `GOOGLE_API_KEY`, `OPENAI_API_KEY`, `CODEX_API_KEY`, plus channel `scrub_env`) to avoid accidental per-token billing. `task check`, `task eval:validate`, and GitHub Actions CI never read external model configs or make model calls.

## Sandboxed worktree A/B skill evaluations (`nono` v0.82.0)

In addition to text-only Promptfoo routing/rubric suites, `evals/worktree_ab/` evaluates core authored skills on real tool-enabled Git worktree fixtures inside `nolabs-ai/nono` (`v0.82.0`, zero Docker/Colima VMs):

- **Kernel isolation invariants:** Every arm runs in a fresh ephemeral Git working copy with a dedicated per-session `TMPDIR`, extending `default` with `groups.exclude: ["system_write_macos"]`, declarative `environment.allow_vars`, API-key scrubbing, and the hidden oracle mounted strictly as an **out-of-worktree sibling `:ro` directory** (explicitly denied during agent edits, read-only with `network.block: true` and SHA-256 integrity checks during oracle scoring).
- **100% offline verification gate:** `task eval:worktree:check` (run automatically by `task check`) verifies `nono` profile validation, `:ro` oracle / `~/.ssh` / env-scrub kernel enforcement, and every fixture's unfixed-fails -> reference-passes invariant with zero LLM calls.
- **On-demand paired A/B runs & retirement rule:** `task eval:worktree:run RUNNER=codex:gpt-5.3-codex@high SKILL=taskfile-authoring` (or `DRY_RUN=1` / `RUNNER=fake`) compares Condition A (bare baseline) against Condition B (`.agents/skills/<name>` installed and excluded from diff size via `.git/info/exclude`), reporting oracle pass/fail, wall time, and diff size. Whenever bare baseline already matches Condition B across all positive fixtures (0% lift), the runner emits a `RETIRE_CANDIDATE` retirement signal to demote/retire the skill or harden its fixtures; any positive or negative-control regression fails with `REGRESSING`.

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
