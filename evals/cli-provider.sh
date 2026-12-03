#!/usr/bin/env bash
# Promptfoo `exec:` adapter for subscription-backed CLIs (agy -> Google Ultra, codex -> OpenAI Pro).
# Usage from Promptfoo:
#   exec:/abs/path/evals/cli-provider.sh <spec>
# where <spec> is `<cli>[:<model>][@<effort>]` (e.g. `agy`, `agy:gemini-3.8-flash@medium`, `codex:gpt-5.3-codex@high`).
# Promptfoo appends: <prompt> <options-json> <context-json>.

set -euo pipefail

# Never accidentally fall back to per-token API keys.
unset GEMINI_API_KEY GOOGLE_API_KEY OPENAI_API_KEY CODEX_API_KEY
if [[ -n "${CLI_PROVIDER_SCRUB_ENV:-}" ]]; then
  IFS=',' read -r -a _extra_scrub <<< "$CLI_PROVIDER_SCRUB_ENV"
  for _var in "${_extra_scrub[@]}"; do
    if [[ "$_var" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]]; then
      unset "$_var"
    fi
  done
  unset CLI_PROVIDER_SCRUB_ENV _extra_scrub _var
fi

spec=${1:?missing provider spec (e.g. agy:gemini-3.8-flash@medium or codex)}
prompt=${2:?missing prompt argument}

effort=""
base_spec="$spec"
if [[ "$base_spec" == *@* ]]; then
  effort=${base_spec##*@}
  base_spec=${base_spec%@*}
fi

cli=${base_spec%%:*}
model=""
if [[ "$base_spec" == *:* ]]; then
  model=${base_spec#*:}
fi

# Isolate from repo .agents/skills/, AGENTS.md, and global user plugins/skills so Baseline vs With-Skill A/B runs stay clean.
real_home="${HOME:-}"
tmpdir=$(mktemp -d)
trap 'rm -rf -- "$tmpdir"' EXIT
eval_home="$tmpdir/home"
mkdir -p "$eval_home" "$tmpdir/work"
cd "$tmpdir/work"

# Prevent agent CLIs from attempting file/shell tool calls in headless text-eval mode.
eval_prompt=$'Answer directly in plain text only. Do not call any tools, read or write files, or run shell commands.\n\n'"$prompt"

case "$cli" in
  agy)
    if [[ -n "$real_home" && -d "$real_home/.gemini/antigravity-cli" ]]; then
      mkdir -p "$eval_home/.gemini"
      ln -s "$real_home/.gemini/antigravity-cli" "$eval_home/.gemini/antigravity-cli"
    fi
    args=(--disable-slash-commands --output-format text)
    if [[ -n "$model" ]]; then
      args+=(--model "$model")
    fi
    if [[ -n "$effort" ]]; then
      args+=(--effort "$effort")
    fi
    # Retry once on transient backend empty-conversation-id errors under concurrent eval runs.
    if HOME="$eval_home" agy "${args[@]}" --print="$eval_prompt" >"$tmpdir/agy.out"; then
      cat "$tmpdir/agy.out"
    else
      sleep 2
      HOME="$eval_home" exec agy "${args[@]}" --print="$eval_prompt"
    fi
    ;;
  codex)
    if [[ -n "$real_home" && -f "$real_home/.codex/auth.json" ]]; then
      mkdir -p "$eval_home/.codex"
      ln -s "$real_home/.codex/auth.json" "$eval_home/.codex/auth.json"
    fi
    args=(exec --ephemeral --sandbox read-only --skip-git-repo-check --ignore-rules --color never -o "$tmpdir/out.txt")
    if [[ -n "$model" ]]; then
      args+=(-m "$model")
    fi
    if [[ -n "$effort" ]]; then
      args+=(-c "model_reasoning_effort=$effort")
    fi
    printf '%s' "$eval_prompt" | HOME="$eval_home" codex "${args[@]}" - >/dev/null 2>&1
    cat "$tmpdir/out.txt"
    ;;
  *)
    printf 'Unsupported CLI provider: %s (expected agy[:model][@effort] or codex[:model][@effort])\n' "$spec" >&2
    exit 2
    ;;
esac
