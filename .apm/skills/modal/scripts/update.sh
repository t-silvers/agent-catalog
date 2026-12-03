#!/usr/bin/env bash
# Refresh the official Modal CLI skill snapshot via `modal skills install --yes --no-docs`.

set -euo pipefail

tmpdir=$(mktemp -d)
trap 'rm -rf -- "$tmpdir"' EXIT

(cd "$tmpdir" && uvx --from modal modal skills install --yes --no-docs)

staged="$tmpdir/.agents/skills/modal/SKILL.md"
test -s "$staged"

sed \
  -e 's|](/|](https://modal.com/|g' \
  -e 's|^Before using this skill, check that its version in the metadata is identical to `modal --version`\..*$|Before using this skill, compare its metadata version with `modal --version`. If they differ, do not mutate this file in place in an APM-managed repository; refresh the bundled snapshot via `.apm/skills/modal/scripts/update.sh` in `agent-skills` and update via APM (see [references/auth-and-apm.md](references/auth-and-apm.md)).|' \
  "$staged" > "$tmpdir/SKILL.md"

if grep -Eq 'run `modal skills (update|install)`' "$tmpdir/SKILL.md"; then
  echo "update.sh: upstream Modal SKILL.md still instructs running modal skills update/install; update the sed rewrite." >&2
  exit 1
fi
cat <<'EOF' >> "$tmpdir/SKILL.md"

# Catalog Addendum (Auth & APM)

Before configuring Modal credentials or updating this skill, read [references/auth-and-apm.md](references/auth-and-apm.md):

- Prefer `fnox` keychain-backed `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` environment variables over plaintext `~/.modal.toml`.
- Never run `modal skills update` or `modal skills install` in an APM-managed repository; refresh through the `agent-skills` catalog instead.
EOF

install -m 644 "$tmpdir/SKILL.md" SKILL.md
