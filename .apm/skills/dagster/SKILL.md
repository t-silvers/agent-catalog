---
name: dagster
description: Use when authoring or validating Dagster asset graphs, dagster-dbt integrations, dg.Config models, and deterministic data execution workflows. Do not use for agentic-dev orchestration (Lobster/OpenProse).
compatibility: Requires Python with `dagster` installed.
metadata:
  author: t-silvers
  version: "0.1.0"
---

# Dagster Orchestration Conventions

Keep Dagster a thin, deterministic orchestration layer wiring `el/` (`dlt`) → `transform/` (`dbt`) → release/snapshot assets.

## Core Invariants

1. **Agentic dev vs. data execution boundary:** `lobster` + OpenProse orchestrate agentic development; Dagster (`orchestration.py`) furnishes the deterministic data workflow executable identically by a human or agent. Never bury multi-source data loops inside ad-hoc shell scripts when Dagster assets exist.
2. **Strict acyclic imports:** `orchestration.py` imports down into `pipeline` / `sources` / `store` and `dagster_dbt`; lower layers (`el/`, `transform/`) must never import `dagster`.
3. **`dg.Config` type traps:** Dagster's Pythonic config inspector rejects Python 3.12+ `type Foo = Literal[...]` (`TypeAliasType`) and `list[Literal[...]]`. Use bare `Literal[...]` for scalar enum fields and `list[str]` + a Pydantic `@field_validator` for list enums. Always guard integer `limit` fields with a `mode="before"` validator rejecting `type(value) is bool`.
4. **Validate config before heavy I/O:** Validate storage/backend options (e.g., `--storage-dir` requiring `--extension-dir`) at the top of every asset before hashing or scanning large input files.
5. **Wire `dagster-dbt` cleanly:** Use `DbtProject(project_dir=..., profiles_dir=...)` + `DbtCliResource` + `@dbt_assets(manifest=...)` when the manifest exists, and propagate `DBT_TARGET` / DuckLake vars cleanly without hardcoding host paths.
6. **Mandatory loadability test:** Always assert `dg.Definitions.validate_loadable(orchestration.defs)` in the offline `pytest` suite so config-schema or resource regressions fail immediately in CI.
