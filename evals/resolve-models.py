#!/usr/bin/env python3
"""Zero-dependency agent-models/v1 resolver for Promptfoo skill evaluations."""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import tomllib
from collections.abc import Mapping
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "agent-models/v1"
DEFAULT_PROFILE = "skill-eval"
_TRUTHY = frozenset({"1", "true", "yes", "on"})
_ENV_VAR_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
_CLI_SPEC_RE = re.compile(r"^(agy|codex)(:|@|$)")
_ALLOWED_BILLING = frozenset({"subscription", "api", "local"})
_ALLOWED_TRANSPORT = frozenset({"cli", "api"})


class ConfigError(ValueError):
    """Raised when an agent-models/v1 config file violates schema or billing rules (exit 2)."""


class MissingTargetError(LookupError):
    """Raised when a profile, tier, model, channel, or live provider is missing (exit 3)."""


def _is_truthy(val: str | None) -> bool:
    return bool(val and val.strip().lower() in _TRUTHY)


def _xdg_user_config(env: Mapping[str, str]) -> Path:
    base = env.get("XDG_CONFIG_HOME", "").strip()
    root = Path(base).expanduser() if base else Path.home() / ".config"
    return root / "agent-models" / "config.toml"


def _find_repo_root(start: Path) -> Path:
    """Return the enclosing Git repository root, or start itself without crossing outside."""
    cur = start.resolve()
    for candidate in (cur, *cur.parents):
        if (candidate / ".git").exists():
            return candidate
    return cur


def _merge_tables(base: dict[str, Any], overlay: Mapping[str, Any]) -> dict[str, Any]:
    """Merge TOML tables recursively by key while replacing lists and leaf scalars."""
    out = dict(base)
    for key, val in overlay.items():
        if isinstance(val, Mapping) and isinstance(out.get(key), Mapping):
            out[key] = _merge_tables(dict(out[key]), val)
        else:
            out[key] = val
    return out


def _validate_layer(data: Mapping[str, Any], source: Path) -> None:
    if data.get("schema_version") != SCHEMA_VERSION:
        raise ConfigError(
            f"{source}: schema_version must be {SCHEMA_VERSION!r}, got {data.get('schema_version')!r}"
        )
    channels = data.get("channels") or {}
    if not isinstance(channels, Mapping):
        raise ConfigError(f"{source}: [channels] must be a table")
    for ch_id, ch in channels.items():
        if not isinstance(ch, Mapping):
            raise ConfigError(f"{source}: [channels.{ch_id}] must be a table")
        billing = ch.get("billing")
        if billing not in _ALLOWED_BILLING:
            raise ConfigError(f"{source}: channels.{ch_id}.billing must be one of {sorted(_ALLOWED_BILLING)}")
        transport = ch.get("transport")
        if transport not in _ALLOWED_TRANSPORT:
            raise ConfigError(
                f"{source}: channels.{ch_id}.transport must be one of {sorted(_ALLOWED_TRANSPORT)}"
            )
        if transport == "cli" and not (isinstance(ch.get("cli"), str) and ch["cli"].strip()):
            raise ConfigError(f"{source}: channels.{ch_id}.cli is required when transport = 'cli'")
        for forbidden in ("api_key", "token", "secret", "password"):
            if forbidden in ch:
                raise ConfigError(f"{source}: channels.{ch_id}.{forbidden} is forbidden; use secret_env")
        if billing == "subscription":
            scrub = ch.get("scrub_env")
            if not isinstance(scrub, list) or not scrub or not all(
                isinstance(k, str) and _ENV_VAR_RE.fullmatch(k) for k in scrub
            ):
                raise ConfigError(
                    f"{source}: channels.{ch_id}.scrub_env must be a non-empty list of env var names"
                )
        if billing == "api" and ch.get("auth_strategy", "env-api-key") != "none":
            secret_env = ch.get("secret_env")
            if not isinstance(secret_env, str) or not _ENV_VAR_RE.fullmatch(secret_env):
                raise ConfigError(
                    f"{source}: channels.{ch_id}.secret_env must be an env var name (e.g. ANTHROPIC_API_KEY)"
                )

    profiles = data.get("profiles") or {}
    if not isinstance(profiles, Mapping):
        raise ConfigError(f"{source}: [profiles] must be a table")
    for pname, prof in profiles.items():
        if not isinstance(prof, Mapping):
            raise ConfigError(f"{source}: [profiles.{pname}] must be a table")
        if prof.get("kind") == "eval" and prof.get("fallback", "never") != "never":
            raise ConfigError(f"{source}: profiles.{pname} (kind='eval') must not set fallback={prof.get('fallback')!r}")


