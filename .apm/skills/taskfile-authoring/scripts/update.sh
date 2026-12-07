#!/usr/bin/env bash
# Refresh topic-split offline Go Task documentation snapshots from taskfile.dev.

set -euo pipefail

BASE_URL='https://taskfile.dev'
DOCS=(
  'agents.md:agents.md'
  'styleguide.md:docs/styleguide.md'
  'variables.md:docs/guide/variables.md'
  'environment.md:docs/guide/environment.md'
  'arguments.md:docs/guide/arguments.md'
  'required-variables.md:docs/guide/required-variables.md'
  'dependencies.md:docs/guide/dependencies.md'
  'loops.md:docs/guide/loops.md'
  'conditional-execution.md:docs/guide/conditional-execution.md'
  'errors-and-cleanup.md:docs/guide/errors-and-cleanup.md'
  'up-to-date.md:docs/guide/up-to-date.md'
  'includes.md:docs/guide/includes.md'
)

tmpdir=$(mktemp -d)
trap 'rm -rf -- "$tmpdir"' EXIT

for entry in "${DOCS[@]}"; do
  dest=${entry%%:*}
  src=${entry#*:}
  curl -fsSL "$BASE_URL/$src" -o "$tmpdir/$dest.raw"
  test -s "$tmpdir/$dest.raw"
  sed 's|](/|](https://taskfile.dev/|g' "$tmpdir/$dest.raw" > "$tmpdir/$dest"
done

mkdir -p references
for entry in "${DOCS[@]}"; do
  dest=${entry%%:*}
  install -m 644 "$tmpdir/$dest" "references/$dest"
done
