---
name: dbt-duckdb
description: Use when building or debugging dbt-duckdb projects over DuckDB, DuckLake, or MotherDuck (profiles.yml, DuckLake attachment persistence, multi-schema staging, and dlt+dbt uv workspaces). Do not use for generic cloud warehouse dbt setups unrelated to DuckDB (use the dbt bundle).
compatibility: Requires Python with `dbt-duckdb` installed.
metadata:
  author: t-silvers
  version: "0.2.0"
---

# `dbt-duckdb` + DuckLake + MotherDuck Conventions

Keep SQL transforms declarative, portable across local DuckDB, DuckLake, and MotherDuck, and decoupled from extract-load code.

## Core Invariants

1. **Clean workspace & `mise` environment separation:** In multi-stage repos, place `dbt` in its own subproject (e.g., `transform/` with `dbt_project.yml`, `profiles.yml`, `pyproject.toml`, `Taskfile.yml`) inside one root `uv` workspace (`uv.lock`) so extract-load and `dbt-duckdb` share the exact same `duckdb` binary version. Anchor `data_dir = "{{ config_root }}/data"` under `[vars]` in `mise.toml` (`DBT_TARGET = "prod"`, `DBT_PROFILES_DIR = "{{ config_root }}"`, `DBT_DUCKDB_PATH = "{{ vars.data_dir }}/warehouse.duckdb"`), overlay `DBT_TARGET = "dev"` + `DBT_DUCKDB_PATH = "{{ vars.data_dir }}/scratch/dev.duckdb"` in `mise.dev.toml`, and invoke `uv run --locked dbt ...` (prefixed with `mise -E dev exec --` in non-interactive shells, creating `$(dirname "$DBT_DUCKDB_PATH")` before `dbt build`).
2. **Portable, fail-loud `profiles.yml` (zero host paths, silent fallbacks, or tokens):** Drive all paths, thread caps, memory limits, and tokens strictly via `env_var(...)` (`DBT_TARGET`, `DBT_PROFILES_DIR`, `DBT_DUCKDB_PATH`, `DUCKLAKE_CATALOG`, `DUCKLAKE_STORAGE_DIR`, `DUCKDB_EXTENSION_DIR`, `MOTHERDUCK_DB`, `DBT_THREADS`, `DBT_DUCKDB_MEMORY_LIMIT`) and keep `DBT_SEND_ANONYMOUS_USAGE_STATS=false`. Keep `path: "{{ env_var('DBT_DUCKDB_PATH') }}"` fail-loud without a silent fallback path so unconfigured shells never write to stray files. Never commit host paths (`/Users/`, `/Volumes/`, `/home/`, `/scratch/`, Windows drives) or literal tokens anywhere in `profiles.yml`—including `path`, `external_root`, `attach[].path`, `attach[].options.*`, `settings.*`, or `config_options.*`.
3. **DuckLake persistence traps (`database:` is mandatory):**
   - When attaching a DuckLake catalog to an in-memory connection (`path: ":memory:"`—or when `path:` is omitted, empty, or `null`, which also defaults to `:memory:` in `dbt-duckdb`), **always set `database: <alias>` on the target**—otherwise `dbt` reads from DuckLake but writes views ephemerally into `:memory:` and discards them on exit.
   - For MotherDuck-managed DuckLake attachments, set `path: "md:<db>"` with `is_ducklake: true`.
   - Never specify `type`, `read_only`, or `secret` both directly on an `attach:` entry and inside its `options:` dict (`dbt-duckdb` raises `DbtRuntimeError`).
