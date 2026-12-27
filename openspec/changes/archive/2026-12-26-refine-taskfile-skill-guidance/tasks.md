# Tasks

## 1. Rewrite `.apm/skills/taskfile/SKILL.md`

- [x] 1.1 Rewrite the posture section of `.apm/skills/taskfile/SKILL.md` to lead with the inline-shell ceiling (extract heredocs/file generators, stateful `mktemp`/`trap` sandboxes, atomic temp-file-and-move installs, and non-trivial control-flow blocks into `./scripts/*.sh`), concrete non-defensive restraint against `clean:dir`/`requires.vars.enum`/`status:`/symlink-guard wrappers around static repo paths, decluttered routine-edit/Python/`:ref:*` sub-bullets, and an updated idiomatic YAML example modeling `summary: |` with wrapped lines; verify every scenario in `Inline-shell ceiling and script extraction` and `Concise skill-craft quality bar and progressive disclosure` is explicitly covered.
- [x] 1.2 Add the `## DAG Hygiene, Offline Safety & Freshness` section covering offline/read-only verification DAG rules (no `npm ci`/`mise install` in `deps:` of `lint`/`test`/`check`/`doctor`/`build`, `.task/` vs. `clean` cache invalidation, `./node_modules/.bin/<tool>` / `npm exec --no` over bare `npx`, `mise exec --` after `mise install`), concrete `generates:` outputs + manifest `sources:` + stale-output cleanup + `run: once` limits + custom `TASK_TEMP_DIR`, `status:` (with `label:` when looped) vs. `if:` vs. idempotent commands, and public/consistent `lint:*` task API symmetry without redundant calls or duplicate compiler passes; verify all scenarios in `Offline-safe verification DAG and toolchain execution`, `Build freshness, status-vs-if, and run-once guardrails`, and `Task API symmetry and destructive-prompt accuracy` are covered.
- [x] 1.3 Update `## Style & Ordering Rules Biome Does Not Check` and `## High-Fragility Semantic Traps` to mandate `summary: |` with wrapped prose lines (~80–100 chars) contrasted with unwrapped single-line commands, accurate destructive `prompt:`/`summary:` disclosures and step ordering, and the new traps (`CLI_ARGS` + `default` dropping defaults on flags, `mvdan/sh` `trap EXIT` missing `SIGINT`/`SIGTERM` + hermetic test env isolation, root-var `requires.vars.enum` CLI override, symlink-following `> target` overwrites, and unset `{{.HOME}}`), while preserving all existing spec requirements and bumping `metadata.version` from `"0.7.0"` to `"0.8.0"`; verify `wc -l .apm/skills/taskfile/SKILL.md` is `<= 160` lines and `skills-ref validate .apm/skills/taskfile` passes (if installed).

## 2. Republish Catalog Artifacts and Verify End-to-End

- [x] 2.1 Run `task pack` and `apm install` to regenerate `marketplace.json`, deploy `.apm/skills/taskfile/SKILL.md` to `.agents/skills/taskfile/SKILL.md`, and refresh `apm.lock.yaml`; verify `diff -u .apm/skills/taskfile/SKILL.md .agents/skills/taskfile/SKILL.md` is empty.
- [x] 2.2 Run `task format`, `task check`, `task apm:check`, and `task pack:check` (including `./.github/scripts/lint-skills.py` and `openspec validate --all --strict`); verify all commands exit 0 with no public-safety, schema, Biome, or parity errors.

## Workflow follow-up

- Archive the `refine-taskfile-skill-guidance` change and sync its delta spec into `openspec/specs/taskfile-skill/spec.md` once implementation is verified.
