# agent-references-skill Specification

## Purpose

Defines the runtime bundle, progressive CLI-first and opt-in MCP workflow, calibrated source-fidelity fail-fast rules, zero-token lineage verification, strict draft-only agent posture, human-only harvest/supersede gates, and Promptfoo evaluation contract for the `agent-references` companion skill aligned with shipped `v0.5` (Changes 1–5.5) `agent-references` specifications.

## Requirements

### Requirement: Clean harness-neutral runtime bundle strictly scoped to shipped v0.5 behavior

The catalog SHALL ship `skills/agent-references/` containing `SKILL.md` and `references/cli-and-mcp.md` with zero evaluation artifacts, test fixtures, or unshipped Change 6/7 commands (`intake commit`, `artifact commit`, Notion mirror sync, or Notion TOC scaffolding). `SKILL.md` SHALL carry a front-loaded `description` with crisp negative boundaries excluding general web search and repository source-code search.

#### Scenario: Runtime bundle validates and scans cleanly without overlap

- **WHEN** the maintainer runs `task skill:check NAME=agent-references` and `task scan`
- **THEN** `skills-ref validate`, relative Markdown link checks, `evals/agent-references/evals.json` validation, and `skill-scanner --check-overlap` all pass with zero `high`-severity findings and zero trigger-overlap warnings

### Requirement: Progressive CLI-first retrieval and delivery-mode selection

`skills/agent-references/SKILL.md` SHALL prescribe progressive CLI-first retrieval (`overview` -> `search --layer ...` -> `get` / `chunks` / `chunk` / `locate` -> L4 `SF_DATALESS`-gated `excerpt`), explain pull-only `.references/` packs (`pack build`, `verified` and `public` only by default), and restrict the 6-tool stdio MCP server (`agent-references mcp`) strictly to per-project opt-in excluding `harvest` and `supersede`.

#### Scenario: Choosing between CLI, project packs, and opt-in MCP

- **WHEN** an agent follows `agent-references` to decide how to connect a repository to the local Zotero library
- **THEN** it defaults to CLI-first offline JSON commands, uses pull-only `.references/` packs for deterministic verified-only public snapshots, and refuses global MCP enablement in favor of per-project opt-in only while recognizing `harvest` and `supersede` are excluded from MCP

### Requirement: Calibrated source-fidelity and non-OCR fail-fast rules

`skills/agent-references/SKILL.md` SHALL encode the §4.3 fail-fast rules: separating advisory `scope_warnings[]` from blocking `passage_warnings[]`, allowing prose synthesis on clean text while failing fast on degraded math/tables/code, capping L4 `--render-page` at `<= 3` pages/call on local non-`ocr_required` PDFs (banning OCR and chained renders), reporting degraded coverage/L3 status, guarding `no_embedded_toc`, and keeping artifacts coarse-grained.

#### Scenario: Handling advisory scope warnings versus blocking passage warnings and OCR render chains

- **WHEN** an agent encounters a clean cached passage carrying `scope_warnings[]` (`truncated_at_100p`, `dataless_attachment`, `corpus_l3_degraded`), a `passage_warnings[]` (`ocr_required`, `low_text_fidelity`, `broken_cmap`, `complex_table_layout`) equation passage, a degraded `corpus_l3_status` (`disabled`, `missing`, `server_mismatch`), or a request to chain `--render-page` across an `ocr_required` chapter
- **THEN** it synthesizes prose from the clean cached passage, fails fast on the degraded equation, refuses to claim absence from the library while L3 is degraded, refuses to chain `--render-page` across `ocr_required` chapters or call `process_pdf_with_ocr`, refuses batch body-text TOC inference on `no_embedded_toc` works, and keeps durable artifacts coarse-grained

### Requirement: Zero-token lineage verification and explicit abstentions

`skills/agent-references/SKILL.md` and `references/cli-and-mcp.md` SHALL document offline `verify-lineage <paths...>` (zero `library/` opens, zero tokens): checking inline citations and artifact refs outside code spans, failing on `superseded`/`rejected` artifacts and out-of-bounds spans, blocking `privacy: private` and Tier 1 vetoes under `--visibility public`, verifying optional `--evidence .run/evidence.jsonl`, and passing `[GAP]`/`[UNGROUNDED]` abstentions.

#### Scenario: Verifying inline lineage with abstentions, supersession, privacy, and fetch receipts

- **WHEN** an agent applies `agent-references` to verify `docs/report.md` via `verify-lineage` with `--evidence .run/evidence.jsonl`
- **THEN** it treats `[GAP]`/`[UNGROUNDED]` abstentions as valid passes, remediates `superseded` artifacts using `superseded_by`, refuses to bypass public-repo `privacy: private` rejections with `--visibility private`, and relies on zero-`open()` metadata checks without storing consumer paths in XDG storage

### Requirement: Strict draft-only agent posture, privacy, and human-only gates

`skills/agent-references/SKILL.md` SHALL require `agent:<harness>` actor identity, restrict agent writes to `status: draft` (supporting `privacy: public|private` and `--derived-from`), enforce `--expected-etag` reconciliation on exit `5` without silent `--force`, allow read-only `harvest scan`, and forbid autonomous agent execution of human-only transitions (`verify`, `supersede`, `reject`, `archive`, `harvest promote`, `pin`, `unpin`, `enrich`).

#### Scenario: Updating durable knowledge and harvesting milestone candidates under human gates

- **WHEN** an agent needs to revise a `verified` artifact, supersede an outdated artifact, encounter an exit `5` `--expected-etag` mismatch, or promote `.references/staging/` candidates
- **THEN** it creates a linked `draft` via `--derived-from`, reconciles `etag` conflicts without `--force`, limits itself to read-only `harvest scan`, confirms `harvest` and `supersede` are excluded from the 6-tool MCP server, and surfaces exact human CLI commands (`artifact supersede`, `harvest promote`, `artifact verify`, `pin`, `enrich`)

### Requirement: Behavioral A/B, trigger routing, and catalog publication

`evals/agent-references/` SHALL ship matching `evals.json` and 2-arm `promptfooconfig.yaml` covering `v0.5` retrieval, fidelity, `verify-lineage`, and human-only `harvest`/`supersede` gates, `evals/triggers.promptfoo.yaml` SHALL cover positive `agent-references` prompts and negative web/code-search prompts, and `apm.yml` / `marketplace.json` / `skills/README.md` SHALL publish `agent-references`.

#### Scenario: Offline catalog, eval, and trigger validation

- **WHEN** the maintainer runs `task catalog:build`, `task eval:validate`, and `task check`
- **THEN** `marketplace.json` includes `agent-references`, `evals/agent-references/promptfooconfig.yaml` and `evals/triggers.promptfoo.yaml` validate cleanly offline, and `task check` exits `0`
