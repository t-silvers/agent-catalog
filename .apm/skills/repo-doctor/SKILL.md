---
name: repo-doctor
description: Use when auditing or retrofitting an existing or legacy repository onto the modern mise, uv, ruff, ty, Biome, Go Task, and reusable-CI foundation. Do not use for greenfield scaffolding from project-templates or routine single-feature edits in already-aligned repos.
metadata:
  author: t-silvers
  version: "0.1.0"
---

# Repo Doctor (Pull-on-Reopen Legacy Retrofit)

Modernize dormant or legacy repositories (PyScaffold, `setup.cfg`/`tox.ini`, ad-hoc `mise.toml`, non-Python ops repos) onto the current foundation toolchain cleanly, without clobbering uncommitted history, breaking runtime APIs, or leaking agent files into public OSS repositories.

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

Determine whether the repository commits agent support (`AGENTS.md`, `apm.yml`, `.agents/`, `openspec/`):

- **Public OSS repos without committed agent files:** Use explicit `biome.json` `files.includes` (`["Taskfile.yml", "biome.json", "renovate.json", ".github/**/*.yml", ".github/**/*.yaml"]`) and explicit `[tool.ruff] include = ["src/**/*.py", "tests/**/*.py", "pyproject.toml"]`. Contributors can then keep untracked local `AGENTS.md`/`.agents/` without breaking `biome ci`, `ruff format --check .`, or polluting public history.
- **Repos with committed agent/OpenSpec files:** Add `extend-exclude = [".agents", "openspec"]` under `[tool.ruff]`, `exclude = [".agents", "openspec", "docs"]` under `[tool.ty.src]`, and `"!!.agents"`, `"!!.apm-local"`, `"!!apm_modules"`, `"!!openspec"` in `biome.json` so Ruff 0.17 Markdown formatting and `ty` never drift APM-deployed files or fail `apm audit --ci`.

### Step 2 — AST Import Audit & Import-to-PyPI Mapping

Never copy `install_requires` blindly from legacy `setup.cfg`—legacy manifests routinely omit runtime dependencies or list wrong PyPI distribution names.

1. Parse AST third-party imports across `src/` and `tests/` and diff against existing declarations (and run `deptry .` when available to catch unused or undeclared dependencies).
2. Map import names to actual PyPI distributions (e.g., `github` → `PyGithub`, `yaml` → `PyYAML`, `sklearn` → `scikit-learn`, `cv2` → `opencv-python`, `PIL` → `Pillow`).
3. Put test-only imports (e.g., `pytest`, `tqdm`) in `[dependency-groups] dev`.

### Step 3 — Merge Configs & Clean Stale Packaging Metadata

