---
name: dbt-duckdb
description: Use when building or debugging dbt-duckdb projects over DuckDB, DuckLake, or MotherDuck (profiles.yml, DuckLake attachment persistence, multi-schema staging, and dlt+dbt uv workspaces). Do not use for generic cloud warehouse dbt setups unrelated to DuckDB.
compatibility: Requires Python with `dbt-duckdb` installed.
metadata:
  author: t-silvers
  version: "0.1.0"
---

# `dbt-duckdb` + DuckLake + MotherDuck Conventions

Keep SQL transforms declarative, portable across local DuckDB, DuckLake, and MotherDuck, and decoupled from `dlt` extract-load code.

## Core Invariants

1. **Clean workspace separation:** In multi-stage repos, place `dbt` in its own template-aligned subproject (`transform/` with `dbt_project.yml`, `profiles.yml`, `pyproject.toml`, `Taskfile.yml`) inside one root `uv` workspace (`uv.lock`) so `dlt` (`el/`) and `dbt-duckdb` (`transform/`) share the exact same `duckdb` binary version.
2. **Portable `profiles.yml` (zero host paths or tokens):** Drive all paths, thread caps, and tokens strictly via `env_var(...)` (`DBT_TARGET`, `DBT_DUCKDB_PATH`, `DUCKLAKE_CATALOG`, `DUCKLAKE_STORAGE_DIR`, `DUCKDB_EXTENSION_DIR`, `MOTHERDUCK_DB`, `DBT_THREADS`) and keep `DBT_SEND_ANONYMOUS_USAGE_STATS=false`.
3. **DuckLake persistence trap (`database:` is mandatory):** When attaching a DuckLake catalog to an in-memory DuckDB connection (`path: ":memory:"` + `attach: [{path: "ducklake:...", alias: cancer_lake, options: {data_path: ...}}]`), **always set `database: cancer_lake` on the target**—otherwise `dbt` reads from DuckLake but writes views ephemerally into `:memory:` and discards them on exit! Always verify persistence with a separate `READ_ONLY` DuckDB query after `dbt build`.
4. **Preserve MotherDuck compatibility:** Write standard DuckDB SQL in `models/` (avoid local-filesystem-only `read_parquet('/abs/path')` inside models; stage external files in `el/` first) and keep a `motherduck` target (`path: "md:{{ env_var('MOTHERDUCK_DB', 'main') }}"`) in `profiles.yml`.
5. **Dynamic multi-schema staging & consumer neutrality:** When `dlt` loads isolated per-cohort/per-source schemas (`tcga_*`, `corum`, `icgc`, etc.), use `information_schema.tables` (`table_schema`, NOT `schema_name`) inside a staging macro with a typed `WHERE 1 = 0` fallback so `dbt parse` and partial loads succeed cleanly. Keep `el/` union-staged and let `dbt` marts or downstream consumers choose intersection strategies.
6. **Gitignore & CI gates:** Always gitignore `transform/target/`, `transform/logs/`, and `transform/dbt_packages/`. Wire `dbt parse --no-partial-parse` into `task lint`, and run an offline E2E `dlt` → `dbt build` test in `pytest`.
