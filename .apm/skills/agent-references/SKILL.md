---
name: agent-references
description: Use when querying, citing, comparing, or synthesizing from local reference books, textbooks, Zotero bibliography/notes, or the materialized `agent-references` public bundle (`agent-references search`/`show`/`grep`/`gaps`/`errata list`, `public_*.parquet`). Do not use for online literature searches or for developing, running, curating errata in, or debugging the `agent-references` ETL pipeline itself.
compatibility: Requires `agent-references` CLI on PATH and/or `duckdb` with a materialized bundle at `$AGENT_REFERENCES_PUBLIC_DIR`, `$AGENT_REFERENCES_CACHE_DIR/public/`, or `${XDG_CACHE_HOME:-~/.cache}/agent-references/public/`.
metadata:
  author: t-silvers
  version: "0.1.0"
---

# Querying the `agent-references` Public Bundle

Query, cross-reference, and synthesize from the materialized public reference bundle with strict provenance, coverage-gap awareness, and explicit epistemic boundaries.

**Bundle root:** `PUBLIC_DIR="${AGENT_REFERENCES_PUBLIC_DIR:-${AGENT_REFERENCES_CACHE_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/agent-references}/public}"` (CLI overrides: `--public-dir <public_dir>` pointing directly at `public/`, or `--cache-dir <cache_root>` pointing to its parent).

## Custody & Progressive Disclosure (L0 → L1 → L2)

1. **Read strictly from `$PUBLIC_DIR`:** Never open `references.duckdb`, write inside `public/`, or inspect upstream Zotero/PDF storage.
2. **Start at L0 (`$PUBLIC_DIR/index.md`), then discover beyond titles:** Inventory materialized books (`citation_key`, extraction coverage, block/section counts), Parquet row counts, and links to L1 book cards. Because relevant material often lives in works whose titles do not match the query domain, pair L0 with an unscoped `agent-references search` or `agent-references grep "<pattern>" --count-only` sweep before narrowing to a book subset.
3. **Read L1 book cards (`$PUBLIC_DIR/books/<slug>.md`, following links from `index.md`) before deep retrieval:** Slugs suffix `--<attachment_key>` on collisions. On vision-extracted cards, check `## Notation Guidance`, `## Deliverables` (`deliverable_key`s and exact `unit_id`s), and any page-offset note; on Docling cards, check `Docling sections` (and how many contain undecoded formulas); on all cards, check `## Coverage Gaps` and `## Verified Errata` when present.
4. **Route L2 retrieval across two lanes:** Use the `agent-references` CLI (`search`, `show`, `grep`, `gaps`, `errata list`) for lexical/regex discovery, surrounding context, gap/errata audits, and verbatim fetches; reserve DuckDB SQL over `$PUBLIC_DIR/tables/public_*.parquet` for aggregations, joins, and structural audits.

## Two-Lane Retrieval Playbook

### Lane 1: CLI (`agent-references search`, `show`, `grep`, `gaps`, & `errata list`)

```bash
# Dual-channel BM25 search: stemmed English prose + verbatim LaTeX/Unicode symbols
agent-references search "<query>" --limit 10
agent-references search '\alpha' --source-kind block --limit 10
agent-references search "<query>" --book <citekey_a> --book <citekey_b> --deliverable <key> --limit 15
agent-references search "<query>" --full --limit 5

# Single-call RE2 regex sweep across all 6 public text tables (double-escape backslashes for RE2)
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
agent-references show --book <citekey> --deliverable <deliverable_key> --limit 50
agent-references show --book <citekey> --page <printed_folio>
agent-references show --book <citekey> --pdf-page <pdf_page_number>
```

