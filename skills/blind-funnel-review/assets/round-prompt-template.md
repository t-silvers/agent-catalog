# Blind-Funnel Round & Synthesis Prompt Templates

Copy and parameterize the template matching the current stage. Strip all repository names, local file paths, internal conventions, and emotional user phrasing before sending any prompt to blind panelists.

---

## 1. Stage 0 — Interactive Charter & Constraint Ladder Probe (Coordinator ↔ Human)

Use this interactive checklist with the human before spawning panelists. Ask only the questions whose answers are still missing or ambiguous:

```markdown
Before launching Round 1 of the blind-funnel review, let's lock the charter and constraint ladder:

1. **Primary goal & failure cost:** What concrete outcome must this system achieve, and which failure mode hurts most in practice?
2. **Bare-baseline null hypothesis:** What is the minimal "do almost nothing / manual discipline" baseline that any proposed design must demonstrably beat?
3. **Most-invariant hard facts (Rung 1 — safe for Round 1):** Which constraints truly cannot move (e.g., solo vs. team maintenance, budget/cost ceiling, OS/host resource caps, public vs. private privacy boundaries, offline/air-gapped requirements, lock-in tolerance)?
4. **Gap check:** Are there any other obvious goals or immovable invariants missing that would cause blind panelists to give generic or unusable Round 1 proposals?
5. **Deferred motivating problems (Rung 2 — hold for Round 2):** Which concrete operational pain points, drift patterns, or scale bottlenecks motivate looking beyond bare baseline?
6. **Deferred opinionated hypotheses (Rung 3 — hold for Round 3+):** Which specific tools, architectures, or patterns are currently in use or under consideration that we want to pressure-test *only after* Rungs 1–2 are explored?
7. **Orthogonal panel lenses (3–4 total):** Confirm 3–4 complementary role or domain lenses matched to the review's goals and invariants (e.g., Operations Minimalist, Workflow Ergonomics Architect, Failure-Mode Skeptic, or distinct domain perspectives).
```

---

## 2. Stage 1 — Blind Divergent Prompt (Round 1)

Send the **same uniform base rubric and Rung 1 constraints** to every panelist, parameterized only by each panelist's role/domain lens. Never include repo names, existing stack choices, or Rung 2/3 items.

```markdown
## Round 1: First-Principles Design Exploration (<TODAY_DATE>)

### Problem Statement & Goal
<GOAL_AND_SUCCESS_CRITERIA_IN_NEUTRAL_TERMS>

### Most-Invariant Hard Facts (Rung 1)
- <HARD_FACT_1>
- <HARD_FACT_2>
- <HARD_FACT_3>

### Explicit Null Hypothesis
Treat **"nothing reliably beats the bare baseline (<BARE_BASELINE_DEFINITION>)"** as a first-class valid outcome. If added tooling or abstraction does not clearly beat bare baseline after accounting for setup, maintenance drift, and human review overhead, argue for bare baseline directly.

### Research & Output Contract
1. Reflect **current best practices as of <TODAY_DATE>** and **independently vet primary sources** (official docs, release notes, ToS/pricing, benchmarks, source code)—do not rely on marketing bullets or secondary summaries.
2. Propose **2–3 genuinely distinct candidate approaches** spanning the full design space (from minimal/native primitives to structured tooling), including an explicit evaluation of the bare-baseline null hypothesis.
3. Tag every major section explicitly as:
   - **(a) Well-established operational failure modes**
   - **(b) Candidate mechanisms & trade-offs**
   - **(c) Key assumptions, unknowns, & null-hypothesis boundaries**
```

---

## 3. Stage 2 — Progressive Constraint Funnel Prompt (Rounds 2..N)

Layer **one calibrated constraint batch per round**. Restate user discussion in neutral analytical terms—never parrot user phrasing verbatim. Differentiated per-panelist follow-up questions are optional and encouraged in Rounds 2..N.

