# Capture Playbook (`radar` Write & Export Operations)

Before any write, confirm the resolved `root` and `source` via `radar where --json` (so a local `./radar.toml` does not silently intercept a write intended for your personal `default_repo`), and confirm target tool IDs, rings, tags, and logical scope IDs. Verify exact flags with `radar <subcommand> --help` when unsure, and never mint ADRs or run `radar init` without explicit user approval.

## 1. Descriptive Entity Identity (`radar tool`, `tools.toml` Only)

Manages mutable descriptive metadata (`name`, `summary`, `url`, `aliases`, `tags`) without touching `docs/decisions/`. Confirm with the user before mutating their radar directory unless they asked you to register or update tools.

```sh
# Register an undecided watchlist tool or map a package alias without minting an ADR
radar tool set chDB --id chdb --summary "In-process ClickHouse engine for Python and CLI" \
  --url https://chdb.io --alias pypi:chdb --tag structured-data --tag sql --json

# Update or clear mutable metadata (tools.toml owns summary, url, aliases, and tags exclusively)
radar tool set speedtest --alias mas:1153157709 --tag network --json
radar tool set chdb --clear-summary --remove-tag sql --json

# Bulk upsert descriptive metadata from JSONL (confirm before writing; never route unvetted external radars into tools.toml)
radar tool import - --json < tools.jsonl

# Remove an undecided entry (decided tools require --force and keep ADRs; undecided ADR-referenced competitors cannot be removed)
radar tool remove temp-tool --json
```

## 2. Non-Authoritative Field Log & Inventory (`log` / `inventory`)

Field log entries (`observations/`) and observed inventory streams (`usage/streams/`) live strictly outside `docs/decisions/` and never break `radar doctor --only authoritative` or `adrs doctor`. Confirm with the user before writing unless they asked you to capture them:

- **Deduplicate log entries first:** Check `radar log list --tool <tool> --json` (or `radar lookup <tool> --full --json`) before `radar log add` so you do not duplicate an existing note.
- **Explicit author & honest basis:** Always pass `--author <agent-id>` (e.g., `agent-codex`, `agent-antigravity`) on `log add`—it overrides any human `RADAR_AUTHOR` shell env var so agents never impersonate the user. Use `--from -` for multiline bodies, choose honest `--basis` (`observed` vs. `reported`), and keep all scopes and metadata free of machine-local home paths.
- **Closed-world manifest syncs:** `inventory sync` closes every open spec absent from the manifest on that `(project/machine, source)` stream (pass `--allow-empty` to intentionally close all active specs). `--source` defaults to `"mise"` when syncing exclusively with `--from-mise`; preview updates with `--dry-run --json`.

```sh
# Empirical field log entry (defaults to basis: [observed]; lock-free; tip: --tool ruff@0.8.1 binds a version)
radar log add "Zero-copy Parquet queries ran in 0.4s" \
  --author <agent-id> --ledger agent-notes --tool duckdb --project analytics --tag sql --json

# Reported reading note (--source without --basis defaults to [reported] even if --project is set)
radar log add "v2.1 release notes highlight zero-copy Arrow streaming" \
  --author <agent-id> --ledger reading --tool chdb --source https://clickhouse.com/blog/chdb --json

# Hybrid entry (reproduced a cited benchmark locally)
radar log add "Confirmed 3.8x Parquet speedup on local 2GB dataset" \
  --author <agent-id> --tool chdb --project analytics \
  --basis observed --basis reported --source https://clickhouse.com/blog/chdb --json

# Bulk idempotent log import from JSONL (preferred target for static external radars such as Thoughtworks, Zalando, and AOE)
radar log import - --ledger thoughtworks --author <agent-id> --json < blips.jsonl

# Closed-world manifest sync (repeatable --from-mise defaults --source to mise; lock-free --dry-run; "latest" ignored)
radar inventory sync --project tool-radar --from-mise mise.toml --dry-run --json
radar inventory sync --project tool-radar --from-mise mise.toml --json

# Sync newline-delimited specs from stdin (requires explicit --source)
brew list --formula --versions | awk '{print "brew:" $1 "\t" $NF}' | \
  radar inventory sync --machine macbook --source brew --from - --json

# Archive or reactivate a retired project/machine stream
radar inventory archive --project old-repo --source mise --json   # pass --unarchive to restore
```

## 3. Pure-Normative Quick Notes & Proposed Drafts (`radar note`, HITL-Gated)

