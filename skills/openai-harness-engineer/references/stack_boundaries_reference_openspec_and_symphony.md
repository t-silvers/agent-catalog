# Reference: Working Alongside OpenSpec and Symphony

Load this reference when hardening a repository that also uses **OpenSpec** (`openspec/`) and/or **Symphony** (`WORKFLOW.md`). The three layers stack as **Environment (Harness) -> Intent/Change Lifecycle (OpenSpec) -> Autonomous Dispatch (Symphony)** and must not duplicate truth.

## 1. File Responsibility Split

| File / Directory                        | Owning Layer | Belongs Here                                                                                                                                                  | Does NOT Belong Here                                                                           |
| :-------------------------------------- | :----------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------ | :--------------------------------------------------------------------------------------------- |
| `AGENTS.md` (~60–100 lines)             | Repo Harness | Directory map, build/test/lint commands, universal invariants, pointers to `ARCHITECTURE.md`, `docs/`, and `openspec/`.                                       | Feature specs, active task checklists, tracker status transitions, long prose manuals.         |
| `openspec/config.yaml`                  | OpenSpec     | Planning `context`, per-artifact `rules` (`proposal`, `specs`, `design`, `tasks`), and `operations` (`apply`, `archive`) guidance.                            | Repo-wide build commands or architectural linters needed outside OpenSpec runs.                |
| `openspec/specs/` & `openspec/changes/` | OpenSpec     | Canonical capability specs and active change proposals/deltas/designs/tasks.                                                                                  | Static repo architecture maps or generic tool-setup notes.                                     |
| `WORKFLOW.md`                           | Symphony     | YAML polling/concurrency/hook config + autonomous issue lifecycle prompt (branching, PR creation, proof-of-work, tracker handoff states like `Human Review`). | Duplicated build/test instructions (point to `AGENTS.md` instead) or core architectural rules. |

---

## 2. Working Alongside OpenSpec

- **Directory substitution:** When `openspec/` is present (either local `specs/` + `changes/` or a `store:` pointer in `openspec/config.yaml`), omit `docs/product-specs/` and `docs/exec-plans/` from the OpenAI harness layout. Point `AGENTS.md` to `openspec/specs/` and `openspec/changes/` instead.
- **Avoid duplicate rules between `AGENTS.md` and `openspec/config.yaml`:**
  - Put facts **every** session needs (directory map, verification entrypoint, architecture pointers) in `AGENTS.md`.
  - Put guidance specific to **artifact authoring, apply, or archive** (e.g., "every task must end with a commit", or which custom skill to apply per task type) in `openspec/config.yaml` under `context`, `rules`, or `operations`.
- **Preserve OpenSpec's skill management:**
  - OpenSpec installs its built-in `openspec-*` skills globally (`~/.agents/skills/`) by default, or in `.agents/skills/` when `skillsScope: project` is set. Detect OpenSpec by checking for `openspec/`, not `.agents/skills/openspec-*`.
  - Never edit files inside built-in `openspec-*` folders (`openspec update` overwrites them). Put project customizations in `openspec/config.yaml`, forked schemas under `openspec/schemas/`, or separately named custom skills.
- **Pure harness changes inside an OpenSpec repo:** If a harness refactor changes no externally visible product behavior (linters, CI, docs, tooling) and is tracked as an OpenSpec change, remember that `openspec validate` rejects zero-delta changes unless `.openspec.yaml` explicitly sets `skip_specs: true`.
- **Cross-tool skill naming:** Reference skills by bare name (e.g., `openspec-apply-change`, `openai-harness-engineer`) in `AGENTS.md` and `openspec/config.yaml` so instructions work across Codex (`$name`) and Antigravity (`/name`).

---

## 3. Preparing a Repo Harness for Symphony

This skill does **not** implement Symphony daemons or write full `WORKFLOW.md` automation policies, but a Symphony-ready repo harness must satisfy four prerequisites:

1. **Deterministic per-issue workspace isolation:** Every issue runs in its own workspace directory. Ensure tests, dev servers, databases, and caches derive isolated paths/ports per worktree and never mutate shared repo-external state or collide across concurrent runs.
2. **Non-interactive, machine-readable checks:** Verification entrypoints referenced by `AGENTS.md` must exit cleanly with clear remediation output and never block on interactive prompts.
3. **Single source of truth for repo commands:** If `WORKFLOW.md` already exists, audit for duplicated build/test/lint instructions or conflicting rules between `WORKFLOW.md` and `AGENTS.md`. Keep repo mechanics in `AGENTS.md` and ticket/PR workflow steps in `WORKFLOW.md`.
4. **Credential & tracker-write boundary:** Symphony acts as a scheduler/runner and tracker reader; ticket mutations (comments, PR links, state transitions to `Human Review`) run via host-side adapter tools configured in Symphony rather than raw tokens stored in the repo. Never instruct agents in `AGENTS.md` to read or commit tracker secrets from disk.
