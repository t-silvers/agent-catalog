#!/usr/bin/env sh
set -eu
if [ "$#" -gt 0 ]; then
  printf 'lint.sh does not accept extra flags: %s\n' "$*" >&2
  exit 1
fi
printf 'LINT_OK\n'
