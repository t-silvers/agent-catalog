#!/usr/bin/env bash
# Template: copy to skills/<name>/scripts/update.sh and fill in BASE_URL, SITE_URL, and DOCS.
# Remember to exclude fetched snapshots in root biome.json:
#   "!skills/<name>/references/*.md" (and re-include any hand-authored reference files).

set -euo pipefail

BASE_URL='https://raw.githubusercontent.com/<org>/<repo>/main/docs'
SITE_URL='https://example.dev'
DOCS=(
  'topic-one.md:path/to/topic-one.md'
  'topic-two.md:path/to/topic-two.md'
)

tmpdir=$(mktemp -d)
trap 'rm -rf -- "$tmpdir"' EXIT

for entry in "${DOCS[@]}"; do
  dest=${entry%%:*}
  src=${entry#*:}
  curl -fsSL "$BASE_URL/$src" -o "$tmpdir/$dest.raw"
  test -s "$tmpdir/$dest.raw"
  sed "s|](/|](${SITE_URL}/|g" "$tmpdir/$dest.raw" > "$tmpdir/$dest"
done

mkdir -p references
for entry in "${DOCS[@]}"; do
  dest=${entry%%:*}
  install -m 644 "$tmpdir/$dest" "references/$dest"
done
