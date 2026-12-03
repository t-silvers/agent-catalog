#!/usr/bin/env bash
# Refresh topic-split offline mise documentation snapshots from jdx/mise.

set -euo pipefail

BASE_URL='https://raw.githubusercontent.com/jdx/mise/main/docs'
DOCS=(
  'backends.md:dev-tools/backends/index.md'
  'pypi.md:dev-tools/backends/pypi.md'
  'python-uv.md:lang/python.md'
  'secrets.md:environments/secrets/index.md'
  'fnox.md:environments/secrets/fnox.md'
  'configuration.md:configuration.md'
  'mise-lock.md:dev-tools/mise-lock.md'
  'deps.md:dev-tools/deps.md'
  'ci.md:continuous-integration.md'
  'agents.md:agents.md'
  'presets.md:mise-cookbook/presets.md'
  'task-discovery.md:tasks/task-discovery.md'
)

tmpdir=$(mktemp -d)
trap 'rm -rf -- "$tmpdir"' EXIT

for entry in "${DOCS[@]}"; do
  dest=${entry%%:*}
  src=${entry#*:}
  curl -fsSL "$BASE_URL/$src" -o "$tmpdir/$dest.raw"
  test -s "$tmpdir/$dest.raw"
  sed 's|](/|](https://mise.jdx.dev/|g' "$tmpdir/$dest.raw" > "$tmpdir/$dest"
done

mkdir -p references
for entry in "${DOCS[@]}"; do
  dest=${entry%%:*}
  install -m 644 "$tmpdir/$dest" "references/$dest"
done
