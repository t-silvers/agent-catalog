---
name: tool-radar
description: Use when consulting or reviewing the user's tool radar, choosing or replacing durable developer tools, CLIs, runtimes, editors/extensions, or foundational data/infra platforms against local radar stances, auditing mise.toml or package lists for radar drift, or recording radar observations, usage footprints, or approved tool decisions. Do not use for routine coding, installing or configuring chosen tools, editing project manifests directly, project-local architecture ADRs, or in-code implementation/application-library picks (e.g., retry, HTTP, utility, or transitive packages) unless the user mentions radar.
compatibility: Requires the radar CLI (v0.7.0+) and a radar directory containing radar.toml selected via --repo, RADAR_REPO, local ./radar.toml, or $XDG_CONFIG_HOME/radar/config.toml (~/.config/radar/config.toml).
metadata:
  author: t-silvers
  version: "0.7.0"
---

# Tool Radar (`radar` CLI)

Consult a local developer-tool decision log (`tools.toml` entity registry + `adrs.toml` + NextGen ADRs) and its non-authoritative evidence layers (`observations/`, `usage/streams/`) via `radar`.

## Preflight (Required Before Running `radar`)

1. Run `radar --version && radar where --json` (or `radar --repo <PATH> where --json` when the user named a radar path). Confirm `radar` is `v0.7.0+`, exits `0`, and returns `"has_radar_config": true` (meaning `radar.toml` is present at the resolved root via `--repo`, `RADAR_REPO`, local `./radar.toml`, or user config `$XDG_CONFIG_HOME/radar/config.toml` / `~/.config/radar/config.toml`).
2. **Never query or mutate a non-radar project's `adrs.toml` (`"has_radar_config": false`, e.g., `"source": "legacy_adrs"`).**
3. If `radar` is missing or `< v0.7.0` (exit `2` on `where`), `"has_radar_config"` is `false`, or `where --json` exits `3`/`4`: state the reason in one line—including `error.code` and `error.message` when user config (`RADAR_CONFIG` / `config.toml`) or `default_repo` is broken—and proceed without radar. **Do not scan parent, sibling, or home directories to locate another radar repo, do not edit `~/.config/radar/config.toml`, and do not run `radar init` without explicit user consent.**

## Core Boundaries

1. **Treat stances as informed defaults, not hard vetoes:**
   - **`not_found`, undecided (`placement: null`), or `status: proposed`** means *unassessed*, **not** forbidden — recommend the best option and note it is unsettled. Still inspect `summary`, `evidence.observations`, and `evidence.usage` when present.
   - **`Caution`/`Hold`/`Avoid` (discouraged rings at or after `retirement_ring`), `retired`, or `superseded`** means *"there was a prior reason not to default here"* — inspect `rationale`, `constraints`, `revisit_when`, and evidence; surface valid exceptions, triggered `revisit_when`, or ecosystem shifts transparently.
   - **`Adopt`/`Trial`** is revisable — flag degradation or stronger alternatives rather than defending a stale default.
2. **Read-only by default & four-plane write discipline:**
   - Treat the radar repository and user-global `~/.config/radar/config.toml` as read-only during routine coding or research unless the user asks to update them.
   - Ask/confirm before mutating `tools.toml` (`radar tool set/remove`), `observations/` (`radar observe add`), or `usage/streams/` (`radar usage sync/sight/retract/archive`) unless explicitly requested. Before `radar observe add`, check `radar observe list --tool <tool> --json` (or `radar lookup <tool> --full --json`) to avoid duplicating an existing note.
   - **Never mint ADRs (`radar note` / `radar decide`), run `radar init`, or edit `~/.config/radar/config.toml` without explicit user approval**, and never edit committed ADRs in place.
   - Keep **portfolio tool stances** (`<radar-root>/docs/decisions/`) distinct from **project-local architecture ADRs** (`<repo>/docs/decisions/`).
3. **Output & path hygiene:**
   - Never copy private project names, machine names, or personal observation/ADR prose from radar output into tracked files, commits, or PRs of another repository. `--no-evidence` omits the entire non-authoritative `evidence` block (observations + usage), **not** authoritative fields (`summary`, `constraints`, `revisit_when`, `decision.rationale`/`consequences`) — always paraphrase and scrub private repo names before citing in public outputs.
   - Never persist machine-local home paths, `~/...`, `file://`, or absolute workspace paths into ADRs, `tools.toml`, observations, or usage metadata.
