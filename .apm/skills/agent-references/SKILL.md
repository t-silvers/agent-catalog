---
name: agent-references
description: Use when querying, citing, comparing, or synthesizing from local reference books, textbooks, verified topic guides, cross-book conventions, Zotero bibliography/notes, or the materialized `agent-references` bundle (`agent-references books`/`guides`/`conventions`/`search`/`show`/`grep`/`gaps`/`deps`/`pack`/`errata list`, `tables/*.parquet`). Do not use for online literature searches or for developing, running, curating errata in, or debugging the `agent-references` ETL pipeline itself.
compatibility: Requires `agent-references` CLI on PATH and/or `duckdb` with a materialized bundle at `$AGENT_REFERENCES_BUNDLE_DIR`, `$AGENT_REFERENCES_CACHE_DIR/bundle/`, or `${XDG_CACHE_HOME:-~/.cache}/agent-references/bundle/`.
metadata:
  author: t-silvers
  version: "0.4.0"
---

# Querying the `agent-references` Bundle

Query, cross-reference, consult verified topic guides, pack prerequisite chains, reconcile cross-book conventions, and synthesize from the materialized reference bundle with strict provenance, coverage-gap awareness, and explicit epistemic boundaries.

**Bundle root:** `BUNDLE_DIR="${AGENT_REFERENCES_BUNDLE_DIR:-${AGENT_REFERENCES_CACHE_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/agent-references}/bundle}"` (CLI overrides: `--bundle-dir <bundle_dir>` pointing directly at `bundle/`, or `--cache-dir <cache_root>` pointing to its parent).

## Custody & Progressive Disclosure (L0 → L1 → L2)

1. **Read strictly from `$BUNDLE_DIR`:** Never open `references.duckdb`, write inside `bundle/`, or inspect upstream Zotero/PDF storage.
2. **Start at L0 (`$BUNDLE_DIR/index.md` + discovery):** `index.md` summarizes all 15 Parquet tables, materialized topic guides (`$BUNDLE_DIR/guides/<topic_id>.md`), book tiers, code languages, and (for >25 books) alphabetical directory shards under `$BUNDLE_DIR/catalog/books-*.md`. Route by task shape right at L0:
   - **Domain-level design, review, solver/architecture choice, or pitfall checks:** Discover available topic guides dynamically via `agent-references guides list` (or `--domain` / `--tag`) before doing ad-hoc book sweeps—never hardcode or assume which topics exist.
   - **Specific theorem, equation, symbol, convention, or passage lookup:** Run an unscoped `agent-references search`, `agent-references conventions list`, or `agent-references grep "<pattern>" --count-only` sweep before narrowing to a book subset.
3. **Read L1 cards before deep L2 retrieval:**
   - **Topic-guide cards** (`$BUNDLE_DIR/guides/<topic_id>.md` or `agent-references guides show <topic_id> --summary`): Treat verified topic guides as first-class L1 synthesis objects—inspect `applicability`, section IDs/kinds, and staleness/growth notices, pull only the needed `--section` / `--kind` cards (or `--layer consensus` / `both`), and spot-check cited `doc_uid`s verbatim via `show` or `pack` before relying on exact formulas, hypotheses, or edge-case constraints.
   - **Book cards** (`$BUNDLE_DIR/books/<slug>.md`, following links from `index.md` or `catalog/books-*.md`): Slugs suffix `--<attachment_key>` on collisions. Check `## Notation Guidance`, `## Deliverables` (`deliverable_key`s and exact `unit_id`s), structural index counts, code languages, any page-offset note, `## Coverage Gaps`, and `## Verified Errata`.
4. **Route L2 retrieval across two lanes:** Use the read-only `agent-references` CLI (`guides`, `search`, `pack`, `deps`, `conventions`, `show`, `grep`, `gaps`, `errata list`) for discovery and verbatim fetches, and DuckDB SQL over `$BUNDLE_DIR/tables/*.parquet` for aggregations, equation/term lookups, and corpus-wide audits. Once you locate primary target block(s) for a derivation or implementation, default to `agent-references pack "<block_uid...>" --budget 8000` (bundling targets, transitive prerequisites, notation, conventions, and verified errata in one call) before falling back to individual `show` calls.