```markdown
## Round <K>: Progressive Constraint Layer (<RUNG_LABEL> — <TODAY_DATE>)

### New Analytical Constraints (Restated Neutrally)
*(Coordinator note: translate user remarks into stripped-down, objective constraints—remove frustration, enthusiasm, leading adjectives, or implied preferences.)*
- <NEUTRAL_CONSTRAINT_1>
- <NEUTRAL_CONSTRAINT_2>

### Targeted Follow-Up for Your Prior Analysis (Optional Per-Panelist Challenge)
In Round <K-1>, you argued <BRIEF_NEUTRAL_SUMMARY_OF_PANELIST_CLAIM>.
- How does that approach hold up against <SPECIFIC_NEW_CONSTRAINT_OR_EDGE_CASE>?
- What primary-source evidence (current as of <TODAY_DATE>) confirms or falsifies <KEY_ASSUMPTION>?

### [Include ONLY When Entering Rung 3 / Naming Candidate Tools or Patterns]
### Candidate Tool / Pattern Hypotheses (Upfront Non-Binding Disclaimer)
> **Non-binding evaluation notice:** The named tools or patterns below are candidate hypotheses under review—**not** committed decisions or coordinator preferences. Concluding that any candidate is unnecessary, premature, inferior to an unnamed alternative, or worse than bare baseline is equally valuable. Vet each candidate directly against primary sources (docs, release notes, maintenance status, real operational failure modes as of <TODAY_DATE>).

- Candidate A: `<TOOL_OR_PATTERN_A>` — `<NEUTRAL_FUNCTIONAL_SCOPE>`
- Candidate B: `<TOOL_OR_PATTERN_B>` — `<NEUTRAL_FUNCTIONAL_SCOPE>`

*(Coordinator prohibition: NEVER send a post-hoc "feel free to disagree with tool X" message after receiving a panelist's reply.)*

### Required Response Structure
1. What changes—and what stays unchanged—in your recommendation given this constraint batch?
2. Re-tag new claims under **(a) failure modes**, **(b) candidate mechanisms**, and **(c) assumptions & null-hypothesis boundaries**.
```

---

## 4. Stage 2b — Neutral Clarification Sub-Round (Anti-Distortion Recovery)

Send immediately **before advancing to the next constraint rung** whenever one or more panelists misread a constraint as an unintended ban or rigid mandate.

```markdown
## Round <K>b: Neutral Scope Clarification (<TODAY_DATE>)

A clarification on one constraint from Round <K>—no new constraints are being added yet:

- **Previous wording:** "<CONCISE_QUOTE_OR_REFERENCE>"
- **Actual factual boundary:** <NEUTRAL_FACTUAL_CLARIFICATION_OF_WHAT_IS_AND_IS_NOT_EXCLUDED>

This clarification does **not** favor adopting or rejecting <RESTORED_OPTION>. Revise only the parts of your Round <K> analysis that relied on the narrower reading; leave unaffected conclusions intact and keep **(a)/(b)/(c)** epistemic tags.
```

---

## 5. Stage 4 — Coordinator-Only Two-Track Synthesis & Formal Decision Register

Complete **only after** passing the Stage 3 transcript blindness audit. Unblind the local repository strictly inside the coordinator session.

```markdown
# Blind-Funnel Review Synthesis: <REVIEW_TOPIC> (<TODAY_DATE>)

## Stage 3 Audit Summary
- **Panelists audited:** `<N>` (`<ROLE_LENSES>`)
- **Workspace blindness:** `0` local reads verified across all included transcripts
- **Contamination / recovery log:** `<NONE | list any DISTORTED-RECOVERED sub-rounds, discounted STEERED turns, or excluded CONTAMINATED panelists>`

## Track 1 — Blind Delta (Missing From or Contradicting the Current System)
- **High-ROI convergences:** `<Ranked blind recommendations absent from or contradicting existing implementation, citing which lenses converged and primary-source evidence>`
- **Killer Tool / Overlooked Insight Probe:** `<Did blind experts surface a simpler native primitive, architectural reframing, or bare-baseline win that collapses existing complexity? State explicitly if YES or NO and why.>`

## Track 2 — Hardening (Spec vs. Implementation Audit on Independent Convergences)
- `<Component where blind panel independently agreed with existing design>` → **Actual repo audit:** `<Verified aligned | Drift/gap found at <file/symbol> + concrete hardening fix>`

## Formal Decision Register

| Candidate Tool / Pattern | Blind Panel Signal | Track | Disposition | Rationale & Primary Evidence |
| --- | --- | --- | --- | --- |
| `<Candidate 1>` | `<Convergence / split / null-win>` | `Blind Delta` | `ADOPT` | `<Concise primary-source & operational rationale>` |
| `<Candidate 2>` | `<Conditional convergence>` | `Blind Delta` | `ADOPT-OPT-IN` | `<Boundary conditions for opt-in use>` |
| `<Existing Component>` | `<Independent convergence>` | `Hardening` | `KEEP & HARDEN` | `<Specific drift/hardening fix identified in Track 2>` |
| `<Candidate 3>` | `<High churn / premature>` | `Blind Delta` | `DEFER` | `<Explicit trigger condition to revisit>` |
| `<Candidate 4>` | `<Fails null hypothesis / high drift>` | `Blind Delta` | `REJECT` | `<Concrete failure mode & why bare baseline or alternative wins>` |
```
