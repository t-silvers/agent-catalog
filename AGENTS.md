# AGENTS.md — `agent-skills`

Personal APM catalog for authored and reviewed Agent Skills (`t-silvers/agent-skills`, private).

Do not consult archive/* tags unless explicitly asked.

## Layout

- `.apm/skills/<name>/` — Authored runtime skills (`SKILL.md`, `references/`, `scripts/`, `assets/`), including portable `roles` (`architect`, `builder`, `simplifier`, `critic`, `verifier`).
- `.apm/instructions/*.instructions.md` — Glob-scoped instructions (`lean`, `notebooks`, `reports`).
- `plugins/<bundle>/apm.yml` — Public-safe, hook-free APM meta-bundles referencing cataloged entries via `marketplace: agent-skills`.
- `apm.yml` & `marketplace.json` — Catalog manifest (`includes: auto`, `marketplace:`) and generated index (`task pack`).
- `openspec/` — Local capability specs (`openspec/specs/`) referencing store `specs`.

## Commands

- `task check` — Run `biome ci .`, `check-jsonschema`, `apm install --frozen`, `apm audit --ci`, `apm pack --check-clean`, and `openspec validate --all --strict`.
- `task format` — Format Biome-tracked YAML, JSON, and Markdown files.
- `task pack` — Regenerate `marketplace.json` from `apm.yml` (`apm pack --force`).

## Invariants

- Keep `t-silvers/agent-skills` private; keep `plugins/` and `marketplace.json` public-safe and hook-free.
- Never place `apm.yml` inside `.apm/skills/<name>/` or `SKILL.md` inside `plugins/<bundle>/`.
- Keep `.apm/` and `openspec/` excluded from `biome.json` so frontmatter Markdown is never reformatted.
