# agent-skills

Personal [APM](https://github.com/microsoft/apm) catalog for authored [Agent Skills](https://agentskills.io) and reviewed upstream skills. See [skills/README.md](skills/README.md) for the skills maintained directly in this repo.

## Catalog flow

All reusable skills—whether custom or public—pass through this catalog before reaching consumer projects. Never drop unreviewed upstream GitHub skill URLs directly into a project's `apm.yml`; review and pin them here first so every downstream project consumes a vetted, locked marketplace entry. Single-repo domain skills live directly inside that project and graduate into this catalog only if reused.

```mermaid
flowchart LR
  custom["Custom skills (skills/ + evals/)"]
  public["Public skills (skills find + SHA & license review)"]
  manifest["Catalog apm.yml"]
  index["marketplace.json (task catalog:build)"]
  proj["Project apm.yml (marketplace: agent-skills)"]
  deployed["apm.lock.yaml + .agents/skills/"]
  local["Project-specific skills (single-repo domain)"]

  custom --> manifest
  public --> manifest
  manifest --> index
  index -->|"apm install"| proj
  proj -->|"apm install --frozen"| deployed
  local --> proj
  local -. "promote if reused" .-> custom
```

## Equip a project with skills

In your target project's root, declare this GitHub repository as a marketplace in `apm.yml` and list the skills you want. APM reads the committed `marketplace.json` and locks exact Git revisions so `apm install --frozen` works on any machine or CI runner—even after you continue editing this library.

```yaml
name: my-project
version: 0.1.0
targets: [antigravity, codex]
marketplaces:
  - name: agent-skills
    source: t-silvers/agent-skills
dependencies:
  apm:
    - { name: taskfile-authoring, marketplace: agent-skills }
    - { name: mise-usage, marketplace: agent-skills }
    - { name: awesome-copilot-review-and-refactor, marketplace: agent-skills }
```

Install from your project root, then commit `apm.yml`, `apm.lock.yaml`, and `.gitignore`:

```sh
apm install
```

On a fresh clone or in CI, restore the locked skills deterministically:

```sh
apm install --frozen
```

### Add or remove one skill from the library checkout

If a project already declares the `agent-skills` marketplace (or you registered it locally), you can also use the Task shortcuts from this checkout:

```sh
task browse
task install NAME=awesome-copilot-review-and-refactor PROJECT=../my-project
task uninstall NAME=awesome-copilot-review-and-refactor PROJECT=../my-project
```

For previewing unreleased local edits in another project before pushing, point `source` at your local `./apm.yml` or register it explicitly (see [docs/workflow-reference.md](docs/workflow-reference.md#local-preview-and-registration)).

## Author a library skill

1. Scaffold the runtime bundle (`skills/<name>/`) and eval dataset (`evals/<name>/`):

   ```sh
   task new NAME=my-skill
   ```

2. Edit `skills/my-skill/SKILL.md` (keep runtime bundles clean—only `SKILL.md`, `references/`, `scripts/`, `assets/`) and optionally add behavioral cases in `evals/my-skill/evals.json` (an empty `"evals": []` passes checks so new drafts are never blocked).

3. Run the focused check (validates frontmatter, relative Markdown links, and `evals.json`):

   ```sh
   task skill:check NAME=my-skill
   ```

4. Publish it in the catalog by adding it under `marketplace.packages` in `apm.yml` and regenerating `marketplace.json`:

   ```yaml
   - name: my-skill
     source: ./skills/my-skill
   ```

   ```sh
   task catalog:build
   ```

5. Optionally enroll it as a development skill in this checkout (or refresh it after edits):

   ```sh
   task dev:install NAME=my-skill
   ```

6. Format and run the full model-free gate before committing:

   ```sh
   task format
   task check
   ```

## Evaluate skills on demand (Promptfoo)

Model evaluations never run automatically during setup, hooks, `task check`, or CI. By default, `mise.toml` routes runs through `evals/cli-provider.sh` against your signed-in CLI subscriptions (`agy:gemini-3.8-flash-medium` on Google Ultra; override with `PROVIDER=codex` / `GRADER=codex` for OpenAI Pro):

```sh
# Validate all Promptfoo configs offline (zero model calls)
task eval:validate

# Run cross-skill trigger routing plus all skill A/B suites
task eval

# Run one skill's A/B suite or trigger routing individually
task eval:run NAME=mise-usage
task eval:triggers

# Override provider/grader (e.g., OpenAI Pro via codex)
task eval:run NAME=taskfile-authoring PROVIDER=codex GRADER=codex

# Inspect baseline vs with-skill outputs interactively
task eval:view
```

See [skills/my-skill-creator/references/evaluation.md](skills/my-skill-creator/references/evaluation.md) for A/B and rubric authoring guidelines.

## Maintain the library

### Setup in a fresh clone

Install and activate [mise](https://mise.jdx.dev/), then run:

```sh
mise trust
mise install task
task setup
```

`task setup` installs all tools from `mise.toml`, runs `apm install --frozen`, installs the pre-commit hook (which runs `mise exec -- task scan` on staged `skills/` edits), and runs `task doctor`.

### Catalog & reference maintenance

```sh
# List catalog entries in this checkout (or a registered alias)
task browse
task marketplace:browse NAME=other -- --offline

# Discover upstream skills (skills.sh) before reviewing and cataloging
skills find <query>

# Add a reviewed upstream skill (40-char commit SHA) and rebuild marketplace.json
task catalog:add -- https://github.com/github/awesome-copilot \
  --name awesome-copilot-review-and-refactor --subdir skills/review-and-refactor \
  --ref f10fdb8b2660ce85c98f220b2f1ca24653768a5c
task catalog:build

# Remove a catalog entry and rebuild marketplace.json
task catalog:remove NAME=awesome-copilot-review-and-refactor
task catalog:build

# Refresh offline topic references (skills/*/scripts/update.sh)
task update
```

See [docs/workflow-reference.md](docs/workflow-reference.md) for local registration, OpenSpec workflow ownership, user vs project scopes, and cutting tagged releases.
