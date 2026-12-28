---
name: dagster
description: Use when authoring or validating lightweight Dagster asset graphs wiring dlt and dagster-dbt integrations, dg.Config schemas, and deterministic data workflows. Do not use for heavy Dagster+ platform administration (use dagster-expert) or general non-Dagster scripts.
compatibility: Requires Python with `dagster` installed.
metadata:
  author: t-silvers
  version: "0.2.0"
---

# Dagster Orchestration Conventions

Keep Dagster a thin, deterministic Python orchestration layer (`@dg.asset` + `dg.Definitions`) wiring extract-load assets (`dlt`) into SQL transformation assets (`dbt`) and downstream release or snapshot assets—avoid heavy Dagster+ cloud configs or multi-file `dg` component YAML hierarchies for simple pipeline graphs.

## Core Invariants

1. **Deterministic data orchestration:** Express multi-stage data pipelines as typed Dagster `@dg.asset` definitions executable identically by a human or agent via CLI or Dagster UI, rather than burying multi-source execution loops inside ad-hoc shell scripts.
2. **Strict acyclic imports:** Orchestration modules may import down into extract-load, storage, and `dagster_dbt` layers; lower-level source, storage, and transformation modules must never import `dagster`.
3. **`dg.Config` type traps:** Dagster's Pythonic config inspector rejects Python 3.12+ `type Foo = Literal[...]` (`TypeAliasType`) and `list[Literal[...]]`. Use bare `Literal[...]` for scalar enum fields and `list[str]` + a Pydantic `@field_validator` for list enums. Always guard integer `limit` fields (defaulting to `None`, unbounded) with a `mode="before"` validator rejecting `isinstance(value, bool)`.
4. **Validate config before heavy I/O:** Validate mutually dependent storage, extension, or backend options at the top of every asset before hashing or scanning large input files.
5. **Wire `dagster-dbt` cleanly (including fresh checkouts):** Use `DbtProject(project_dir=..., profiles_dir=...)` + `DbtCliResource(project_dir=dbt_project)` + `@dbt_assets(manifest=dbt_project.manifest_path)` (never deprecated `load_assets_from_dbt_manifest`), propagating target and catalog env vars without hardcoded host paths. Because fresh checkouts/CI lack `target/manifest.json` until `dbt parse --no-partial-parse` runs, either generate the manifest before validation or register `@dbt_assets` conditionally on `dbt_project.manifest_path.exists()`. Map upstream EL `@dg.asset` keys cleanly to dbt sources without importing `dagster` into EL.
6. **Mandatory loadability test:** Assert `dg.Definitions.validate_loadable(defs)` in offline boundary/integration tests (or run `dg check defs` / `dagster definitions validate` via CLI) so config-schema or resource regressions fail immediately in CI.

## Canonical Thin Asset Pattern

```python
from pathlib import Path
from typing import Any, Literal

import dagster as dg
from dagster_dbt import DbtCliResource, DbtProject, dbt_assets
from pydantic import field_validator

ALLOWED_SOURCES = frozenset({"alpha", "beta"})


class LoadConfig(dg.Config):
    mode: Literal["incremental", "replace"] = "incremental"
    sources: list[str] = ["alpha"]
    limit: int | None = None

    @field_validator("sources")
    @classmethod
    def _check_sources(cls, values: list[str]) -> list[str]:
        unknown = sorted(set(values) - ALLOWED_SOURCES)
        if unknown:
            raise ValueError(f"Unknown sources: {unknown}")
        return values

    @field_validator("limit", mode="before")
    @classmethod
    def _reject_bool_limit(cls, value: Any) -> Any:
        if isinstance(value, bool):
            raise TypeError("limit must be an int or None, not bool")
        return value


dbt_project = DbtProject(project_dir=Path("transform"), profiles_dir=Path("transform"))
assets: list[dg.AssetsDefinition] = []

if dbt_project.manifest_path.exists():
    @dbt_assets(manifest=dbt_project.manifest_path)
    def warehouse_dbt_assets(context: dg.AssetExecutionContext, dbt: DbtCliResource):
        yield from dbt.cli(["build"], context=context).stream()

    assets.append(warehouse_dbt_assets)

defs = dg.Definitions(
    assets=assets,
    resources={"dbt": DbtCliResource(project_dir=dbt_project)},
)
```

## Boundaries & Sibling Handoffs

- Extract-load resources, destinations, `mise.dev.toml`, and GC: follow `dlt` when available; otherwise keep EL config-driven and free of `dagster` imports.
- `profiles.yml`, DuckLake `database:` persistence, and SQL models: follow `dbt-duckdb` when available; otherwise keep transforms in a separate dbt subproject.
- Single-Hop Scientific Integrity, strict declarative schemas, and avoiding validation bloat across asset boundaries: follow `python-clean-contracts` when available; otherwise validate direct inputs once at asset boundaries.
- Heavy Dagster+ platform administration, `dg` YAML components/scaffolding, schedules, sensors, and partitions: follow `dagster-expert` when available; otherwise keep orchestration minimal with `@dg.asset` + `dg.Definitions`.
- Keeping heavy `dagster`/`dagster_dbt` imports out of fast unit tiers while testing `dg.Definitions.validate_loadable(defs)`: follow `test-and-ci-scoping` when available.
