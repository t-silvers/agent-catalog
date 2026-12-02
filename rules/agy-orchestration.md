# Antigravity Multi-Agent Orchestration

Disclose the chosen tier before heavy/multi-agent work; pick the lightest tier that isolates it.

| Tier                    | Mechanism                        | Use when                          | Avoid when                   |
| ----------------------- | -------------------------------- | --------------------------------- | ---------------------------- |
| **Direct**              | Main agent / `TypeName="self"`   | `<= ~5` files, clear scope        | Multi-repo; ambiguous design |
| **Single-pass roles**   | `invoke_subagent` (native roles) | Read-only design/review/check     | Source edits; shared state   |
| **Swarm (`/teamwork`)** | `swarm{action:"add"}` + board    | Disjoint multi-repo builds        | Standalone `<= ~5` files     |
| **2-stage (`/boost`)**  | `DeepCoder` / `DeepInvestigator` | `<=1` ambiguous single-scope pass | Follow-ups, fixes, sweeps    |

- **`/boost` de-escalation:** Cap `/boost` at one high-ambiguity single-scope pass; drop to Direct or parallel `architect`/`critic`/`verifier` for verification, small fixes, or sweeps (nudge user to lighter tiers if asked).
- **Hybrid `/teamwork` & flat fan-out:** `swarm{action:"add"}` only spawns read+write `worker`s (`TypeName` cannot be set). Outside `/teamwork`, keep `<= ~5`-file edits Direct (or `invoke_subagent(TypeName="self")`); inside an active multi-repo swarm, a flat depth-1 role-bound worker (`builder`/`simplifier`/`verifier` `SKILL.md`) for a disjoint stream is fine for board visibility, while still invoking native `architect`/`critic`/`verifier` via `invoke_subagent` for read-only/verification passes. Workers never call `swarm{action:"add"}` unilaterally.
- **Self-contained packets:** `critic` (`[read_file]`) and `architect` (`[read_file, search_web]`) lack shell/dir listing (`verifier` `[read_file, run_command]` cannot edit). Inline exact paths, checklist IDs, criteria, and `agent-kit review-bundle --role critic` paths; shard multi-change/repo reviews into parallel `critic` runs (1 each).
- **Risk-proportional review depth:** Match adversarial rigor to blast radius—reserve multi-round critique for core numerical/state kernels, shared contracts, and trust/persistence boundaries; use deterministic checks + 1 single-pass `critic` (capped at `<= 2` rounds) for CLI/UI/plumbing, and inline the repo's `AGENTS.md` non-defensive/operating-envelope bar in the critic packet.
- **Watchdogs & restart audit:** Never poll short subagents (reactive wakeup is free). For runs `> 5–10 min`, set one auto-cancelling `schedule` (`DurationSeconds: 480–600`, `TimerCondition: "any"` or sender ID). After any IDE/VS Code server restart, audit `pgrep`, worktrees, transcripts, and mtimes directly, not only `manage_subagents(kill)` or cached handles.
