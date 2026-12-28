#!/usr/bin/env bash
# Template: copy to .apm/skills/<name>/scripts/update.sh and fill in BASE_URL, SITE_URL, and DOCS.
# Note: .apm/ is excluded from Biome formatting in root biome.json.

set -euo pipefail

BASE_URL='https://raw.githubusercontent.com/<org>/<repo>/main/docs'
SITE_URL='https://example.dev'
DOCS=(
  'topic-one.md:path/to/topic-one.md'
  'topic-two.md:path/to/topic-two.md'
)

skill_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
refs_dir="$skill_dir/references"

tmpdir=$(mktemp -d)
trap 'rm -rf -- "$tmpdir"' EXIT

for entry in "${DOCS[@]}"; do
  dest=${entry%%:*}
  src=${entry#*:}
  curl -fsSL "$BASE_URL/$src" -o "$tmpdir/$dest.raw"
  test -s "$tmpdir/$dest.raw"
  sed "s|](/\\([^/]\\)|](${SITE_URL}/\\1|g" "$tmpdir/$dest.raw" > "$tmpdir/$dest"
done

mkdir -p "$refs_dir"
for entry in "${DOCS[@]}"; do
  dest=${entry%%:*}
  install -m 644 "$tmpdir/$dest" "$refs_dir/$dest"
done
