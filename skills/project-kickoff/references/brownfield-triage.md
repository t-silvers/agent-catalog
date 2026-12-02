# Brownfield Adoption & 3-Bucket Triage

Step-by-step onboarding for existing repositories: establish a verified baseline, stop boil-the-ocean refactors with 3-bucket triage, lock legacy debt behind a ratchet floor, and transition cleanly into feature work.

## 1. Confirm Setup Level & Gather Deterministic Baseline

1. Confirm the repository's adoption level (`agent-kit adopt --level 0|1|2`) with the user if adoption has not been initialized yet:
   - **Level 0:** Local-only footprint—writes `.harness/verify.toml` locally and excludes harness files via `.git/info/exclude` without tracking them in Git.
   - **Level 1:** Tracked minimal canonical docs (`INTENT.md`, `AGENTS.md`) and `.harness/verify.toml`.
   - **Level 2:** Full harness and CI verification integration.
2. Read the supplied `agent-kit kickoff` snapshot—or run `agent-kit kickoff` (add `--run-verify` when a fresh live verification snapshot is needed)—to gather `verify`, `map` (boundary & gate map), `check-docs`, and the current health **ratchet floor**.
3. Inspect relevant text/Markdown files in the user's `notes/` strictly **read-only** (never create, edit, move, or delete files inside `notes/`; skip binaries unless explicitly requested and never dump raw binary contents).

## 2. Read-Only Audit First

Before proposing any edit, run a strictly read-only baseline audit:

- Combine `verifier` (current test/lint/verify failures, exit codes, and health ratchet baseline) with `architect` (active entry points, boundaries, enforcement surfaces, and code-vs-doc mismatches).
- **Selective `legacy-codebase-docs` gating:** Delegate to `legacy-codebase-docs` **ONLY** when the repository has broad stale, missing, or untrusted prose documentation requiring full code-first multi-page reconstruction with reachability proofs and a coverage ledger. Do **not** invoke `legacy-codebase-docs` for routine `INTENT.md` / `AGENTS.md` kickoff distillation or small targeted doc updates.

## 3. Strict 3-Bucket Classification

Assign every finding to exactly one bucket so onboarding never spirals into an unbounded rewrite:

| Bucket                           | Scope                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | Action during kickoff                 |
| -------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------- |
| **Bucket 1 — Baseline Blockers** | Failing tests or CI, broken local setup, active critical-path bugs, missing minimal deterministic verify command, secret or hygiene leaks                                                                                                                                                                                                                                                                                                                                   | **Fix now** in the stabilization pass |
| **Bucket 2 — Canonical Context** | Verified `INTENT.md` (`<80`L with Current Gear & Operating Envelope), `AGENTS.md` (`<60`L grounded strictly in verified `agent-kit map` and code facts—never stale prose), untracked root `DECISIONS.md` (`Date \| Topic \| Choice \| Alternatives \| Why \| Revisit if \| Origin`, `—` when unset), `.harness/verify.toml`, **ratchet baseline floor lock**, and confirming `/notes/` and `/DECISIONS.md` are ignored in `.gitignore` (or `.git/info/exclude` for Level 0) | **Distill and lock now**              |
| **Bucket 3 — Legacy Tech Debt**  | Pre-existing high cyclomatic complexity, style/lint drift, dead code, missing broad test coverage in untouched legacy modules                                                                                                                                                                                                                                                                                                                                               | **Defer — do NOT rewrite now**        |

### Handling Bucket 3 Without Erosion

- **Lock the floor:** Enable `agent-kit` ratchet mode (`agent-kit verify --health-mode ratchet`) so existing legacy debt does not block day-1 onboarding while all new diffs are held to clean health standards.
- **Stage discrete follow-ups:** For qualifying medium-or-higher defects discovered during triage (`severity >= medium`, `category` in `{bug, security, tech-debt}`), follow `out-of-scope-findings` (`<= 3` findings/session; silent with zero calls in eval/CI sandboxes when `AGENT_CUSTODY_MODE=off`, `HARBOR_TRIAL_ID`, or `AGENT_LAB_EVAL=1` is set): stage out-of-worktree via `agent-kit finding emit` and publish via `agent-kit finding publish`. Summarize minor non-qualifying debt in a short prioritized backlog for human review.

## 4. Human Triage Gate

Present the 3-bucket table clearly—naming exact files and commands in Bucket 1, proposed `INTENT.md` / `AGENTS.md` / `DECISIONS.md` / `.harness/verify.toml` updates in Bucket 2, and deferred items in Bucket 3.

**Wait for explicit human confirmation** of the Bucket 1 vs. Bucket 3 boundary and approval to write canonical docs before making any repository edit.

## 5. Stabilization Commit

Land approved Bucket 1 + Bucket 2 work cleanly without touching Bucket 3 legacy modules:

1. **`builder`:** Implement only approved Bucket 1 blockers and Bucket 2 canonical docs, `.harness/verify.toml`, and ratchet floor configuration; before committing, verify `/notes/` and `/DECISIONS.md` are ignored in `.gitignore` (or `.git/info/exclude` for Level 0) and keep Level 0 harness files untracked.
2. **`verifier`:** Confirm `agent-kit verify` exits `0` with the ratchet baseline floor locked cleanly.
3. **`critic`:** Perform an independent read-only review of the stabilization diff before starting feature work.

## 6. Transition to Gear-Matched Feature Planning

Once the stabilization commit is green, immediately hand off any remaining feature goals from `notes/` into Gear-matched planning:

- **Gear 1 spike:** `architect` (1 thin vertical E2E slice contract) -> `builder` -> `verifier` -> `critic`.
- **Gear 2/3 structured delivery:** `openspec-propose` (or `openspec-explore` if scope still needs shaping) -> `openspec-apply-change` + `agent-roles` loop.
- **Optional `skill-manager` follow-up:** Hand off to `skill-manager` if the repository still needs project-scoped `apm.yml` skill bundles.
