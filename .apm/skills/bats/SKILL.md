---
name: bats
description: Use when writing, reviewing, refactoring, or linting Bats (bats-core) shell and CLI test suites (*.bats). Do not use for Python/JS/Go unit tests or general shell script authoring outside Bats tests.
metadata:
  author: t-silvers
  tags: bats
  version: "0.1.0"
---

# Bats Test Authoring

Write crisp, deterministic, black-box CLI and shell test suites with modern `bats-core` (`>= 1.11.0`), enforced by `shellcheck` and `shfmt` so tests stay lean, portable, and bug-free.

## Modern Bats Defaults & Anti-Zany Guardrails

1. **Pin a modern floor:** Start every `.bats` file with `#!/usr/bin/env bats` and `bats_require_minimum_version 1.11.0`. This unlocks native `run -0`, `run !`, `run -<code>`, `--separate-stderr`, `$BATS_TEST_TMPDIR`, and `$BATS_FILE_TMPDIR` without external helper libraries.
2. **Prefer native assertions over submodule bloat:** Use `run -0`, `run !`, `run -2`, `[ "$output" = "..." ]`, and `[[ "$output" == *"..."* ]]` directly. Do **not** vendor `bats-support` / `bats-assert` / `bats-file` submodules unless the repository already depends on them.
3. **Never write bare `! cmd` inside `@test` (`SC2314` / `SC2315`):** Bats tracks failures via `set -e` + `trap ERR`, which Bash suppresses under `!`. Always assert expected failure with `run ! <cmd>` (or fold negation inside brackets: `[ ! -e "$path" ]`, `[[ "$output" != *"bad"* ]]`).
4. **Isolate every test in `$BATS_TEST_TMPDIR`:** Never write into the repository tree, `/tmp` with fixed names, or real `$HOME`. Override `HOME="$BATS_TEST_TMPDIR/home"` when testing tools that inspect user config, and stub external binaries (`gh`, `curl`, `sbatch`) in `$BATS_TEST_TMPDIR/bin` via scoped `env PATH="$fake_bin:$PATH"`.
5. **Stay macOS + Linux portable:** Bats runs under `bash`, which may be macOS Bash 3.2. Avoid Bash 4+ syntax (`${var^^}`, `mapfile`, `declare -A`) unless the suite explicitly targets Linux Bash 4+; use `tr` and `while IFS= read -r` instead.
6. **Keep tests behavioral, fast, and deterministic:** Test observable exit codes, stdout/stderr (`--separate-stderr`), and filesystem effects—never internal variable names or brittle line numbers. Never use `sleep` loops, live network calls, or real secrets in unit `.bats` suites.
7. **Always run with failure output visible:** Invoke `bats --print-output-on-failure tests/` (and keep runs single-process by default in shared multi-agent workspaces unless the repo explicitly configures `-j`).

```bats
#!/usr/bin/env bats

bats_require_minimum_version 1.11.0

setup_file() {
  export ROOT
  ROOT="$(cd "$BATS_TEST_DIRNAME/.." && pwd)"
}

@test "cli succeeds cleanly and isolates external tools" {
  local fake_bin="$BATS_TEST_TMPDIR/bin"
  mkdir -p "$fake_bin"
  cat > "$fake_bin/curl" << 'EOF'
#!/usr/bin/env bash
printf 'ok:%s\n' "$*"
EOF
  chmod +x "$fake_bin/curl"

  run -0 --separate-stderr env PATH="$fake_bin:$PATH" "$ROOT/scripts/fetch.sh" https://example.org/a.txt
  [[ "$output" == *"ok:"* ]]
  [ -z "$stderr" ]
}

@test "cli rejects invalid input without mutating workspace" {
  run ! "$ROOT/scripts/fetch.sh" "file:///etc/passwd"
  [ ! -e "$BATS_TEST_TMPDIR/a.txt" ]
}
```

## Static Gates (Required on Every Bats Repo)

Wire both static checks into `lint` and CI alongside `bats`:

1. **ShellCheck (native Bats dialect):** Run `shellcheck tests/*.bats` **without** `-s bash` so ShellCheck auto-detects `#!/usr/bin/env bats` and enforces Bats-specific rules (`SC2314`, `SC2315`) plus standard quoting/word-splitting checks.
2. **shfmt (`-ln bats`):** Format with `shfmt -w -i 2 -ci -ln bats tests/*.bats` and check in lint/CI with `shfmt -d -i 2 -ci -ln bats tests/*.bats`.
3. **Avoid `bash -c '...'` wrappers for simple assertions:** Write pipeline captures directly (`bad=$(... || true); [ -z "$bad" ]`) to avoid noisy `SC2016` warnings or disable comments.

## Boundaries & Sibling Handoffs

- **Toolchain declarations:** Follow `mise` when available when pinning `bats`, `shellcheck`, and `shfmt` in `mise.toml`; otherwise match the repository's existing tool manager.
- **Task wiring:** Follow `taskfile` when available when adding `format`, `lint`, and `test` tasks in `Taskfile.yml`.
- **Suite scoping & CI:** Follow `test-and-ci-scoping` when available for fast-vs-integration tiering and concurrency caps.
