# Design

## Context

Two independent audits—transcript forensics of a 22-minute `dotfiles` refactor (`11m 47s` in a single XHigh `critic` pass) and an architectural consultation (`34b7fff0`) paired with a live audit of mature production roles (`anthropics/claude-plugins-official`, DeepMind `/teamwork`, `obra/superpowers`, OpenAI Codex)—established why our 5 role skills (`architect`, `builder`, `simplifier`, `critic`, `verifier`) underperformed:
1. All 5 roles were authored once (`0ae5278`) as thin ~26–37-line abstract slogan lists with only 2 toy Q&A `evals.json` cases each, and then received incremental 1-sentence patches without cohesive structure or real failure-mode calibration.
2. No upstream repo provides drop-in portable Agent Skills (`SKILL.md`) covering our stack: `anthropics/skills`, `openai/skills`, and the Antigravity Marketplace ship no software-role skills; `anthropics/claude-plugins-official` (`Apache-2.0`) ships Claude Code `agents/*.md` hardcoded to `CLAUDE.md`, Claude tools, and (in `code-simplifier.md`) React/TS/ES-module rules, and knows nothing of `agent-kit verify` (`0`/`1`/`2`), `review-bundle`, `map`, or Lean/notebook/report artifacts.
3. Conversely, naively stapling 6 separate patches onto our existing role files would create a bloated, contradictory "Frankenstein's monster."

This design adopts **Anthropic's cohesive role structures as the clean backbone** (`code-reviewer.md`, `code-architect.md`, `code-simplifier.md`, `silent-failure-hunter.md`, `pr-test-analyzer.md`) minimally adapted for our polyglot + `agent-kit` stack, paired with `/teamwork`'s 4-gate failure-mode defenses, Antigravity's OS-sandbox probe model, fail-safe `Model="pro"` routing in `agy-orchestration.md`, and **five explicit anti-Frankenstein guarantees**.

## Goals / Non-Goals

**Goals:**
- Rewrite all 5 portable role skills (`0.1.0` → `0.2.0`) with one cohesive voice, one unified schema per role, strict line caps, and zero AGY or model-tier coupling.
- Align `Verification Probes` with Antigravity's OS terminal sandbox (`docs/sandbox.md`: network/secrets blocked mechanically; `$TMPDIR` writable) rather than adding over-defensive prose refusal gates that would block disposable `mktemp -d` probes.
- Keep `agents/critic.md` frontmatter fail-safe (`inherit`, avoiding `model: pro` vs. `Model="inherit"` sentinel collision) while driving `Model="pro"` default + proactive/reactive `Model="inherit"` escalation via `always_on` `rules/agy-orchestration.md` (with 3 objective triggers + anti-shopping guardrails).
- Upgrade `evals/{architect,builder,simplifier,critic,verifier}/evals.json` with realistic failure-mode cases and enforce an independent anti-Frankenstein coherence review before live plugin install.
- Zero new roles, zero new files, zero new dependencies, zero VM usage.

**Non-Goals (Explicitly Out of Scope):**
- **Non-AGY model selection & escalation:** Codex CLI, Claude Code, and unattended `agent-ops` control models externally via CLI/profile/`agent-models/v1` config; portable `critic/SKILL.md` emits only a harness-neutral optional `Escalation:` signal.
- Granting `run_command` to `critic` (preserve strict read-only separation between static `critic` and no-edit `verifier`).
- Adding new roles beyond the 5-role `plugins/roles` cap (or cataloging third-party `obra/superpowers` skills in this change—handled separately if desired).
- Deterministic hook/script enforcement of escalation (explicitly framed as caller-side rules).

## Decisions

### 1. Five Explicit Anti-Frankenstein Guarantees
To guarantee each role reads as *"what Anthropic authored, minimally adapted for this stack"* rather than stitched patches:
1. **Anthropic backbone, full cohesive rewrite (no patch appending):** Structure `critic`, `architect`, and `simplifier` directly on Anthropic's 3-part anatomy (`Role Purpose` → `Core Process / Operating Rules` → `Output / Handoff`), replacing overlapping legacy text instead of stapling new clauses onto old sentences.
2. **Concept coalescing (zero competing taxonomies or duplicate sections):**
   - Collapse confidence scoring, severity, and runtime probes onto **one single scale** in `critic`: `>= 80` = `blocking` (verified static/spec/contract defect); `50–79` or unverifiable runtime hypothesis = `advisory` (with `1–3` `Verification Probes` when empirical); `< 50` / untouched pre-existing code / linter-catchable trivia = **dropped silently**.
   - Collapse `Checked` + `obra/superpowers` *"Declined to judge"* into **one** 1-line `Checked:` field (audited files/receipts/checklist + any out-of-scope items explicitly set aside).
   - Keep universal packet requirements ONLY in `rules/role-routing.md`; keep AGY-only rules ONLY in `rules/agy-orchestration.md`.