## Two-Lane Retrieval Playbook

### Lane 1: Read-Only Consumer CLI

```bash
# Discover books in the materialized library (titles, authors, slugs, coverage, code languages)
agent-references books
agent-references books --lang python

# Dual-channel BM25 search: stemmed English prose + verbatim LaTeX/Unicode + fenced code language
agent-references search "<query>" --exclude-toc --limit 10
agent-references search '\alpha' --source-kind block --limit 10
agent-references search "<query>" --lang python --limit 10
agent-references search "<query>" --book <citekey_a> --book <citekey_b> --deliverable <key> --limit 15
agent-references search "<query>" --full --limit 5

# Intra-book dependency graph traversal & budget-bounded verbatim context packing
agent-references deps "<block_uid>" --depth 2 --direction out
agent-references deps "<block_uid>" --direction both --kind theorem --kind equation
agent-references pack "<block_uid_1>" "<block_uid_2>" --budget 6000 --depth 2

# Cross-book Convention Rosetta Stone (reconcile signs, normalizations, indexing across books)
agent-references conventions list --concepts-only
agent-references conventions list --book <citekey>
agent-references conventions show <concept_id>

# Verified sectioned topic guides (Layer 2 operational guide + Layer 1 corpus consensus)
agent-references guides list
agent-references guides list --domain <domain> --tag <tag>
agent-references guides show <topic_id> --summary
agent-references guides show <topic_id> --section <section_id>
agent-references guides show <topic_id> --kind decision_rule --kind pitfall
agent-references guides show <topic_id> --layer consensus
agent-references guides show <topic_id> --layer both

# Single-call RE2 regex sweep across all 6 bundle text tables (double-escape backslashes for RE2)
agent-references grep "<regex>" --count-only
agent-references grep '\\alpha' --table blocks --table sections --limit 20

# Inspect documented coverage gaps and verified source errata
agent-references gaps --book <citekey> --extractable-only
agent-references errata list --book <citekey> --severity breaking

# Browse compact headers or fetch verbatim records (optionally with N surrounding blocks)
agent-references show --book <citekey> --kind theorem --summary --limit 50
agent-references show "<doc_uid_1>" "<doc_uid_2>"
agent-references show "<block_uid>" --neighbors 1
agent-references show --book <citekey> --unit <unit_id>
agent-references show --book <citekey> --page <printed_folio>
agent-references show --book <citekey> --pdf-page <pdf_page_number>
```

