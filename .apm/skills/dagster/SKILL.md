---
name: dagster
description: Use when authoring or validating lightweight Dagster asset graphs, dagster-dbt integrations, dg.Config schemas, and deterministic data workflows. Do not use for heavy Dagster+ platform administration (use dagster-expert) or general non-Dagster scripts.
compatibility: Requires Python with `dagster` installed.
metadata:
  author: t-silvers
  version: "0.1.1"
---

# Dagster Orchestration Conventions

Keep Dagster a thin, deterministic orchestration layer wiring extract-load assets (`dlt`) into SQL transformation assets (`dbt`) and downstream release or snapshot assets.

## Core Invariants

1. **Deterministic data orchestration:** Express multi-stage data pipelines as typed Dagster `@dg.asset` definitions executable identically by a human or agent via CLI or Dagster UI, rather than burying multi-source execution loops inside ad-hoc shell scripts.
2. **Strict acyclic imports:** Orchestration modules may import down into extract-load, storage, and `dagster_dbt` layers; lower-level source, storage, and transformation modules must never import `dagster`.
3. **`dg.Config` type traps:** Dagster's Pythonic config inspector rejects Python 3.12+ `type Foo = Literal[...]` (`TypeAliasType`) and `list[Literal[...]]`. Use bare `Literal[...]` for scalar enum fields and `list[str]` + a Pydantic `@field_validator` for list enums. Always guard integer `limit` fields with a `mode="before"` validator rejecting `type(value) is bool`.
4. **Validate config before heavy I/O:** Validate mutually dependent storage, extension, or backend options at the top of every asset before hashing or scanning large input files.
5. **Wire `dagster-dbt` cleanly:** Use `DbtProject(project_dir=..., profiles_dir=...)` + `DbtCliResource` + `@dbt_assets(manifest=...)` when the manifest exists, and propagate target and catalog environment variables cleanly without hardcoding host paths.
6. **Mandatory loadability test:** Always assert `dg.Definitions.validate_loadable(defs)` in the offline `pytest` suite so config-schema or resource regressions fail immediately in CI.
