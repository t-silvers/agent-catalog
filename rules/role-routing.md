# Role Routing & Fast Verification

Use the matching portable role skill when the task crosses phase boundaries:

| Intent                                                                    | Role         | Rule                                                                                      |
| ------------------------------------------------------------------------- | ------------ | ----------------------------------------------------------------------------------------- |
| Open-ended design, boundary, or migration contract                        | `architect`  | Read-only; lock interfaces, operational failure modes, & checks before editing.           |
| Implementing features, fixes, or tests                                    | `builder`    | Keep diffs cohesive; no silent fallbacks, error swallowing, or weakened checks.           |
| Post-green diff cleanup and complexity reduction                          | `simplifier` | Diff-scoped after tests pass; clarity over brevity; revert on any regression.             |
| Independent review of diff, plan, skill, rule, proof, notebook, or report | `critic`     | Strictly read-only; `>= 80` `blocking` vs `advisory` + `Verification Probes` & `Checked`. |
| Running checks, probes, and classifying `0`/`1`/`2` receipts              | `verifier`   | Never mutate repo state; report probes separately; halt retries on exit `2` breach.       |

- Prefer `agent-kit verify` when `.harness/verify.toml` (or `agent-kit`) is available; run `agent-kit init --local-only` to bootstrap verification without dirtying tracked files.
- Give `critic` a self-contained packet: `agent-kit review-bundle --role critic`, objective verification receipts (`.harness/last-verify.json` or command output), and the repo's declared `AGENTS.md` operating bar.
- Shell-capable callers may run trivial 1-line read-only or disposable-`$TMPDIR` `Verification Probes` directly (batching into `verifier` when delegating verification or shell-isolated) before treating runtime hypotheses as blockers.
