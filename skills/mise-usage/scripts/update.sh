#!/usr/bin/env bash
# Refresh the offline mise documentation snapshot from jdx/mise.

set -euo pipefail

candidate=$(mktemp)
trap 'rm -f -- "$candidate"' EXIT

curl -fsSL 'https://raw.githubusercontent.com/jdx/mise/main/llms.txt' -o "$candidate"
test -s "$candidate"

install -m 644 "$candidate" references/docs.md
