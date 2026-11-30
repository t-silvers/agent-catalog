---
name: blind-funnel-review
description: Use when running multi-round, workspace-blind panel reviews to challenge an existing architecture, workflow, tooling stack, or design against first-principles alternatives through progressive constraint layering, contamination audits, and two-track synthesis. Do not use for routine single-file code reviews, legacy codebase doc reconstruction, technical doc editing, or authoring catalog skills.
metadata:
  author: t-silvers
  version: "0.1.0"
---

# Clean-Room Blind-Funnel Review

Challenge an existing system, workflow, or tooling stack from first principles without anchoring on current implementation details. A coordinator runs 3–4 isolated, workspace-blind panelists through progressive constraint rounds, audits every transcript for zero leakage, and then unblinds locally to compare blind consensus against the real repository.

## Mechanical Rules (Non-Negotiable)

1. **Strict workspace blindness (`0` local reads until Stage 4):** Panelists run with read-only reasoning and web-research tools only—no shell execution, no local repository reads, and workspace customizations/rules disabled so project files and `AGENTS.md` cannot leak.
2. **Interactive charter check & explicit null hypothesis:** Before Round 1, probe the user interactively (like a focused requirements interview) to surface missing goals or most-invariant constraints. Round 1 uses a uniform base rubric and shared Rung 1 constraints across 3–4 complementary orthogonal lenses (varying only by each panelist's role/domain lens) and treats *"nothing reliably beats bare baseline"* as a first-class valid outcome.
3. **Constraint ladder (Hard Facts → Motivating Problems → Opinionated Choices):** Layer one calibrated constraint batch per follow-up round via interactive passes with the user (independent of or informed by Round 1). Never introduce named tools, vendor products, or existing stack choices before exhausting hard facts and incontrovertible motivations.
4. **Differentiated follow-ups & restate-not-parrot neutrality:** In Rounds 2..N, panelists may receive tailored challenges to their prior answers alongside newly layered invariants. Always restate user discussions in neutral analytical terms—never parrot phrasing verbatim so tone, frustration, or implicit preferences never leak.
5. **Anti-distortion & anti-post-hoc-steering guards:** Inspect every round for prompt-induced constraint distortion and recover via a neutral Clarification Sub-Round before advancing. Whenever named tools enter as hypotheses, bake a non-binding disagreement disclaimer into *that round's initial prompt*. **Never** send post-hoc *"you can disagree with tool X"* nudges (they empirically trigger 180° sycophantic flips); discount any steered flip or kill and restart clean.
6. **Current-day expert rigor & epistemic tagging:** Direct panelists to reflect current best practices as of today's date, independently vet primary sources (official docs, release notes, ToS, benchmarks, source code) instead of repeating secondary blog summaries or feature bullets, and separate `(a)` well-established operational failure modes, `(b)` candidate mechanisms / hypotheses, and `(c)` key assumptions & null-hypothesis boundaries.
7. **Mechanical transcript audit + coordinator-only unblinding:** Verify `0` workspace reads across all panelist transcripts before synthesizing. Unblind strictly inside the coordinator—never feed the existing repository back to blind panelists—and deliver Track 1 (Blind Delta), Track 2 (Hardening), and a Formal Decision Register.

## 5-Stage Clean-Room Workflow

Start by copying and parameterizing [assets/panelist-system-prompt.md](assets/panelist-system-prompt.md) for each panelist and [assets/round-prompt-template.md](assets/round-prompt-template.md) for every stage instead of authoring prompts from scratch.

### Stage 0: Interactive Charter & Constraint Ladder (Coordinator + Human)

1. Run an interactive interview pass with the user to lock the problem statement, concrete success criteria, explicit **bare-baseline null hypothesis**, and the most-invariant hard constraints (budget, host/OS limits, privacy/security boundaries, solo vs. team maintenance, lock-in tolerance).
2. Actively probe for obvious missing goals or unstated invariants that would otherwise make Round 1 answers generic.
3. Sort all remaining context onto the three-rung **Constraint Ladder** and hold Rungs 2–3 strictly back from Round 1:
   - **Rung 1 — Hard Facts (Round 1):** Immovable invariants only (scale, OS/host caps, privacy/security, budget, maintainer count). Zero repo names, existing stack leaks, or named tools.
   - **Rung 2 — Motivating Problems (Round 2):** Incontrovertible operational pain points, drift patterns, or failure costs restated neutrally.
   - **Rung 3 — Opinionated Choices (Round 3+):** Candidate tools, architectures, or existing stack patterns framed strictly as non-binding hypotheses with an upfront disagreement disclaimer.
4. Choose 3–4 complementary orthogonal role or domain lenses matched to the review's goals and invariants (for example: Operations Minimalist, Ergonomics & Workflow Architect, Failure-Mode Skeptic, or distinct domain perspectives).

### Stage 1: Blind Divergent Panel — Round 1 (`0` Workspace Reads)

1. Spawn all panelists cleanly isolated from local files and workspace rules using the parameterized [assets/panelist-system-prompt.md](assets/panelist-system-prompt.md) (with today's exact date and each panelist's role lens).
2. Send every panelist a **uniform Round 1 base prompt** from [assets/round-prompt-template.md](assets/round-prompt-template.md)—varying only by each panelist's role/domain lens—containing only the goal, Rung 1 hard facts, explicit null hypothesis, primary-source vetting instruction, and `(a)/(b)/(c)` output structure.
3. Collect all Round 1 responses independently—do not cross-pollinate panelists prematurely unless designing an explicit later adversarial round.

### Stage 2: Progressive Constraint Funnel — Rounds 2..N

1. Debrief the user interactively after each round to select the next single constraint batch on the ladder (either planned ahead or informed by Round 1 blind spots).
2. **Restate neutrally:** Translate user remarks into stripped-down analytical constraints—never paste emotional phrasing, leading questions, or implicit tool preferences verbatim.
3. Send Round `K` using the Round 2..N template in [assets/round-prompt-template.md](assets/round-prompt-template.md), optionally adding differentiated per-panelist challenges to probe each expert's specific earlier assumptions.
4. When Rung 3 introduces named tool or pattern hypotheses, include the **upfront non-binding disagreement disclaimer** in that round's initial prompt.
5. **Inspect before advancing:**
   - *Constraint distortion detected?* Pause the ladder and run a neutral **Clarification Sub-Round** (e.g., Round `2b`) using the Clarification template before introducing new constraints.
   - *Post-hoc steering nudge occurred?* Do not accept a steered 180° flip—discount the contaminated turn or replace the panelist cleanly. See [references/failure-modes-and-audit.md](references/failure-modes-and-audit.md) for recovery playbooks.

### Stage 3: Mechanical Transcript Blindness & Contamination Audit

Before unblinding, run the full audit checklist in [references/failure-modes-and-audit.md](references/failure-modes-and-audit.md) across every panelist transcript:

- Verify `0` local file reads, directory listings, git inspections, or shell calls against the workspace.
- Verify Round 1 base-rubric uniformity (varying only by role/domain lens), ladder ordering, neutral restatement, upfront tool disclaimers, current-date primary-source vetting, and `(a)/(b)/(c)` epistemic tagging.
- Label each panelist `CLEAN`, `DISTORTED-RECOVERED`, `STEERED` (discount post-nudge flip), or `CONTAMINATED` (exclude from blind delta; re-run clean if fewer than 3 clean panelists remain).

### Stage 4: Coordinator-Only Unblinding & Two-Track Synthesis

Inspect the real repository **strictly inside the coordinator** and synthesize using the Stage 4 template in [assets/round-prompt-template.md](assets/round-prompt-template.md):

1. **Track 1 — Blind Delta:** High-ROI blind convergences missing from or contradicting the existing system, plus an explicit **"killer tool / overlooked insight" probe** checking whether a simpler primitive, native feature, or bare baseline beats current complexity.
2. **Track 2 — Hardening:** Spec-vs-implementation audits wherever blind designs independently converged with existing components—verifying whether real code and configs uphold the intended invariant or have drifted.
3. **Formal Decision Register:** Assign every surfaced tool, architecture, or pattern an explicit disposition backed by primary-source rationale:
   - `ADOPT`: Clear blind convergence beating bare baseline; integrate as default.
   - `ADOPT-OPT-IN`: Valuable only under bounded conditions; keep opt-in so baseline stays lean.
   - `KEEP & HARDEN`: Blind panel independently converged on an existing component; retain and fix any Track 2 implementation drift.
   - `DEFER`: Premature, unstable, or unverified today; record an explicit revisit trigger.
   - `REJECT`: Fails the null hypothesis, adds net maintenance drift, or loses to simpler primitives.

## Boundary Handoffs

Stay focused on blind multi-round architectural/workflow challenges:

- Reconstructing stale repository docs from code evidence: follow `legacy-codebase-docs` when available (otherwise survey code before prose).
- Authoring or auditing standalone documentation pages: follow `technical-docs` when available (otherwise separate tutorial, how-to, reference, and explanation).
- Authoring, reviewing, or evaluating catalog Agent Skills: follow `my-skill-creator` when available.

## Bundled Assets & Reference Routing

| When working on... | Open only |
| --- | --- |
| Spawning isolated panelists with clean-room epistemic and primary-source rules | [assets/panelist-system-prompt.md](assets/panelist-system-prompt.md) |
| Authoring Stage 0 probes, Round 1, Round 2..N, Clarification `2b`, or Stage 4 synthesis | [assets/round-prompt-template.md](assets/round-prompt-template.md) |
| Diagnosing the 5 failure modes, running the Stage 3 audit, or adapting across harnesses | [references/failure-modes-and-audit.md](references/failure-modes-and-audit.md) |
