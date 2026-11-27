---
name: oss-community-docs
description: Use when creating or auditing public open-source community, governance, and repository health files (CONTRIBUTING.md, CODE_OF_CONDUCT.md, SECURITY.md, SUPPORT.md, issue/PR templates, GOVERNANCE.md, SPDX license hygiene). Do not use for personal/private repo READMEs, product tutorials/references/runbooks, ADRs, AGENTS.md, or OpenSpec changes.
metadata:
  author: t-silvers
  version: "0.1.0"
---

# Open-Source Community & Repository Health Docs

Author and audit public open-source repository health, contribution, security, and governance files using distilled MIT-0 structures from **The Good Docs Project (TGDP)** community pack alongside standard open-source repository conventions (SPDX, GitHub community health files, and OpenSSF baseline practices).

## Core Policies

1. **Gate on public OSS posture first.** Inspect `LICENSE` (or `UNLICENSED`), package manifests (`private: true`, license metadata), git remotes, and existing community files before writing anything. If a repository declares `UNLICENSED` or appears personal/private with no stated plan to publish publicly, flag that posture and ask for explicit confirmation before creating `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, or public issue templates.
2. **Calibrate artifact set to project scale.** Match governance weight to real maintainer capacity—never dump an enterprise governance suite onto a small single-maintainer library:
   - **Small public library / CLI (lean tier):** `LICENSE` (SPDX), concise `CONTRIBUTING.md`, `SECURITY.md`, and one lightweight bug-report issue template.
   - **Active multi-contributor project (standard tier):** Add PR template, feature-request template, `CODE_OF_CONDUCT.md`, and `SUPPORT.md`.
   - **Mature org / multi-maintainer project (full tier, opt-in only):** Add `GOVERNANCE.md` and TGDP Code of Conduct response plan, incident record, and remediation record templates only when explicitly requested.
3. **Never fabricate maintainer contacts, URLs, or SLAs.** If a repository has no security email, GitHub Private Vulnerability Reporting setting, enforcement contact, support channel, or response SLA on record, insert an explicit placeholder (`**[maintainer confirmation needed: <detail>]**`) instead of inventing `security@example.com`, fake handles, or unapproved timelines.
4. **Ground contribution steps in actual repository tooling.** Verify setup, test, lint, format, and CI commands against `Taskfile.yml`, `Makefile`, `package.json`, `pyproject.toml`, `mise.toml`, or `.github/workflows/` before writing `CONTRIBUTING.md`. Link to `README.md` or `docs/` rather than duplicating installation guides.
5. **Keep `openspec/` read-only.** When `openspec/` exists in the repository, never edit OpenSpec artifacts or create competing planning directories; reference `openspec/` as a contributor workflow pointer only if the repo accepts external OpenSpec changes.

## Workflow

1. **Inspect repository posture and tooling:** Check `LICENSE`, manifests, `.github/`, task runners, CI checks, and `openspec/` (if present). Confirm public OSS intent if the repository looks personal or `UNLICENSED`.
2. **Select proportionate scope:** Choose only the files matching the project's scale and the user's request.
3. **Load only the matching reference:** Open [references/community-templates.md](references/community-templates.md) for `CONTRIBUTING.md`, issue/PR templates, and `SUPPORT.md`, or [references/governance-and-security.md](references/governance-and-security.md) for `SECURITY.md`, `CODE_OF_CONDUCT.md` (and response records), `GOVERNANCE.md`, and SPDX license hygiene.
4. **Draft grounded files and verify links:** Use verified commands, explicit placeholders for missing human contacts/policies, and check that every cross-link between `README.md` and community files resolves.

## Boundaries & Sibling Handoffs

- Follow `technical-docs` when available (otherwise keep READMEs and guides concise, Diátaxis-aligned, and verified against code) for `README.md`, quickstarts, tutorials, how-to guides, reference docs, troubleshooting, runbooks, and changelogs.
- Follow `wshobson-adr` when available (otherwise record context, decision, alternatives, and consequences concisely) for Architecture Decision Records and deprecation RFCs.
- Follow `getsentry-agents-md` when available (otherwise keep root instructions concise and pointer-based) for `AGENTS.md` or `CLAUDE.md` agent instruction files.

## Reference Routing

Consult **only** the reference file matching your task—do not read unrelated files:

| When working on... | Read only |
| --- | --- |
| `CONTRIBUTING.md`, bug-report/feature issue templates, PR templates, and `SUPPORT.md` (distilled TGDP community pack) | [references/community-templates.md](references/community-templates.md) |
| `SECURITY.md`, `CODE_OF_CONDUCT.md` (+ optional response/incident/remediation records), `GOVERNANCE.md`, and SPDX license/attribution hygiene | [references/governance-and-security.md](references/governance-and-security.md) |
