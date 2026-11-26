#!/usr/bin/env bash
# Promptfoo `exec:` adapter for subscription-backed CLIs (agy -> Google Ultra, codex -> OpenAI Pro).
# Usage from Promptfoo:
#   exec:/abs/path/evals/cli-provider.sh <spec>
# where <spec> is `agy`, `agy:<model>`, `codex`, or `codex:<model>`.
# Promptfoo appends: <prompt> <options-json> <context-json>.

set -euo pipefail

# Never accidentally fall back to per-token API keys.
unset GEMINI_API_KEY GOOGLE_API_KEY OPENAI_API_KEY

spec=${1:?missing provider spec (e.g. agy:gemini-3.8-flash-medium or codex)}
prompt=${2:?missing prompt argument}

cli=${spec%%:*}
model=""
if [[ "$spec" == *:* ]]; then
  model=${spec#*:}
fi

# Isolate from repo .agents/skills/ and AGENTS.md so Baseline vs With-Skill A/B runs stay clean.
tmpdir=$(mktemp -d)
trap 'rm -rf -- "$tmpdir"' EXIT
cd "$tmpdir"

# Prevent agent CLIs from attempting file/shell tool calls in headless text-eval mode.
eval_prompt=$'Answer directly in plain text only. Do not call any tools, read or write files, or run shell commands.\n\n'"$prompt"

case "$cli" in
  agy)
    args=(--disable-slash-commands --output-format text)
    if [[ -n "$model" ]]; then
      args+=(--model "$model")
    fi
    # Retry once on transient backend empty-conversation-id errors under concurrent eval runs.
    if agy "${args[@]}" --print="$eval_prompt" >"$tmpdir/agy.out"; then
      cat "$tmpdir/agy.out"
    else
      sleep 2
      exec agy "${args[@]}" --print="$eval_prompt"
    fi
    ;;
  codex)
    args=(exec --ephemeral --sandbox read-only --skip-git-repo-check --ignore-rules --color never -o "$tmpdir/out.txt")
    if [[ -n "$model" ]]; then
      args+=(-m "$model")
    fi
    printf '%s' "$eval_prompt" | codex "${args[@]}" - >/dev/null 2>&1
    cat "$tmpdir/out.txt"
    ;;
  *)
    printf 'Unsupported CLI provider: %s (expected agy[:model] or codex[:model])\n' "$spec" >&2
    exit 2
    ;;
esac
