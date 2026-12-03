# Proposal

## Why

An audited `Taskfile.yml` refactor in `dotfiles` exposed both orchestration latency (`critic` spending `11m 47s` across 37 reads chasing unrelated host manifests to prove a non-reproducing macOS Bash 3.2 `"$@"` hunch) and a deeper structural gap: our 5 role skills (`architect`, `builder`, `simplifier`, `critic`, `verifier`) were originally drafted as ~26–37-line slogan lists and patched reactively without adopting the cohesive, battle-tested structures of mature production roles (Anthropic's `claude-plugins-official`, DeepMind's `/teamwork`, and `obra/superpowers`). Because neither non-AGY harnesses nor Antigravity subagents/swarms in non-`/teamwork` settings can rely on `/teamwork`, our 5 portable role skills and AGY orchestration rules need a clean, unified revision—modeling Anthropic's cohesive role structures minimally adapted for our polyglot + `agent-kit` stack, rather than stacking disconnected patches.

## What Changes

- **Cohesively rewrite our 5 portable role skills (all bumped `0.1.0` → `0.2.0`, zero AGY or model-tier coupling, bounded line budgets to prevent Frankenstein bloat):**
  - **`skills/critic/SKILL.md` (`<= 60` lines, modeled on Anthropic `code-reviewer.md` + `/teamwork` static-vs-probe separation):** Packet-bounded reads (never crawling reference doc trees or unrelated host/packaging manifests not in the diff); unified **0–100 confidence gate** (`>= 80` required for `blocking`, `50–79` / unverifiable runtime hypotheses demoted to `advisory` or capped `1–3` `Verification Probes`, `< 50` / pre-existing untouched code / linter-catchable trivia dropped); **`Plans, skills & rules`** artifact lens alongside code, proofs, notebooks, and reports; receipt & test-diff anti-gaming audit; Pass-2+ fix-regression check; and one compact output schema (`Checked:`, `Verdict:`, `Blocking Findings`, `Advisory & Verification Probes`, optional harness-neutral `Escalation:`).
  - **`skills/verifier/SKILL.md` (`<= 40` lines):** Preserve no-repo-mutation verification and authorize executing `1–3` read-only or disposable-`$TMPDIR` `Verification Probes` (relying on the OS/harness sandbox for network/secret isolation, matching Antigravity's `commandExecutionPolicy: sandbox` model rather than a prose security-refusal gate), reported separately from canonical `0`/`1`/`2` suite receipts (`confirmed` / `refuted` + raw exit code + minimal output).
  - **`skills/architect/SKILL.md` (`<= 55` lines, modeled on Anthropic `code-architect.md`):** Require `file:line`-anchored pattern discovery, decisive single-path architectural choices with explicit trade-offs (not vague option menus), and an explicit **Operational Failure Modes** stress test (runtime/override quirks, caller incentives, non-target-harness assumptions).
  - **`skills/simplifier/SKILL.md` (`<= 55` lines, modeled on Anthropic `code-simplifier.md`, stripped of JS/TS/React rules):** Add Anthropic's **Maintain Balance (clarity over brevity)** guardrail forbidding dense one-liners, nested ternaries, or merging unrelated concerns just to reduce LOC, while preserving strict diff scoping and atomic `agent-kit verify` rollback.
  - **`skills/builder/SKILL.md` (`<= 40` lines, informed by Anthropic `silent-failure-hunter` & `pr-test-analyzer`):** Require explicit/justified fallbacks only (never silent upstream masking) and behavioral contract + negative/boundary-case tests over brittle implementation-detail tests.
- **Strengthen role `evals.json` & portable `rules/role-routing.md`:**
  - Add 1–2 realistic failure-mode cases to each of `evals/{architect,builder,simplifier,critic,verifier}/evals.json` (testing `< 80` runtime hunches, shallow `APPROVE`, probe exit-code separation, anti-over-simplification balance, and operational failure-mode analysis).
  - Update `rules/role-routing.md` (`<= 25` lines, zero AGY tokens): include `plans, skills & rules` in `critic` routing, specify universal `critic` packet fields (`review-bundle --role critic`, objective receipts, declared operating bar), and allow shell-capable callers to run trivial 1-line probes directly (batching into `verifier` when delegating verification or shell-isolated).
- **Add fail-safe AGY `Model="pro"` default, `/swarm` cleanup & caller-side escalation (`rules/agy-orchestration.md` + `scripts/build_agy_plugin.py`):**
  - Keep `agents/critic.md` frontmatter without `model:` (default `inherit`, avoiding fail-unsafe sentinel collision on security/kernel audits), bump `PLUGIN_MANIFEST["version"]` (`0.1.0` → `0.2.0`), fix both line 9 and line 13 of `rules/agy-orchestration.md` (`/swarm` vs. `/teamwork`), deduplicate universal packet fields from `rules/role-routing.md`, and codify `Model="pro"` default + proactive `Model="inherit"` + 3 objective caller-side escalation triggers (`<= 1` pass) with anti-shopping guardrails.
- **Add explicit anti-Frankenstein craft audit & strict verification:** Enforce per-skill line caps, run an independent craft coherence review against Anthropic's prompts and `my-skill-creator`, extend `scripts/test_build_agy_plugin.py`, run `task check`, and reinstall live via `task agy:plugin:install`.

## Capabilities

### New Capabilities

### Modified Capabilities
- `skill-consumption`: Cohesively upgrade all 5 portable role skills (Anthropic-modeled structures minimally adapted for our stack with hard line budgets and failure-mode evals), harden `rules/role-routing.md` and `rules/agy-orchestration.md` (AGY-sandbox-aligned `Verification Probes`, `/swarm` cleanup, fail-safe `Model="pro"` default with 3 objective caller-side escalation triggers), and bump compiled `agent-roles` plugin to `0.2.0`.

## Impact

- `skills/{architect,builder,simplifier,critic,verifier}/SKILL.md` and `evals/{architect,builder,simplifier,critic,verifier}/evals.json`.
- `rules/role-routing.md`, `rules/agy-orchestration.md`, `scripts/build_agy_plugin.py` (version bump only), `scripts/test_build_agy_plugin.py`.
- Generated `marketplace.json` (`task catalog:build`) and installed `~/.gemini/config/plugins/agent-roles` (`task agy:plugin:install`).
