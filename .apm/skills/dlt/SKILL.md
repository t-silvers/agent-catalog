---
name: dlt
description: Use when building, refactoring, or debugging Python extract-load pipelines with OSS dlt (sources, resources, transformers, DuckDB/DuckLake/SQL/filesystem destinations). Do not use for dbt SQL transforms, Dagster asset orchestration, or general non-dlt scripts.
compatibility: Requires Python with `dlt` installed.
metadata:
  author: t-silvers
  version: "0.2.0"
---

# OSS `dlt` Conventions

Write idiomatic, config-driven OSS `dlt` extract-load pipelines with zero unnecessary wrapper glue.

## Configuration & Environments

1. **Let `dlt` own state, schema, normalization, and destination persistence:** Put portable, path-free defaults (including `[load] delete_completed_jobs = true`) in `.dlt/config.toml`. Anchor `data_dir = "{{ config_root }}/data"` under `[vars]` in committed `mise.toml` (exporting `DLT_DATA_DIR` and `DLT_LOCAL_DIR`), put shared dev overrides in `mise.dev.toml` (`scratch/` + `PIPELINES__<NAME>__REFRESH = "drop_sources"`), and put machine-specific paths in gitignored `mise.local.toml` (`[vars].data_dir`) or `mise.dev.local.toml`—never commit host paths.
2. **Avoid pipeline naming & config traps:**
   - Never include double underscores (`__`) in `pipeline_name`—`dlt` uses `__` as its env-var section delimiter (`PIPELINES__<NAME>__REFRESH`), so double underscores break environment overrides.
   - Keep DuckDB file stems distinct from `dataset_name` (DuckDB 2.0 binder rejects identical catalog and schema names).
   - Never leave `.dlt/config.toml` decorative while hardcoding `destination`, `dataset_name`, and `pipelines_dir` in Python (if a multi-layer package must embed `dlt`, omit `[pipelines.<name>]` from `.dlt/config.toml` and record the measured trade-off in an ADR), and do not trap `dlt` inside a throwaway `TemporaryDirectory` DuckDB solely to `COPY` tables to Parquet and discard `pipelines_dir`.
3. **Telemetry off & secret hygiene:** Keep `dlthub_telemetry = false` (`RUNTIME__DLTHUB_TELEMETRY=false`—not the common typo `RUNTIME__DLT_TELEMETRY`). Prefer runtime environment-variable secret injection (`SOURCES__...` / `DESTINATION__...` via `fnox` / `mise` grants) over storing plaintext secrets in `.dlt/secrets.toml`. Keep `.dlt/secrets.toml` gitignored, document expected shapes in `.dlt/secrets.toml.example` when helpful, and never read, log, or commit real credentials.
4. **Keep project root runnable and domain parsing decoupled:** Do not add a root-level `__init__.py` (keep `pipeline.py` as a runnable script). Place custom sources in `sources/<name>.py` (or `sources/<name>/` once complex), keeping pure parsing/API logic decoupled from thin `dlt` wrappers.

## Extraction, Schemas & Storage

1. **Use native `dlt` primitives and explicit keys:** Express extraction with `@dlt.source`, `@dlt.resource` (explicit `write_disposition`, keys, `dlt.sources.incremental` where stateful), staged `selected=False` → `@dlt.transformer` (or `|`) pipelines with `dlt.mark.with_table_name` / `dlt.mark.with_hints`, or core sources (`rest_api`, `filesystem`, `sql_database`).
   - **Never use `write_disposition="merge"` without `primary_key` or `merge_key`:** `dlt` silently falls back to `append`. Pick a real natural key or switch explicitly to `"replace"` / `"append"`—never invent a synthetic row-index key just to silence the check.
2. **Columnar streaming & empirical storage boundaries:** For large tabular/matrix streams, yield PyArrow `Table` or `RecordBatch` chunks directly into `@dlt.resource` and consider `loader_file_format="parquet"`—never one Python `dict` per cell. Treat performance-sensitive storage choices for dense matrices (routing through `dlt` vs. specialized blocked Parquet/Zarr writers, chunk/tile geometry, codecs, batch size, worker/memory caps) as empirically governed by measured receipts (elapsed, peak RSS, allocated bytes, disk spill).
3. **Keep dev bounds non-permanent and contracts tight:** Default row/sample/batch limits to `None` (unbounded) so `task load` always runs a real full load; never bake dev toy limits into `.dlt/config.toml`. Use `task load:dev` / `mise -E dev` (isolated scratch `DLT_DATA_DIR`/`DLT_LOCAL_DIR` + transactional `refresh="drop_sources"`) instead of hardcoding `dev_mode=True` (which accumulates timestamped `*_YYYYMMDDHHMMSS` schemas), and keep `resource.add_limit(...)` strictly in scratch probes or tests. Always call `load_info.raise_on_failed_jobs()`, check `schemas/*.schema.json` for silent type-conflict variant columns (`<col>__v_text`, `__v_double`, etc.), and tighten `schema_contract` (`"evolve"` → `"freeze"`) once schemas stabilize.
4. **Ground APIs in the installed `.venv`:** Inspect exact signatures from the project environment (`mise exec -- pydoc dlt.<symbol>` or `mise exec -- python -c "import inspect, ..."`).