| Command | Filters (`*` = repeatable) | `--limit` (def/max) | Errata surfacing |
| :--- | :--- | :---: | :--- |
| `search <q>` | `--book*`, `--source-kind` (`block`/`section`/`item`/`note`), `--kind` (exact case), `--deliverable`, `--full` | 10 / 100 | `--full` & `--json` only (default text snippets omit) |
| `show <uid...>` | `--summary`, `--neighbors <0..20>` (`<uid...>` & `--neighbors` cannot mix with `--book` flags) | — | Text, `--summary` (`[N erratum/errata]`), & `--json` |
| `show --book*` | `--page` (1 folio), `--pdf-page` (1 int), `--kind` (case-insensitive), `--deliverable`, `--unit`, `--summary` | 50 / 500 | Text, `--summary` (`[N erratum/errata]`), & `--json` |
| `grep <re>` | `--book*`, `--table*` (`blocks`/`sections`/`toc_entries`/`notes`/`items`/`coverage_gaps`), `--case-sensitive`, `--count-only` | 20 / 200 | None (neither text nor `--json`) |
| `gaps` | `--book*`, `--kind` (scalar, case-insensitive), `--extractable-only` | 100 / 500 | N/A |
| `errata list` | `--book*`, `--severity*` (`breaking`/`minor`), `--kind*` (`source_typo`/`sign_or_index_error`/`table_value_error`/`convention_ambiguity`), `--block*` | 100 / 500 | Lists errata directly |

- **`doc_uid` forms & non-`show`-able hits:** The 4 `show`-able UIDs are vision blocks `<attachment_key>:<block_id>` (`public_blocks.block_uid`), Docling sections `<attachment_key>:sec:<idx>`, Zotero items `item:<item_key>`, and Zotero notes `note:<note_key>`. `grep` hits from `toc_entries` (`<att>:toc:<idx>`) and `coverage_gaps` (`<gap_uid>`) are **not** accepted by `show <doc_uid>`—inspect them via `agent-references grep "." --table toc_entries` (or `public_toc_entries.parquet`) and `agent-references gaps`.
- **`search` query semantics:** Queries containing `\macro` or Unicode math/Greek/arrow symbols require verbatim `AND` matches on `latex_symbols` (no stemming fallback). Queries with structured reference numbers (e.g., `Algorithm 10.5`, `Theorem B.2.3`, `Eq. (11.71)`) require matching tokens on `label`/`latex_symbols` and boost exact defining labels. Prose queries use `OR` across `label`, `title`, `latex_symbols`, `section`, and `body` (`"..."` for phrases, `+term` to require). Punctuation and ASCII operators (`=`, `+`, `^`) are not indexed—use `grep` for exact formulas/substrings.
- **`search --kind` exact casing:** `search --kind` is **case-sensitive exact match**—use lowercase for vision blocks (`definition`, `theorem`, `lemma`, `proposition`, `corollary`, `algorithm`, `notation`, `table`, `remark`, `example`, `exercise`, `section`) and exact Zotero camelCase `item_type` (e.g., `journalArticle`) for `--source-kind item`.
- **`grep` RE2 & starvation caveats:** Escape literal backslashes for RE2 (e.g., `'\\alpha'`, not `'\alpha'`), pass `--` before patterns starting with `-`, and note `--limit` is shared across tables in fixed order (`blocks` → `sections` → `toc_entries` → `notes` → `items` → `coverage_gaps`)—run `--count-only` first or pass `--table` so `blocks` does not starve later tables.
- **`show` ordering, `--neighbors`, & batching:** `show --book` slices `public_blocks.parquet` only, ordered by `(coalesce(citation_key, attachment_key), attachment_key, unit_min_page, unit_id, deliverable_key, block_index)` before `LIMIT` (no `--offset`—prefer one `--book` per call, or DuckDB for >500 rows). `--neighbors N` returns up to `N` preceding/following blocks in reading order (within `(attachment_key, unit_id, deliverable_key)` for digests; bridging consecutive `full_text` units of the same book), deduplicated with `[neighbor]` / `"is_neighbor": true` (passing non-block UIDs through unchanged). Keep `show <doc_uid...>` to ~8–10 IDs per call; re-fetch in smaller batches if terminal output truncates.
- **`--json` shapes & silent omissions:** `search --json` and `show --json` emit record lists (`doc_uid`, `source_kind`, `citation_key`, `kind`, `label`, `title`, `printed_pages`, `pdf_pages`, `unit_id`, `deliverable_key`, `section`, `errata`, plus `score`/`snippet` on `search` and `is_neighbor` on `show --neighbors N` with `N > 0`; `body` appears only on `show --json` without `--summary` and `search --full --json`). By contrast, `grep --json` returns `{pattern, case_sensitive, counts, total_matches, matches}`, `gaps --json` uses `gap_uid`, and `errata list --json` keeps `block_uid`/`erratum_uid`. `--json` suppresses stderr warnings, empty-slice hints, and `--limit` truncation notices—check when returned count equals `--limit`.
- **`--book` casing & exit codes:** Copy exact `citation_key` casing from `index.md` (`--book` is case-sensitive on `search`/`show`/`grep`/`gaps`). Exit codes: `0` (including 0 matches), `2` (invalid flags/regex/enum/custody), `3` (missing/unmaterialized bundle).

