# Tasks

## 1. Topic-Split Offline Documentation and Updater

- [x] 1.1 Rewrite `skills/mise-usage/scripts/update.sh` as a simple atomic bash loop fetching the 10 upstream `jdx/mise/main/docs/*.md` topic pages into `skills/mise-usage/references/` with VitePress root-relative link rewriting (`](/...)` -> `](https://mise.jdx.dev/...)`), remove obsolete `skills/mise-usage/references/docs.md`, and run `task update` to verify all 10 files download cleanly with zero broken relative links.
- [x] 1.2 Update `biome.json` to replace `!skills/mise-usage/references/docs.md` with `!skills/mise-usage/references/*.md`, and verify `biome ci .` passes without modifying fetched upstream snapshots.

## 2. Bundled Python Scaffold Asset and Opinionated `SKILL.md`

- [x] 2.1 Create executable `skills/mise-usage/assets/scaffolds/python` (mise cookbook file task with `#MISE dir="{{cwd}}"` and `#USAGE` headers installing `python` and `uv` while leaving project workflows to Go Task) and verify shell syntax with `bash -n skills/mise-usage/assets/scaffolds/python` and executable mode (`test -x`).
- [x] 2.2 Rewrite `skills/mise-usage/SKILL.md` with opinionated guidance covering read-only global config alignment (`~/.config/mise/config.toml` / `mise generate config -t .tool-versions`, permission required before mutating global config or `~/.config/mise/tasks/`), version pinning, registry-default backend policy, `fnox` + keychain vs dotenv, Go Task soft handoff + scaffold preset workflow, and the 10-doc routing table; verify frontmatter and relative links via `skills-ref validate skills/mise-usage` and `task scan`.

## 3. Behavioral A/B and Trigger Evaluations

- [x] 3.1 Create `evals/mise-usage/promptfooconfig.yaml` (`baseline` vs `with-skill`, `providers: [echo]`) with the 6 trap cases (`seed-and-pin-from-global`, `modern-python-uv-pypi`, `secrets-fnox-vs-dotenv`, `task-boundary-scaffolds`, `ci-split-and-agent-exec`, `doc-routing-selectivity`), and verify offline with `mise exec -- promptfoo validate -c evals/mise-usage/promptfooconfig.yaml`.
- [x] 3.2 Update `evals/mise-usage/evals.json` (preserving `project-local-app-mode` and adding structured cases for the 6 traps) and `evals/mise-usage/README.md`, add a negative `uv add` routing case to `evals/triggers.promptfoo.yaml`, and verify via `task skill:check NAME=mise-usage` and `mise exec -- promptfoo validate -c evals/triggers.promptfoo.yaml`.

## 4. Integration and Verification

- [x] 4.1 Refresh the dev deployment via `task dev:install NAME=mise-usage` (and rebuild `marketplace.json` via `task catalog:build` if `apm.yml` metadata changed), then run `task check` once to verify Biome, catalog, all skills, `skill-scanner`, `openspec validate --all --strict`, and `apm audit --ci` all pass.