## DuckDB, DuckLake & Testing

1. **DuckDB / DuckLake destinations & embedded lifecycle (`dlt 1.33+`):** Never pass `global_config=...` directly to `dlt.destinations.duckdb(...)`—`DuckDbClientConfiguration` silently drops it; pass a configured `duckdb.connect(..., config=...)` connection via `credentials=` or construct `DuckDbCredentials(..., global_config=...)`. For DuckLake, use first-class `dlt.destinations.ducklake(credentials=DuckLakeCredentials(catalog=..., storage=...))` (splitting local catalog from external Parquet storage where appropriate, URI-escaping `catalog`, setting `credentials.global_config = {...}` for host-budgeted memory/threads/spill/`extension_directory`), and prefer `pipeline.sql_client()` / `pipeline.dataset()` / `pipeline.sync_destination()` over opening a separate raw connection. When invoking `dlt.pipeline(...)` inside library or test helpers, call `pipeline.deactivate()` in a `finally:` block so global active-pipeline state does not leak across calls.
2. **Arrow nullability parity & log capture in tests:** When streaming PyArrow `Table`/`RecordBatch` into `@dlt.resource` alongside `columns=` hints, set `pa.field(..., nullable=False)` on every non-null key column so Arrow and `dlt` schemas match identically. To assert zero `dlt >= WARNING` logs in tests (`dlt` logs schema-merge drift via `logging.WARNING` with `logger.propagate = False`), attach a `logging.Handler` directly to `logging.getLogger("dlt")` inside a `try/finally` block rather than relying on pytest's `caplog`.
3. **Multi-source isolation & GC hygiene:** Scope multi-source or multi-partition loads into isolated dataset schemas inside one shared DuckLake catalog (preventing `write_disposition="replace"` from clobbering sibling datasets), guard existing work directories against silent backend or storage-path switches, and provide periodic DuckLake GC (`ducklake_expire_snapshots` + `ducklake_cleanup_old_files`). Audit local pipeline dirs for stuck `load/new` packages, retained `load/loaded` payloads, orphaned `normalize/extracted` files, and lingering `*_YYYYMMDDHHMMSS` `dev_mode` schemas. Keep EL staging union-anchored and push intersection policies downstream to `dbt` marts.

## Live Introspection & Debugging

- **Prefer read-only `dlt-mcp` when connected:** When the read-only `dlt-mcp` MCP server is connected, prefer its tools for live pipeline, schema, and DuckDB inspection; otherwise attach via `p = dlt.attach(pipeline_name=...)` and inspect `ds = p.dataset()` (`ds.tables`, `ds.row_counts().fetchall()`, `ds["<table>"].limit(5).fetchall()` or `.arrow()`), `p.default_schema.to_pretty_yaml()`, and `p.state` (never import raw destination drivers solely for validation).
- **Stage-isolated debugging:** On any failure or stall, inspect `p.last_trace` first to isolate `extract` vs. `normalize` vs. `load`. For slow or memory-heavy runs, enable `dlt.progress.log(dump_system_stats=False)` (or install `psutil` for CPU/RAM stats).
- **Safe shell triage & `clean:dev` guard:** Use `task info`, `task abort`, and `mise -E dev exec -- task clean:dev` (prefix `task info` / `task abort` with `mise -E dev exec --` for dev), plus `uv run --locked dlt pipeline <name> info | trace | failed-jobs | schema`. Enforce the `clean:dev` `MISE_ENV=dev` and `*/scratch` guard in `cmds:` (not `--force`-bypassed `preconditions:`) so `rm -rf` can never wipe production `data/`.
- **Adding upstream verified/core sources:** Run `dlt --disable-telemetry --non-interactive init <source> <destination>` (with `--eject` after `init` for editable core sources), then remove any generated `requirements.txt` and protect `.gitignore`.
- **Execution rule:** Inside `Taskfile.yml`, invoke `uv run --locked python` / `dlt` / `pytest` so lockfile sync and `.venv` resolution never depend on shell-hook activation; in non-interactive agent shells, prefix with `mise exec --` so `mise.toml` `[env]` loads alongside `.venv`.

## Boundaries & Sibling Handoffs

- Downstream SQL transforms, `profiles.yml`, and DuckLake `database:` persistence: follow `dbt-duckdb` when available; otherwise keep EL union-anchored and push intersection logic to SQL.
- Thin asset-graph orchestration wiring `dlt` → `dbt`: follow `dagster` when available; otherwise keep `pipeline.py` runnable directly and never import `dagster` into EL modules.
- Single-Hop Scientific Integrity, strict declarative schemas, and pure `sources/` parsing without validation bloat: follow `python-clean-contracts` when available; otherwise validate direct inputs once at the boundary and rely on `dlt` schema contracts + `raise_on_failed_jobs()`.
- `[vars].data_dir`, `mise.dev.toml`, `fnox` secret grants, and `Taskfile.yml` wiring: follow `mise` and `taskfile` when available.
