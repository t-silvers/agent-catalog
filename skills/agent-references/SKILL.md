---
name: agent-references
description: Use when querying the local Zotero library via agent-references CLI or 6-tool stdio MCP, inspecting cached full-text chunks or L4 PDF excerpts, verifying inline citation/artifact lineage (verify-lineage), drafting durable knowledge artifacts or intake proposals, building pull-only .references/ project packs, or harvesting staged milestone notes. Do not use for general web search or repository source-code search.
metadata:
  author: t-silvers
  version: "0.3.0"
---

# `agent-references` Workflow & Safety Rules (`v0.5`)

Query the local Zotero library offline, verify inline citation lineage, inspect bounded passages, build deterministic `.references/` packs, draft durable knowledge artifacts, and stage milestone harvests strictly within `v0.5` (Changes 1–5.5) invariants. For exact CLI flags, default caps, exit codes, and the 6-tool MCP schemas, read [references/cli-and-mcp.md](references/cli-and-mcp.md).

## 1. Choose the Right Delivery Mode

1. **CLI-first (default):** Run `agent-references <command> --json` whenever shell access is available. Read commands (including `verify-lineage`) run offline (`< 100 ms` cold start, zero loopback Zotero HTTP on `search`/`get`/`chunks`/`locate`/`verify-lineage`, zero persistent tool-schema token tax).
2. **Pull-only `.references/` project packs:** Use `agent-references pack build --manifest .references/manifest.toml --json` when a consumer repo needs a deterministic, self-contained snapshot (`INDEX.md`, `catalog.jsonl`, `references.bib`, `notes/`, `artifacts/`, `tocs/`, `.pack-state.json`). Packs export `verified` and `privacy: public` artifacts only by default (`include_drafts = true` / `include_private = true` opt-in; `superseded` and `intake` never exported), never open `library/`, never store consumer paths, and record unmaterialized facets in `pack_gaps[]` with remediation commands (pass `--pin-missing` only when explicitly requested; Tier 1 hard vetoes are skipped cleanly).
3. **Per-project opt-in 6-tool stdio MCP (`agent-references mcp`):** Enable `agent-references mcp --client-name <harness>` **strictly per project** when an interactive agent needs structured tool calls without shell execution (`overview`, `search`, `inspect`, `excerpt`, `draft_artifact`, `propose_intake`). **Never enable globally** across unrelated projects so unrelated sessions pay zero MCP schema token tax. `harvest`, `supersede`, `verify`, `reject`, `archive`, `pin`, `unpin`, and `enrich` remain **excluded** from the 6-tool MCP server.

## 2. Progressive Retrieval Workflow (L0 -> L1–L3 -> L4)

Always narrow before reading large text; never bypass the CLI/MCP to open files under `~/Documents/References/library/` directly or query `$XDG_CACHE_HOME/agent-references/lake/` DuckDB files.

1. **L0 Orient:** Run `agent-references overview --json` (or MCP `overview`) to check provenance (`zotero_online`, `zotero_server_mismatch`, `corpus_l3_status`), passive coverage counts, active pins, and actionable `gaps`.
2. **L1–L3 Search:** Run `agent-references search "<query>" --layer <catalog|notes|artifacts|toc|deep|fulltext|all> --json` (or MCP `search`).
   - Safe sanitization is enabled by default for code/math/hyphens (`clap::Parser`, `Blackwell-MacQueen`); use `--raw-query` only when native FTS5/Tantivy boolean syntax is explicitly needed.
   - `notes` hides `automated_system_note` by default (`--include-system-notes` opts in).
   - `artifacts` excludes `archived`/`rejected`/`superseded` by default and badges `draft` results as unverified (`--verified-only` restricts strictly to verified).
   - `fulltext` deduplicates `deep` over `radar` (`max_chunks_per_work = 2`, `max_snippet_chars = 320`, `--limit 10` or `4`/layer on `all`) and emits both `scope_warnings[]` and dynamic `passage_warnings[]`.
3. **L1/L2 Inspect & L3 Bounded Passages:**
   - `agent-references get <citekey|itemKey> --with-notes --with-artifacts --with-fulltext-snippet --json` (or MCP `inspect` `mode="item"`): bounded `<= 500`-char previews and chunk 0 from `tantivy` with zero `library/` opens.
   - `agent-references chunks <ref> --pages A-B --json` (or MCP `inspect` `mode="chunks"`): contiguous cached passages capped at `--max-chunks 8 --max-chars 12000` with `--cursor` pagination; use `chunk <chunk_id> --window N --json` for surrounding neighbors.
   - `agent-references locate <id-prefix|query> --json` (or MCP `inspect` `mode="locate"`): resolves artifact path, `etag`, and dynamic `stale_state`/`link_status` (falls back directly to disk when cache is empty).
