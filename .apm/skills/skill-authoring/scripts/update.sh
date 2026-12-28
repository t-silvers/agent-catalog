#!/usr/bin/env bash
# Refresh topic-split offline Agent Skills and OpenAI skill-creator docs.

set -euo pipefail

AGENTSKILLS_BASE='https://raw.githubusercontent.com/agentskills/agentskills/main/docs'
AGENTSKILLS_DOCS=(
  'specification.md:specification.mdx'
  'best-practices.md:skill-creation/best-practices.mdx'
  'evaluating-skills.md:skill-creation/evaluating-skills.mdx'
  'optimizing-descriptions.md:skill-creation/optimizing-descriptions.mdx'
  'using-scripts.md:skill-creation/using-scripts.mdx'
)
OPENAI_URL='https://raw.githubusercontent.com/openai/skills/main/skills/.system/skill-creator/SKILL.md'

skill_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
refs_dir="$skill_dir/references"

tmpdir=$(mktemp -d)
trap 'rm -rf -- "$tmpdir"' EXIT

for entry in "${AGENTSKILLS_DOCS[@]}"; do
  dest=${entry%%:*}
  src=${entry#*:}
  curl -fsSL "$AGENTSKILLS_BASE/$src" -o "$tmpdir/$dest.raw"
  test -s "$tmpdir/$dest.raw"
  sed 's|](/\([^/]\)|](https://agentskills.io/\1|g' "$tmpdir/$dest.raw" > "$tmpdir/$dest"
done

curl -fsSL "$OPENAI_URL" -o "$tmpdir/openai-skill-creator.md"
test -s "$tmpdir/openai-skill-creator.md"

mkdir -p "$refs_dir"
for entry in "${AGENTSKILLS_DOCS[@]}"; do
  dest=${entry%%:*}
  install -m 644 "$tmpdir/$dest" "$refs_dir/$dest"
done
install -m 644 "$tmpdir/openai-skill-creator.md" "$refs_dir/openai-skill-creator.md"
