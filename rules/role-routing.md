# Role Routing & Fast Verification

Use the matching portable role skill when the task crosses phase boundaries:

| Intent                                                 | Role         | Rule                                                                     |
| ------------------------------------------------------ | ------------ | ------------------------------------------------------------------------ |
| Open-ended design, boundary, or migration contract     | `architect`  | Read-only; lock interfaces & checks before editing.                      |
| Implementing features, fixes, or tests                 | `builder`    | Keep diffs cohesive; no silent error swallowing or weakened checks.      |
| Post-green diff cleanup and complexity reduction       | `simplifier` | Diff-scoped only after tests pass; revert on any regression.             |
| Independent review of diff, proof, notebook, or report | `critic`     | Strictly read-only; emit line-anchored `blocking` vs `advisory` verdict. |
| Running checks and classifying `0`/`1`/`2` receipts    | `verifier`   | Never edit code; halt retries immediately on exit `2` breach.            |

- Prefer `agent-kit verify` when `.harness/verify.toml` (or `agent-kit`) is available; run `agent-kit init --local-only` to bootstrap verification without dirtying tracked files.
- Before handing a diff to `critic` or the user, generate a bounded packet with `agent-kit review-bundle --role critic`.