def load_layered_config(
    *,
    repo_root: Path,
    env: Mapping[str, str],
    explicit_config: str | None = None,
    config_only: bool = False,
) -> tuple[dict[str, Any], list[str]]:
    """Load and merge agent-models/v1 layers without walking past repo_root."""
    paths: list[Path] = []
    skip_user = config_only or _is_truthy(env.get("AGENT_MODELS_NO_USER_CONFIG"))
    if not skip_user:
        user_cfg = _xdg_user_config(env)
        if user_cfg.is_file():
            paths.append(user_cfg)

    for local_name in (".agent-models.toml", ".agent-models.local.toml"):
        cand = repo_root / local_name
        if cand.is_file():
            paths.append(cand)

    raw_overlay = explicit_config if explicit_config is not None else env.get("AGENT_MODELS_CONFIG", "")
    if raw_overlay and raw_overlay.strip():
        for entry in raw_overlay.split(os.pathsep):
            item = entry.strip()
            if not item:
                continue
            ov_path = Path(item).expanduser()
            if not ov_path.is_file():
                raise ConfigError(f"Explicit model config file not found: {ov_path}")
            paths.append(ov_path.resolve())

    merged: dict[str, Any] = {}
    sources: list[str] = []
    for path in paths:
        try:
            doc = tomllib.loads(path.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError) as exc:
            raise ConfigError(f"Failed parsing {path}: {exc}") from exc
        _validate_layer(doc, path)
        merged = _merge_tables(merged, doc)
        sources.append(str(path))
    return merged, sources


def _format_raw_override(spec: str, cli_provider_path: Path) -> str:
    cleaned = spec.strip()
    if _CLI_SPEC_RE.match(cleaned):
        return f"exec:{cli_provider_path} {cleaned}"
    return cleaned


def _resolve_target(
    ref: Any,
    merged: Mapping[str, Any],
    cli_provider_path: Path,
) -> tuple[str, dict[str, Any]]:
    tiers = merged.get("tiers") or {}
    models = merged.get("models") or {}
    channels = merged.get("channels") or {}

    if isinstance(ref, str) and ref.startswith("tier:"):
        tier_name = ref.removeprefix("tier:")
        if tier_name not in tiers or not isinstance(tiers[tier_name], Mapping):
            raise MissingTargetError(f"Tier {tier_name!r} is not defined in loaded agent-models config")
        target = dict(tiers[tier_name])
    elif isinstance(ref, Mapping):
        target = dict(ref)
    else:
        raise ConfigError(f"Invalid target reference: {ref!r}")

    model_id = target.get("model")
    channel_id = target.get("channel")
    if model_id not in models or not isinstance(models[model_id], Mapping):
        raise MissingTargetError(f"Model {model_id!r} is not defined in loaded agent-models config")
    if channel_id not in channels or not isinstance(channels[channel_id], Mapping):
        raise MissingTargetError(f"Channel {channel_id!r} is not defined in loaded agent-models config")

    model = models[model_id]
    channel = channels[channel_id]
    declared_channels = model.get("channels") or []
    channel_ids = model.get("channel_ids") or {}
    if channel_id not in declared_channels or channel_id not in channel_ids:
        raise ConfigError(f"Model {model_id!r} does not declare channel_ids mapping for channel {channel_id!r}")

    slug = str(channel_ids[channel_id]).strip()
    defaults = model.get("default_settings") if isinstance(model.get("default_settings"), Mapping) else {}
    effort = (
        target.get("effort")
        or target.get("reasoning_effort")
        or defaults.get("effort")
        or defaults.get("reasoning_effort")
    )

    if channel.get("transport") == "cli" and channel.get("cli") in ("agy", "codex"):
        cli_name = str(channel["cli"])
        spec = f"{cli_name}:{slug}" + (f"@{effort}" if effort else "")
        provider_arg = f"exec:{cli_provider_path} {spec}"
    else:
        provider_arg = slug
    return provider_arg, dict(channel)