`radar note` writes one numbered NextGen MADR 4 ADR (`radar.schema: 2`) and never modifies `tools.toml` (`--url`, `--alias`, `--clear-tags`, `--quadrant`, and `--stub` do not exist on `radar note`). Passing `--constraint` or `--competitor` **replaces** the tool's prior list rather than appending—re-include any existing items you want to keep.

Use `radar note` for standalone commodity utilities, daily workhorses, and single-slot tools so unrelated tools never share searchable ADR prose.

- **Settled quick evaluation** (`status: accepted`): `--because "<reason>"` is required, plus optional `--ring`, `--title`, `--adr-tag` (ADR topic tags; manage tool tags with `radar tool set --tag`), `--constraint`, `--clear-constraints`, `--revisit-when`, `--clear-revisit`, `--context`, or `--consequences` (use `--consequences="- Good, because..."` with `=` when starting with `- ` so `clap` does not treat it as a flag):
  ```sh
  radar note chdb --ring Assess --title "Assess chDB for embedded ClickHouse OLAP" \
    --context "Need fast embedded analytical queries beyond DuckDB on ClickHouse-native workloads." \
    --because "Promising embedded OLAP engine worth benchmarking against DuckDB; promote only if query ergonomics or throughput justify a second embedded engine." \
    --consequences="- Good, because chDB is tracked explicitly without displacing DuckDB.\n- Bad, because ClickHouse SQL dialect differs from DuckDB." \
    --json
  ```
- **Intentional proposed ADR draft** (`status: proposed`; rejected with exit `2` on tools with an existing non-`proposed` ADR): pass `--proposed` explicitly:
  ```sh
  radar note chdb --ring Assess --proposed --context "Evaluate embedded ClickHouse engine" --json
  ```

## 4. Full Comparisons, Replacements & Multi-Tool Decisions (`radar decide`, HITL-Gated)

Scope every `radar decide` ADR to **one cohesive problem space, replacement lineage, or contested strategic tool**—never bundle unrelated domains into a grab-bag ADR (doing so poisons `radar search` with cross-domain prose bleed). Always articulate real selection criteria, considered competitors, and **what evidence would overturn the decision** so future agents can evaluate undocumented newcomers independently.

Always pipe non-interactive drafts via `--from - --json` using **MADR 4 minimal headings** (`## Context and Problem Statement`, `## Considered Options`, `## Decision Outcome`, `### Consequences`) with **no top-level `#` H1 heading** (or use `--because` with `--retire`, `--reinstate`, or `--replace` to skip `$EDITOR` without `--from`). Put at least two `- ` bullets under `## Considered Options` and `- Good, because ...` / `- Bad, because ...` bullets under `### Consequences` so `adrs doctor` stays clean:

- **Single-tool adoption or multi-predecessor replacement:** Repeatable `--replace <id>` requires an **existing catalog stable ID** (active decided or undecided in `tools.toml`—not an alias, untracked tool, or already inactive predecessor, else exit `2`), emits `radar.schema: 2`, clears stale predecessor `revisit_when`, and emits `constraints: []` on replaced predecessors with inherited constraints. To supersede an untracked tool, either register it with `radar tool set` first or declare it directly in a `schema: 2` frontmatter `updates` entry (`ring`, `lifecycle: superseded`, `superseded_by: <successor>`).
  ```sh
  radar decide ruff --title "Consolidate Python linting on Ruff" --ring Adopt \
    --replace black --replace isort --replace pylint --from - --json <<'EOF'
  ## Context and Problem Statement

  Python linting and formatting fragmented across black, isort, and pylint with slow CI loops.

  ## Considered Options

  - Maintain separate black, isort, and pylint configs across repositories.
  - Consolidate linting, import sorting, and formatting on ruff.

  ## Decision Outcome

  Adopt ruff as the single Python linter and formatter, superseding black, isort, and pylint.
  Overturn only if a repo needs deep semantic checks neither ruff nor ty covers.

  ### Consequences

  - Good, because linting and formatting run in milliseconds from one pyproject.toml config.
  - Bad, because a narrow subset of pylint heuristics has no direct ruff equivalent.
  EOF
  ```
