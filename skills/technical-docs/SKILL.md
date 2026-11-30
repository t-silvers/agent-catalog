---
name: technical-docs
description: Use when writing, structuring, auditing, or rewriting user- or developer-facing technical documentation (README, quickstart, tutorial, how-to, concept, reference, troubleshooting, runbook, changelog, release notes). Do not use for OSS community/governance files (CONTRIBUTING, SECURITY, Code of Conduct), full legacy-codebase doc reconstruction campaigns, ADRs, AGENTS.md, or OpenSpec specs/changes.
metadata:
  author: t-silvers
  version: "0.1.0"
---

# Technical Documentation Authoring & Audits

Author, organize, audit, and tighten human-facing software documentation by combining **Diátaxis** information architecture, distilled MIT-0 structures from **The Good Docs Project (TGDP)**, **Google Developer Documentation Style Guide** mechanics, **Keep a Changelog**, and code-first truth grounding.

## Core Policies

1. **Detect repository posture before choosing sections.** Inspect `LICENSE` (or `UNLICENSED`), manifest privacy fields (`package.json`, `pyproject.toml`, `apm.yml`), and existing `CONTRIBUTING.md` before drafting—ask when ambiguous:
   - **Personal / internal posture:** Write for future-you or an internal operator. Keep `README.md` terse (purpose, prerequisites, quick bootstrap/commands, directory layout, categorized `docs/` links). Omit badge walls, "How to Contribute", Code of Conduct, community support sections, issue templates, and unrequested `CHANGELOG.md` or release-note theater.
   - **Public OSS posture:** Write for external readers evaluating or adopting the project with zero insider context. Include problem framing, installation/quickstart, compatibility expectations, license statement, and links to dedicated community files (without pasting full governance policies into `README.md`).
2. **Enforce one Diátaxis job per page.** Classify every page into exactly one quadrant—**Tutorial** (learning), **How-to** (task), **Reference** (facts), or **Explanation** (understanding)—plus entry/operational wrappers (`README`, quickstart, troubleshooting, runbook, changelog/release notes). Split and cross-link rather than mixing concepts, step-by-step commands, and flag tables on one page.
3. **Prune template sections aggressively while keeping core anchors.** Use distilled TGDP section skeletons as checklists, never quotas—delete optional sections that add no value, while preserving high-signal structural anchors:
   - **How-to guides:** `Overview`, `Before you start`, bare-infinitive task headings with verb-led numbered steps chunked into sub-sections of **at most 10 steps**, and `See also`.
   - **Troubleshooting:** Explicit `Symptom`, `Cause`, and `Solution` structure with concrete recovery commands.
4. **Ground every technical claim in repository truth.** Verify commands, flags, defaults, file paths, exit codes, and outputs against actual source code, tests, schemas, or CLI `--help` before writing. Never copy unverified prose from stale docs or invent behavior; mark missing non-repo context explicitly as `**[source wanted: <what and from whom>]**`.
5. **Write crisp, direct, scannable prose.** Address the reader as `you`, use active voice and present tense, place conditions before actions, use sentence-case headings, spell out acronyms on first use per document, use descriptive kebab-case filenames matching titles, and strip AI filler ("simply", "just", "seamlessly", "leverage", "delve").
6. **Verify formatting and relative links.** Confirm every internal Markdown link resolves to an existing path and matches the repository's configured formatter/linter when present.

## Workflow

1. **Inspect repo context & posture:** Read manifests, `LICENSE`, existing `README.md`/`docs/`, CLI/task entrypoints, and `openspec/` (if present). Establish personal/internal vs. public OSS posture.
2. **Classify or audit the target:** Choose the single Diátaxis quadrant and TGDP page type (or audit existing docs for quadrant mixing, stale claims, and structural bloat—consult [references/audit-and-ia.md](references/audit-and-ia.md)).
3. **Load only the matching reference:** Open [references/page-templates.md](references/page-templates.md) for section skeletons, or [references/style-and-grounding.md](references/style-and-grounding.md) for prose/grounding rules.
4. **Verify claims against source:** Check referenced commands, options, config keys, and file paths against the codebase before drafting or rewriting.
5. **Draft, prune, and check links:** Remove filler and unneeded optional sections, ensure acronyms are expanded on first use, and verify relative Markdown links and formatting.

## Conditional OpenSpec Interface

When `openspec/` is present in the target repository:

- **No competing planning trees:** Never create `docs/product-specs/`, `docs/specs/`, `docs/rfcs/`, or `docs/exec-plans/`, and never copy `SHALL` or `WHEN`/`THEN` spec boilerplate into user docs. Translate capabilities into task-oriented prose.
- **Read-only toward `openspec/`:** You may read `openspec/specs/` to map intended capabilities, but never edit `openspec/` artifacts under this skill.
- **Code beats spec for current behavior:** Verify behavior against running code and tests first. If code and `openspec/specs/` disagree, document verified code behavior and report the drift explicitly.
- **Do not leak unshipped changes:** Ignore active `openspec/changes/<name>/` as live behavior unless explicitly executing a documentation task within that change. Use `openspec/changes/archive/` and `git log` as input for user-impact changelog/release-note entries when applicable.
- **Keep change designs separate from ADRs:** Leave change-scoped implementation rationale in `openspec/changes/*/design.md`; cross-cutting choices that outlive a single change belong in ADRs.

## Boundaries & Sibling Handoffs

- Follow `oss-community-docs` when available (otherwise draft minimal, truthful public-health files without fabricating maintainer contacts) for `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `SUPPORT.md`, `GOVERNANCE.md`, and issue/PR templates.
- Follow `legacy-codebase-docs` when available (otherwise inventory surfaces and verify code reachability before drafting) when reconstructing missing or untrusted documentation across an entire existing codebase.
- For Architecture Decision Records and deprecation RFCs, record context, decision, alternatives, and consequences concisely (or keep change-scoped design rationale inside `openspec/changes/*/design.md`).
- Follow `getsentry-agents-md` when available (otherwise keep root instructions concise and pointer-based) for `AGENTS.md` or `CLAUDE.md` agent instruction files.

## Reference Routing

Consult **only** the reference file matching your task—do not read unrelated files:

| When working on... | Read only |
| --- | --- |
| Page skeletons and section rules (`README`, quickstart, tutorial, how-to, concept, reference, troubleshooting, runbook, release notes, Keep a Changelog) | [references/page-templates.md](references/page-templates.md) |
| Editorial mechanics (voice, tense, procedures, headings, acronyms, word list, anti-AI-filler) and code-first truth/sourcing rules | [references/style-and-grounding.md](references/style-and-grounding.md) |
| Diátaxis quadrant selection, splitting tangled pages, `docs/` directory taxonomy, doc audits, and link/formatting verification | [references/audit-and-ia.md](references/audit-and-ia.md) |
