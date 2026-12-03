# Survey, Evidence Hierarchy, Reachability, and Quirks Split

Standalone methodology for grounding legacy or stale codebase documentation in verified repository evidence (adapted from MIT `riekelt/technical-writer` patterns).

## 1. Survey-First Inventory

Before writing any prose, map the repository along seven concrete surfaces:

1. **Manifests & toolchain:** `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `mise.toml`, `Taskfile.yml`, `Makefile`, lockfiles.
2. **Executable entry points:** CLI commands/subcommands, HTTP/RPC servers, queue workers, cron jobs, scripts, CI workflows (`.github/workflows/`).
3. **Domain boundaries & core modules:** Top-level packages, state machines, service boundaries, side-effecting adapters.
4. **Data & external contracts:** Database migrations/schemas, file formats, env vars, API/event DTOs, third-party integrations.
5. **Verification surface:** Unit vs. integration test suites, fixtures, linters, schema validators.
6. **Existing documentation:** `README.md`, `docs/`, inline comments, changelogs (catalog as _unverified hypotheses_).
7. **Planning contracts (if present):** `openspec/specs/` and `openspec/changes/` (read-only reference; never treat active unshipped changes as live behavior).

## 2. Depth-Per-Surface Budgeting

Spend detail where confusion or failure is expensive; keep low-risk glue terse:

| Surface tier                          | Examples                                                                                 | Target depth                                                    |
| ------------------------------------- | ---------------------------------------------------------------------------------------- | --------------------------------------------------------------- |
| **High (external/operator boundary)** | Public CLI/API contracts, auth, config/env vars, data schemas, deployment/recovery paths | Full verified reference + concrete how-to / troubleshooting     |
| **Medium (core architecture)**        | Domain flows, state lifecycles, module ownership, non-obvious invariants                 | Concise concept/architecture explanation + diagram when helpful |
| **Low (internal glue)**               | Standard helpers, generated boilerplate, trivial wrappers                                | Mention in layout map only—do not write per-file documentation  |

## 3. Evidence Hierarchy & OpenSpec Drift Detection

Resolve every conflict strictly top-down:

```text
  1. Verified code, tests, schemas, lockfiles, git HEAD   (AUTHORITATIVE)
          |
          v  (if contradiction -> log as SPEC DRIFT; do not edit openspec/)
  2. openspec/specs/ (when present)                       (INTENDED CONTRACT)
          |
          v  (if contradiction -> log as DOC DRIFT; fix or flag stale doc)
  3. Existing README, docs/, and inline comments          (UNTRUSTED HYPOTHESIS)
```

- Run counts and structural queries against committed `HEAD` when recording repository statistics, and note the command used when the figure is load-bearing.
- Never copy an existing doc's claim without verifying the backing code path first.
- When `openspec/specs/` contradicts code, document the **actual current code behavior** in user/operator docs and emit a clear **Spec Drift** entry naming both the code path and the spec path so the maintainer can reconcile them intentionally.

## 4. Dead, Dormant, and Live Reachability Proofs

Before describing any module, flag, route, or job as active behavior:

1. **Trace callers / wiring:** Search for references from active entry points (`main`, CLI router, HTTP router, CI workflow, task runner, exported public API).
2. **Classify explicitly:**
   - **Live:** Invoked on a real reachable execution path -> document in current tense.
   - **Dormant:** Wired into the app/config but disabled by default, guarded by an env/feature flag, or manually invoked only -> document the exact activation condition rather than implying always-on behavior.
   - **Dead:** Zero reachable callers, commented-out registration, or orphaned legacy script -> **omit from active usage docs** and list in the findings log with proof of unreachability.

## 5. Quirks, Defects, and Findings Separation

Keep factual documentation clean by splitting findings into two strictly separate buckets:

- **Factual docs (`README.md`, `docs/`):** Accurate, neutral description of how the system behaves right now (including real constraints or known failure modes operators must work around).
- **Findings / quirks log (report or dedicated review note):**
  - **Code defects / subtle quirks:** e.g., silent truncation, swallowed errors, race conditions, hardcoded paths.
  - **Dead / dormant code:** unreachable handlers, unused config keys, legacy scripts.
  - **Doc & OpenSpec drift:** exact mismatches between code, `README.md`/`docs/`, and `openspec/specs/`.
  - **Refactor / cleanup proposals:** kept strictly out of reference and how-to docs.