- **Merge, never overwrite `.gitattributes`:** Append Taskfile Linguist attributes (`Taskfile.yml linguist-detectable=true`, `Taskfile.*.yml linguist-detectable=true`, `taskfiles/**/*.yml linguist-detectable=true`) while preserving existing language/diff rules (e.g., Mathematica `*.wls`).
- **Update `.gitignore` cleanly:** Remove `uv.lock` exclusions (`reusable-ci.yml` gates Python setup on committed `uv.lock`) and stale `!setup.cfg` negations; add `.ruff_cache/` and `.task/` while preserving domain ignores.
- **Migrate PyScaffold cleanly:** Remove `setup.cfg`, `setup.py`, `tox.ini`, `.coveragerc` once replaced by Hatchling `pyproject.toml` (eliminates PyScaffold's `--cov` `addopts` breaking bare `pytest` and mixed CRLF artifacts). Check `docs/conf.py` (`importlib.metadata` works seamlessly under Hatchling) and update stale `.readthedocs.yml` Python versions if present.
- **Clean stale `.egg-info`:** Delete ignored `src/*.egg-info/` directories before `uv sync --locked` so Hatchling editable metadata is clean.

### Step 4 — `mise.toml` & Taskfile Alignment

- Follow `mise` when available (otherwise match the foundation pinned-tool pattern): pin `python = "3.14"`, `uv`, `ruff`, `ty`, `biome`, `task`, `check-jsonschema`; set `uv_venv_auto = "source"` and `UV_PYTHON_PREFERENCE = "only-system"`; remove legacy `[deps.uv] auto = true`, `uv = "latest"`, and hardcoded `UV_PYTHON` templates.
- Follow `taskfile` when available:
  - Invoke `ruff check .`, `ruff format --check .`, and `ty check` (not `ruff check src tests`) so `pyproject.toml` config (`include` / `[tool.ty.src]`) is honored and `pyproject.toml` itself is checked.
  - Consolidate multi-Taskfile schema validation into root `lint` with `shopt: [globstar]` and `check-jsonschema -v --builtin-schema vendor.taskfile Taskfile.yml taskfiles/**/*.yml`.
  - Preserve established stdlib `unittest` runners (`uv run --locked python -m unittest discover -s tests -v`) rather than forcing `pytest`.
  - For repos with no `tests/` directory yet, guard `test` with Go Task `preconditions:` (`sh: test -d tests` + clear `msg:`) instead of failing with cryptic `pytest` exit code 5.
  - For repos wrapping external runtimes (`conda`/`mamba`, `Rscript`, Wolfram, Apptainer), split `task test` (`pytest -m 'not integration'`) from `task test:integration` (`pytest -m integration`).
  - When a repo initializes or uses OpenSpec (`openspec/`), replace default `openspec init` boilerplate in `openspec/config.yaml` with real project `context:`/`rules:` and wire `openspec validate --all --strict` into `Taskfile.yml`'s `check` task.

### Step 5 — Lock, Sync & Capture Real-Venv Static Baselines

1. Run `uv lock && uv sync --locked` **before** running `ty check` (running `ty` without a synced `.venv` inflates false `import-not-found` errors).
2. Configure `[tool.ty.src]` explicitly so bare `ty check` does not scan Sphinx `docs/conf.py` or scratch scripts:
   - Default (`src` + clean `tests`): `[tool.ty.src] include = ["src", "tests"]`.
   - Legacy suites with heavy negative-type contract tests or duck-typed test doubles: `[tool.ty.src] include = ["src"]` keeps `src/` strict with zero `# ty: ignore` noise in tests.
3. Keep Ruff 0.17's modern default ruleset enabled; preserve legacy tested `ValueError` contracts with targeted `# noqa: TRY004` and use `__all__` (not `X as X`, which triggers `PLC0414`) for explicit re-exports.

### Step 6 — Mandatory Isolated-CWD Import & Public-API Smoke Probe

**Locking and syncing wheels does not prove runtime compatibility.** Scientific wheels resolve cleanly on Python 3.14 while unpinned upstream APIs, import-time relative paths, or missing abstract methods crash at runtime.

1. Run `python -c "import <pkg>"` from an isolated directory (e.g., `/tmp`, never the repo root) using the synced `.venv` to expose import-time filesystem/network side effects (`src/assets`, `<repo>/usr/*.db`).
2. Exercise one representative public API or CLI call and record every runtime error or deprecation warning.

### Step 7 — Choose the Legacy Ratchet Strategy Before Turning CI Green

- **Option A — Clean-Baseline Gate (small or near-green repos):** Fix runtime/import crashes, add minimal offline smoke tests if absent, resolve Ruff/`ty` issues (using targeted `# ty: ignore[incompatible-method-override]` only for genuine upstream MRO conflicts), and verify 100% green `task check` before publishing CI.
- **Option B — Baseline Ratchet (heavy legacy debt):** Stage infra alignment locally first, or use `ty check --baseline .ty-baseline.json` (line-number-independent JSON baseline blocking regressions while burning down existing debt) and fix broken runtime/test suites before enabling strict CI on `main`.

## Verification Checklist

Confirm all applicable offline gates pass before handoff:

- `biome ci`, `check-jsonschema` (Taskfile + Renovate), `mise fmt --check`
- `jactionlint` and `zizmor --offline .` (via local workflow lint or `taskfiles` `presets:workflows:lint`)
- `uv lock --check` and `uv sync --locked`
- Isolated-CWD import smoke check (`/tmp`)
- `task check` (or documented Option B baseline counts when intentionally deferring `src/` repairs)