| Command | Filters (`*` = repeatable) | `--limit` / budget | Errata surfacing |
| :--- | :--- | :---: | :--- |
| `books [q]` | `[query]`, `--lang*` | 100 / 500 | Shows errata counts per book |
| `search <q>` | `--book*`, `--source-kind` (`block`/`section`/`item`/`note`), `--kind` (matches exact or lowercase), `--deliverable`, `--lang*` (normalized aliases, e.g. `py`→`python`), `--exclude-toc`, `--full` | 10 / 100 | `--full` & `--json` only (default text snippets omit) |
| `show <uid...>` | `--summary`, `--neighbors <0..20>` (`<uid...>` & `--neighbors` cannot mix with `--book` flags) | — | Text, `--summary` (`[N erratum/errata]`), & `--json` |
| `show --book*` | `--page` (1 folio), `--pdf-page` (1 int), `--kind` (case-insensitive), `--deliverable`, `--unit`, `--summary` | 50 / 500 | Text, `--summary` (`[N erratum/errata]`), & `--json` |
| `deps <uid>` | `--depth <1..5>` (def `2`), `--direction` (`out`/`in`/`both`, def `out`), `--kind*` (edge `ref_kind`) | — | Shows `[N erratum/errata]` per node (`errata[]` in `--json`) |
| `pack <uid...>` | `--budget <500..64000>` (def `6000` tok), `--depth <0..4>` (def `2`), `--include-notation/--no-notation`, `--include-conventions/--no-conventions` | 6000 tok | Automatic on targets & packed prerequisites + omitted manifest |
| `conventions list` | `--concept*`, `--book*`, `--domain*`, `--concepts-only` | 100 / 500 | N/A (`block_uid`-anchored overlay) |
| `conventions show <id>` | `--book*` | — | Side-by-side table, standalone LaTeX, translation notes, verbatim quotes |
| `guides list` | `--domain*`, `--tag*`, `--book*`, `--layer` (`consensus`/`guide`) | 100 / 500 | Surfaces `stale_errata_count`, `missing_source_books_count`, `closed_corpus_gaps_count`, & `new_candidate_books_count` |
| `guides show <id>` | `--layer` (`guide`/`consensus`/`both`), `--section*`, `--kind*` (`consensus`/`tension`/`decision_rule`/`recipe`/`pitfall`/`tooling_boundary`/`supersession`), `--summary` | — | Per-section & topic provenance counts, staleness/growth notices, and `cited_erratum_uids` (`--json`) |
| `grep <re>` | `--book*`, `--table*` (`blocks`/`sections`/`toc_entries`/`notes`/`items`/`coverage_gaps`), `--case-sensitive`, `--count-only` | 20 / 200 | None (neither text nor `--json`) |
| `gaps` | `--book*`, `--kind` (scalar, case-insensitive), `--extractable-only` | 100 / 500 | N/A |
| `errata list` | `--book*`, `--severity*` (`breaking`/`minor`), `--kind*`, `--block*` | 100 / 500 | Lists errata directly |

- **When to reach for `guides`, `deps`, `pack`, `conventions`, and `--lang` first:**
  - Starting domain-wide work, code/design review, solver or architecture selection, or pitfall audits? Run `agent-references guides list` (optionally `--domain` / `--tag` / `--book`) at L0 to discover whether a verified topic guide covers the area, inspect its outline with `agent-references guides show <topic_id> --summary`, and pull only the relevant `--section` or `--kind` (`decision_rule`, `pitfall`, `recipe`, `tension`, `consensus`, `tooling_boundary`, `supersession`) cards before spot-checking cited `doc_uid`s verbatim via `show` or `pack`.
  - Implementing a theorem or algorithm that cites earlier lemmas/definitions/equations? Use `agent-references pack "<block_uid...>" --budget 8000 --depth 2` (or inspect the graph first with `agent-references deps "<block_uid>" --depth 3`) instead of chasing citations one block at a time; check `## Omitted Prerequisites` if the budget filled up.
  - Translating or combining formulas across books (Fourier/DFT, wavelets/Daubechies, LASSO/Tikhonov, Kalman/EnKF, Markov chains, POMDPs, inner products, matrix calculus, MCMC, Fisher info, Dirichlet processes, spectral density)? Run `agent-references conventions show <concept_id>` first to inspect verified per-book sign/scaling/indexing rules, then verify full primary blocks with `show`.
  - Looking for runnable code implementations? Pair `search "<topic>" --lang python` (or `--lang bash`, `--lang r`, `--lang matlab`, `--lang cpp`, `--lang sql`, `--lang console`; aliases like `py`/`sh`/`c++` normalize automatically).