def resolve_for_promptfoo(
    *,
    role: str,
    repo_root: Path,
    cli_provider_path: Path,
    env: Mapping[str, str],
    profile_name: str | None = None,
    provider_override: str | None = None,
    grader_override: str | None = None,
    explicit_config: str | None = None,
    config_only: bool = False,
) -> dict[str, Any]:
    merged, sources = load_layered_config(
        repo_root=repo_root,
        env=env,
        explicit_config=explicit_config,
        config_only=config_only,
    )
    eff_profile = (profile_name or env.get("AGENT_MODELS_PROFILE") or DEFAULT_PROFILE).strip()
    eff_provider = (provider_override if provider_override else env.get("EVAL_PROVIDER", "")).strip()
    eff_grader = (grader_override if grader_override else env.get("EVAL_GRADER", "")).strip()

    profiles = merged.get("profiles") or {}
    profile = profiles.get(eff_profile) if isinstance(profiles, Mapping) else None

    providers: list[str] = []
    active_channels: list[dict[str, Any]] = []
    grader: str | None = None

    if eff_provider:
        providers = [_format_raw_override(p, cli_provider_path) for p in eff_provider.split(",") if p.strip()]
    else:
        if not isinstance(profile, Mapping):
            raise MissingTargetError(
                f"No model provider configured for profile {eff_profile!r} (role {role!r}). "
                "Pass PROVIDER=<spec> (e.g. PROVIDER=agy:gemini-3.8-flash@medium) "
                "or configure ~/.config/agent-models/config.toml / AGENT_MODELS_CONFIG."
            )
        field = "triggers" if role == "triggers" else "providers"
        raw_targets = profile.get(field)
        if not raw_targets and role == "triggers":
            raw_targets = profile.get("providers")
        if not isinstance(raw_targets, list) or not raw_targets:
            raise MissingTargetError(
                f"Profile {eff_profile!r} defines no {field!r} targets for role {role!r}."
            )
        for item in raw_targets:
            arg, ch = _resolve_target(item, merged, cli_provider_path)
            providers.append(arg)
            active_channels.append(ch)

    if role == "eval":
        if eff_grader:
            grader = _format_raw_override(eff_grader, cli_provider_path)
        elif isinstance(profile, Mapping) and profile.get("grader") is not None:
            grader, ch = _resolve_target(profile["grader"], merged, cli_provider_path)
            active_channels.append(ch)

    concurrencies: list[int] = []
    if isinstance(profile, Mapping) and isinstance(profile.get("max_concurrency"), int):
        concurrencies.append(profile["max_concurrency"])
    for ch in active_channels:
        if isinstance(ch.get("max_concurrency"), int):
            concurrencies.append(ch["max_concurrency"])
    max_concurrency = min(concurrencies) if concurrencies else None

    scrub_env = sorted(
        {
            var
            for ch in active_channels
            if ch.get("billing") == "subscription"
            for var in (ch.get("scrub_env") or [])
        }
    )
    billing_modes = sorted({str(ch["billing"]) for ch in active_channels if "billing" in ch})

    return {
        "profile": eff_profile,
        "role": role,
        "providers": providers,
        "grader": grader,
        "max_concurrency": max_concurrency,
        "scrub_env": scrub_env,
        "billing_modes": billing_modes,
        "sources": sources,
    }


def build_promptfoo_command(
    resolved: Mapping[str, Any],
    *,
    config_file: str,
    extra_args: list[str] | None = None,
) -> tuple[list[str], dict[str, str]]:
    """Build exact `promptfoo eval` argv and child env additions from resolved output."""
    cmd = ["promptfoo", "eval", "-c", config_file]
    if providers := resolved.get("providers"):
        cmd.extend(["--providers", *providers])
    if grader := resolved.get("grader"):
        cmd.extend(["--grader", grader])
    if (conc := resolved.get("max_concurrency")) is not None:
        cmd.extend(["-j", str(conc)])
    if extra_args:
        cmd.extend(extra_args)
    env_updates: dict[str, str] = {}
    if scrub := resolved.get("scrub_env"):
        env_updates["CLI_PROVIDER_SCRUB_ENV"] = ",".join(scrub)
    return cmd, env_updates


