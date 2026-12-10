---
name: dlt
description: Use when building, refactoring, or debugging Python extract-load pipelines with OSS dlt (sources, resources, transformers, DuckDB/DuckLake/SQL/filesystem destinations). Do not use for dbt SQL transforms or general non-dlt scripts.
compatibility: Requires Python with `dlt` installed.
metadata:
  author: t-silvers
  version: "0.1.0"
---

# OSS `dlt` Conventions

Write idiomatic, config-driven OSS `dlt` extract-load pipelines with zero unnecessary wrapper glue.

## Core Invariants

1. **Let `dlt` own state, schema, normalization, and destination persistence:** Put portable, path-free defaults (including `[load] delete_completed_jobs = true`) in `.dlt/config.toml`, anchor `data_dir = "{{ config_root }}/data"` under `[vars]` in committed `mise.toml` (exporting `DLT_DATA_DIR` and `DLT_LOCAL_DIR`), put shared dev overrides in `mise.dev.toml` (`scratch/` + `PIPELINES__<NAME>__REFRESH = "drop_sources"`), and put machine-specific external paths in gitignored `mise.local.toml` (`[vars].data_dir`) or `mise.dev.local.toml`—never commit host paths. Never wrap `dlt` in ephemeral temp-DB glue or leave `.dlt/config.toml` decorative while hardcoding `destination`, `dataset_name`, and `pipelines_dir` in Python (if a multi-layer package cannot let `dlt` own config-driven persistence, either extract a standalone `dlt` subproject or document why `dlt` is embedded). Keep DuckDB file stems distinct from `dataset_name` (DuckDB 2.0 binder rejects identical catalog and schema names).
2. **Use native `dlt` primitives & columnar batching:** Express extraction with `@dlt.source`, `@dlt.resource` (explicit `write_disposition`, keys, `dlt.sources.incremental` where stateful), `@dlt.transformer`, or core sources (`rest_api`, `filesystem`, `sql_database`). For dense matrices or large tabular streams, yield PyArrow Tables or RecordBatches directly into `@dlt.resource`—never one Python `dict` per cell.
3. **Keep project root runnable and domain parsing decoupled:** Do not add a root-level `__init__.py` (keep `pipeline.py` as a runnable script). Place custom sources in `sources/<name>.py` (or `sources/<name>/` once complex), keeping pure parsing/API logic decoupled from thin `dlt` wrappers.
4. **Telemetry off & secret hygiene:** Keep `dlthub_telemetry = false` (`RUNTIME__DLTHUB_TELEMETRY=false`—not the common typo `RUNTIME__DLT_TELEMETRY`). Document secret shape in `.dlt/secrets.toml.example`; keep `.dlt/secrets.toml` gitignored and never read, log, or commit real credentials.
5. **Ground APIs in the installed `.venv`:** Inspect exact signatures from the project environment (`mise exec -- pydoc dlt.<symbol>` or `mise exec -- python -c "import inspect, ..."`).
6. **Keep dev bounds non-permanent:** Default row/sample/gene limits to `None` (unbounded) so `task load` always runs a real full load; never bake dev toy limits as required values in `.dlt/config.toml`. Use `task load:dev` / `mise -E dev` (isolated scratch `DLT_DATA_DIR`/`DLT_LOCAL_DIR` + transactional `refresh="drop_sources"`) instead of hardcoding `dev_mode=True` (which accumulates timestamped schemas forever), and keep `resource.add_limit(...)` strictly in scratch probes or tests; check `load_info.raise_on_failed_jobs()` on every run; tighten `schema_contract` (`"evolve"` → `"freeze"`) and add conformance tests once schemas stabilize.
7. **DuckDB destination & embedded lifecycle (`dlt 1.33+`):** Never pass `global_config=...` directly to `dlt.destinations.duckdb(...)`—`DuckDbClientConfiguration` silently drops it; pass a configured `duckdb.connect(..., config=...)` connection via `credentials=` or construct `DuckDbCredentials(..., global_config=...)`. When invoking `dlt.pipeline(...)` inside library or test helpers, call `pipeline.deactivate()` in a `finally:` block so global active-pipeline state does not leak across calls.

## Live Introspection & Debugging

- **Destination-agnostic inspection (`pipeline.dataset()`):** Never import raw destination drivers (`duckdb`, `psycopg`, etc.) for validation or inspection—always attach via `p = dlt.attach(pipeline_name=...)` and inspect `ds = p.dataset()` (`ds.tables`, `ds.row_counts().fetchall()`, `ds["<table>"].limit(5).fetchall()` or `.arrow()`), plus `p.default_schema.to_pretty_yaml()` and `p.state`.
- **Stage-isolated debugging:** On any failure or stall, inspect `p.last_trace` first to isolate `extract` vs. `normalize` vs. `load`. For slow or memory-heavy runs, enable `dlt.progress.log(dump_system_stats=False)` (or install `psutil` for CPU/RAM stats).
- **Quick shell triage:** `task info`, `task abort`, `task clean:dev` (prefix with `mise -E dev exec --` to inspect/abort dev), and `dlt pipeline <name> info | trace | failed-jobs | schema`.
- **Adding upstream verified/core sources:** Run `dlt init --non-interactive --disable-telemetry <source> <destination>` (with `--eject` for editable core sources), then remove any generated `requirements.txt` and protect `.gitignore`.
- **Execution rule:** Inside `Taskfile.yml` and activated shells, call bare `python` / `dlt` / `pydoc`; in non-interactive agent shells, prefix with `mise exec --` so both `mise.toml` `[env]` and `.venv` load together.
