---
name: safe-outputs-gate
description: Use when designing or running a two-stage structured-schema review gate that deduplicates, sanitizes, and approves agent-generated findings before publishing GitHub issues, PR comments, or external artifacts across multi-worker or unattended runs. Do not use for single-worker local stealth tracking (use bd init --stealth) or routine interactive PR authoring.
metadata:
  author: t-silvers
  version: "0.1.0"
---

# Two-Stage Safe-Outputs Gate

Separate **worker discovery** from **external publishing** with a read-only, schema-validated gate so autonomous workers never spam duplicate GitHub issues, punt in-scope work prematurely, or leak local paths and secrets into public trackers.

## 1. Choose the Right Sink First

- **Local / unattended solo dev (`beads`):** Prefer local git-excluded `bd init --stealth` whenever findings do not need to hit GitHub immediately—zero tracker noise, offline-native, and zero cross-branch collision.
- **Multi-worker / team / public GitHub sinks (Safe-Outputs Gate):** Use this two-stage pattern whenever one or more autonomous workers produce findings intended for `gh issue create`, PR review comments, or external trackers—never give untrusted or parallel workers direct unreviewed write access to `gh issue create`.

## 2. Two-Stage Pipeline Architecture

### Stage 1 — Append-Only Candidate Staging (Workers Have Zero Publisher Write Access)

Workers write candidate findings as newline-delimited JSON (`candidates.jsonl`)—never invoking `gh issue create` or mutating remote state directly. Each JSONL record must include:

- `id`: worker-local candidate ID (e.g., `w1-001`)
- `worker`: producer identifier / branch / repo
- `title`: crisp, searchable issue title
- `category`: `bug` | `tech-debt` | `spec-gap` | `security` | `escalation`
- `priority`: `P1` | `P2` | `P3`
- `evidence`: `path:line` anchor or reproducible command output (quoteless/unanchored claims are rejected)
- `in_scope_check`: explicit statement explaining why this finding was **not** fixed in-scope during the current run
- `body`: concise problem + acceptance criterion (public-safe prose)

### Stage 2 — Read-Only Structured-Schema Gate Reviewer

After workers finish, run one fresh, **read-only** Gate Reviewer with a strict JSON output schema—start by copying and parameterizing [assets/gate_schema.json](assets/gate_schema.json) (e.g., passed via `--output-schema gate_schema.json` in CLI harnesses or structured JSON output) rather than authoring a schema from scratch—receiving: (1) all `candidates.jsonl` records, (2) a snapshot of currently open tracker issues (`gh issue list --state open --json number,title,labels`), and (3) the run's scope contract.

The Gate Reviewer classifies every candidate into exactly one disposition:

| Disposition | When to Emit | Action Taken by Deterministic Publisher |
| :--- | :--- | :--- |
| **`publish`** | Unique (not matching any open issue or higher-quality batch sibling), grounded in concrete evidence, genuinely out-of-scope for the current run, passes secret/path hygiene, and within per-run cap | Deterministic shell/script publishes via `gh issue create` (never let the LLM construct shell commands directly) |
| **`dedup_reject`** | Duplicates an existing open issue (`duplicate_of: "#42"`) or another approved candidate in the same batch (`duplicate_of: "w1-001"`) | Dropped cleanly; logged in gate receipt |
| **`scope_reject`** | Represents in-scope debt or a failure the worker should have fixed rather than punting to an issue | Dropped from public tracker; routed back to rework or local bead |
| **`hygiene_hold`** | Contains machine-local paths (`/Users/`, `/home/`, `/Volumes/`), internal/private identifiers, credentials, or destructive/policy actions requiring human-approval escalation | Held in `held_candidates.json` for explicit human approval |

## 3. Non-Negotiable Mechanical Guardrails

1. **Deterministic pre-publish hygiene filter:** Even after the LLM Gate Reviewer approves a `publish` batch, run a deterministic sanitizer/scanner (regex check for host paths + secret scanner) and enforce a hard `MAX_PUBLISH_PER_RUN` cap before invoking `gh issue create`.
2. **Pass fields via stdin/argv, never shell-interpolated markdown:** Invoke `gh issue create --title "$title" --body-file "$tmp_body"` from a deterministic script reading the validated JSON output—eliminating shell-injection risks from untrusted backticks or quotes in LLM output.
3. **Immutable audit trail:** Persist `candidates.jsonl`, `gate_decisions.json`, and `published_receipts.json` under the run directory so dedup rates, hygiene holds, and published issue URLs remain inspectable.

## Boundaries & Sibling Handoffs

- Adversarial read-only code/diff review before staging work: follow `critic` when available.
- Deterministic verification receipts and exit-`2` secret/policy breach classification: follow `verifier` when available.
- Capturing local non-blocking follow-ups without touching GitHub: use local `beads` (`bd init --stealth`).