3. **Hard mechanical line caps (enforced in `scripts/test_build_agy_plugin.py`):**
   - `skills/critic/SKILL.md`: `<= 60` lines (matching Anthropic's 55-line `code-reviewer.md`)
   - `skills/architect/SKILL.md`: `<= 55` lines (matching Anthropic's 39-line `code-architect.md`)
   - `skills/simplifier/SKILL.md`: `<= 55` lines (matching Anthropic's 50-line `code-simplifier.md`)
   - `skills/builder/SKILL.md`: `<= 40` lines
   - `skills/verifier/SKILL.md`: `<= 40` lines
   - `rules/role-routing.md`: `<= 25` lines; `rules/agy-orchestration.md`: `<= 25` lines.
4. **Independent anti-Frankenstein craft review (Task 3.2):** Before installing the plugin, run a dedicated read-only review comparing our rewritten role skills against Anthropic's structure and `my-skill-creator/references/best-practices.md` for voice coherence, zero conflicting rules, and zero unnecessary prose.
5. **Failure-mode evals + immediate real dogfooding:** Add concrete failure-mode cases to all 5 `evals/<role>/evals.json` files and immediately dogfood the upgraded `critic` on our next OpenSpec change (`harden-taskfile-authoring-skill`).

### 2. Minimal, Cohesive Role Designs (Portable, Zero AGY/Model-Tier Coupling)
- **`skills/critic/SKILL.md` (`<= 60` lines, `0.2.0`):**
  - *Scope & Evidence:* Stay strictly read-only within the supplied packet (review bundle, touched/untracked files, test diffs, receipts) and directly imported callers/contracts—ignore untouched pre-existing code, linter-catchable trivia, reference doc trees, and unrelated host/packaging manifests not in the diff. Audit test diffs and objective receipts (`.harness/last-verify.json` / `review-bundle` / command output) rather than prose claims; on Pass-2+ re-reviews verify both blocker fixes and fix-induced regressions against fresh receipts.
  - *Unified Confidence & Severity Filter:* Rate issues 0–100: **`blocking` (`>= 80`)** only for concrete, reachable static/spec/contract defects or explicit `AGENTS.md` violations anchored to `path:line`; **`advisory` (`50–79` or unverifiable runtime/OS quirk)** for non-blocking suggestions or empirical hypotheses (paired with `1–3` `Verification Probes`, each stating a 1-line command, hypothesis, and pass/fail criterion); **drop `< 50`**.
  - *Artifact Lenses (1 line each):* Code, Formal proofs, Data/ML & notebooks, Reports & syntheses, **Plans, skills & rules** (behavioral backfires, cargo-culting/over-defensiveness, harness/subagent assumptions breaking in case X, self-grading incentives), plus enforcement-surface/boundary-map drift (`agent-kit map`).
  - *Single Compact Output Schema:* `Checked:` (audited files/receipts/checklist + out-of-scope items set aside), `Verdict:` (`APPROVE` | `REQUEST_CHANGES`), `Blocking Findings`, `Advisory & Verification Probes`, optional harness-neutral `Escalation:`.
- **`skills/verifier/SKILL.md` (`<= 40` lines, `0.2.0`):**
  - Keep canonical verification entrypoints, universal `0`/`1`/`2` exit taxonomy, and never-mutate-repo/never-weaken-gates invariant.
  - Add one concise probe rule matching Antigravity's OS-sandbox model: execute `1–3` read-only or disposable-`$TMPDIR` `Verification Probes` handed off from `critic` or the caller without mutating repo/git state (honoring repo constraints such as no unapproved VMs; relying on the OS/harness sandbox for network/secret isolation), and report probe results (`confirmed` / `refuted` + exact command, raw exit code, minimal output) **separately from canonical `0`/`1`/`2` suite receipts**.
- **`skills/architect/SKILL.md` (`<= 55` lines, `0.2.0`):**
  - Model cleanly on Anthropic `code-architect.md`: (1) `file:line`-anchored read-only discovery of existing patterns/boundaries, (2) decisive single-path design committing to one approach with explicit non-goals and trade-offs (not vague option menus), (3) explicit **Operational Failure Modes** check (reachable operating bounds, runtime/override quirks, caller incentives, non-target-harness assumptions), (4) concrete interfaces, deterministic verification plan, and `agent-kit map` alignment.
- **`skills/simplifier/SKILL.md` (`<= 55` lines, `0.2.0`):**
  - Model cleanly on Anthropic `code-simplifier.md` (polyglot, zero React/TS hardcoding): green-first precondition, strict `git diff` scope, enhance clarity (nesting, duplication, dead code), **Maintain Balance — choose clarity over brevity** (never compress into dense one-liners, nested ternaries, or merged concerns just to lower LOC), preserve every public contract, and re-verify atomically via `agent-kit verify` (reverting on any regression).
- **`skills/builder/SKILL.md` (`<= 40` lines, `0.2.0`):**
  - Keep 5 tight rules, adding two minimal Anthropic grafts: **explicit/justified fallbacks only** (never silent masking of upstream errors) and testing **observable contracts & negative/boundary cases** with real collaborators/behavioral fakes rather than brittle internals.
- **`rules/role-routing.md` (`<= 25` lines, portable):**
  - Include `plan, skill, or rule` alongside `diff, proof, notebook, or report` on the `critic` row.
  - Specify universal `critic` packet fields (`agent-kit review-bundle --role critic`, objective receipts, declared operating bar) and note that shell-capable callers may run trivial 1-line read-only/disposable-`$TMPDIR` `Verification Probes` directly (batching into `verifier` when delegating verification or shell-isolated) before treating runtime hypotheses as blockers.

### 3. Fail-Safe AGY `Model="pro"` Default & Caller-Side Escalation (`agy-orchestration.md`, `build_agy_plugin.py`)
- **Option A — Keep `agents/critic.md` frontmatter free of `model: pro` (stays `inherit`):** Eliminates the fail-unsafe sentinel collision where explicit `Model="inherit"` could silently defer to frontmatter `model: pro` on security/kernel audits. Bump `PLUGIN_MANIFEST["version"]` to `"0.2.0"` in `scripts/build_agy_plugin.py`.
- **`rules/agy-orchestration.md` (`<= 25` lines, deduplicated against `rules/role-routing.md`):**
  - Fix both line 9 (`Swarm (/teamwork)` → `Swarm (/swarm)`) and line 13 (`Hybrid /teamwork` / `Outside /teamwork` → `/swarm`), framing `invoke_subagent` native roles (`architect`/`critic`/`verifier`) as the universal non-`/teamwork` verification path across direct sessions, subagents, and swarms.
  - State only AGY-specific packet deltas (tool restrictions, exact touched/untracked/test paths omitting reference doc trees and unrelated manifests, inlined verified host runtime facts, parallel sharding).
  - Direct `Model="pro"` default on routine single-pass `critic` reviews, proactive `Model="inherit"` up front on high-blast-radius surfaces (kernels, formal proofs, shared contracts, trust/persistence/security boundaries), and **3 objective caller-side escalation triggers** (`<= 1` fresh `Model="inherit"` pass): (1) structural/factual breakdown (missing anchors, fabricated lines/symbols, or `APPROVE` whose `Checked:` omits/contradicts attached receipts/checklist), (2) explicit `critic` `Escalation:` flag, or (3) Round-2 semantic tie-breaker on a `blocking` finding—with anti-shopping guardrails (forward verbatim `pro` findings + counter-evidence neutrally, never drop unrefuted blockers, and close isolated disproved routine probes without forcing `inherit`).

### 4. Compiler & Line-Cap Enforcement (`scripts/test_build_agy_plugin.py`)
- Enforce all line caps (`<= 60` `critic`, `<= 55` `architect`/`simplifier`, `<= 40` `builder`/`verifier`, `<= 25` `role-routing.md` & `agy-orchestration.md`), `plugin.json` version `"0.2.0"`, `agents/critic.md` `tools: [read_file]` with no `model: pro`, expanded forbidden AGY tokens on `rules/AGENTS.md` (`/boost`, `/swarm`, `/teamwork`, `TimerCondition`, `Model=`, `invoke_subagent`, `TypeName=`), and core contract assertions across `critic`, `verifier`, and `orchestration.md`.

## Risks / Trade-offs

- **Risk:** Rewriting all 5 role skills could accidentally break an existing `evals/<role>/evals.json` assertion or `skill-scanner` overlap check. → **Mitigation:** Cross-check every rewritten `SKILL.md` against existing `evals.json` assertions and run `task skill:check NAME=<role>` + `task scan` (which runs `--check-overlap --use-behavioral --use-trigger`).
- **Risk:** Dropping `34b7fff0`'s prose refusal gate in `verifier` leaves non-sandboxed harnesses relying on `verifier`'s no-repo-mutation rule. → **Mitigation:** `verifier` still strictly prohibits editing/mutating repo or git state and honors repo `AGENTS.md` rules (including no unapproved VMs), while OS/harness sandboxes (`sandbox-exec`, Linux namespaces, `nono`) enforce network and secret boundaries mechanically.

## Verification Plan

1. Targeted: `task skill:check` on all 5 roles (`architect`, `builder`, `simplifier`, `critic`, `verifier`), `python3 -m unittest scripts/test_build_agy_plugin.py` (enforcing line caps and forbidden tokens), `task agy:plugin:check` (`agy plugin validate --strict`), and `task scan` (`--check-overlap`).
2. Independent anti-Frankenstein craft review (read-only) comparing the 5 rewritten role skills against Anthropic's structure and `my-skill-creator/references/best-practices.md`.
3. Integration & deploy: `task catalog:build`, `task check` (`openspec validate --all --strict`, `apm audit --ci`), and `task agy:plugin:install`.
