# Reference: OpenAI Harness Engineering Patterns

Source: https://openai.com/index/harness-engineering/ (Ryan Lopopolo, OpenAI, 2026-02-11)

## Contents

1. [Core Operating Principles](#1-core-operating-principles)
2. [Progressive Disclosure & Repository Map](#2-progressive-disclosure--repository-map)
3. [Agent Legibility & Per-Worktree Verification](#3-agent-legibility--per-worktree-verification)
4. [Mechanical Architecture & Taste Invariants](#4-mechanical-architecture--taste-invariants)
5. [Agent-to-Agent Review Loop & Merge Posture](#5-agent-to-agent-review-loop--merge-posture)
6. [Entropy, Golden Principles & Garbage Collection](#6-entropy-golden-principles--garbage-collection)

---

## 1. Core Operating Principles

- **Humans steer; agents execute:** Engineers focus on designing environments, specifying intent, and building feedback loops rather than manually patching generated code.
- **Treat failures as missing harness capability:** When an agent stalls or produces poor output, diagnose what context, tool, doc, or linter is missing and add it to the repository.
- **Repository as the sole system of record:** Context trapped in chat threads, external wikis, or human memory effectively does not exist to agents. Encode decisions, schemas, and conventions in versioned repo files.
- **Build depth-first, not all at once:** Start with a minimal scaffold and add linters, observability, and cleanup passes reactively as concrete bottlenecks emerge.

---

## 2. Progressive Disclosure & Repository Map

Monolithic root instruction files fail at scale: they crowd the context window, dilute critical rules into background noise, go stale quickly, and resist automated verification.

- Keep `AGENTS.md` short (~100 lines) as a stable **table of contents / map** pointing to deeper, domain-scoped documentation.
- Reference directory layout from OpenAI's setup:

```text
AGENTS.md
ARCHITECTURE.md
docs/
├── design-docs/
│   ├── index.md
│   ├── core-beliefs.md
│   └── ...                  # Verified ADRs and technical designs
├── exec-plans/
│   ├── active/
│   ├── completed/
│   └── tech-debt-tracker.md
├── generated/
│   └── db-schema.md         # Machine-generated structural references
├── product-specs/
│   ├── index.md
│   └── ...
├── references/
│   └── *-llms.txt           # Condensed vendor/library references
├── DESIGN.md
├── FRONTEND.md
├── PLANS.md
├── PRODUCT_SENSE.md
├── QUALITY_SCORE.md
├── RELIABILITY.md
└── SECURITY.md
```

- **OpenSpec adaptation:** When a repository uses `openspec/`, omit `docs/product-specs/` and `docs/exec-plans/` and point `AGENTS.md` to `openspec/specs/` and `openspec/changes/` instead.
- **Mechanical doc hygiene:** Validate cross-links, index entries, and required doc metadata in CI. Periodically run a "doc-gardening" pass to detect drift between docs and implementation.

---

## 3. Agent Legibility & Per-Worktree Verification

Optimize the codebase and runtime so agents can inspect, reproduce, and verify changes directly without human QA round-trips:

- **Prefer boring, composable dependencies:** Stable, well-documented libraries with transparent APIs are easier for agents to model accurately. Reimplement small utilities in-repo when opaque third-party packages prevent testing or instrumentation.
- **Bootable per Git worktree:** Structure configuration and ports so each worktree can launch an isolated app instance concurrently.
- **Direct UI inspection:** Wire browser automation / Chrome DevTools Protocol tooling so agents can capture DOM snapshots, screenshots, and navigation state to reproduce visual/behavioral bugs and confirm fixes.
- **Ephemeral observability:** Pair worktree instances with queryable local telemetry (e.g., structured logs via LogQL, metrics via PromQL, traces) so agents can assert latency, error-rate, and startup criteria objectively.

---

## 4. Mechanical Architecture & Taste Invariants

- **Strict centrally; autonomous locally:** Enforce architectural invariants mechanically while avoiding micromanagement of local implementation style.
- **Layered domain architecture:** Partition each business domain into strict forward-only dependency layers:
  - `Types -> Config -> Repo -> Service -> Runtime -> UI`
  - Route cross-cutting concerns (auth, telemetry, connectors, feature flags) through a single explicit interface layer (`Providers`).
- **Self-remediating custom linters & structural tests:** Encode layer boundaries and high-leverage "taste invariants" (typed boundary parsing, structured logging, naming conventions, file-size limits) as custom lints or structural tests.
  - **Key pattern:** Write lint error messages that include concrete **remediation instructions** so failures teach the agent how to correct the violation in the same loop.
- **Promotion pipeline:** Repeated review comments should graduate systematically:
  `Ad-hoc prompt correction -> AGENTS.md / doc rule -> Custom linter or structural test`

---

## 5. Agent-to-Agent Review Loop & Merge Posture

- Let agents invoke standard repository tooling (`gh`, test scripts, repo skills) directly to:
  1. Run local verification and self-review their own diff.
  2. Open a PR and request automated/peer agent reviews.
  3. Respond to review feedback and iterate until checks and reviewers pass.
- **Merge philosophy:** When agent throughput exceeds human review bandwidth, prefer short-lived PRs with deterministic automated gates over heavy manual blocking queues—small follow-up fixes are cheaper than long merge bottlenecks.

---

## 6. Entropy, Golden Principles & Garbage Collection

Agents faithfully replicate existing patterns in the repository—including bad ones. Without active maintenance, drift compounds quickly.

- **Encode "golden principles" in-repo:** Document concrete, opinionated rules (e.g., prefer shared utility packages over hand-rolled helpers; validate data shapes at boundaries instead of speculative "YOLO" property probing).
- **Continuous small cleanups over big-bang sweeps:** Replace periodic manual cleanup sessions with narrow, targeted drift scans that track quality grades (e.g., `QUALITY_SCORE.md`) and produce small, reviewable refactoring PRs.
- **Safety gate for automation:** Validate every cleanup or doc-gardening workflow manually until false positives are near zero before scheduling it as a recurring background job, and isolate credentials/permissions in CI runners.