### Lane 2: DuckDB SQL over `$PUBLIC_DIR/tables/public_*.parquet`

Always pass `-light-mode` (or `-dark-mode`) with `-csv`, `-markdown`, or `-json` to disable PTY color-probe timeouts and wide box truncation. Use `regexp_matches(col, pattern)` for substring regex (`~` is full-string), `list_contains(col, val)` for `LIST` columns (`pdf_pages`, `printed_pages`), and `len(col)` for list length (DuckDB rejects `list_length(col)`).

> **Errata note for SQL reads:** Reading `body_md` from `public_blocks.parquet` does **not** print errata callouts. Inspect `errata_count` and join `public_errata.parquet` whenever `errata_count > 0` (or fetch via `agent-references show`).

```bash
PUBLIC_DIR="${AGENT_REFERENCES_PUBLIC_DIR:-${AGENT_REFERENCES_CACHE_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/agent-references}/public}"

duckdb -light-mode -markdown -c "
SELECT citation_key, kind, COUNT(*) AS n
FROM read_parquet('$PUBLIC_DIR/tables/public_blocks.parquet')
WHERE citation_key IN ('<citekey_a>', '<citekey_b>')
GROUP BY 1, 2 ORDER BY 1, 3 DESC;
"
```

Parquet marts under `$PUBLIC_DIR/tables/` (`search`/`show --json` normalize `block_uid`/`body_md` to `doc_uid`/`body`):

| Table | Key columns & notable types |
| :--- | :--- |
| `public_books` | `attachment_key`, `item_key`, `citation_key`, `title`, `has_docling`, `has_extraction`, `goal_tier`, `page_count`, `coverage_percent`, `blocks_total`, `page_offset_note`, `notation_guidance`, `deliverables` (`JSON`) |
| `public_blocks` | `block_uid`, `attachment_key`, `citation_key`, `work_title`, `unit_id`, `deliverable_key`, `block_index`, `kind`, `label`, `title`, `section`, `pdf_pages` (`INTEGER[]`), `printed_pages` (`VARCHAR[]`), `body_md`, `errata_count` |
| `public_sections` | `section_id`, `attachment_key`, `citation_key`, `work_title`, `heading`, `page_start`, `page_end`, `page_label`, `body` |
| `public_coverage_gaps` | `gap_uid`, `attachment_key`, `citation_key`, `work_title`, `gap_index`, `kind`, `label`, `pdf_page_ranges`, `reason`, `extractable_later` |
| `public_errata` | `erratum_uid`, `block_uid`, `attachment_key`, `item_key`, `citation_key`, `work_title`, `kind`, `severity`, `printed_excerpt`, `correction_md`, `basis`, `verified_at` |
| `public_toc_entries` | `entry_id`, `attachment_key`, `citation_key`, `work_title`, `level`, `title`, `source`, `page_start`, `page_end`, `page_label` |
| `public_items` | `item_key`, `citation_key`, `item_type`, `title`, `creators` (`VARCHAR`, `"; "`-delimited), `year`, `abstract`, `tags` (`VARCHAR`, `", "`-delimited), `collections` (`VARCHAR`, `"; "`-delimited) |
| `public_notes` | `note_key`, `parent_key`, `citation_key`, `parent_title`, `body` |
| `public_attachments` | `attachment_key`, `parent_key`, `title`, `content_type`, `indexed_pages`, `total_pages` |

## Bundle Nuances

