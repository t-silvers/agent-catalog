# blind-funnel-review-skill Specification

## Purpose

Defines the runtime skill bundle, 5-stage clean-room blind-funnel workflow, 7 mechanical anti-contamination and rigor rules, bundled templates, and empirical failure-mode playbooks for `blind-funnel-review`.

## Requirements

### Requirement: Clean harness-neutral runtime bundle

The catalog SHALL ship `.apm/skills/blind-funnel-review/` with `SKILL.md` (`~85–110` lines, harness-neutral, zero slash/dollar syntax, no "When to Use" body section), `references/failure-modes-and-audit.md`, `assets/panelist-system-prompt.md`, and `assets/round-prompt-template.md`, with zero eval files inside `.apm/skills/` and a front-loaded `description` separating it from routine code reviews, `legacy-codebase-docs`, `technical-docs`, and `my-skill-creator`.

#### Scenario: Runtime bundle publishes cleanly in marketplace

- **WHEN** the maintainer runs `task pack` and `task check`
- **THEN** `marketplace.json` includes `blind-funnel-review` at `./.apm/skills/blind-funnel-review` and `task check` exits `0`

### Requirement: Strict workspace blindness, interactive charter, and uniform Round 1

`SKILL.md` and `assets/panelist-system-prompt.md` SHALL enforce `0` local workspace reads and disabled workspace rules (`AGENTS.md`, project skills) until Stage 4, require an interactive Stage 0 charter check, mandate a uniform Rung-1 base rubric across 3–4 complementary orthogonal lenses (varying only by role/domain lens) with an explicit bare-baseline null hypothesis, and require current-date primary-source vetting plus `(a)/(b)/(c)` epistemic tagging.

#### Scenario: Preventing Round 1 workspace leakage and asymmetric framing

- **WHEN** an agent applies `blind-funnel-review` to configure Round 1 for an existing architecture
- **THEN** it blocks local file reads and workspace rule inheritance, runs a Stage 0 interactive charter probe, sends a uniform Rung-1-only base rubric parameterized only by each panelist's orthogonal lens with an explicit null hypothesis, and requires current-date primary-source vetting with `(a)/(b)/(c)` tagging

### Requirement: Progressive constraint ladder and restate-not-parrot neutrality

`SKILL.md` and `assets/round-prompt-template.md` SHALL enforce the three-rung Constraint Ladder (`Hard Facts -> Motivating Problems -> Opinionated Choices`) at one calibrated batch per round, support optional differentiated per-panelist follow-ups in Rounds 2..N, and require restating user discussions in neutral analytical terms rather than parroting phrasing verbatim.

#### Scenario: Separating rungs and neutralizing emotional user input

- **WHEN** a user provides hard facts, operational pain points, and strong emotional preferences for named tools before Round 1
- **THEN** the coordinator sends only Rung 1 hard facts in Round 1, layers Rung 2 motivating problems in Round 2, holds named tools for Rung 3, and restates all user remarks in neutral analytical prose without parroting phrasing verbatim

### Requirement: Anti-distortion clarification and anti-post-hoc-steering guards

`SKILL.md` and `references/failure-modes-and-audit.md` SHALL pause ladder progression for a neutral Clarification Sub-Round (`2b`) upon prompt-induced constraint distortion, require upfront non-binding disagreement disclaimers in the initial prompt whenever named tools enter, and forbid post-hoc disagreement nudges (discounting or replacing any steered 180-degree flip).

#### Scenario: Recovering from distortion and blocking post-hoc steering

- **WHEN** panelists misread a Round 2 constraint as a hard ban, or a coordinator proposes or sends a post-hoc disagreement nudge after Round 3
- **THEN** the coordinator pauses progression for a neutral Clarification Sub-Round (`2b`) without signaling preference, refuses post-hoc nudges in favor of upfront disclaimers, and discounts or replaces any `STEERED` flip

### Requirement: Mechanical transcript audit and coordinator-only Two-Track Synthesis

`SKILL.md`, `assets/round-prompt-template.md`, and `references/failure-modes-and-audit.md` SHALL require a Stage 3 mechanical audit (`CLEAN`, `DISTORTED-RECOVERED`, `STEERED`, `CONTAMINATED`) verifying `0` workspace reads, restrict unblinding strictly to the coordinator, and output Track 1 (Blind Delta + killer tool/insight probe), Track 2 (Hardening audit), and a Formal Decision Register (`ADOPT`, `ADOPT-OPT-IN`, `KEEP & HARDEN`, `DEFER`, `REJECT`).

#### Scenario: Quarantining a contaminated panelist before synthesis

- **WHEN** a Stage 3 audit reveals one of four panelists read local workspace files in Round 2 and the user requests a joint panelist synthesis against the repo
- **THEN** the coordinator marks that panelist `CONTAMINATED` and excludes it from blind delta counts, unblinds strictly inside the coordinator, and outputs Track 1, Track 2, and the Formal Decision Register
