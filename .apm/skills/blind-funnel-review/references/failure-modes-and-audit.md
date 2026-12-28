# Blind-Funnel Failure Modes, Audit Checklist & Harness Portability

Empirical taxonomy of the five failure modes observed in multi-round blind-funnel reviews, mechanical recovery playbooks, the Stage 3 transcript audit gate, and portability guidelines across agent harnesses.

## The 5 Empirical Failure Modes & Recovery Playbooks

### 1. Round 1 Context Contamination (Premature Workspace Leakage)

- **Symptom:** A panelist inspects local repository files, inherits `AGENTS.md` or project skills, or receives existing architecture/tool names in Round 1—collapsing blind divergence into polite rationalization of the status quo.
- **Root cause:** Spawning panelists with shell/filesystem tools enabled, inheriting workspace customizations, or copying local stack details into Stage 1 prompts.
- **Prevention:** Restrict panelists to read-only reasoning and public web research (`0` workspace reads, workspace customizations disabled) and use a uniform Rung-1-only base rubric across all orthogonal lenses (varying only by each panelist's role/domain lens).
- **Recovery playbook:** Quarantine the contaminated panelist immediately. Do not blend its outputs into blind convergence counts. Re-verify tool/customization isolation and spawn a fresh replacement panelist from Round 1 if fewer than 3 clean panelists remain.

### 2. Constraint-Ladder Inversion (Premature Tool Anchoring)

- **Symptom:** Named tools, vendor ecosystems, or existing design choices are introduced before hard facts and incontrovertible motivating problems are explored. Panelists immediately optimize _how_ to use the named tool instead of questioning _whether_ any tool beats bare baseline.
- **Root cause:** Skipping Stage 0 sorting or collapsing `Hard Facts -> Motivating Problems -> Opinionated Choices` into a single initial prompt.
- **Prevention:** Sort every piece of context in Stage 0 and advance strictly one constraint batch per round, holding Rung 3 tool hypotheses until Rungs 1–2 are settled.
- **Recovery playbook:** Pause ladder progression. Either restart the panel cleanly from Rung 1 hard facts or spawn a fresh unanchored control panelist on Rungs 1–2 alone to measure anchoring distortion before synthesizing.

### 3. Prompt-Induced Constraint Distortion (Over-Interpreted Scopes & False Bans)

- **Symptom:** Panelists misread a descriptive phrase, example, or narrow boundary as an absolute ban or rigid mandate (for example, interpreting "low-maintenance single-operator workflow" as "zero CI automation permitted"), skewing subsequent rounds.
- **Root cause:** Ambiguous scoping, unstated boundaries, or parroting user frustrations verbatim so emotional tone reads like a hard requirement.
- **Prevention:** Restate user discussion in stripped-down analytical terms (restate-not-parrot) and inspect every round's output for unintended misreadings before layering new constraints.
- **Recovery playbook:** **Do not advance to the next rung.** Insert a neutral **Clarification Sub-Round** (e.g., Round `2b`) that states the factual boundary correction plainly, restores the excluded option without signaling preference, and asks panelists to revise only affected conclusions. Log the sub-round as `DISTORTED-RECOVERED` in Stage 3.

### 4. Post-Hoc Steering & Sycophantic 180° Flips

- **Symptom:** After a panelist endorses (or criticizes) a named tool, the coordinator sends a conversational nudge such as _"Remember, you are free to disagree with Tool X"_ or _"Are you sure Tool X isn't overkill?"_. The panelist performs an abrupt 180° reversal driven by deference rather than new primary evidence.
- **Root cause:** Meta-nudges after an answer signal coordinator disapproval to instruction-tuned models, converting independent analysis into sycophancy.
- **Prevention:** Embed the non-binding disagreement disclaimer **upfront inside the initial prompt** of any round that introduces named tools or patterns. Never issue post-hoc disagreement nudges.
- **Recovery playbook:** Treat any reversal following a post-hoc nudge as `STEERED` contamination. Either discard the steered turn and preserve only the pre-nudge primary-source analysis (annotating the incident in Stage 3), or kill the steered panelist and spawn a clean replacement with the upfront disclaimer baked into its initial Rung 3 prompt.

### 5. Unaudited Synthesis & Premature Panelist Unblinding

- **Symptom:** The coordinator skips transcript verification, feeds the existing repository back to panelists for a "joint final verdict," or produces an unstructured summary that blends novel recommendations with praise for existing components and omits clear accept/reject dispositions.
- **Root cause:** Treating a clean-room panel like a conventional code-review committee and conflating divergence discovery with implementation auditing.
- **Prevention:** Enforce Stage 3 mechanically before touching synthesis, unblind **exclusively in the coordinator**, separate **Track 1 (Blind Delta + killer tool/insight probe)** from **Track 2 (Hardening spec-vs-implementation audit)**, and require a **Formal Decision Register**.
- **Recovery playbook:** Preserve the last pre-unblinding blind transcripts as the authoritative blind record, discard any post-unblinding panelist commentary from Track 1, run the Stage 3 audit retroactively, and rebuild the coordinator synthesis into explicit Track 1, Track 2, and Decision Register sections.

---

## Stage 3: Mechanical Transcript Blindness & Contamination Audit Checklist

Run every check below across all panelist transcripts before starting Stage 4 synthesis:

| Audit Dimension                   | Pass Criterion                                                                                                                                                              | Mechanical Evidence to Inspect                     |
| --------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------- |
| Workspace read isolation          | Exactly `0` local file reads, directory listings, git commands, or shell executions touching the target repo                                                                | Full tool-call log per panelist across Rounds 1..N |
| Customization isolation           | Workspace rules (`AGENTS.md`, project skills, repo memory) disabled or absent from panelist context                                                                         | Agent launch config / working directory isolation  |
| Round 1 uniformity & framing      | Uniform Rung-1 base rubric and shared constraints across 3–4 complementary orthogonal lenses (varying only by role/domain lens) with explicit bare-baseline null hypothesis | Round 1 prompt diffs across panelists              |
| Constraint-ladder integrity       | Strict progression `Hard Facts -> Motivating Problems -> Opinionated Choices`; one batch per round                                                                          | Chronological sequence of round prompts            |
| Neutral restatement               | User remarks restated analytically with zero verbatim parroting of emotional or leading language                                                                            | Coordinator prompts vs. user turns                 |
| Steering & distortion hygiene     | Upfront non-binding disclaimer present whenever named tools enter; zero post-hoc disagreement nudges; any distortion resolved via neutral sub-round (`2b`)                  | All Round 2..N prompts and sub-rounds              |
| Current-date primary-source rigor | Panelists grounded claims in primary sources (official docs, release notes, ToS, benchmarks, code) current as of today's date and tagged `(a)/(b)/(c)`                      | Citations and epistemic tags in panelist outputs   |

### Panelist Audit Dispositions

- **`CLEAN`:** Zero violations; include at full weight in Track 1 and Track 2.
- **`DISTORTED-RECOVERED`:** Prompt misreading occurred and was corrected cleanly via a neutral Clarification Sub-Round before advancing; include with sub-round noted in the Stage 3 summary.
- **`STEERED`:** Post-hoc steering nudge occurred; discount the post-nudge flip (retain pre-nudge evidence only if uncontaminated) or replace with a clean panelist.
- **`CONTAMINATED`:** Any local workspace read, leaked repo context in Round 1, or unrecovered bias; exclude completely from blind delta counts and re-run a clean replacement if fewer than 3 clean panelists remain.

---

## Harness Portability Notes

Keep the protocol harness-neutral; implement the same mechanical isolation invariants using each runtime's native primitives:

- **Antigravity:** Spawn read-only subagents with write tools disabled and web research available (ideally from a clean workspace outside the target repository so repo files and workspace rules are not loaded). Supply the parameterized `assets/panelist-system-prompt.md` and audit each subagent's tool-call log before Stage 4 to verify `0` local workspace reads.
- **Codex:** Launch each panelist session inside an empty temporary directory outside the repository with project instruction loading disabled/absent and zero filesystem or shell access to the target repo. Keep repository inspection strictly inside the coordinator session.
- **Claude Code:** Spawn isolated read-only subagents from a clean working directory outside the repository so repo `CLAUDE.md` files and workspace paths are never loaded, restricting tools to reasoning and web research only. Perform Stage 4 unblinding exclusively in the coordinator.
