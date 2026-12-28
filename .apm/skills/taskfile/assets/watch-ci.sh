#!/usr/bin/env sh
# Await a GitHub Actions workflow run for a commit and print failed logs on error.
# Usage: watch-ci.sh [git-ref]
# Optional env: CI_WORKFLOW=<workflow-file-or-name> (e.g. ci.yml)

set -eu

sha="$(git rev-parse --verify "${1:-HEAD}^{commit}")"
run_id=""
i=0

while [ "$i" -lt 30 ]; do
  i=$((i + 1))
  if [ -n "${CI_WORKFLOW:-}" ]; then
    run_id="$(gh run list --commit "$sha" --workflow "$CI_WORKFLOW" --limit 1 --json databaseId --jq '.[0].databaseId // empty')"
  else
    run_id="$(gh run list --commit "$sha" --limit 1 --json databaseId --jq '.[0].databaseId // empty')"
  fi
  [ -n "$run_id" ] && break
  sleep 2
done

if [ -z "$run_id" ]; then
  echo "No GitHub Actions run found for $sha" >&2
  exit 1
fi

gh run watch "$run_id" --exit-status --compact --interval 10 || {
  gh run view "$run_id" --log-failed
  exit 1
}
