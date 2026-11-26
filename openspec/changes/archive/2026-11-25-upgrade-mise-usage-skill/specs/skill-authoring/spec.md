# Spec Delta

## MODIFIED Requirements

### Requirement: Skill-owned offline reference updates

`task update` SHALL discover `skills/*/scripts/update.sh` and execute each updater from its skill directory. Each skill updater SHALL fetch its upstream documentation snapshots atomically, rewrite root-relative documentation links to canonical upstream HTTPS URLs so local relative-link validation passes, and preserve previous snapshots if a download fails.

#### Scenario: Refresh the mise offline reference

- **WHEN** the maintainer runs `task update`
- **THEN** `skills/mise-usage/scripts/update.sh` fetches the configured upstream `jdx/mise/main/docs/*.md` topic pages into `skills/mise-usage/references/` atomically, rewrites VitePress root-relative links (`](/...)`) to `](https://mise.jdx.dev/...)`, and preserves previous snapshots if any download fails.
