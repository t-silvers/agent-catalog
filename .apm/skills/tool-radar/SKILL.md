---
name: tool-radar
description: Use when consulting or reviewing the user's tool radar, choosing or replacing durable developer tools, CLIs, runtimes, editors/extensions, or foundational data/infra platforms against local radar stances, auditing mise.toml or package lists for radar drift, or recording radar observations, usage footprints, or approved tool decisions. Do not use for routine coding, installing or configuring chosen tools, editing project manifests directly, project-local architecture ADRs, or in-code implementation/application-library picks (e.g., retry, HTTP, utility, or transitive packages) unless the user mentions radar.
compatibility: Requires the radar CLI (v0.7.0+) and a radar directory containing radar.toml selected via --repo, RADAR_REPO, local ./radar.toml, or $XDG_CONFIG_HOME/radar/config.toml (~/.config/radar/config.toml).
metadata:
  author: t-silvers
  version: "0.8.1"
---

# Tool Radar (`radar` CLI)

Consult a local developer-tool decision log (`tools.toml` entity registry + `adrs.toml` + NextGen ADRs) and its non-authoritative evidence layers (`observations/` field log, `usage/streams/` observed inventory) via `radar`.

## Preflight (Required Before Running `radar`)

1. Run `radar --version && radar where --json` (or `radar --repo <PATH> where --json` when the user named a radar path). Confirm `radar` is `v0.7.0+`, exits `0`, and returns `"has_radar_config": true` (meaning `radar.toml` is present at the resolved root via `--repo`, `RADAR_REPO`, local `./radar.toml`, or user config `$XDG_CONFIG_HOME/radar/config.toml` / `~/.config/radar/config.toml`).
2. **Never query or mutate a non-radar project's `adrs.toml` (`"has_radar_config": false`, e.g., `"source": "legacy_adrs"`).**
3. If `radar` is missing or `< v0.7.0` (exit `2` on `where`), `"has_radar_config"` is `false`, or `where --json` exits `3`/`4`: state the reason in one line—including `error.code` and `error.message` when user config (`RADAR_CONFIG` / `config.toml`) or `default_repo` is broken—and proceed without radar. **Do not scan parent, sibling, or home directories to locate another radar repo, do not edit `~/.config/radar/config.toml`, and do not run `radar init` without explicit user consent.**

## Core Boundaries

1. **Treat stances as conditional, informed defaults—not hard vetoes:**
   - Rings express fit **conditional on problem, ecosystem, and project stack** (not raw install count): `Adopt` (proven default or approved conditional choice), `Trial` (likely fit whose contours are being validated), `Assess` (open evaluation / overlapping competitors / unresolved trade-offs), and `Hold`/`Avoid` (discouraged, superseded, or broken).
   - **`not_found`, undecided (`placement: null`), or `status: proposed`** means *unassessed*, **not** forbidden — recommend the best option and note it is unsettled. Still inspect `summary`, `evidence.observations`, and `evidence.usage` when present.
   - **`Caution`/`Hold`/`Avoid` (discouraged rings at or after `retirement_ring`), `retired`, or `superseded`** means *"there was a prior reason not to default here"* — inspect `rationale`, `constraints`, `revisit_when`, and evidence; surface valid exceptions, triggered `revisit_when`, or ecosystem shifts transparently.
   - **`Adopt`/`Trial`** is revisable — when comparing a brand-new or undocumented competitor against an incumbent, read the incumbent's ADR (`Decision Outcome`, `Consequences`, `revisit_when`) and evaluate the newcomer against the original selection and overturn criteria rather than defending a stale default.
   - **Breaking upstream package renames vs. aliases:** Reserve `aliases` for interchangeable spellings of the same living package (e.g., `rg` ↔ `ripgrep`, `go-task` ↔ `task`). When a rename/rewrite ships as a separate package requiring explicit uninstall/reinstall migration (e.g., `jactionlint` v2 → `arbitre` v3), model the predecessor as a separate `superseded` tool so `audit`, `review`, and `inventory align` surface migration drift.
2. **Read-only by default & four-plane write discipline:**
   - Treat the radar repository and user-global `~/.config/radar/config.toml` as read-only during routine coding or research unless the user asks to update them.
   - Ask/confirm before mutating `tools.toml` (`radar tool set/remove/import`), `observations/` (`radar log add/import`), or `usage/streams/` (`radar inventory sync/archive`) unless explicitly requested. Before `radar log add`, check `radar log list --tool <tool> --json` (or `radar lookup <tool> --full --json`) to avoid duplicating an existing note.
   - **Never mint ADRs (`radar note` / `radar decide`), run `radar init`, or edit `~/.config/radar/config.toml` without explicit user approval**, and never edit committed ADRs in place.
   - Keep **portfolio tool stances** (`<radar-root>/docs/decisions/`) distinct from **project-local architecture ADRs** (`<repo>/docs/decisions/`).
3. **Output & path hygiene:**
   - Never copy private project names, machine names, or personal log/ADR prose from radar output into tracked files, commits, or PRs of another repository. `--no-evidence` omits the entire non-authoritative `evidence` block (log + inventory), **not** authoritative fields (`summary`, `constraints`, `revisit_when`, `decision.rationale`/`consequences`) — always paraphrase and scrub private repo names before citing in public outputs.
   - Never persist machine-local home paths, `~/...`, `file://`, or absolute workspace paths into ADRs, `tools.toml`, log entries, or inventory metadata.
