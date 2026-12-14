---
name: repo-doctor
description: Use when auditing or retrofitting an existing or legacy repository onto the modern mise, uv, ruff, ty, Go Task, and reusable-CI foundation (plus Biome for config-heavy or JS/TS repos). Do not use for greenfield scaffolding from project-templates or routine single-feature edits in already-aligned repos.
metadata:
  author: t-silvers
  version: "0.2.0"
---

# Repo Doctor (Pull-on-Reopen Legacy Retrofit)

Modernize dormant or legacy repositories (PyScaffold, `setup.cfg`/`tox.ini`, ad-hoc `mise.toml`, non-Python ops repos) onto the current foundation toolchain cleanly, without clobbering uncommitted history, breaking runtime APIs, or leaking secrets and machine-local paths into public repositories.

## Retrofit Protocol (Execute Strictly in Order)

### Step 0 — Remote, Tag & Working-Tree Preflight (Non-Negotiable)

Run read-only git checks **before modifying a single file**:

1. Inspect `git status --ignored -s`, `git fetch --dry-run` (or `git ls-remote origin HEAD`), `git log --oneline -n 5`, and `git tag --sort=-v:refname`.
2. **Halt and ask the user** if any of the following hold:
   - Local `HEAD` is behind or diverged from `origin/HEAD` (never retrofit a stale or force-pushed local checkout blindly; preserve diverged local commits on a local backup branch before syncing if approved).
   - Untracked competing infra/policy files exist (`mise.toml`, `pyproject.toml`, `AGENTS.md`, `.agents/`, `openspec/`), because overwriting untracked files has no git undo net.
3. **Version-floor guard:** When migrating `setuptools_scm` to static Hatchling `version`, read existing git tags so `version` never regresses below an already-tagged pre-v1 release (e.g., existing `v0.3` tag → `version = "0.3.0"`, staying pre-v1 `0.x.y`).
4. Never push, tag, or flip visibility on a public repository without explicit post-review user approval.

### Step 1 — Public vs. Private Agent-File Boundary

Keep public repos clean and decoupled by default (a guiding principle, not a hard ban: repos may commit self-contained `AGENTS.md` or `openspec/` when useful, provided core builds/CI stay decoupled and zero secrets, machine-local paths, or private-store references enter tracked files):

- **Repos without committed agent files:** Scope `[tool.ruff] include = ["src/**/*.py", "tests/**/*.py"]` (plus explicit `biome.json` `files.includes` if the repo uses Biome) so contributors can keep untracked local `AGENTS.md`/`.agents/` without breaking lint or polluting public history.
- **Repos opting into committed agent/OpenSpec/APM files:** Add `extend-exclude = [".agents", "openspec"]` under `[tool.ruff]`, configure `[tool.ty.src]` with either explicit `include = ["src", "tests"]` or `exclude = [".agents", "openspec", "docs"]`, gitignore `.agents/skills/`, `.apm-local/`, and `apm_modules/`, and mark `apm.lock.yaml linguist-generated=true` in `.gitattributes`. When Biome is present, never set `vcs.useIgnoreFile: true` and exclude `"!!.agents"`, `"!!.apm-local"`, `"!!apm_modules"`, `"!!.beads"`, and `"!!openspec"` so Biome 2's Markdown formatter never flattens YAML frontmatter or drifts `apm audit --ci`.

### Step 2 — AST Import Audit & Import-to-PyPI Mapping

Never copy `install_requires` blindly from legacy `setup.cfg`—legacy manifests routinely omit runtime dependencies or list wrong PyPI distribution names.

1. Parse AST third-party imports across `src/` and `tests/` and diff against existing declarations (and run `deptry .` when available to catch unused or undeclared dependencies).
2. Map import names to actual PyPI distributions (e.g., `github` → `PyGithub`, `yaml` → `PyYAML`, `sklearn` → `scikit-learn`, `cv2` → `opencv-python`, `PIL` → `Pillow`).
3. Put test-only imports (e.g., `pytest`, `tqdm`) in `[dependency-groups] dev`.

### Step 3 — Merge Configs & Clean Stale Packaging Metadata