4. **L4 Pinpoint Local Read (only when L3 is insufficient):** Run `agent-references excerpt <ref> --pages A-B --json` (or MCP `excerpt`). It checks `os.lstat` `SF_DATALESS == 0`, rejects `.icloud` placeholders and paths outside `library/`, runs PDF extraction in a bounded `45 s SIGKILL` subprocess, and refuses to hydrate cloud-only files (`dataless_attachment`, exit `3`).

## 3. Calibrated Source-Fidelity & Non-OCR Fail-Fast Rules

Zero bulk OCR and zero heroic reconstruction from degraded text (`process_pdf_with_ocr` is hard-banned).

### Warning Arrays — Never Conflate

| Array | Scope | Codes | Required Agent Behavior |
| --- | --- | --- | --- |
| `scope_warnings[]` | Doc-level (precomputed) | `truncated_at_100p`, `dataless_attachment`, `corpus_l3_degraded` | **Advisory only.** Do NOT refuse authoring when the target passage is cleanly present inside cached pages. |
| `passage_warnings[]` | Chunk-level (dynamic at read time) | `ocr_required`, `low_text_fidelity`, `broken_cmap`, `complex_table_layout` | **Blocking for authoring** from that passage—especially formal math, tables, and verbatim code. |

### Task-Sensitive Authoring & Visual Verification

- **Prose synthesis:** Proceed normally on clean text (`scope_warnings[]` do not block; minor isolated glyphs `<= 1,000` `fffd_ppm` do not block).
- **Exact formal equations, matrices, multi-column tables, and verbatim code excerpts:** **FAIL FAST** whenever `passage_warnings[]` is non-empty OR structural scrambling is visible (delimiter-free linearized tables, page-header/footnote splices inside code, garbled display equations). Report the exact degradation instead of guessing.
- **Pinpoint L4 `--render-page` verification:** On verified-local (`SF_DATALESS == 0`), non-`ocr_required` PDFs **only**, a multimodal agent may verify a single equation or table via `agent-references excerpt <ref> --pages <n> --render-page --json` (or MCP `excerpt(..., render_page=true)`), capped at **`<= 3` pages per call** (cached in `100 MB` / `200`-file LRU `renders/`). **Hard ban:** NEVER chain `--render-page` calls across `ocr_required` chapters or scanned PDFs (exits `2`).

### Non-OCR Fail-Fast Triggers

- **Unindexed / empty full text:** If `fulltext_coverage` is `not_found`, `unindexed`, or `empty`, report missing full-text coverage rather than speculating about contents.
- **Degraded `corpus_l3_status`:** If `corpus_l3_status` is `disabled`, `missing`, or `server_mismatch`, **NEVER claim *"not in library"***—report the degraded L3 state and scope conclusions strictly to L1/L2 (`catalog`/`notes`/`artifacts`).
- **`no_embedded_toc` guard:** Never batch-infer multi-chapter TOCs by scanning arbitrary body text. Single-book printed Contents extraction is allowed only when explicitly requested and printed Contents pages pass clean whitespace/page-number alignment checks.
- **Coarse-grained artifact discipline:** Keep durable artifacts coarse-grained (`concept_card`, `reading_digest`, `errata`, `excerpt`, curated `toc`, domain packs such as `phrasebook`); do not flood `$XDG_DATA_HOME/artifacts/` with per-flashcard micro-artifacts.

## 4. Zero-Token Lineage Verification (`verify-lineage`)

Run `agent-references verify-lineage <paths...> --json` (zero LLM tokens, `< 100 ms`, zero `library/` opens) before finalizing library-grounded docs, notes, or PRs:

- Parses inline `[@citekey#p.XX[-YY]]`, `[@artifact:<id>]`, `[[artifact:<id>]]`, and abstentions outside fenced/inline code spans (supports `--pack-dir` offline fallback and `--strict-verified`).
- Fails (exit `2` under default `--exit-taxonomy native`) on unresolved references, `superseded` artifacts (surfacing `superseded_by` replacement ID), `rejected` artifacts, out-of-bounds page spans, and mismatched spans/TOCs. Pass `--exit-taxonomy verify` (used by `agent-kit` `research` preset `task lineage`) to map retryable domain lineage failures to exit `1` while keeping privacy/policy/env breaches at hard-stop exit `2`.
- **Public privacy gate:** Default `--visibility public` blocks `privacy: private` artifacts and Tier 1 hard privacy vetoes from `promotions.toml` (pass `--visibility private` only in explicitly private repos).
- **Fetch-receipt logging & check:** Pass `--evidence-log .run/evidence.jsonl` (or export `AGENT_REFERENCES_EVIDENCE_LOG=.run/evidence.jsonl`) on read commands (`get`, `chunks`, `chunk`, `locate`, `artifact show`, `excerpt`) or `agent-references mcp` to append locked JSONL receipts strictly outside `library/` and XDG storage (`get` logs `scope: "metadata"`, covering work-level `[@citekey]` only, not page spans), then pass `--evidence .run/evidence.jsonl` (or `--require-evidence`) to `verify-lineage`.
- **Explicit abstentions pass cleanly:** `[GAP]` / `[GAP: reason]` and `[UNGROUNDED]` / `[UNGROUNDED: reason]` are recorded in `abstentions[]` and pass with exit `0`—prefer explicit abstention over fabricating unsupported citations.

