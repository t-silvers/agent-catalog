#!/usr/bin/env bash
# Refresh the official Modal CLI skill snapshot via `modal skills install --yes --no-docs`.

set -euo pipefail

tmpdir=$(mktemp -d)
trap 'rm -rf -- "$tmpdir"' EXIT

(cd "$tmpdir" && uvx --from modal modal skills install --yes --no-docs)

staged="$tmpdir/.agents/skills/modal/SKILL.md"
test -s "$staged"

sed 's|](/|](https://modal.com/|g' "$staged" > "$tmpdir/SKILL.md"
cat <<'EOF' >> "$tmpdir/SKILL.md"

# Catalog Addendum (Auth & APM)

Before configuring Modal credentials or updating this skill, read [references/auth-and-apm.md](references/auth-and-apm.md):

- Prefer `fnox` keychain-backed `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` environment variables over plaintext `~/.modal.toml`.
- Never run `modal skills update` or `modal skills install` in an APM-managed repository; refresh through the `agent-skills` catalog instead.
EOF

install -m 644 "$tmpdir/SKILL.md" SKILL.md
