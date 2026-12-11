---
name: phased-refactor
description: Run deterministic cold-start phased brownfield refactors using Lobster (assets/workflow.lobster) and OpenProse (assets/workflow.prose.md) with Codex, repo-scoped MCPs, Beads preflight handoffs, Tier-3 approval gates, plumb/task gates, and a read-only diff Critic.
metadata:
  author: t-silvers
  version: "0.1.0"
---

# Phased Refactor (Lobster + OpenProse + Codex)

Orchestrate unattended or Tier-3-gated multi-phase refactors across a single repository or paired repositories (`repo` + `extra_repos`, e.g., code repo + companion report repo) with isolated cold-start `codex exec` phases.

## Bundled Assets

- [assets/workflow.lobster](assets/workflow.lobster): Deterministic Lobster DAG (`preflight_phase1 → phase1_build → gate1 → check_tier3 → [tier3_approval] → preflight_phase2 → phase2_harden → gate2 → critic → parse_verdict → [rework → gate3]`).
- [assets/workflow.prose.md](assets/workflow.prose.md): Declarative OpenProse phase contract (risk tiers, tool invariants, Phase 1/2/3/rework obligations, and the 8 empirical Critic probes).

## Usage

Resolve `SKILL_DIR` to the directory containing this `SKILL.md` (e.g., `~/.gemini/config/skills/phased-refactor` or `.agents/skills/phased-refactor`), then run from any shell:

```sh
# Validate DAG without executing (single repo)
lobster run --dry-run --file "$SKILL_DIR/assets/workflow.lobster" \
  --args-json "{\"repo\":\"/abs/path/to/repo\",\"base_ref\":\"main\",\"prose_file\":\"$SKILL_DIR/assets/workflow.prose.md\"}"

# Paired-repo run (primary repo loads .codex/config.toml via -C;
# extra_repos receive --add-dir + merged read-only MCPs via -c without dirtying git)
lobster run --file "$SKILL_DIR/assets/workflow.lobster" \
  --args-json "{\"repo\":\"/abs/path/to/repo\",\"extra_repos\":\"/abs/path/to/repo_report\",\"base_ref\":\"main\",\"prose_file\":\"$SKILL_DIR/assets/workflow.prose.md\"}"

# Visualize DAG and conditional approval/rework gates
lobster graph --file "$SKILL_DIR/assets/workflow.lobster" --format ascii

# Resume after a Tier-3 approval halt (open bead labeled tier-3-escalation)
lobster resume --token <token> --approve yes
```

## Multi-Repo Batch Sequencing

When refactoring a portfolio of projects (e.g., multiple paired repos in a workspace):

1. Create an isolated git worktree + branch per repo (never run directly on `main`).
2. Run `lobster run --dry-run` against each repo or pair first to validate paths, `base_ref`, and `prose_file`.
3. Execute each independent repo/pair sequentially or in isolated worktrees, collecting each run's `VERDICT:` line and any `resumeToken` from Tier-3 halts.
4. Keep agentic dev orchestration strictly in Lobster/OpenProse; data/analysis pipelines themselves must live in deterministic repo-local workflows (e.g., Dagster or `Taskfile.yml`) executable identically by a human or agent.
