---
name: dbt-duckdb
description: Use when building or debugging dbt-duckdb projects over DuckDB, DuckLake, or MotherDuck (profiles.yml, DuckLake attachment persistence, multi-schema staging, and dlt+dbt uv workspaces). Do not use for generic cloud warehouse dbt setups unrelated to DuckDB (use the dbt bundle).
compatibility: Requires Python with `dbt-duckdb` installed.
metadata:
  author: t-silvers
  version: "0.1.1"
---

# `dbt-duckdb` + DuckLake + MotherDuck Conventions

Keep SQL transforms declarative, portable across local DuckDB, DuckLake, and MotherDuck, and decoupled from extract-load code.

## Core Invariants

1. **Clean workspace separation:** In multi-stage repos, place `dbt` in its own subproject (e.g., `transform/` with `dbt_project.yml`, `profiles.yml`, `pyproject.toml`, `Taskfile.yml`) inside one root `uv` workspace (`uv.lock`) so extract-load and `dbt-duckdb` share the exact same `duckdb` binary version.
2. **Portable `profiles.yml` (zero host paths or tokens):** Drive all paths, thread caps, memory limits, and tokens strictly via `env_var(...)` (`DBT_TARGET`, `DBT_DUCKDB_PATH`, `DUCKLAKE_CATALOG`, `DUCKLAKE_STORAGE_DIR`, `DUCKDB_EXTENSION_DIR`, `MOTHERDUCK_DB`, `DBT_THREADS`, `DBT_DUCKDB_MEMORY_LIMIT`) and keep `DBT_SEND_ANONYMOUS_USAGE_STATS=false`.
3. **DuckLake persistence trap (`database:` is mandatory):** When attaching a DuckLake catalog to an in-memory DuckDB connection (`path: ":memory:"` + `attach: [{path: "ducklake:...", alias: lake, options: {data_path: ...}}]`), **always set `database: lake` on the target**—otherwise `dbt` reads from DuckLake but writes views ephemerally into `:memory:` and discards them on exit! Always verify persistence with a separate `READ_ONLY` DuckDB query after `dbt build`.
4. **Preserve MotherDuck compatibility:** Write standard DuckDB SQL in `models/` (avoid local-filesystem-only `read_parquet('/abs/path')` inside models; stage external files in EL first) and keep a `motherduck` target (`path: "md:{{ env_var('MOTHERDUCK_DB', 'main') }}"`) in `profiles.yml`.
5. **Dynamic multi-schema staging & consumer neutrality:** When EL loads isolated per-partition or per-source schemas (`raw_a`, `raw_b`, `ref_lookup`, etc.), query `information_schema.tables` (`table_schema`, NOT `schema_name`) inside a staging macro with a typed `WHERE 1 = 0` fallback so `dbt parse` and partial loads succeed cleanly. Keep EL union-staged and let `dbt` marts or downstream consumers choose intersection policies.
6. **Gitignore & CI gates:** Always gitignore `target/`, `logs/`, and `dbt_packages/`. Wire `dbt parse --no-partial-parse` into `task lint`, and run an offline E2E EL → `dbt build` test in `pytest`.