- **`doc_uid` forms & non-`show`-able hits:** The 4 `show`-able UIDs are vision blocks `<attachment_key>:<block_id>` (`blocks.block_uid`), Docling sections `<attachment_key>:sec:<idx>`, Zotero items `item:<item_key>`, and Zotero notes `note:<note_key>`. `toc_entries` (`:toc:` / `:vtoc:` / `:vsec:` / `:dsec:`) and `coverage_gaps` (`<gap_uid>`) are not accepted by `show <doc_uid>`—inspect them via `grep --table toc_entries`, `toc_entries.parquet`, or `gaps`.
- **`search` query semantics:** Queries containing `\macro` or Unicode math/Greek/arrow symbols require verbatim `AND` matches on `latex_symbols` (no stemming fallback). Queries with structured reference numbers (`Algorithm 10.5`, `Theorem B.2.3`, `Eq. (11.71)`) require matching tokens on `label`/`latex_symbols` and boost exact defining labels. Punctuation and ASCII operators (`=`, `+`, `^`) are not indexed—use `grep` for exact syntax.
- **`search --kind` casing:** Matches both the exact input and its lowercase form (`--kind Theorem` matches `theorem`; exact Zotero camelCase `item_type` like `journalArticle` still works with `--source-kind item`).
- **`grep` RE2 & starvation caveats:** Double-escape literal backslashes (`'\\alpha'`), pass `--` before patterns starting with `-`, and run `--count-only` first or pass `--table` so `blocks` does not starve later tables.
- **`--json` & exit codes:** All consumer commands support `--json`, `--bundle-dir`, `--cache-dir`, and `--contract`. Exit codes: `0` (success, including 0 matches on `search`/`grep`/`gaps`/`errata list`/`conventions`/`guides list`), `2` (invalid flags/regex/enum/custody, unknown `<block_uid>` on `deps`/`pack`, or unknown `<topic_id>` / unavailable `--layer` / unmatched `--section` or `--kind` on `guides show`), `3` (missing/unmaterialized bundle or Parquet table).

### Lane 2: DuckDB SQL over `$BUNDLE_DIR/tables/*.parquet`

Always pass `-light-mode` (or `-dark-mode`) with `-csv`, `-markdown`, or `-json` to disable PTY color-probe timeouts. Use `regexp_matches(col, pattern)` for substring regex (`~` is full-string), `list_contains(col, val)` for `LIST` columns (`pdf_pages`, `printed_pages`, `code_languages`), and `len(col)` for list length.

> **Errata note for SQL reads:** Reading `body_md` from `blocks.parquet` does **not** print errata callouts. Inspect `errata_count` and join `errata.parquet` whenever `errata_count > 0` (or fetch via `agent-references show` / `pack`).

```bash
BUNDLE_DIR="${AGENT_REFERENCES_BUNDLE_DIR:-${AGENT_REFERENCES_CACHE_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/agent-references}/bundle}"

duckdb -light-mode -markdown -c "
SELECT citation_key, eq_tag, block_uid, left(latex, 80) AS formula
FROM read_parquet('$BUNDLE_DIR/tables/equations.parquet')
WHERE citation_key = 'boggessFirstCourseWavelets2013' AND eq_tag LIKE '5.%'
ORDER BY equation_uid LIMIT 15;
"
```

All 15 Parquet marts under `$BUNDLE_DIR/tables/`:

| Table | Key columns & notable types |
| :--- | :--- |
| `books` | `attachment_key`, `item_key`, `citation_key`, `title`, `has_docling`, `has_extraction`, `goal_tier`, `page_count`, `coverage_percent`, `blocks_total`, `equations_count`, `block_refs_count`, `defined_terms_count`, `toc_entries_count`, `code_blocks_count`, `code_languages` (`VARCHAR[]`), `errata_count`, `conventions_count`, `page_offset_note`, `notation_guidance`, `deliverables` (`JSON`) |
| `blocks` | `block_uid`, `attachment_key`, `citation_key`, `work_title`, `unit_id`, `deliverable_key`, `block_index`, `kind`, `label`, `title`, `section`, `pdf_pages` (`INTEGER[]`), `printed_pages` (`VARCHAR[]`), `body_md`, `errata_count`, `code_languages` (`VARCHAR[]`) |
| `block_refs` | `ref_uid`, `source_block_uid`, `target_block_uid`, `attachment_key`, `citation_key`, `ref_kind`, `ref_num`, `ref_text`, `match_source` (`named_ref` / `bare_equation_ref`) |
| `equations` | `equation_uid`, `block_uid`, `attachment_key`, `citation_key`, `unit_id`, `kind`, `label`, `eq_tag`, `latex`, `pdf_pages`, `printed_pages` |
| `defined_terms` | `term_uid`, `block_uid`, `attachment_key`, `citation_key`, `block_kind`, `block_label`, `term`, `term_norm`, `term_kind` (`term` / `symbol`), `extraction_source`, `description`, `pdf_pages`, `printed_pages` |
| `conventions` | `convention_uid`, `concept_id`, `concept_name`, `domain`, `summary`, `drift_axes` (`VARCHAR[]`), `block_uid`, `attachment_key`, `citation_key`, `supporting_block_uids` (`VARCHAR[]`), `defining_formula_latex`, `convention_signature`, `parameter_conventions` (`JSON`), `translation_notes`, `verbatim_quote`, `generated_at` |
| `guides` | `topic_id`, `title`, `domain`, `tags` (`VARCHAR[]`), `version`, `summary`, `applicability`, `source_selector` (`JSON`), `available_layers` (`VARCHAR[]`), `section_count`, `source_attachment_keys` (`VARCHAR[]`), `source_citation_keys` (`VARCHAR[]`), `source_books` (`JSON`), `corpus_gaps` (`JSON`), `cited_doc_uids` (`VARCHAR[]`), `cited_erratum_uids` (`VARCHAR[]`), `cited_concept_ids` (`VARCHAR[]`), `stale_errata_count`, `missing_source_books_count`, `closed_corpus_gaps_count`, `candidate_citation_keys` (`VARCHAR[]`), `new_candidate_books_count`, `generated_at` |
| `guide_sections` | `section_uid`, `topic_id`, `section_id`, `section_index`, `title`, `layer` (`consensus`/`guide`), `kind`, `epistemic_mode`, `cited_doc_uids` (`VARCHAR[]`), `cited_erratum_uids` (`VARCHAR[]`), `cited_concept_ids` (`VARCHAR[]`), `body_md`, `stale_errata_count` |
| `toc_entries` | `entry_id`, `attachment_key`, `citation_key`, `work_title`, `level`, `title`, `source` (`pdf_outline` / `docling_headings` / `vision_contents` / `vision_sections` / `docling_sections`), `page_start`, `page_end`, `page_label` |
| `sections` | `section_id`, `attachment_key`, `citation_key`, `work_title`, `heading`, `page_start`, `page_end`, `page_label`, `body` |
| `coverage_gaps` | `gap_uid`, `attachment_key`, `citation_key`, `work_title`, `gap_index`, `kind`, `label`, `pdf_page_ranges`, `reason`, `extractable_later` |
| `errata` | `erratum_uid`, `block_uid`, `attachment_key`, `item_key`, `citation_key`, `work_title`, `kind`, `severity`, `printed_excerpt`, `correction_md`, `basis`, `verified_at` |
| `items` | `item_key`, `citation_key`, `item_type`, `title`, `creators`, `year`, `abstract`, `tags`, `collections` |
| `notes` | `note_key`, `parent_key`, `citation_key`, `parent_title`, `body` |
| `attachments` | `attachment_key`, `parent_key`, `title`, `content_type`, `indexed_pages`, `total_pages` |

## Bundle Nuances