- **Printed folios vs. PDF pages (`pp.` vs. `pdf p.`):** CLI output prints `pp.<folio>` when `printed_pages` is populated and `pdf p.<n>` when only 1-based PDF pages exist. Filter `pp.` with `--page`, `pdf p.` with `--pdf-page`, and preserve the distinction in citations.
- **Two ToC sources:** `public_toc_entries.parquet` holds `pdf_outline` bookmarks or fallback `docling_headings` (`source`) for Docling and `--toc-only` books; vision-extracted Contents live in `public_blocks.parquet` (`deliverable_key = 'contents'`). Check both before assuming a book has no ToC.
- **Docling-only & `--toc-only` retrieval:** In text mode, `show --book` prints a stderr hint for works without vision blocks. Query Docling-only books via `agent-references search "<q>" --book <citekey> --source-kind section`, `show "<att>:sec:<idx>"`, or `agent-references grep "<re>" --book <citekey> --table sections`. `--toc-only` books add rows to `public_toc_entries.parquet` only (beyond Zotero metadata in `public_items`/`public_attachments`/`public_notes`)—they have no `public_books` row, no `books/<slug>.md` card, and no `public_coverage_gaps`, so query them via `agent-references grep "<re>" --book <citekey> --table toc_entries`, `agent-references search "<q>" --source-kind item` (or `note`), or `public_toc_entries.parquet`.
- **Absence vs. extraction scope vs. unmaterialized items:** Missing hits often reflect omitted scopes, undecoded Docling formulas, or unmaterialized sibling PDFs documented in `## Coverage Gaps` / `public_coverage_gaps.parquet`—or undocumented cases: `--toc-only` outline-only books and cataloged Zotero items (`public_items`, `source_kind=item`) with no materialized full text. Distinguish these from genuine absence.
- **Cross-source convention drift:** Works routinely differ on notation, definitions, units, signs, indexing, and normalization. Check each cited book's `## Notation Guidance` (and `notation` deliverable, if present) before combining expressions across sources.

## Epistemic Modes & Citation Discipline

Honor the caller's requested mode (default: **`corpus-anchored`**). For corpus-backed claims, cite `citation_key`, `label` (when present), folio (`pp.` or `pdf p.`, when present), and exact `doc_uid`. Standard gap markers: `[CORPUS GAP: <citation_key>, <scope/pages>, <reason>]` and `[NOT FOUND IN EXTRACTED CORPUS]` (confirm negative claims via `agent-references search` **and** `agent-references grep "<pattern>" --count-only`, or DuckDB `regexp_matches` across all 6 public text tables).

| Mode | Corpus-backed claims & data | Bridging prose, intuition & derivations | Gaps & absent topics |
| :--- | :--- | :--- | :--- |
| **`strict-corpus`** | Full records retrieved this session only. | Thin structural transitions and `[Derived Translation]` convention mappings only—no intuition prose, external claims, or assembled proofs. | Never backfill from memory or web. Emit standard gap marker and stop. |
| **`corpus-anchored`** _(default)_ | Full records retrieved this session only. | Motivation, intuition, assembled derivations, and cross-source bridges **over retrieved concepts only**, tagged `[Synthesis / Intuition]` / `[Derived Translation]`. | Emit standard gap marker and stop—never explain absent topics from pretraining under `[Synthesis / Intuition]`. |
| **`open-augmented`** | Corpus results cited with provenance. | Full synthesis plus external knowledge/web allowed when tagged `[General Knowledge]` / `[External Source]`. | May supplement gaps/absent topics only under explicit `[General Knowledge]` / `[External Source]` tags. |

Apply these citation invariants across all modes:

- **Exact individual `doc_uid`s only:** List every cited `doc_uid` verbatim and individually—never compress consecutive IDs into range shorthands or infer adjacent indices; cite `unit_id` when referring to a unit as a whole.
- **Inspect full bodies before citing:** Never reconstruct claims, conditions, constants, or statements from truncated search snippets, `--summary` headers, or partial SQL previews. Fetch full verbatim bodies first via `agent-references show`, `agent-references search --full`, or an untruncated DuckDB query.
- **Tag derived conversions explicitly:** Mark any cross-source convention mapping, unit/scale conversion, or derived expression not stated verbatim in a retrieved record with `[Derived Translation]`.
- **Apply verified errata with dual provenance:** When a retrieved block has a `public_errata` entry, preserve the printed text (`body` / `body_md`) verbatim for what the source prints, apply `correction_md` in downstream derivations or implementations, and cite both `<doc_uid>` and `<erratum_uid>`.
- **Never patch unlisted errors silently:** If a block without a `public_errata` entry appears to contain a printed or extraction error, do not silently overwrite it from pretraining memory. Document the discrepancy explicitly and either preserve verbatim, exclude the broken result, or derive a correction strictly from other retrieved corpus records under `[Derived Translation]` (or `[General Knowledge]` only in `open-augmented` mode).