- **Multi-tool split-scope / problem-space decision** (omit positional tool selectors and single-tool CLI flags; put `title`, optional ADR topic `tags`, and normative-only `updates` in YAML frontmatter):
  ```sh
  radar decide --from - --json <<'EOF'
  ---
  title: Split formatting boundary between Biome and Prettier
  updates:
    - tool: biome
      ring: Adopt
      constraints:
        - JS, TS, JSON, and CSS formatting and linting
    - tool: prettier
      ring: Trial
      constraints:
        - Markdown, YAML, and HTML formats
      revisit_when: Revisit when Biome ships stable Markdown, YAML, and HTML formatting
  ---

  ## Context and Problem Statement

  Non-Python repos need fast JS/TS/JSON/CSS linting and formatting plus clean Markdown, YAML, and HTML formatting without formatters fighting over the same files.

  ## Considered Options

  - Standardize solely on Prettier plus ESLint, accepting slower runs and two tools for JS/TS.
  - Adopt Biome for JS/TS/JSON/CSS and keep Prettier in Trial strictly for Markdown, YAML, and HTML.

  ## Decision Outcome

  Adopt biome for JS, TS, JSON, and CSS, and keep prettier in Trial for Markdown, YAML, and HTML.
  Retire prettier once Biome ships stable, frontmatter-safe Markdown, YAML, and HTML formatting.

  ### Consequences

  - Good, because JS/TS/JSON/CSS formatting and linting run in one fast binary.
  - Bad, because repos editing YAML or Markdown still carry Prettier until Biome reaches parity.
  EOF
  ```
- **Retire, reinstate, or replace inline:** `radar decide <id> --retire --because "<reason>" --json` (clears inherited `constraints` unless `--constraint` is set), `radar decide <id> --reinstate --ring <RING> --because "<reason>" --json`, or `radar decide <new> --ring Adopt --replace <old> --because "<reason>" --json` (`--because` cannot be combined with `--from`).

## 5. Exports (User-Requested Only; File-Writing)

Never write export artifacts into a consumer repository unless the user explicitly asks, and never commit `export tables` or unredacted BYOR exports into public repositories.

```sh
# Thoughtworks BYOR snapshot (zero-config canonical 4x4; defaults to csv + active accepted; omits --output -> stdout)
radar export byor --output radar.csv
radar export byor --format json --since 2026-01-01 --include-inactive --output radar.json

# Star-schema inventory export (writes 4 CSV/JSONL files into --out-dir; supports --json receipt)
radar export tables --format csv --out-dir ./radar-star-csv --json
```

## Write Gotchas & Verification

- **Pure-normative `schema: 2` & RFC 7396 merge-patch rules:** `radar.schema: 2` is the sole ADR schema (no `schema: 1`, no `quadrant` anywhere in core). In `updates`, omitted normative fields inherit; non-empty `constraints`/`competitors` **replace the entire prior list** (always re-include kept items); `null` clears nullable scalars (`revisit_when`); `[]` clears lists (`constraints`, `competitors`); `null` lists exit `2`. Brand-new or undecided tools require `ring:`, and reinstating an inactive tool via frontmatter requires explicit `lifecycle: active`. Registry-owned per-tool keys (`summary`, `url`, `aliases`, `tags`, `add_tags`, `remove_tags`) are rejected in `decide --from` drafts — manage those with `radar tool set`.
- **Forbidden keys:** Never put normative keys (`ring`, `quadrant`, `lifecycle`, `constraints`, `status`, etc.) in `tools.toml` (exit `3`, `invalid_registry`), never put `quadrants` or `[byor]` in `radar.toml`, and never put machine-owned keys (`number`, `date`, `status`, `schema`, `sequence`, `radar`) in `decide --from` frontmatter.
- **Heading & `adrs` lint hygiene:** Never put a `#` H1 heading in `--from` drafts or `#`/`##` headings inside `--context`/`--because`/`--consequences`. Always use MADR 4 headings (`## Context and Problem Statement`, `## Considered Options`, `## Decision Outcome`, `### Consequences`), avoid literal `placeholder`, `...`, or raw angle-bracket HTML tags in `## Decision Outcome`, and pass `--consequences="- Good, because..."` with `=` when starting with `- ` (`radar init` adds `[doctor] ignore = ["ADR014"]` for sparse drafts).
- **Verify after writing:** Run `radar doctor --json` (alias `radar check --json`) after recording registry changes, ADRs, or evidence (it runs in-process `adrs_core` lints against the resolved radar root; confirm `healthy: true` and inspect `layers.*.warnings`). Run standalone `adrs doctor` only explicitly inside `<radar-root>` when debugging native `adrs` CLI parity.
