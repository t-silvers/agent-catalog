---
name: project-kickoff
description: Use when kicking off a new project or onboarding an existing repository from agent-kit kickoff and unstructured notes/ to distill canonical INTENT.md, AGENTS.md, and DECISIONS.md, run brownfield 3-bucket triage, and hand off to Gear-matched planning. Do not use for single-feature design in an already-onboarded repo (architect), standalone AGENTS.md or ADR edits, deep legacy prose doc reconstruction (legacy-codebase-docs), editing project apm.yml (skill-manager), or mid-task out-of-scope bug filing.
metadata:
  author: t-silvers
  version: "0.1.0"
---

# Project Kickoff & Brownfield Onboarding

Bridge deterministic repository state (`agent-kit kickoff`) and human scratch notes (`notes/`) into concise canonical context, safe brownfield triage, and Gear-matched delivery planning.

## Core Policies

1. **Anchor on `agent-kit kickoff` first.** Read the supplied `agent-kit kickoff` packet—or run `agent-kit kickoff` (zero-mutation; add `--run-verify` only when a fresh live verification snapshot is needed)—before proposing docs or edits. Never guess repository mode (`greenfield` vs. `brownfield`), setup level, doc state, or health ratchet floor.
2. **Enforce the two-plane boundary:**
   - **`notes/` (human plane — untracked, strictly read-only):** Treat repo-root `notes/` as structure-free human working space. Never create, edit, rename, move, or delete files inside `notes/`. Read only text/Markdown files relevant to kickoff; skip binary files (PDFs, images, archives, spreadsheets) unless the user explicitly asks, and never dump raw binary contents.
   - **`DECISIONS.md` (untracked root rationale ledger):** Record key choices in the exact 7-column Markdown table: `Date | Topic | Choice | Alternatives | Why | Revisit if | Origin` (use `—` in `Revisit if` when unset; cite `notes/<file>` or `chat` in `Origin`).
   - **`INTENT.md` (tracked canonical intent, `<80` lines):** Capture goal, non-goals, **Current Gear** (`Gear 1` spike vs. `Gear 2/3` structured delivery), and **Operating Envelope / Non-Defensive Bar**.
   - **`AGENTS.md` (tracked current truth only, `<60` lines):** Capture verified layout, canonical commands, and active invariants from code and `agent-kit map`—never stale prose, scratch wishes, or task backlogs.
3. **Stop at mandatory human checkpoints.** Wait for explicit human approval before writing or updating `INTENT.md`, `AGENTS.md`, or untracked root `DECISIONS.md`, and before executing any brownfield stabilization edits.
4. **Stay scoped and lock legacy debt instead of rewriting.** On existing repos, fix only approved baseline blockers + canonical context, lock untouched legacy debt behind `agent-kit` ratchet mode, and stage discrete follow-ups via `out-of-scope-findings` (`agent-kit finding emit` / `agent-kit finding publish`) rather than boiling the ocean.

## Workflow

1. **Snapshot state:** Read the supplied `agent-kit kickoff` output or run `agent-kit kickoff` (add `--run-verify` only when a fresh live verification snapshot is needed).
2. **Route by repository mode:** Open **only** the single matching reference file in the table below—`references/greenfield.md` for new/empty/stub repos, or `references/brownfield-triage.md` for existing codebases.
3. **Read-only discovery:** Inspect text/Markdown files in `notes/` (never mutating `notes/` or dumping binaries); on brownfield repos, pair `verifier` + `architect` read-only and classify findings into Buckets 1 / 2 / 3.
4. **Human gate -> canonical writes:** Present open ambiguities (greenfield) or the 3-bucket triage table (brownfield), wait for explicit human approval, and only then write `INTENT.md`, `AGENTS.md`, untracked `DECISIONS.md`, or approved stabilization edits.
5. **Gear-matched handoff:** Once kickoff docs (and any brownfield stabilization commit) pass verification, transition straight into Gear 1 (`architect` thin vertical slice) or Gear 2/3 (`openspec-propose` / `openspec-explore`) planning.

## Reference Routing

Consult **only** the reference file matching the repository mode—do not read the other file:

| Repository mode | Read only |
| --- | --- |
| New, empty, or freshly scaffolded (`greenfield`) repositories—inspecting `notes/`, batched alignment, canonical doc distillation, and Gear-matched planning handoff | [references/greenfield.md](references/greenfield.md) |
| Existing (`brownfield`) repositories—`agent-kit adopt --level 0\|1\|2`, read-only audit, 3-bucket triage, ratchet floor lock, stabilization, and transition to feature planning | [references/brownfield-triage.md](references/brownfield-triage.md) |

## Sibling Handoff Boundaries

Route follow-on work strictly by portable skill name (no harness-specific slash or positional-arg syntax):

- **Gear 1 spike or single-feature contract:** hand off to `architect` for 1 thin vertical E2E slice contract -> `builder` -> `verifier` -> `critic` (use `simplifier` for post-green diff cleanup when needed).
- **Gear 2/3 structured delivery:** hand off to `openspec-propose` (or `openspec-explore` first when requirements still need shaping) -> `openspec-apply-change` with the `agent-roles` loop.
- **Broad stale or untrusted prose docs:** delegate to `legacy-codebase-docs` *only* when a brownfield repo needs full code-first multi-page doc reconstruction with reachability proofs and a coverage ledger.
- **Deferred brownfield defects (`severity >= medium`):** follow `out-of-scope-findings` (`agent-kit finding emit` / `agent-kit finding publish`, `<= 3`/session, silent in eval/CI sandboxes).
- **Project skill installation (`apm.yml`):** follow `skill-manager` once the repository is ready to equip coarse stack meta-bundles declaratively.