## 5. Strict Draft-Only Agent Posture, Privacy & Human Gates

1. **Always set agent actor identity:** Pass `--actor agent:<harness>` or export `AGENT_REFERENCES_ACTOR=agent:<harness>` on every agent CLI command (`agent-references mcp` binds `agent:<client>` automatically).
2. **Draft-only durable writes & privacy:** Create or update `status: draft` artifacts only (`artifact new [--privacy public|private]`, `artifact update`, `artifact edit-meta`, or MCP `draft_artifact` / `propose_intake`). Never mutate `verified` artifacts in place (exits `2` under `agent:*`); create a linked `draft` via `--derived-from <id-prefix>` (or MCP `derived_from`) instead.
3. **Optimistic concurrency (`--expected-etag`):** Read the current `etag` (`file_sha256`) via `locate` / `artifact show` / `inspect` before editing, and always pass `--expected-etag <sha>` (or MCP `expected_etag`). On exit code `5` conflict, re-read the updated on-disk artifact and reconcile—never bypass with `--force` silently.
4. **Milestone harvest & human-only transitions (zero autonomous agent execution):**
   - Agents may draft staging candidates inside a project's `.references/staging/` and run read-only `agent-references harvest scan --from .references/staging --json` (and `verify-lineage`), but **NEVER** execute `harvest promote` autonomously.
   - Never run `artifact verify`, `artifact supersede`, `artifact reject`, `artifact archive`, `harvest promote`, `pin`, `unpin`, or `enrich` autonomously without explicit human direction (none exist on the 6-tool MCP surface; `verify`/`supersede`/`reject`/`archive`/`harvest promote` exit `2` under `agent:*`). Surface exact human CLI commands (`artifact supersede <old> --by <new> --expected-etag <sha>`, `harvest promote --from .references/staging --yes`, `artifact verify`, `pin`, `enrich`) for the human operator instead.
5. **Custody & config safety:** Never write to `~/Documents/References`, `~/Zotero`, `/Volumes/LaCie/References`, or `$XDG_CONFIG_HOME/agent-references/promotions.toml`, and never persist consumer or staging paths into XDG storage (`.lock` files live exclusively in `$XDG_CACHE_HOME`).

## 6. Silent Capture Protocol

> **Eval & Missing-Catalog Suppression (read first):** If `AGENT_CUSTODY_MODE=off`, `HARBOR_TRIAL_ID`, or `AGENT_LAB_EVAL=1` is set, inside CI/benchmark sandboxes, or if `$XDG_CACHE_HOME/agent-references/catalog.sqlite` is absent, skip silent capture completely with **ZERO** tool calls and **ZERO** retries.

1. **Two-tier signal bar (prevent inbox bankruptcy):**
   - **Skip:** API docs, StackOverflow threads, transient syntax/config lookups, release notes, and works already present in `catalog.sqlite`.
   - **Stage ONLY:** Durable, citable works (DOI, arXiv, ISBN, foundational specification, or technical monograph) that **materially altered a design, algorithm, or proof** during the session. Every silent capture MUST include a concise 1–2 sentence `fields.why_it_mattered` justification.
2. **Mandatory dedup-first check:** Run `agent-references search "<title-or-identifier>" --layer all --json` (or MCP `search`) before staging. If the work is already indexed in `catalog` or staged in `artifacts`, do not stage a duplicate `intake`—link directly to the existing `citekey` or `artifact_id`.
3. **Hard session cap & parent-only writes:**
   - Stage at most **`<= 2`** silent captures (`intake` proposals or synthesis drafts) per parent session.
   - Subagents and parallel workers MUST **NEVER** run `propose_intake`, `draft_artifact`, or `artifact new`; return bibliographic candidates to the parent agent to deduplicate and stage once.
4. **Draft-only staging mechanics (zero Zotero writes):**
   - **Missing citable work:** Stage via MCP `propose_intake` (or CLI `agent-references artifact new --kind intake --actor agent:<harness> --tag silent-capture --field why_it_mattered="..." --field capture_mode=silent --payload-file <json> --json`) with `tags: ["silent-capture"]` and `fields.why_it_mattered` (plus `fields.dedup_key` when DOI/arXiv/ISBN/URL is known).
   - **Synthesized insight/usage note:** Stage via MCP `draft_artifact(action="create", ...)` (or CLI `agent-references artifact new --kind concept_card|reading_digest --actor agent:<harness> --tag silent-capture`) linking to an existing work via `--source <citekey>` or a newly staged intake via `--derived-from <intake-id>`.
   - Unreviewed `silent-capture` drafts stay strictly in `$XDG_DATA_HOME/agent-references/artifacts/` (excluded from `.references/` packs and `--verified-only` searches) until human review via `agent-references artifact list --kind intake --status draft`.