def _extract_cli_exec_targets(resolved: Mapping[str, Any], extra_args: list[str] | None = None) -> list[str]:
    candidates: list[str] = list(resolved.get("providers") or [])
    if grader := resolved.get("grader"):
        candidates.append(str(grader))
    args = list(extra_args or [])
    idx = 0
    while idx < len(args):
        arg = args[idx]
        if arg in ("-r", "--providers") and idx + 1 < len(args):
            idx += 1
            while idx < len(args) and not args[idx].startswith("-"):
                candidates.append(args[idx])
                idx += 1
            continue
        if arg.startswith("--providers="):
            candidates.append(arg.split("=", 1)[1])
        idx += 1
    seen: set[str] = set()
    unique: list[str] = []
    for target in candidates:
        cleaned = str(target).strip()
        if cleaned.startswith("exec:") and cleaned not in seen:
            seen.add(cleaned)
            unique.append(cleaned)
    return unique


def preflight_targets(
    resolved: Mapping[str, Any],
    *,
    env: Mapping[str, str] | None = None,
    extra_args: list[str] | None = None,
    timeout: int = 60,
) -> tuple[bool, list[str]]:
    """Run a 1-call smoke check on each unique resolved `exec:` CLI provider/grader."""
    targets = _extract_cli_exec_targets(resolved, extra_args=extra_args)
    if not targets:
        return True, []
    child_env = dict(os.environ if env is None else env)
    if scrub := resolved.get("scrub_env"):
        child_env["CLI_PROVIDER_SCRUB_ENV"] = ",".join(scrub)
    errors: list[str] = []
    for target in targets:
        argv = shlex.split(target.removeprefix("exec:"))
        try:
            proc = subprocess.run(
                [*argv, "Reply with OK"],
                env=child_env,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            errors.append(f"{target}: {exc}")
            continue
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()
            errors.append(f"{target}: {detail}")
    return not errors, errors


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    extra_args: list[str] = []
    if "--" in raw_argv:
        sep = raw_argv.index("--")
        extra_args = raw_argv[sep + 1 :]
        raw_argv = raw_argv[:sep]

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--role", choices=("eval", "triggers"), required=True)
    parser.add_argument("--profile", default=None)
    parser.add_argument("--provider", default=None)
    parser.add_argument("--grader", default=None)
    parser.add_argument("--config", default=None)
    parser.add_argument("--config-only", action="store_true")
    parser.add_argument("--repo-root", default=None)
    parser.add_argument("--promptfoo-config", default=None)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true", dest="as_json", default=True)
    args = parser.parse_args(raw_argv)

    script_dir = Path(__file__).resolve().parent
    repo_root = Path(args.repo_root).resolve() if args.repo_root else _find_repo_root(script_dir.parent)
    cli_provider_path = (script_dir / "cli-provider.sh").resolve()

    cli_has_providers = any(
        arg in ("-r", "--providers") or arg.startswith("--providers=") for arg in extra_args
    )

    try:
        result = resolve_for_promptfoo(
            role=args.role,
            repo_root=repo_root,
            cli_provider_path=cli_provider_path,
            env=os.environ,
            profile_name=args.profile,
            provider_override=args.provider,
            grader_override=args.grader,
            explicit_config=args.config,
            config_only=args.config_only,
        )
    except ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except MissingTargetError as exc:
        if (args.promptfoo_config or args.preflight) and cli_has_providers:
            result = {
                "profile": args.profile or os.environ.get("AGENT_MODELS_PROFILE") or DEFAULT_PROFILE,
                "role": args.role,
                "providers": [],
                "grader": None,
                "max_concurrency": None,
                "scrub_env": [],
                "billing_modes": [],
                "sources": [],
            }
        else:
            print(f"error: {exc}", file=sys.stderr)
            return 3

    if args.preflight:
        ok, errs = preflight_targets(result, env=os.environ, extra_args=extra_args)
        if not ok:
            for err in errs:
                print(f"model preflight failed: {err}", file=sys.stderr)
            return 4
        if not args.promptfoo_config:
            return 0

    if args.promptfoo_config:
        cmd, env_updates = build_promptfoo_command(
            result, config_file=args.promptfoo_config, extra_args=extra_args
        )
        if args.dry_run:
            print(json.dumps({**result, "argv": cmd, "env_updates": env_updates}, indent=2))
            return 0
        child_env = dict(os.environ)
        child_env.update(env_updates)
        os.execvpe(cmd[0], cmd, child_env)

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
