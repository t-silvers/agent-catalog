# Spec Delta

## ADDED Requirements

### Requirement: Cohesive portable role skills with Anthropic-modeled calibration and 4-gate defenses

`skills/{architect,builder,simplifier,critic,verifier}/SKILL.md` and `rules/role-routing.md` SHALL remain cohesive, single-voice, harness-neutral (`<= 60`L `critic`, `<= 55`L `architect`/`simplifier`, `<= 40`L `builder`/`verifier`, `<= 25`L `role-routing.md`) with zero AGY/model-tier coupling, structured on single production backbones and backed by failure-mode `evals.json` cases.

#### Scenario: Static critic filters low-confidence hunches, emits Checked proof, and hands probes to verifier

- **WHEN** `critic` (strictly read-only) reviews code, plans, skills, rules, proofs, notebooks, or reports with a bounded `review-bundle --role critic`, objective receipts, and a declared operating bar
- **THEN** `critic` stays within the supplied packet and direct callers/contracts (ignoring untouched pre-existing code, linter-catchable trivia, and unrelated manifests not in the diff), requires `>= 80` confidence for `blocking` findings (demoting unverifiable runtime/OS hypotheses to `advisory` with `1–3` `Verification Probes` stating command, hypothesis, and pass/fail criterion), emits a 1-line `Checked:` summary (including any out-of-scope items set aside), audits receipts/test diffs and Pass-2 fix regressions, emits an optional harness-neutral `Escalation:` line when warranted, and `verifier` (or a shell-capable caller) executes probes without mutating repo/git state (disposable `$TMPDIR` allowed) and reports outcomes separately from `0`/`1`/`2` suite receipts

#### Scenario: Architect, simplifier, and builder uphold decisive, balanced, and non-silent-fallback standards

- **WHEN** `architect`, `simplifier`, or `builder` operates on a repository task or is validated by `evals/<role>/evals.json`
- **THEN** `architect` grounds existing patterns in `file:line` references, commits decisively with explicit tradeoffs, and checks operational failure modes (runtime quirks, caller incentives, non-target-harness assumptions); `simplifier` preserves clarity over brevity (refusing dense one-liners, nested ternaries, or merging distinct concerns just to lower LOC); and `builder` avoids unrequested silent fallbacks while testing observable contracts and negative/boundary cases

### Requirement: Fail-safe AGY pro critic default with objective caller-side escalation rules

`rules/agy-orchestration.md` SHALL separate `/swarm` from `/teamwork` across the tier table and fan-out guidance, deduplicate universal packet fields from `rules/role-routing.md`, require lean AGY critic packets with inlined verified host facts, keep `agents/critic.md` frontmatter at `inherit` while directing `Model="pro"` by default on routine reviews, and define proactive plus 3 objective caller-side `Model="inherit"` escalation triggers (`<= 1` pass) with anti-shopping guardrails.

#### Scenario: Caller applies fail-safe Model="pro" default and objective escalation without verdict shopping

- **WHEN** an AGY main agent or subagent invokes `critic` via `invoke_subagent`
- **THEN** `rules/orchestration.md` directs `Model="pro"` by default on routine single-pass reviews and `Model="inherit"` up front on high-blast-radius kernels/contracts/proofs/trust boundaries, and escalates at most one fresh `Model="inherit"` pass only on (1) structural/factual breakdown (missing anchors, fabricated symbols, or `Checked:` omitting/contradicting receipts/checklist), (2) an explicit `critic` `Escalation:` flag, or (3) a Round-2 semantic tie-breaker on a `blocking` finding—forwarding verbatim `pro` findings plus counter-evidence neutrally without silently dropping unrefuted blockers or escalating isolated disproved routine probes
