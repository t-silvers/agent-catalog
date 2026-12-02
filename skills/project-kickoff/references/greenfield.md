# Greenfield Project Kickoff

Step-by-step bridge from a newly initialized repository and unstructured `notes/` to approved canonical context and the first Gear-matched slice.

## 1. Read Deterministic State & Inspect `notes/` (Read-Only)

1. Read the supplied `agent-kit kickoff` output, or run `agent-kit kickoff` from the repository root to inspect `mode: greenfield`, setup level / template tier, existing `INTENT.md` / `AGENTS.md` / `DECISIONS.md` status, and the bounded `notes/` inventory.
2. Read relevant text and Markdown files inside `notes/` to capture the user's ideas, constraints, and open questions.
3. **Preserve the human plane strictly:**
   - Never create, edit, rename, move, or delete any file inside `notes/`.
   - Skip binary files (PDFs, images, spreadsheets, archives) unless the user explicitly asks about a specific file, and never dump raw binary contents into chat or docs.

## 2. Run One Concise Batched Alignment Pass

Synthesize what is already settled in `notes/` and repository manifests, then ask **one batched set of questions** covering only load-bearing ambiguities:

1. **Goal & explicit non-goals:** What concrete outcome proves the first milestone, and what stays explicitly out of scope?
2. **Operating envelope & fail-loud bar:** Expected scale, single-user vs. shared posture, trust boundaries, reachable input bounds, and where code should fail loudly instead of adding defensive fallbacks.
3. **Load-bearing stack & tool choices:** Only unresolved runtime, language, storage, or verification choices surfaced by `notes/` (skip anything already clear).
4. **Starting gear:**
   - **Gear 1 spike:** Fast thin vertical slice to validate shape and core invariants with minimal ceremony.
   - **Gear 2/3 structured build:** Durable specs, explicit contracts, and multi-change delivery discipline from the start.

## 3. Human Gate & Canonical Context Distillation

Present a concise preview of the proposed documents and **wait for explicit human approval** before creating or modifying any file.

After approval, write only clean, concise artifacts:

1. **Tracked `INTENT.md` (`<80` lines):** Problem statement, explicit non-goals, **Current Gear**, **Operating Envelope / Non-Defensive Bar**, and milestone success criteria.
2. **Tracked `AGENTS.md` (`<60` lines):** Current verified truth only—repository layout, canonical local commands, and active invariants. Do not paste scratch thoughts, speculative modules, or future backlogs here.
3. **Untracked root `DECISIONS.md` (gitignored rationale ledger):** Record initial kickoff decisions in the exact 7-column Markdown table, using `—` in `Revisit if` when no trigger is set yet and citing `notes/<file>` or `chat` in `Origin`:

```markdown
| Date | Topic | Choice | Alternatives | Why | Revisit if | Origin |
| --- | --- | --- | --- | --- | --- | --- |
| YYYY-MM-DD | Starting gear | Gear 1 spike | Gear 2 OpenSpec upfront | Validate core pipeline shape before locking spec surface | Core data model stabilizes across 2+ consumers | notes/ideas.md |
| YYYY-MM-DD | Storage format | Local SQLite | Flat JSONL, Postgres | Single-file transactional queries with zero server ops | — | chat |
```

## 4. Gear-Matched Planning Handoff

Transition immediately into execution matched to the chosen gear:

- **Gear 1 spike:** Hand off to `architect` to define **1 thin vertical end-to-end slice contract** (concrete boundary, fail-loud error modes, and at least 1 smoke or unit test per core invariant; defer OpenSpec ceremony) -> `builder` -> `verifier` -> `critic` (plus `simplifier` if post-green diff cleanup is warranted).
- **Gear 2/3 structured delivery:** Hand off to `openspec-propose` (or `openspec-explore` first when requirements still need interactive shaping) -> `openspec-apply-change` executed through the `agent-roles` loop (`architect` -> `builder` -> `simplifier` -> `verifier` -> `critic`).

## 5. Optional `skill-manager` Follow-Up

Once stack choices are settled and the repository is ready to equip project-scoped skills, hand off to `skill-manager` to configure declarative `apm.yml` entries (preferring coarse meta-bundles under `MAX_SKILLS=5`) and run bare `apm install`.
