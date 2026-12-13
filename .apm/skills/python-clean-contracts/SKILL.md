---
name: python-clean-contracts
description: Use when designing, refactoring, or auditing Python data contracts, serialization boundaries, analytical report pipelines, or module structure for clean, non-bloated scientific engineering. Do not use for untrusted multi-tenant web security hardening, low-level numerical kernel optimization, or non-Python codebases.
metadata:
  author: t-silvers
  version: "0.1.1"
---

# Python Clean Contracts & Scientific Code Design

Write concise, strongly typed Python modules and analytical report pipelines anchored to **Single-Hop Scientific Integrity** rather than hand-rolled validation boilerplate or adversarial security theater.

## 1. Single-Hop Scientific Integrity

In trusted local-workspace scientific and data-engineering pipelines, validate **direct inputs once at the boundary** and trust verified upstream producers:

- **Check at the boundary:** file existence, strict schema compliance, SHA-256 of files directly consumed by this stage, non-empty/finite data, and domain invariants (required columns, valid keys, non-degenerate ranges).
- **Do not re-derive N-hop provenance:** downstream consumers and report renderers verify the direct manifest/seal they read; they never re-walk or re-hash grandparent raw inputs or upstream build chains.
- **Reject paranoid security theater in local workspaces** (unless a project spec explicitly defines an untrusted multi-tenant threat model):
  - Never copy local files to temporary files solely to guard against same-machine TOCTOU races.
  - Never walk ancestor directories to `/` checking for symlinks on trusted local data mounts.
  - Never parse Parquet Thrift metadata (`parquet_schema()`) or micro-police consumer Parquet footers when Arrow/DuckDB schema reads suffice.
  - Never add `object_pairs_hook` duplicate-key JSON guards or redundant column `null_mask_sha256` re-hashing on trusted producer artifacts.
  - Never write `test_resealed_*` adversarial-tampering tests that simulate malicious same-machine attackers replacing manifests and seals together.

## 2. Declarative Strict Schemas over Procedural Walls

Replace procedural `dict.get` / `isinstance` chains and 4+ clause boolean guards with declarative strict decoders:

- Prefer **`msgspec.Struct(frozen=True)`** + **`msgspec.json.decode(..., type=..., strict=True)`** (or equivalent strict declarative models already in the project stack).
- Strict declarative decoding eliminates `bool`-as-`int` coercion, `None == None` accidental equality, nonfinite JSON floats, missing required keys, and 20-line hand-rolled dict walkers by construction.
- Keep JSON serialization strict (`allow_nan=False` or `msgspec.json.encode` with explicit finite-value validation) so `NaN`/`Inf` never corrupt manifests or bundles.
- When `isinstance(..., int)` is genuinely needed outside a decoder, guard explicitly against `bool` (`isinstance(x, int) and not isinstance(x, bool)`).

## 3. Cohesive Module & Function Design (Anti-Code-Golf)

Optimize for a reader holding each function in their head at once:

- **One responsibility per function:** Split monolithic workflows along genuine domain seams (e.g., load/validate → transform/fit → serialize/render), not mechanical `_part1`/`_part2` fragments.
- **Eliminate mode-flag multiplexing:** If a function branches repeatedly on `if partitioned:` or `if mode == ...:` across dozens of lines, extract distinct cohesive paths sharing small pure helpers.
- **Complete type annotations:** Annotate all non-test function parameters and return types so `ty` catches contract drift statically.
- **Parameterized SQL only:** Use bound parameters (`con.execute("... WHERE col = ?", [val])`) or typed relation expressions instead of f-string value interpolation in `.filter(...)` / `.execute(...)` / `.sql(...)`.
- **No lint-gaming:** Never silence structural rules with unjustified `# noqa`, compress logic into dense one-liners, or smuggle loose parameters inside `**kwargs` or opaque `dict` bags to dodge parameter-count thresholds.

## 4. Canonical Interchange & Declarative Freeze-Locks

- **Single source of truth for cross-repo contracts:** Author shared interchange schemas once in the owning upstream module. When sibling repositories run standalone CI without monorepo path dependencies, vendor the compact canonical module byte-identically and assert byte-SHA equality in tests/audits rather than hand-rolling divergent copies.
- **Declarative freeze-locks:** Never hardcode 64-hex SHA-256 artifact digests or expected empirical conclusion assertions (`p`/`q` thresholds, null-result outcomes) in runtime Python modules. Store frozen snapshot digests and lock metadata in declarative `evidence.lock.json` files loaded at runtime.

## 5. Three-Stage Analytical Reports

Keep analytical report repositories clean, reproducible, and separated by concern:

1. **Core Compute:** Simulation generators, model fitters, and heavy statistical routines belong in their owning library packages (`src/<lib>/`), never as cross-venv scripts dropped into report roots. Standalone research compendia without an external library live cleanly under `src/<pkg>/`.
2. **Normalized Evidence Bundle:** Emit one self-contained bundle per run (`build/evidence/{bundle.json, tables/*.csv, figures/*.{pdf,png}, provenance.json}`) validated by a strict schema.
3. **Presentation Surfaces:**
   - **Manuscript:** Author in Quarto (`paper/manuscript.qmd` + `paper/references.bib` + `paper/_quarto.yml` with `output-dir: ../build` and `pdf: keep-tex: false`) consuming the normalized bundle to render `.md` (`--to gfm`), standalone Texifier-ready `.tex` (`--to latex`), and `.pdf` (`--to pdf` via TinyTeX) as sequential format steps.
   - **Interactive Vignette:** Keep `notebooks/vignette.py` thin with one top-level `import marimo`, at most one cell `import marimo as mo`, one bundle loader cell, and zero duplicated aliased `marimo` imports; verify via `marimo check` and an `app.run()` smoke test.

## Boundary Handoffs

- Detailed Quarto manuscript, BibTeX/TinyTeX build, `evidence.lock.json`, and Marimo vignette authoring: `quarto-manuscript`.
- Up-front boundary or module decomposition: `architect`.
- Implementing feature/refactor changes: `builder`.
- Post-green simplification and deduplication: `simplifier`.
- Independent read-only review for bugs, structural debt, or security-theater relapse: `critic`.
