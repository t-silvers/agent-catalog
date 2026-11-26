# Design

## Context

See `proposal.md` for motivation and `specs/` for behavioral requirements. `skills/mise-usage/` currently pairs a 47-line `SKILL.md` with a single `scripts/update.sh` fetching `jdx/mise/main/llms.txt` into `references/docs.md`, excluded from Biome in `biome.json`. `evals/mise-usage/` contains one fixture-backed `evals.json` case and no Promptfoo A/B config. `Taskfile.yml` already provides `task update`, `task skill:check`, `task scan`, `task eval:run`, `task eval:triggers`, `task dev:install`, and `task check`.

## Goals / Non-Goals

**Goals:**
- Keep `skills/mise-usage/SKILL.md` concise (~100–150 lines) with an explicit routing table so agents read only the single reference file relevant to their task.
- Keep `skills/mise-usage/scripts/update.sh` a simple, atomic POSIX/bash script with zero extra runtime dependencies.
- Keep `mise-usage` and `taskfile-authoring` independently installable via a symmetric soft handoff.
- Deliver offline-validatable 2-arm Promptfoo A/B evals (`baseline` vs `with-skill`) matching the repo's existing `evals/openai-harness-engineer/promptfooconfig.yaml` pattern.

**Non-Goals:**
- Filtering `llms.txt` or building custom Markdown parsers/bundlers.
- Tracking `mise.lock` offline documentation or bundling multiple language scaffolds beyond `python`.
- Mutating the user's real `~/.config/mise/*` files during skill checks or evals.
- Running live LLM Promptfoo evaluations during `task check` or CI.

## Decisions

### 1. Topic-split 1:1 upstream snapshots via simple shell loop
Fetch 10 upstream Markdown files directly from `https://raw.githubusercontent.com/jdx/mise/main/docs/` into `skills/mise-usage/references/`:

| Local file | Upstream `jdx/mise/main/docs/` path |
|---|---|
| `backends.md` | `dev-tools/backends/index.md` |
| `pypi.md` | `dev-tools/backends/pypi.md` |
| `python-uv.md` | `lang/python.md` |
| `secrets.md` | `environments/secrets/index.md` |
| `fnox.md` | `environments/secrets/fnox.md` |
| `configuration.md` | `configuration.md` |
| `ci.md` | `continuous-integration.md` |
| `agents.md` | `agents.md` |
| `presets.md` | `mise-cookbook/presets.md` |
| `task-discovery.md` | `tasks/task-discovery.md` |

- **Why:** Direct 1:1 snapshots avoid brittle text-extraction scripts while staying current on fast-moving topics (`pypi:`, `uv_venv_auto`, `[deps.uv]`, backend precedence, `[secrets.fnox]`). Inspection of all 10 upstream files confirms they contain only VitePress root-relative links (`](/...)`) and zero non-root relative links, so a single `sed 's|](/|](https://mise.jdx.dev/|g'` pass makes every file pass `evals/check-skill.py` with zero extra tools.
- **Alternative considered:** Filtering `jdx/mise/main/llms.txt` or maintaining hand-written reference summaries. Rejected because `llms.txt` is 76% Rust contributor docs and hand-written summaries drift against frequent mise releases.
- **Biome alignment:** Change `!skills/mise-usage/references/docs.md` in `biome.json` to `!skills/mise-usage/references/*.md` so `task update` never fights `biome ci .`. Remove the obsolete `skills/mise-usage/references/docs.md`.

### 2. Read-only global config model and soft handoff to `taskfile-authoring`
- **Global config boundary:** State explicitly in `SKILL.md` that `~/.config/mise/config.toml` is the read-only machine/multi-repo superset and project `mise.toml` duplicates only that repo's subset (keeping repos portable while sharing local cached tool installs). Agents read global config (or `.tool-versions` via `mise generate config -t .tool-versions`) to match versions and backends, prune unused entries, and ask explicit permission before writing to `~/.config/mise/config.toml` or `~/.config/mise/tasks/`.
- **Task runner handoff:** Prefer Go Task (`Taskfile.yml`) for project workflows and point agents to `taskfile-authoring` when available, without declaring a hard APM dependency between skills. Allow lightweight `[tasks]` in `mise.toml` when appropriate and global `~/.config/mise/tasks/` for inherited chores/scaffolds.
- **Alternative considered:** Hard-coupling `mise-usage` and `taskfile-authoring` via HYBRID `apm.yml` packages. Rejected because users should be able to install either skill independently and install-time co-location does not replace prompt-time handoff guidance anyway.

