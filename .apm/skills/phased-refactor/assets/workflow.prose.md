---
kind: responsibility
name: brownfield-refactor-contract
requires:
  - repo_root
  - base_ref
  - open_beads_snapshot
ensures:
  - phase1_substrate_and_core_refactor_committed
  - phase2_docs_tests_openspec_and_hardening_committed
  - independent_diff_critic_pass
  - out_of_scope_findings_logged_in_beads
  - all_mechanical_gates_green
---

# OpenProse Contract — Phased Brownfield Refactor

Executed in isolated cold-start phases orchestrated by `workflow.lobster`.
Read the pre-flight context piped on `stdin` (`bd list --status open` + `git log`) **before editing anything**. Never duplicate an already-open bead; close any bead resolved by your phase.

## Risk-Tiered Oversight (All Phases)
- **Tier 1 (Autonomous):** Docs (`ARCHITECTURE.md` ≤100L, pointer `AGENTS.md` ≤40L, ADRs via `adrs new --no-edit`), config alignment, formatting/linting, bounded offline tests.
- **Tier 2 (OpenSpec + Full Verification):** Code refactors, schema/contract changes → execute via OpenSpec (`propose → apply → verify → sync → archive`) with green `task check`, `plumb`, and `habit-hooks --branch`.
- **Tier 3 (Halt & Escalate — Never Auto-Apply):** Destructive drops of real/prod data, credential changes, or core stack pivots → **do NOT execute**; file a bead via `bd create --title '...' --description '...' --labels agent-finding,tier-3-escalation`. `workflow.lobster` will pause at the Tier-3 approval gate with a `resumeToken`.

## Tool & Hygiene Invariants
- Query **Context7 MCP** (and inspect installed `.venv` signatures) before refactoring framework APIs.
- Use `habit-hooks --branch` strictly on branch-modified code—never slice untouched legacy modules mechanically, never smuggle parameters behind `Unpack[TypedDict]` / `*args, **kwargs`, and never break public signatures.
- When initializing `openspec`, replace default template boilerplate in `openspec/config.yaml` with real `context:`/`rules:` and wire `openspec validate --all --strict` into `Taskfile.yml`.
- Keep default `task check` offline and `<15s` on bounded fixtures (10–50 rows, zero mock theater, zero `# TODO` / `NotImplementedError` stubs).
- **Orchestration boundary:** `lobster` + OpenProse orchestrate **agentic dev**; data or analysis execution MUST live in a deterministic workflow (e.g. Dagster `orchestration.py` or `Taskfile.yml`) executable identically by a human or agent.

## Phase 1 (`phase1_build`) — Substrate & Core Domain Refactor
1. Align `mise.toml` / `mise.dev.toml` / `.gitignore` / `Taskfile.yml` / `.dlt/config.toml` (keep shared `[runtime]`/`[load]`/`[extract]` defaults in `.dlt/config.toml`, and declare `[pipelines.<name>]` **only** for config-driven pipelines—never add decorative `[pipelines.<name>]` blocks for embedded pipelines) and equip project skills/MCPs via `apm.yml` (`agent-catalog-manager`) if absent.
2. Execute the core domain/contract refactor through an OpenSpec change, pruning dead dependencies (`deptry .`) and fixing real correctness bugs cleanly.
3. Verify `MISE_ENV=dev mise exec -- task check`, `plumb`, and `habit-hooks --branch`; commit cleanly.

## Phase 2 (`phase2_harden`) — Docs, ADRs, Behavioral Tests & OpenSpec Closure
1. Update physically accurate `ARCHITECTURE.md`, minimal pointer `AGENTS.md`, and ADRs (with explicit alternatives considered and `## Revisit Trigger`).
2. Add high-signal offline behavioral tests covering real library paths, negative/boundary cases, and error diagnostics; close and archive completed OpenSpec changes (`openspec validate --all --strict` green, 0 active orphaned changes).
3. **Bounded real-data canary:** When real landed archives are accessible (e.g. `DATASETS_ROOT` mounted), run a tiny scratch canary (`3–5` samples / `1,000` rows per source through EL → `dbt build` → read-only query, then delete scratch) to catch real-archive quirks (non-`01` sample codes, centromeric `NA`s, DuckLake persistence) that synthetic fixtures miss.
4. Reconcile and close any resolved `.beads/` items; commit cleanly.

## Phase 3 (`critic`) — Independent Read-Only Adversarial Review
- Read the **actual `git diff <base_ref>..HEAD`** (never rely on commit messages or summaries) and run live read-only runtime probes.
- Explicitly probe these 8 recurring failure classes whenever touched code parses data, configs, or manifests:
  1. **Fail-open manifest/integrity bypasses:** missing inventory/manifest fields must fail closed (never silently skip SHA-256 or schema verification without an explicit opt-in flag).
  2. **Python `bool`-as-`int` traps:** integer version/ID/count checks must reject `True`/`False` (`type(v) is not int`, not bare `isinstance(v, int)`).
  3. **Unplaced / sentinel coordinate entries:** annotation/genomic parsers must handle unplaced or sentinel records (e.g. `chrom in {"", "*"}`, non-numeric starts/ends) without crashing.
  4. **Empty / degenerate matrices & implicit type coercion:** empty sample/feature vectors, empty-string IDs (`""`), duplicate keys, and DuckDB numeric↔string join coercion (e.g. integer `1` matching `"01"`) must fail closed.
  5. **Idiomatic `dlt` without empirical regression:** if `dlt` is used, verify sources use native `@dlt.source`/`@dlt.resource`/`@dlt.transformer` idioms and persistent config-driven pipelines rather than throwaway `TemporaryDirectory` DuckDB shims—while flagging any unmeasured performance/memory regression on dense matrices (require measured receipts before overriding benchmarked dense storage choices).
  6. **Silent framework warnings & cross-sink schema parity:** check stdlib `dlt` logger records at `>= WARNING` (not just Python `warnings`) and verify swappable sinks emit matching identifier nullability (`nullable=False`) and types.
  7. **Multi-cohort coexistence & strict acyclic layer DAG:** verify `write_disposition="replace"` scopes per cohort/source so sibling datasets are never clobbered, backend/storage switches fail fast, and no hidden lazy imports (`PLC0415`) mask circular module cycles.
  8. **CLI/README parity, portability, and real-archive edge cases:** verify documented CLI commands match the live parser, no hardcoded local host/mount assumptions leak into library code, and real-world archive quirks (e.g. non-`01` barcodes, centromeric `NA`s, duplicate donor/specimen mirror files, overlapping replicate segments) are tested rather than assumed away.
- **Line 1 MUST be strictly `VERDICT: PASS` or `VERDICT: FAIL`** (never emit a numeric score).
- Issue `VERDICT: FAIL` **only** for genuine blocking defects (broken gates, runtime/data-integrity bugs, stubbed code, broken public signatures, inaccurate `ARCHITECTURE.md`, unarchived OpenSpec changes, or silent framework config drops).
- Place stylistic or out-of-scope observations under `## Non-blocking nits` (never fail on nits alone). Cite exact `file:line` for every blocking defect.

## Conditional Rework (`rework`)
- Fix **every** blocking defect cited by the Critic with regression tests; log non-blocking nits into `beads` instead of churning clean code; verify all gates and commit cleanly.