4. **Always use `--json` (`schema_version: 4`) except on `radar export`, and check exit codes:**
   - `radar export` has no `--json` flag (emits raw BYOR CSV/JSON on stdout and plain-text errors on stderr).
   - `0`: success (including `lookup` outcomes `ambiguous`, `mentioned`, `not_found`, empty results, and non-fatal evidence `warnings`).
   - `1`: opt-in `--fail-on` policy violation on `mise-diff`/`diff` (stdout still holds valid diff JSON, never an `error` envelope).
   - `2`: invalid usage, missing author/scope/`--because`, path-hygiene rejection, invalid transition, ambiguity, or malformed draft.
   - `3`: corrupt ADR, `tools.toml` (`invalid_registry`), config (`adrs.toml`/`radar.toml`/user `config.toml`), unconfigured `where`, or `doctor` error (note: `radar doctor --json` returns a `DoctorReport` with `healthy: false` and `layers.*.errors`, not an `error` envelope).
   - `4`: filesystem error, missing explicit `RADAR_CONFIG`/`default_repo`, dangling config symlink, or active write lock (`busy_lock`).

## Query & Audit Playbook (Read-Only)

Pick the command matching the question; run `radar <subcmd> --help` for full filter flags:

- **Explore a domain, watchlist, or inventory** (do not use `lookup` for domain discovery):
  ```sh
  radar tags --json
  radar list --active --compact --json
  radar list --undecided --json
  radar search "csv streaming" --active --json
  ```
- **Check one specific tool (stance + constraints + live evidence):**
  ```sh
  radar lookup ruff --json                 # up to 3 newest observation snippets + all active usage scopes
  radar lookup ruff --full --json          # all observations with full body strings + all active usage scopes
  radar lookup ruff --no-evidence --json   # omits evidence block; preferred when drafting public-repo docs
  ```
  Inspect top-level `outcome`, `match_kind` (treat `substring` as tentative and follow up with `search`), `tools[]` (`summary`, nullable `placement` and `decision`), `mentions[]`, `evidence`, and `warnings`.
- **Periodic review, timeline, and observations:**
  ```sh
  radar review --json
  radar history <stable-id> --with-evidence --json
  radar observe list --tool ruff --basis observed --json
  radar observe show <id-or-prefix> --json
  ```
- **Fleet usage & manifest drift:**
  ```sh
  radar usage tools --undecided --sort scopes --json    # also --unused, --untracked, --inactive
  radar usage align --prefix thesis/ --json             # also --tool, --tag, --source; or pairwise --project/--machine instead of --prefix
  radar mise-diff --only-drift --json mise.toml         # add --fail-on <inactive|discouraged|undecided|untracked|drift> for CI exit 1
  code --list-extensions | radar diff --only-drift --json -
  ```
- **Resolution & integrity:**
  ```sh
  radar where --json
  radar check --json
  radar doctor --json
  ```

## Proposing & Executing Writes or Exports (HITL)

Propose concise, ready-to-run captures only when session work produces **durable, reusable signal** (a triggered `revisit_when`, a settled multi-repo tool trade-off, a reusable tool quirk, a recurring alias/watchlist entry, or a stale manifest sync) — skip one-off debugging noise, application-local libraries, and zero-choice boilerplate.

**Before drafting or executing any mutating or file-writing command (`tool set/remove`, `observe add`, `usage sync/sight/retract/archive/export`, `note`, `decide`, `export --output`), read [references/capture-playbook.md](references/capture-playbook.md) first.**

## Query Gotchas

- `--undecided` conflicts with `--decided`, `--ring`, `--quadrant`, `--active`, `--status`, and `--revisit` (exit `2`). On `usage tools`, `--unused` conflicts with `--untracked`, `--ambiguous`, `--project`, `--machine`, `--source`, and `--stale-days` (exit `2`).
- `--status` accepts only `proposed`, `accepted`, `deprecated`, `superseded`, or a custom status already in the catalog. `radar export` skips undecided tools and defaults to `--status accepted` (pass `--all-statuses` to include `proposed`).
- `[usage] ignore` suppresses noisy **untracked** specs at read/diff time while preserving tracked, undecided, inactive, discouraged, and ambiguous matches.
