---
name: quarto-manuscript
description: Use when authoring, structuring, or debugging reproducible Quarto manuscripts, BibTeX/TinyTeX PDF and Texifier-ready LaTeX pipelines, declarative evidence.lock.json bundles, or paired Marimo analytical vignettes. Do not use for software user/developer Markdown docs (use technical-docs), OSS community files, or pure Python library code without a manuscript or notebook surface.
metadata:
  author: t-silvers
  version: "0.1.0"
---

# Reproducible Quarto Manuscripts & Marimo Vignettes

Author reproducible research reports and technical white papers around a single authoritative Quarto manuscript (`paper/manuscript.qmd`) and a thin reactive Marimo vignette (`notebooks/report.py` or `notebooks/vignette.py`) backed by one normalized evidence bundle.

## 1. Choose the Right Repository Shape

Keep analytical compute separated from presentation prose:

- **Paired white paper** (analyzing an external library/pipeline): consume upstream library CLIs or sealed releases to materialize `build/evidence/`; keep report Python minimal (bundle loading, table formatting, plotting) rather than duplicating library simulation or modeling code inside the report repo.
- **Standalone research compendium** (no separate upstream library): house all reusable analysis, statistical, and plotting modules in a typed `src/<pkg>/` package (`pyproject.toml` with Hatchling, strict Ruff `extend-select`, `ty`), never as a pile of flat root-level scripts mixing CLI parsing, math, plotting, and Markdown f-strings.

## 2. Normalized Evidence Bundle & Declarative `evidence.lock.json`

Decouple computation from rendering through one self-contained bundle per run:

- **Canonical bundle layout:** `build/evidence/{bundle.json, tables/*.csv, figures/*.{pdf,png}, provenance.json}` validated by a strict declarative schema (`msgspec.Struct(frozen=True)` with `strict=True` or equivalent).
- **Zero hardcoded experiment freezes in Python:** Never hardcode 64-character SHA-256 artifact digests or expected empirical outcomes (`p`-value thresholds, null-result assertions, cohort counts) inside runtime Python modules. Store frozen publication digests and pin metadata in declarative `evidence.lock.json` (or test fixtures) so living reports re-run cleanly on new cohorts or regenerated outputs without editing source code.
- **Zero hardcoded prose numbers:** Pull reported summary statistics, table cells, and figure assets from `build/evidence/` rather than pasting static numbers into manuscript prose or notebook cells.

## 3. Authoritative Quarto Manuscript (`paper/`)

Use `paper/manuscript.qmd` as the **single authoritative prose source**—never generate manuscript headings or prose paragraphs from Python f-strings:

1. **Standard layout (`paper/`):**
   - `paper/_quarto.yml`: set `project: { type: default, output-dir: ../build }` and under `format.pdf` set `keep-tex: false` (so `paper:pdf` does not clobber standalone `.tex` or leave stray `.tex`/`.aux` files in `paper/`).
   - `paper/manuscript.qmd`: YAML frontmatter (`title`, `bibliography: references.bib`), native `@citekey` BibTeX citations, native `@fig-` / `@tbl-` cross-references, and short inline/chunk reads of `build/evidence/`.
   - `paper/references.bib`: canonical BibTeX entries (avoid raw bare URLs where bibliographic citations belong).
   - `paper/.gitignore`: ignore Quarto scratch/cache artifacts (`**/.quarto/`, `**/*.quarto_ipynb`, `*_files/`, `*.aux`, `*.log`, `*.out`, `*.toc`, `*.fls`, `*.fdb_latexmk`) so rendering leaves `git status` clean.
2. **Sequential format rendering (Texifier-ready `.tex`):** Render formats as separate, sequential Go Task targets rather than multi-format parallel Quarto runs (avoiding shared LaTeX intermediate races):
   - `paper:md`: `quarto render paper/manuscript.qmd --to gfm` (writes `build/manuscript.md` via `output-dir: ../build`)
   - `paper:tex`: `quarto render paper/manuscript.qmd --to latex` (produces standalone Texifier-ready LaTeX in `build/manuscript.tex`)
   - `paper:pdf`: `quarto render paper/manuscript.qmd --to pdf` (compiles `build/manuscript.pdf` using `mise`-pinned `quarto-cli` and `tinytex`)
   - `paper:clean`: remove only `build/manuscript.*` without wiping `build/evidence/` or exported notebook HTML.
3. **Prose diffs & co-author review:** When reviewing prose revisions across commits or sharing tracked changes with co-authors, diff the rendered Markdown output (`build/manuscript.md` from `task paper:md`) with `git diff` (or an optional external prose-diff tool if installed) rather than running raw `pandoc` on `.qmd` cell options/shortcodes or cluttering `.qmd` sources with inline review markup.

## 4. Thin Reactive Marimo Vignettes (`notebooks/`)

Keep `notebooks/report.py` (or `notebooks/vignette.py`) a pure, lightweight inspection view over the same normalized bundle:

1. **Single-import discipline:** Use exactly **one** top-level `import marimo` and **at most one** cell-level `import marimo as mo`—never duplicate aliased `marimo` imports across cells.
2. **Single bundle input:** Load one `REPORT_BUNDLE` path (defaulting cleanly to `build/evidence/bundle.json`) in one loader cell; never re-hash upstream pipelines or read 5+ scattered environment variables inside notebook cells.
3. **Deterministic verification:** Wire `uv run --locked marimo check notebooks` into `task lint`, add a fast offline `app.run()` smoke test in `pytest` exercising the notebook against a minimal fixture bundle, and export standalone HTML via `task notebook:export` (`marimo export html`).

## 5. Toolchain & Verification Checklist

- Pin `github:quarto-dev/quarto-cli` (with cross-platform `platforms` `asset_pattern` entries for `macos-arm64`, `macos-x64`, `linux-x64`, `linux-arm64`) and `tinytex` in `mise.toml`.
- Verify `task lint` (`ruff`, `ty`, `marimo check`), `task test` (including notebook `app.run()` smoke test), sequential `task paper:md` / `task paper:tex` / `task paper:pdf`, `task notebook:export`, and clean `git status` after rendering.

## Boundaries & Sibling Handoffs

- Upstream Python data contracts, Single-Hop Scientific Integrity, and `msgspec` schemas: follow `python-clean-contracts` when available.
- Software/developer Markdown documentation (`README.md`, Diátaxis tutorials/how-tos/references, runbooks): follow `technical-docs` when available.
- `mise.toml` cross-platform tool pinning and `Taskfile.yml` wiring: follow `mise` and `taskfile` when available.
- Independent review for ungrounded numeric claims, freeze-lock regressions, or broken cross-refs: follow `critic` when available.