- **Printed folios vs. PDF pages (`pp.` vs. `pdf p.`):** CLI output prints `pp.<folio>` when `printed_pages` is populated and `pdf p.<n>` when only 1-based PDF pages exist. Filter `pp.` with `--page`, `pdf p.` with `--pdf-page`, and preserve the distinction in citations.
- **Unified L1.5 `toc_entries`:** Every materialized book now has hierarchical ToC rows in `toc_entries.parquet` (prioritizing `pdf_outline` / `docling_headings` > `vision_contents` > `vision_sections` > `docling_sections`). Note `vision_contents` entries carry printed `page_label` with `page_start`/`page_end = NULL`.
- **Docling-only & `--toc-only` retrieval:** Query Docling-only books via `search "<q>" --book <citekey> --source-kind section`, `show "<att>:sec:<idx>"`, or `grep "<re>" --book <citekey> --table sections`. `--toc-only` books live in `toc_entries.parquet` plus Zotero `items`/`notes`/`attachments`.
- **Absence vs. extraction scope vs. unmaterialized items:** Missing hits often reflect omitted scopes or undecoded Docling formulas in `coverage_gaps.parquet`, `--toc-only` books, or cataloged Zotero `items` without full text. Distinguish these from genuine absence.
- **Cross-source convention drift:** Check `agent-references conventions show <concept_id>` and each cited book's `## Notation Guidance` (or `pack` output) before combining expressions across sources.

## Epistemic Modes & Citation Discipline

Honor the caller's requested mode (default: **`corpus-anchored`**). For corpus-backed claims, cite `citation_key`, `label` (when present), folio (`pp.` or `pdf p.`, when present), and exact `doc_uid`. Standard gap markers: `[CORPUS GAP: <citation_key>, <scope/pages>, <reason>]` and `[NOT FOUND IN EXTRACTED CORPUS]` (confirm negative claims via `agent-references search` **and** `agent-references grep "<pattern>" --count-only`, or DuckDB `regexp_matches` across all 6 bundle text tables).

| Mode | Corpus-backed claims & data | Bridging prose, intuition & derivations | Gaps & absent topics |
| :--- | :--- | :--- | :--- |
| **`strict-corpus`** | Full records retrieved this session only. | Thin structural transitions and `[Derived Translation]` convention mappings only—no intuition prose, external claims, or assembled proofs. | Never backfill from memory or web. Emit standard gap marker and stop. |
| **`corpus-anchored`** _(default)_ | Full records retrieved this session only. | Motivation, intuition, assembled derivations, and cross-source bridges **over retrieved concepts only**, tagged `[Synthesis / Intuition]` / `[Derived Translation]`. | Emit standard gap marker and stop—never explain absent topics from pretraining under `[Synthesis / Intuition]`. |
| **`open-augmented`** | Corpus results cited with provenance. | Full synthesis plus external knowledge/web allowed when tagged `[General Knowledge]` / `[External Source]`. | May supplement gaps/absent topics only under explicit `[General Knowledge]` / `[External Source]` tags. |

Apply these citation invariants across all modes:

- **Exact individual `doc_uid`s only:** List every cited `doc_uid` verbatim and individually—never compress consecutive IDs into range shorthands or infer adjacent indices; cite `unit_id` when referring to a unit as a whole.
- **Inspect full primary bodies before citing source statements:** Never reconstruct primary-source claims, conditions, constants, or formulas from truncated search snippets, `--summary` headers, `conventions` summaries, topic-guide synthesis cards alone, or partial SQL previews. Fetch full verbatim records first via `agent-references show`, `agent-references pack`, `agent-references search --full`, or an untruncated DuckDB query.
- **Tag derived conversions explicitly:** Mark any cross-source convention mapping, unit/scale conversion, or derived expression not stated verbatim in a retrieved record with `[Derived Translation]`.
- **Apply verified errata with dual provenance:** When a retrieved block has an `errata` entry, preserve the printed text (`body` / `body_md`) verbatim for what the source prints, apply `correction_md` in downstream derivations or implementations, and cite both `<doc_uid>` and `<erratum_uid>`.
- **Never patch unlisted errors silently:** If a block without an `errata` entry appears to contain a printed or extraction error, do not silently overwrite it from pretraining memory. Document the discrepancy explicitly and either preserve verbatim, exclude the broken result, or derive a correction strictly from other retrieved corpus records under `[Derived Translation]` (or `[General Knowledge]` only in `open-augmented` mode).