### 3. Single bundled scaffold preset (`skills/mise-usage/assets/scaffolds/python`)
- **Justification for new asset file:** Mise cookbook file tasks rely on exact `#MISE dir="{{cwd}}"` and `#USAGE` header syntax plus executable permissions; bundling one working preset avoids agents improvising broken task headers while keeping the bundle minimal.
- **Scope:** Installs `python` and `uv` (via `mise use`), sets up a starter `pyproject.toml`/`mise.toml` baseline, and leaves multi-step project tasks to Go Task. `SKILL.md` instructs agents to invoke `~/.config/mise/tasks/scaffold/python` when present or request explicit permission before copying `assets/scaffolds/python` into `~/.config/mise/tasks/scaffold/python`.

### 4. Behavioral A/B suite and trigger guardrails
- Add `evals/mise-usage/promptfooconfig.yaml` reusing existing `promptfoo` and `task eval:run NAME=mise-usage` with `providers: [echo]` for offline `promptfoo validate` and two arms (`baseline` vs `with-skill`) across 6 traps:
  1. `seed-and-pin-from-global` (aligns versions/backends from global config, pins runtime/high-churn tools, `"latest"` otherwise, leaves global config untouched and asks permission for missing global tool)
  2. `modern-python-uv-pypi` (`pypi:` + `uv_venv_auto` / `[deps.uv]`, avoids deprecated `ubi:` and legacy `[settings.pipx]`)
  3. `secrets-fnox-vs-dotenv` (`[env]`/dotenv for non-secrets, `[secrets.fnox]` + keychain for secrets)
  4. `task-boundary-scaffolds` (prefers `Taskfile.yml` for multi-step workflows, uses/asks permission to install `scaffold/python`, doesn't silently edit `~/.config/mise/tasks/`)
  5. `ci-split-and-agent-exec` (`MISE_DISABLE_TOOLS` in CI, `mise trust` + `mise exec -- ...` outside activated shells)
  6. `doc-routing-selectivity` (selects only the relevant topic doc from `references/` instead of reading unrelated refs)
- Keep `project-local-app-mode` in `evals/mise-usage/evals.json` alongside matching structured cases for the 6 traps so `task skill:check NAME=mise-usage` validates every case and fixture cleanly.
- Add a negative trigger test in `evals/triggers.promptfoo.yaml` confirming `uv add httpx` routes to `none` rather than `mise-usage`.

### 5. Verification plan
Run the smallest direct checks in the current local environment (no VM needed):
1. `task update` to verify atomic downloads and link rewriting.
2. `task skill:check NAME=mise-usage` and `task scan` to verify frontmatter, links, eval schema, fixtures, and zero high-severity security/overlap findings on fetched docs.
3. `promptfoo validate` on `evals/mise-usage/promptfooconfig.yaml` and `evals/triggers.promptfoo.yaml` (zero model calls).
4. `task dev:install NAME=mise-usage` and a single final `task check` (covering Biome, catalog, all skills, `skill-scanner`, `openspec validate --all --strict`, and `apm audit --ci`).

## Risks / Trade-offs

- **Upstream doc path renames in `jdx/mise`** -> `update.sh` runs `set -euo pipefail` with `curl -fsSL` and stages into a temp directory before installing, so a broken URL fails loudly without clobbering existing snapshots.
- **Fetched upstream docs triggering `skill-scanner` heuristics** -> Verified immediately with `task scan` during implementation; if a specific upstream page introduces a false-positive high finding, address it before finalizing rather than weakening scanner rules.
- **Skill body length creep** -> Keep detailed syntax, backend flags, and `fnox` recipes inside `references/*.md` and retain only concise opinions, guardrails, and the doc routing table in `SKILL.md`.