4. **Always use `--json` (`schema_version: 4`) except on `radar export byor`, and check exit codes:**
   - `radar export byor` has no `--json` flag (emits raw BYOR CSV/JSON on stdout, or writes `--output` with a concise summary on stderr). `radar export tables` supports `--json`.
   - `0`: success (including `lookup` outcomes `ambiguous`, `mentioned`, `not_found`, empty results, and non-fatal evidence `warnings`).
   - `1`: opt-in `--fail-on` policy violation on `radar audit` (stdout still holds valid audit JSON, never an `error` envelope).
   - `2`: invalid usage, missing author/scope/`--because`, path-hygiene rejection, invalid transition, ambiguity, or malformed draft.
   - `3`: corrupt ADR, `tools.toml` (`invalid_registry`), config (`adrs.toml`/`radar.toml`/user `config.toml`), unconfigured `where`, or `doctor` error (note: `radar doctor --json` returns a `DoctorReport` with `healthy: false` and `layers.*.errors`, not an `error` envelope).
   - `4`: filesystem error, missing explicit `RADAR_CONFIG`/`default_repo`, dangling config symlink, or active write lock (`busy_lock`).

## Query & Audit Playbook (Read-Only)

Start with the narrowest query matching the question (`lookup` for a named tool or competitor, `search` for a problem domain, `log search` for external radars) and stop querying once the target stance and ADR are resolved—avoid dumping the full catalog (`tags`, `list`, `review`, `audit`) on single-domain questions. Run `radar <subcmd> --help` for full filter flags:

- **Explore a domain, watchlist, or inventory** (do not use `lookup` for domain discovery):
  ```sh
  radar tags --json
  radar list --state active --compact --json
  radar list --state undecided --json
  radar list --state inactive --compact --json     # includes inactive_reason cause-of-death preview
  radar search csv streaming --state active --json
  ```
- **Check one specific tool (stance + lineage + observed lifespan + live evidence):**
  ```sh
  radar lookup ruff --json                 # up to 3 newest log snippets + inventory lifespan & scopes
  radar lookup ruff --full --json          # all log entries with full body + all active/removed/archived scopes
  radar lookup ruff --no-evidence --json   # omits evidence block; preferred when drafting public-repo docs
  ```
  Inspect top-level `outcome`, `match_kind` (treat `substring` as tentative and follow up with `search`), `tools[]` (`summary`, nullable `placement` and `decision`, derived `supersedes[]`), `mentions[]`, `evidence` (including `evidence.usage.lifespan`, `active_scopes`, `removed_scopes`, `archived_scopes`), and `warnings`.
- **Periodic review, timeline, field log, and offline external-radar discovery:**
  ```sh
  radar review --json                      # revisits, proposed, aging, post-ADR log, hotspots, extinct_active, high-usage undecided
  radar history <stable-id> --with-evidence --json
  radar log list --tool ruff --basis observed --json
  radar log search parquet speedup --json  # offline full-text search across personal notes + static ingested external radars (Thoughtworks/Zalando/AOE)
  radar log show <id-or-prefix> --json
  ```
- **Observed inventory & manifest drift:**
  ```sh
  radar inventory tools --undecided --sort scopes --json         # also --unused, --untracked, --inactive, --include-removed
  radar inventory tools --include-removed --verbose              # human per-scope lifespan breakdown (active/removed/archived)
  radar inventory align --prefix thesis/ --json                  # also --tool, --tag, --source; or pairwise --project/--machine
  radar audit --only-drift --json                                # auto-discovers project-tree mise configs up to .git
  radar audit --from-mise mise.toml --only-drift --fail-on drift --json
  code --list-extensions | radar audit --only-drift --json
  ```
- **Resolution & integrity:**
  ```sh
  radar where --json
  radar doctor --json                      # alias: radar check; accepts --only authoritative|log|inventory
  ```

## Proposing & Executing Writes or Exports (HITL)

Propose concise, ready-to-run captures only when session work produces **durable, reusable signal** (a triggered `revisit_when`, a settled multi-repo tool trade-off, a reusable tool quirk, a recurring alias/watchlist entry, or a stale manifest sync) — skip one-off debugging noise, application-local libraries, and zero-choice boilerplate.

**Before drafting or executing any mutating or file-writing command (`tool set/remove/import`, `log add/import`, `inventory sync/archive`, `note`, `decide`, `export byor/tables`), read [references/capture-playbook.md](references/capture-playbook.md) first.**

## Query Gotchas

- `--state undecided` conflicts with `--ring` and `--revisit` (exit `2`). Core `radar.toml` and core commands have no `--quadrant` flag — `radar export byor` projects automatically onto Thoughtworks' canonical 4×4 rings and quadrants from `radar.toml` and catalog tags with zero config.
- On `inventory tools`, `--unused` conflicts with `--untracked`, `--ambiguous`, `--project`, `--machine`, `--source`, and `--stale-days` (exit `2`).
- `radar export byor` skips undecided tools and defaults to `--format csv`, `--status accepted`, and active tools only (pass `--include-inactive` for retired/superseded tools, `--since YYYY-MM-DD` for date-based movement, or `--all-statuses` to include `proposed`).
- `[usage] ignore` suppresses noisy **untracked** specs at read/audit time while preserving tracked, undecided, inactive, discouraged, and ambiguous matches.