4. **MotherDuck auth & read-only inspection:**
   - Write standard DuckDB SQL in `models/` (avoid local-filesystem-only `read_parquet('/abs/path')` inside models; stage external files in EL first) and keep a `motherduck` target (`path: "md:{{ env_var('MOTHERDUCK_DB', 'main') }}"`) in `profiles.yml`.
   - Supply MotherDuck credentials exclusively through `MOTHERDUCK_TOKEN` (injected via `fnox` / `mise` env grants—never hardcoded in `profiles.yml` or URI query params, and never duplicated across both `motherduck_token:` and `settings.motherduck_token:`, which raises `DbtRuntimeError`).
   - Verify persistence and inspect local DuckDB, DuckLake, or MotherDuck outputs read-only via `duckdb -readonly`, `duckdb.connect(..., read_only=True)`, `attach[].read_only: true`, or read-only `dlt-mcp` (for `dlt`-managed schemas). Never mutate production or MotherDuck targets during inspection.
5. **Dynamic multi-schema staging & consumer neutrality:** When EL loads isolated per-partition or per-source schemas (`raw_a`, `raw_b`, `ref_lookup`, etc.), query `information_schema.tables` (`table_schema`, not `schema_name`) inside a staging macro with a typed `WHERE 1 = 0` fallback so `dbt parse` and partial loads succeed cleanly. Keep EL union-staged and let `dbt` marts or downstream consumers choose intersection policies.
6. **Gitignore & CI gates:** Always gitignore `target/`, `logs/`, `dbt_packages/`, `*.duckdb`, and `*.wal`. Wire `uv run --locked dbt parse --no-partial-parse` into `task lint`, and run an offline E2E EL → `dbt build` test in `pytest`.

## Canonical `profiles.yml` Skeleton

```yaml
my_project:
  target: "{{ env_var('DBT_TARGET', 'dev') }}"
  outputs:
    dev:
      type: duckdb
      path: "{{ env_var('DBT_DUCKDB_PATH') }}"
      threads: "{{ env_var('DBT_THREADS', '2') | int }}"
      settings:
        memory_limit: "{{ env_var('DBT_DUCKDB_MEMORY_LIMIT', '4GB') }}"
        preserve_insertion_order: false
    lake:
      type: duckdb
      path: ":memory:"
      database: lake
      threads: "{{ env_var('DBT_THREADS', '2') | int }}"
      settings:
        memory_limit: "{{ env_var('DBT_DUCKDB_MEMORY_LIMIT', '4GB') }}"
        preserve_insertion_order: false
      extensions:
        - ducklake
      attach:
        - path: "ducklake:{{ env_var('DUCKLAKE_CATALOG') }}"
          alias: lake
          options:
            data_path: "{{ env_var('DUCKLAKE_STORAGE_DIR') }}"
    motherduck:
      type: duckdb
      path: "md:{{ env_var('MOTHERDUCK_DB', 'main') }}"
      threads: "{{ env_var('DBT_THREADS', '4') | int }}"
    prod:
      type: duckdb
      path: "{{ env_var('DBT_DUCKDB_PATH') }}"
      threads: "{{ env_var('DBT_THREADS', '4') | int }}"
      settings:
        memory_limit: "{{ env_var('DBT_DUCKDB_MEMORY_LIMIT', '4GB') }}"
        preserve_insertion_order: false
```

## Boundaries & Sibling Handoffs

- Extract-load staging, DuckLake catalog/storage creation, and multi-schema EL isolation: follow `dlt` when available; otherwise stage external files upstream before SQL transforms.
- Wiring `@dbt_assets` + `DbtProject` / `DbtCliResource` downstream of EL: follow `dagster` when available; otherwise execute `dbt` through `Taskfile.yml`.
- Generic dbt modeling, unit testing, CLI flags, and documentation outside DuckDB/DuckLake/MotherDuck adapter mechanics: follow the `dbt` bundle (`using-dbt-for-analytics-engineering`, `adding-dbt-unit-test`, `running-dbt-commands`, `maintaining-dbt-documentation`) when available.
- Downstream Python consumers reading materialized marts under Single-Hop Scientific Integrity and parameterized SQL: follow `python-clean-contracts` when available.
- `[vars].data_dir`, `mise.dev.toml` target overlays, and `Taskfile.yml` `lint`/`build:dev`/`clean:dev` wiring: follow `mise` and `taskfile` when available.
