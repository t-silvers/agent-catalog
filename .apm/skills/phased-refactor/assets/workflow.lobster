name: openprose-phased-refactor
description: Cold-start OpenProse + Codex refactor with repo-scoped MCP loading, deterministic gates, Tier-3 Lobster approval pause, and read-only diff Critic.

args:
  repo:
    default: "."
  extra_repos:
    default: ""
  base_ref:
    default: "HEAD"
  prose_file:
    default: "./workflow.prose.md"
  model:
    default: "gpt-6.2-sol"
  reasoning:
    default: "max"

steps:
  - id: preflight_phase1
    cwd: "${repo}"
    run: |
      export PATH="$HOME/.local/bin:$HOME/.local/share/mise/shims:/opt/homebrew/bin:$PATH"
      python3 - "$LOBSTER_ARG_REPO" "$LOBSTER_ARG_EXTRA_REPOS" "$LOBSTER_ARG_BASE_REF" <<'PY'
      import os, subprocess, sys
      repos = [sys.argv[1]] + [r.strip() for r in sys.argv[2].split(",") if r.strip()]
      base = sys.argv[3]
      for r in repos:
          print(f"=== REPO: {r} ===")
          print(f"--- GIT LOG ({base}..HEAD) ---")
          subprocess.run(["git", "-C", r, "log", "--oneline", f"{base}..HEAD"], check=False)
          print("--- OPEN BEADS ---")
          if os.path.isdir(os.path.join(r, ".beads")):
              subprocess.run(["bd", "list", "--status", "open"], cwd=r, check=False)
          else:
              print("(no .beads initialized)")
      PY

  - id: phase1_build
    cwd: "${repo}"
    stdin: $preflight_phase1.stdout
    timeout_ms: 1800000
    run: |
      export PATH="$HOME/.local/bin:$HOME/.local/share/mise/shims:/opt/homebrew/bin:$PATH"
      PREFLIGHT="$(cat)"
      mise exec -- python3 - "$LOBSTER_ARG_REPO" "$LOBSTER_ARG_EXTRA_REPOS" "$LOBSTER_ARG_MODEL" "$LOBSTER_ARG_REASONING" "$LOBSTER_ARG_PROSE_FILE" "$PREFLIGHT" <<'PY'
      import json, os, pathlib, sys, tomllib

      def to_toml(v):
          if isinstance(v, bool):
              return "true" if v else "false"
          if isinstance(v, (int, float)):
              return str(v)
          if isinstance(v, str):
              return json.dumps(v)
          if isinstance(v, list):
              return "[" + ", ".join(to_toml(x) for x in v) + "]"
          if isinstance(v, dict):
              return "{" + ", ".join(f"{k} = {to_toml(val)}" for k, val in v.items()) + "}"
          raise TypeError(type(v))

      repo, extra_csv, model, reasoning, prose, preflight = sys.argv[1:7]
      extras = [r.strip() for r in extra_csv.split(",") if r.strip()]
      cmd = [
          "codex", "exec",
          "-C", repo,
          "-m", model,
          "-c", f'model_reasoning_effort="{reasoning}"',
          "-c", "mcp_servers.context7.startup_timeout_sec=45",
          "--approve-for-me", "--trust", "--dangerously-bypass-hook-trust",
      ]
      primary_cfg = pathlib.Path(repo) / ".codex" / "config.toml"
      seen = set(tomllib.loads(primary_cfg.read_text()).get("mcp_servers", {}).keys()) if primary_cfg.is_file() else set()
      for ex in extras:
          cmd.extend(["--add-dir", ex])
          cfg = pathlib.Path(ex) / ".codex" / "config.toml"
          if cfg.is_file():
              for name, spec in tomllib.loads(cfg.read_text()).get("mcp_servers", {}).items():
                  if name not in seen:
                      cmd.extend(["-c", f"mcp_servers.{name}={to_toml(spec)}"])
                      seen.add(name)
      prompt = f"Execute Phase 1 (phase1_build) of {prose}.\nPre-flight context (git log & open beads):\n{preflight}"
      cmd.append(prompt)
      os.execvp("codex", cmd)
      PY

  - id: gate1
    cwd: "${repo}"
    run: |
      export PATH="$HOME/.local/bin:$HOME/.local/share/mise/shims:/opt/homebrew/bin:$PATH"
      for r in "$LOBSTER_ARG_REPO" $(printf '%s' "$LOBSTER_ARG_EXTRA_REPOS" | tr ',' ' '); do
        [ -z "$r" ] && continue
        (
          cd "$r"
          MISE_ENV=dev mise exec -- task check
          plumb mise .
          plumb openspec .
          if [ -d .dlt ]; then plumb dlt .; fi
          if [ -d el/.dlt ]; then plumb dlt el/; fi
          if [ -f dbt_project.yml ]; then
            plumb dbt .
            MISE_ENV=dev mise exec -- uv run --offline --locked dbt parse --project-dir . --profiles-dir . --no-partial-parse
          fi
          if [ -f transform/dbt_project.yml ]; then
            plumb dbt transform/
            MISE_ENV=dev mise exec -- uv run --offline --locked dbt parse --project-dir transform --profiles-dir transform --no-partial-parse
          fi
          if [ -f orchestration.py ]; then
            MISE_ENV=dev mise exec -- uv run --offline --locked python -c "import dagster as dg, orchestration; dg.Definitions.validate_loadable(orchestration.defs)"
          fi
          if [ -f .habit-hooks/config.toml ]; then habit-hooks --branch "$LOBSTER_ARG_BASE_REF" < /dev/null || true; fi
        )
      done

  - id: check_tier3
    cwd: "${repo}"
    run: |
      export PATH="$HOME/.local/bin:$HOME/.local/share/mise/shims:/opt/homebrew/bin:$PATH"
      python3 - "$LOBSTER_ARG_REPO" "$LOBSTER_ARG_EXTRA_REPOS" <<'PY'
      import json, os, subprocess, sys
      repos = [sys.argv[1]] + [r.strip() for r in sys.argv[2].split(",") if r.strip()]
      all_items = []
      for r in repos:
          if os.path.isdir(os.path.join(r, ".beads")):
              out = subprocess.run(
                  ["bd", "list", "--status", "open", "--label", "tier-3-escalation", "--json"],
                  cwd=r, capture_output=True, text=True, check=False,
              ).stdout
              items = json.loads(out or "[]")
              for item in items:
                  item["repo"] = r
              all_items.extend(items)
      print(json.dumps({"has_tier3": len(all_items) > 0, "count": len(all_items), "items": all_items}))
      PY

  - id: tier3_approval
    approval: "Tier-3 escalation(s) filed in Beads. Review open tier-3-escalation beads and approve to proceed to Phase 2?"
    stdin: $check_tier3.json
    when: $check_tier3.json.has_tier3

  - id: preflight_phase2
    cwd: "${repo}"
    run: |
      export PATH="$HOME/.local/bin:$HOME/.local/share/mise/shims:/opt/homebrew/bin:$PATH"
      python3 - "$LOBSTER_ARG_REPO" "$LOBSTER_ARG_EXTRA_REPOS" "$LOBSTER_ARG_BASE_REF" <<'PY'
      import os, subprocess, sys
      repos = [sys.argv[1]] + [r.strip() for r in sys.argv[2].split(",") if r.strip()]
      base = sys.argv[3]
      for r in repos:
          print(f"=== REPO: {r} ===")
          print(f"--- GIT LOG ({base}..HEAD) ---")
          subprocess.run(["git", "-C", r, "log", "--oneline", f"{base}..HEAD"], check=False)
          print("--- OPEN BEADS ---")
          if os.path.isdir(os.path.join(r, ".beads")):
              subprocess.run(["bd", "list", "--status", "open"], cwd=r, check=False)
          else:
              print("(no .beads initialized)")
      PY

  - id: phase2_harden
    cwd: "${repo}"
    stdin: $preflight_phase2.stdout
    timeout_ms: 1800000
    run: |
      export PATH="$HOME/.local/bin:$HOME/.local/share/mise/shims:/opt/homebrew/bin:$PATH"
      PREFLIGHT="$(cat)"
      mise exec -- python3 - "$LOBSTER_ARG_REPO" "$LOBSTER_ARG_EXTRA_REPOS" "$LOBSTER_ARG_MODEL" "$LOBSTER_ARG_REASONING" "$LOBSTER_ARG_PROSE_FILE" "$PREFLIGHT" <<'PY'
      import json, os, pathlib, sys, tomllib

      def to_toml(v):
          if isinstance(v, bool):
              return "true" if v else "false"
          if isinstance(v, (int, float)):
              return str(v)
          if isinstance(v, str):
              return json.dumps(v)
          if isinstance(v, list):
              return "[" + ", ".join(to_toml(x) for x in v) + "]"
          if isinstance(v, dict):
              return "{" + ", ".join(f"{k} = {to_toml(val)}" for k, val in v.items()) + "}"
          raise TypeError(type(v))

      repo, extra_csv, model, reasoning, prose, preflight = sys.argv[1:7]
      extras = [r.strip() for r in extra_csv.split(",") if r.strip()]
      cmd = [
          "codex", "exec",
          "-C", repo,
          "-m", model,
          "-c", f'model_reasoning_effort="{reasoning}"',
          "-c", "mcp_servers.context7.startup_timeout_sec=45",
          "--approve-for-me", "--trust", "--dangerously-bypass-hook-trust",
      ]
      primary_cfg = pathlib.Path(repo) / ".codex" / "config.toml"
      seen = set(tomllib.loads(primary_cfg.read_text()).get("mcp_servers", {}).keys()) if primary_cfg.is_file() else set()
      for ex in extras:
          cmd.extend(["--add-dir", ex])
          cfg = pathlib.Path(ex) / ".codex" / "config.toml"
          if cfg.is_file():
              for name, spec in tomllib.loads(cfg.read_text()).get("mcp_servers", {}).items():
                  if name not in seen:
                      cmd.extend(["-c", f"mcp_servers.{name}={to_toml(spec)}"])
                      seen.add(name)
      prompt = f"Execute Phase 2 (phase2_harden) of {prose}.\nPre-flight context (git log & open beads):\n{preflight}"
      cmd.append(prompt)
      os.execvp("codex", cmd)
      PY

  - id: gate2
    cwd: "${repo}"
    run: |
      export PATH="$HOME/.local/bin:$HOME/.local/share/mise/shims:/opt/homebrew/bin:$PATH"
      for r in "$LOBSTER_ARG_REPO" $(printf '%s' "$LOBSTER_ARG_EXTRA_REPOS" | tr ',' ' '); do
        [ -z "$r" ] && continue
        (
          cd "$r"
          MISE_ENV=dev mise exec -- task check
          plumb mise .
          plumb openspec .
          if [ -d .dlt ]; then plumb dlt .; fi
          if [ -d el/.dlt ]; then plumb dlt el/; fi
          if [ -f dbt_project.yml ]; then
            plumb dbt .
            MISE_ENV=dev mise exec -- uv run --offline --locked dbt parse --project-dir . --profiles-dir . --no-partial-parse
          fi
          if [ -f transform/dbt_project.yml ]; then
            plumb dbt transform/
            MISE_ENV=dev mise exec -- uv run --offline --locked dbt parse --project-dir transform --profiles-dir transform --no-partial-parse
          fi
          if [ -f orchestration.py ]; then
            MISE_ENV=dev mise exec -- uv run --offline --locked python -c "import dagster as dg, orchestration; dg.Definitions.validate_loadable(orchestration.defs)"
          fi
          if [ -f .habit-hooks/config.toml ]; then habit-hooks --branch "$LOBSTER_ARG_BASE_REF" < /dev/null || true; fi
        )
      done

  - id: critic
    cwd: "${repo}"
    timeout_ms: 900000
    run: |
      export PATH="$HOME/.local/bin:$HOME/.local/share/mise/shims:/opt/homebrew/bin:$PATH"
      mise exec -- python3 - "$LOBSTER_ARG_REPO" "$LOBSTER_ARG_EXTRA_REPOS" "$LOBSTER_ARG_MODEL" "$LOBSTER_ARG_REASONING" "$LOBSTER_ARG_PROSE_FILE" "$LOBSTER_ARG_BASE_REF" <<'PY'
      import json, os, pathlib, sys, tomllib

      def to_toml(v):
          if isinstance(v, bool):
              return "true" if v else "false"
          if isinstance(v, (int, float)):
              return str(v)
          if isinstance(v, str):
              return json.dumps(v)
          if isinstance(v, list):
              return "[" + ", ".join(to_toml(x) for x in v) + "]"
          if isinstance(v, dict):
              return "{" + ", ".join(f"{k} = {to_toml(val)}" for k, val in v.items()) + "}"
          raise TypeError(type(v))

      repo, extra_csv, model, reasoning, prose, base_ref = sys.argv[1:7]
      extras = [r.strip() for r in extra_csv.split(",") if r.strip()]
      cmd = [
          "codex", "exec",
          "-C", repo,
          "-m", model,
          "-c", f'model_reasoning_effort="{reasoning}"',
          "-c", "mcp_servers.context7.startup_timeout_sec=45",
          "-s", "read-only", "--trust", "--dangerously-bypass-hook-trust",
      ]
      primary_cfg = pathlib.Path(repo) / ".codex" / "config.toml"
      seen = set(tomllib.loads(primary_cfg.read_text()).get("mcp_servers", {}).keys()) if primary_cfg.is_file() else set()
      for ex in extras:
          cfg = pathlib.Path(ex) / ".codex" / "config.toml"
          if cfg.is_file():
              for name, spec in tomllib.loads(cfg.read_text()).get("mcp_servers", {}).items():
                  if name not in seen:
                      cmd.extend(["-c", f"mcp_servers.{name}={to_toml(spec)}"])
                      seen.add(name)
      repo_list = ", ".join([repo] + extras)
      cmd.append(f"Execute Phase 3 (critic) of {prose} reviewing git diff {base_ref}..HEAD directly across: {repo_list}.")
      os.execvp("codex", cmd)
      PY

  - id: parse_verdict
    stdin: $critic.stdout
    run: |
      export PATH="$HOME/.local/bin:$HOME/.local/share/mise/shims:/opt/homebrew/bin:$PATH"
      python3 -c 'import json,sys; txt=sys.stdin.read(); first=(txt.strip().splitlines()[:1] or [""])[0].strip(); print(json.dumps({"failed": first.startswith("VERDICT: FAIL"), "verdict_line": first}))'

  - id: rework
    cwd: "${repo}"
    stdin: $critic.stdout
    when: $parse_verdict.json.failed
    timeout_ms: 1800000
    run: |
      export PATH="$HOME/.local/bin:$HOME/.local/share/mise/shims:/opt/homebrew/bin:$PATH"
      CRITIC_REPORT="$(cat)"
      mise exec -- python3 - "$LOBSTER_ARG_REPO" "$LOBSTER_ARG_EXTRA_REPOS" "$LOBSTER_ARG_MODEL" "$LOBSTER_ARG_REASONING" "$LOBSTER_ARG_PROSE_FILE" "$CRITIC_REPORT" <<'PY'
      import json, os, pathlib, sys, tomllib

      def to_toml(v):
          if isinstance(v, bool):
              return "true" if v else "false"
          if isinstance(v, (int, float)):
              return str(v)
          if isinstance(v, str):
              return json.dumps(v)
          if isinstance(v, list):
              return "[" + ", ".join(to_toml(x) for x in v) + "]"
          if isinstance(v, dict):
              return "{" + ", ".join(f"{k} = {to_toml(val)}" for k, val in v.items()) + "}"
          raise TypeError(type(v))

      repo, extra_csv, model, reasoning, prose, report = sys.argv[1:7]
      extras = [r.strip() for r in extra_csv.split(",") if r.strip()]
      cmd = [
          "codex", "exec",
          "-C", repo,
          "-m", model,
          "-c", f'model_reasoning_effort="{reasoning}"',
          "-c", "mcp_servers.context7.startup_timeout_sec=45",
          "--approve-for-me", "--trust", "--dangerously-bypass-hook-trust",
      ]
      primary_cfg = pathlib.Path(repo) / ".codex" / "config.toml"
      seen = set(tomllib.loads(primary_cfg.read_text()).get("mcp_servers", {}).keys()) if primary_cfg.is_file() else set()
      for ex in extras:
          cmd.extend(["--add-dir", ex])
          cfg = pathlib.Path(ex) / ".codex" / "config.toml"
          if cfg.is_file():
              for name, spec in tomllib.loads(cfg.read_text()).get("mcp_servers", {}).items():
                  if name not in seen:
                      cmd.extend(["-c", f"mcp_servers.{name}={to_toml(spec)}"])
                      seen.add(name)
      prompt = f"Execute Conditional Rework (rework) of {prose}.\nCritic report:\n{report}"
      cmd.append(prompt)
      os.execvp("codex", cmd)
      PY

  - id: gate3
    cwd: "${repo}"
    when: $parse_verdict.json.failed
    run: |
      export PATH="$HOME/.local/bin:$HOME/.local/share/mise/shims:/opt/homebrew/bin:$PATH"
      for r in "$LOBSTER_ARG_REPO" $(printf '%s' "$LOBSTER_ARG_EXTRA_REPOS" | tr ',' ' '); do
        [ -z "$r" ] && continue
        (
          cd "$r"
          MISE_ENV=dev mise exec -- task check
          plumb mise .
          plumb openspec .
          if [ -d .dlt ]; then plumb dlt .; fi
          if [ -d el/.dlt ]; then plumb dlt el/; fi
          if [ -f dbt_project.yml ]; then
            plumb dbt .
            MISE_ENV=dev mise exec -- uv run --offline --locked dbt parse --project-dir . --profiles-dir . --no-partial-parse
          fi
          if [ -f transform/dbt_project.yml ]; then
            plumb dbt transform/
            MISE_ENV=dev mise exec -- uv run --offline --locked dbt parse --project-dir transform --profiles-dir transform --no-partial-parse
          fi
          if [ -f orchestration.py ]; then
            MISE_ENV=dev mise exec -- uv run --offline --locked python -c "import dagster as dg, orchestration; dg.Definitions.validate_loadable(orchestration.defs)"
          fi
          if [ -f .habit-hooks/config.toml ]; then habit-hooks --branch "$LOBSTER_ARG_BASE_REF" < /dev/null || true; fi
        )
      done
