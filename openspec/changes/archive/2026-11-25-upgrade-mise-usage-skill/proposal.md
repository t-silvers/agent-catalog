# Proposal

## Why

The current `mise-usage` skill (`skills/mise-usage/`) is too generic to enforce opinionated personal project practices, ships an unusable offline reference, and lacks meaningful behavioral evaluation:

1. **Generic guidance misses core workflow opinions:** `SKILL.md` does not express the read-only global-config superset model (seeding portable project `mise.toml` files from `~/.config/mise/config.toml` or `.tool-versions` so local tool caches stay lean), backend selection rules, the `fnox` + keychain default for secrets vs dotenv for lightweight config, the Go Task vs `[tasks]` boundary with global chore/scaffold tasks, or a reusable Python scaffold preset.
2. **Broken offline documentation:** `skills/mise-usage/references/docs.md` fetches `jdx/mise/main/llms.txt` (1,033 lines), of which 76% (788 lines) is Rust contributor/architecture prose and only 245 lines is an outdated cheat sheet. Fast-moving areas—such as `pypi:` replacing `pipx:`, `uv_venv_auto`, `[deps.uv]`, backend resolution order (with `ubi:` deprecated), and `[secrets.fnox]`—are missing or stale.
3. **Weak evaluation coverage:** `evals/mise-usage/` has only a single trivial env-var case (`project-local-app-mode`), no 2-arm Promptfoo A/B suite testing baseline-vs-skill lift on real traps, and no negative trigger check distinguishing `mise` from `uv add`.

## What Changes

- **Rewrite `skills/mise-usage/SKILL.md`** with concise, opinionated guidance covering:
  - Read-only global config (`~/.config/mise/config.toml`) as the machine/multi-repo superset; project `mise.toml` duplicates only needed tools (seeded from global config or `mise generate config -t .tool-versions`, matching global versions and backends for lean tool caches, then pruned); agents must ask explicit permission before modifying `~/.config/mise/config.toml` or `~/.config/mise/tasks/`.
  - Version pinning policy: pin core runtimes and high-churn tools; default to `"latest"` otherwise.
  - Tool backend policy: use mise registry defaults; specify an explicit backend only when tool developers explicitly recommend a non-default backend or the tool is absent from the registry (following mise's current resolution order and agreeing with global config).
  - Task boundary: prefer Go Task (`Taskfile.yml`, deferring to `taskfile-authoring` when available) for project workflows, permit lightweight `[tasks]` when sensible, and use global `~/.config/mise/tasks/` for inherited chores and `scaffold:*` presets.
  - Config & secrets: use `[env]` / dotenv for lightweight non-secret configuration; default to `fnox` + keychain (`[secrets.fnox]`, task `secrets = [...]`, `mise x --secrets`) for secrets while respecting existing secret setups.
  - Explicit task-to-doc routing table pointing agents to the exact topic reference file instead of reading all docs.
- **Bundle a reusable Python scaffold preset** at `skills/mise-usage/assets/scaffolds/python` (mise cookbook file task installing `python` + `uv` and leaving project tasks to Go Task) and document using `~/.config/mise/tasks/scaffold/python` or asking permission before installing the preset globally.
- **Replace monolithic `references/docs.md` with 10 topic-split upstream docs** fetched directly from `jdx/mise/main/docs/` (`backends.md`, `pypi.md`, `python-uv.md`, `secrets.md`, `fnox.md`, `configuration.md`, `ci.md`, `agents.md`, `presets.md`, `task-discovery.md`) via a simple shell `skills/mise-usage/scripts/update.sh` that rewrites VitePress root-relative links for offline link checks; update `biome.json` to exclude all fetched snapshots under `skills/mise-usage/references/*.md`.
- **Upgrade `evals/mise-usage/` and trigger routing:** add a 2-arm Promptfoo A/B suite (`evals/mise-usage/promptfooconfig.yaml`) with 6 trap cases (including read-only global config, modern `pypi:`/`uv`, `fnox` vs dotenv, task/scaffold boundaries, CI split + `mise exec`, and doc-routing selectivity), refresh `evals/mise-usage/evals.json` and fixtures, and add a negative `uv add` trigger check to `evals/triggers.promptfoo.yaml`.

## Capabilities

### New Capabilities

- `mise-usage-skill`: Behavioral contract for the `mise-usage` Agent Skill covering opinionated `mise.toml` authoring, read-only global-config alignment, backend resolution, secrets/dotenv boundaries, scaffold presets, topic-routed offline docs, and A/B + trigger evaluations.

### Modified Capabilities

- `skill-authoring`: Update `Skill-owned offline reference updates` so `skills/mise-usage/scripts/update.sh` refreshes topic-split upstream `jdx/mise/docs/*.md` snapshots instead of the monolithic `llms.txt` into `references/docs.md`.

## Impact

- `skills/mise-usage/SKILL.md`, `skills/mise-usage/scripts/update.sh`, `skills/mise-usage/references/*` (replace `docs.md` with 10 topic snapshots), `skills/mise-usage/assets/scaffolds/python`
- `evals/mise-usage/promptfooconfig.yaml`, `evals/mise-usage/evals.json`, `evals/mise-usage/README.md`, `evals/mise-usage/files/*`, `evals/triggers.promptfoo.yaml`
- `biome.json` (exclude `skills/mise-usage/references/*.md`), `apm.lock.yaml` / `.agents/skills/mise-usage/` (refreshed via `task dev:install NAME=mise-usage`), `marketplace.json` (if metadata/description changes)