- **CI overlay collision guard:** Use `copier copy --defaults gh:t-silvers/project-templates <repo-dir> -d template=github` **only** when neither `.github/workflows/ci.yml` nor `.gitattributes` exists; otherwise merge manually (never run Copier `--skip-if-exists` over shared existing files like `Taskfile.yml`, `.gitignore`, or `pyproject.toml`). Treat `renovate.json` as opt-in rather than default boilerplate.
- **Merge, never overwrite `.gitattributes`:** Append Taskfile Linguist attributes (`Taskfile.yml linguist-detectable=true`, `Taskfile.*.yml linguist-detectable=true`, `taskfiles/**/*.yml linguist-detectable=true`) while preserving existing language/diff rules.
- **Update `.gitignore` cleanly:** Remove `uv.lock` exclusions (`reusable-ci.yml` gates Python setup on committed `uv.lock`) and stale `!setup.cfg` negations; add `.ruff_cache/`, `.task/`, `mise.local.toml`, and `mise.*.local.toml` while preserving domain ignores.
- **Code-health config scoping (Python repos):** When adding `.habit-hooks/config.toml` or `.jscpd.json`, exclude `tests/**`, `.venv/**`, `.agents/**`, `openspec/**`, and lockfiles (`*.lock`, `apm.lock.yaml`) so structural checks stay high-signal on `src/`.
- **Migrate PyScaffold cleanly:** Remove `setup.cfg`, `setup.py`, `tox.ini`, `.coveragerc` once replaced by Hatchling `pyproject.toml` (eliminates PyScaffold's `--cov` `addopts` breaking bare `pytest` and mixed CRLF artifacts). Check `docs/conf.py` (`importlib.metadata` works seamlessly under Hatchling) and update stale `.readthedocs.yml` Python versions if present.
- **Clean stale `.egg-info`:** Delete ignored `src/*.egg-info/` directories before `uv sync --locked` so Hatchling editable metadata is clean.

### Step 4 — `mise.toml` & Taskfile Alignment

- Follow `mise` when available (otherwise match the unlocked, exact-pinned project `mise.toml` pattern): pin `python = "3.14"`, `uv`, `ruff`, `ty`, `task`, and `"pypi:check-jsonschema"` (keep `biome` and `biome.json` only on JS/TS or config-heavy infra repos—omit Biome on standard Python repos); set `[settings.pypi] uvx = true`, `[settings.python] uv_venv_auto = "source"`, and `UV_PYTHON_PREFERENCE = "only-system"`; remove legacy `[deps.uv] auto = true`, `uv = "latest"`, and hardcoded `UV_PYTHON` templates. Add `[doctor.checks.*]` (`mise doctor project`) when the repo depends on external native libs, daemons, or auth state.
- Follow `taskfile` when available:
  - Invoke `ruff check .`, `ruff format --check .`, and `ty check` (not `ruff check src tests`) so `[tool.ruff]` `include`/`exclude` rules govern cleanly across `src/`, `tests/`, and root scripts.
  - Consolidate multi-Taskfile schema validation into root `lint` with `shopt: [globstar]` and `check-jsonschema -v --builtin-schema vendor.taskfile Taskfile.yml taskfiles/**/*.yml`.
  - Preserve established stdlib `unittest` runners (`uv run --locked python -m unittest discover -s tests -v`) rather than forcing `pytest`.
  - For repos with no `tests/` directory yet, guard `test` with Go Task `preconditions:` (`sh: test -d tests` + clear `msg:`) instead of failing with cryptic `pytest` exit code 5.
  - For repos wrapping external runtimes (`conda`/`mamba`, `Rscript`, Wolfram, Apptainer), split `task test` (`pytest -m 'not integration'`) from `task test:integration` (`pytest -m integration`).
  - For analytical report repos (`paper/` or `notebooks/`), wire Quarto + TinyTeX in `mise.toml` (when publishing manuscripts) and `uv run --locked marimo check notebooks` in `task lint`.
  - When a repo initializes or uses OpenSpec (`openspec/`), replace default `openspec init` boilerplate in `openspec/config.yaml` with real project `context:`/`rules:` and wire `openspec validate --all --strict` into `Taskfile.yml`'s `check` task.

### Step 5 — Lock, Sync & Capture Real-Venv Static Baselines

1. Run `uv lock && uv sync --locked` **before** running `ty check` (running `ty` without a synced `.venv` inflates false `import-not-found` errors).
2. Configure `[tool.ty.src]` explicitly so bare `ty check` skips `.agents/`, Sphinx `docs/conf.py`, and scratch scripts (using either `include` or `exclude` cleanly):
   - Default (`src` + clean `tests`): `[tool.ty.src] include = ["src", "tests"]` (or `exclude = [".agents", "openspec", "docs"]` when checking additional tracked root/package directories while excluding `.agents`).
   - Legacy suites with heavy negative-type contract tests or duck-typed test doubles: `[tool.ty.src] include = ["src"]` keeps `src/` strict with zero `# ty: ignore` noise in tests.
3. Configure `[tool.ruff.lint]` with **`extend-select`** (never bare `select`, which drops Ruff defaults): `["I", "UP", "B", "SIM", "E402", "B905", "PERF401", "C901", "PLR0911", "PLR0912", "PLR0913", "PLR0915", "PLC0415"]`, explicit complexity caps (`max-complexity = 15`, `max-args = 7`, `max-branches = 12`, `max-returns = 6`, `max-statements = 50`), and `per-file-ignores` on `tests/**/*.py` for complexity/lazy-import codes. Preserve legacy tested `ValueError` contracts with targeted `# noqa: TRY004` and use `__all__` (not `X as X`, which triggers `PLC0414`) for explicit re-exports.

### Step 6 — Mandatory Isolated-CWD Import & Public-API Smoke Probe

**Locking and syncing wheels does not prove runtime compatibility.** Scientific wheels resolve cleanly on Python 3.14 while unpinned upstream APIs, import-time relative paths, or missing abstract methods crash at runtime.

1. Run `python -c "import <pkg>"` from an isolated directory (e.g., `/tmp`, never the repo root) using the synced `.venv` to expose import-time filesystem/network side effects (`src/assets`, `<repo>/usr/*.db`).
2. Exercise one representative public API or CLI call and record every runtime error or deprecation warning.

### Step 7 — Choose the Legacy Ratchet Strategy Before Turning CI Green

- **Option A — Clean-Baseline Gate (small or near-green repos):** Fix runtime/import crashes, add minimal offline smoke tests if absent, resolve Ruff/`ty` issues (using targeted `# ty: ignore[incompatible-method-override]` only for genuine upstream MRO conflicts), and verify 100% green `task check` before publishing CI.
- **Option B — Baseline Ratchet (heavy legacy debt):** Stage infra alignment locally first, use targeted Ruff `per-file-ignores` while keeping `extend-select` intact, use `ty check --baseline .ty-baseline.json` (line-number-independent JSON baseline blocking regressions while burning down existing debt), and fix broken runtime/test suites before enabling strict CI on `main`.

## Verification Checklist

Confirm all applicable offline gates pass before handoff:

- `check-jsonschema` (Taskfile + opt-in Renovate when present), `mise fmt --check`, and `biome ci` (when the repo uses Biome)
- `mise doctor project` (when `[doctor]` checks are configured) and any repo-configured invariant linters
- `jactionlint` and `zizmor --offline .` (when `.github/workflows/` exists)
- `uv lock --check` and `uv sync --locked`
- Isolated-CWD import smoke check (`/tmp`)
- `task check` (or documented Option B baseline counts when intentionally deferring `src/` repairs)

## Boundary Handoffs

- Toolchain pinning and secrets: `mise`.
- `Taskfile.yml` structure and schema hygiene: `taskfile`.
- Splitting slow or external-runtime test suites and CI tiers: `test-and-ci-scoping`.
- Refactoring legacy Python contracts or analytical report pipelines: `python-clean-contracts`.
- Running structured verification receipts and probes: `verifier`.
- Equipping APM skills and bundles: `agent-catalog-manager`.
