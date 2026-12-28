# Page Templates & Section Conventions

Distilled, agent-tuned skeletons adapted from The Good Docs Project (`gitlab.com/tgdp/templates`, MIT-0) and Keep a Changelog. Treat optional sections as opt-in—delete any section that adds no concrete value for the target reader.

## 1. README (`README.md`)

Adapt sections strictly to repository posture:

### Personal / internal posture (lean default)

```markdown
# <Project Name>

<1-2 sentences: what this repository does and what problem it solves.>

## Prerequisites

- <Required external runtimes, CLIs, or services—point to `mise.toml` or package manifests instead of duplicating pinned dev tool versions that drift>

## Quickstart

<Minimal verified commands to bootstrap and run the primary workflow.>

## Common commands

| Task | Command |
| --- | --- |
| <Task> | `<verified command>` |

## Repository layout

- `<dir>/` — <role>

## Documentation

- [Concepts](docs/concepts/) — <architecture, ownership, and mental models>
- [How-to guides](docs/how-to/) — <step-by-step operational tasks>
- [Reference](docs/reference/) — <CLI flags, config schemas, exit codes>
- [Troubleshooting](docs/troubleshooting.md) — <common errors and recovery steps>
```

Omit badge walls, "How to Contribute", Code of Conduct, community support, issue templates, and unrequested `CHANGELOG.md` / release-note links.

### Public open-source posture

Include:

1. **Title & concise pitch** (what it does, for whom, and how it differs from alternatives when non-obvious).
2. **Installation & quickstart** (shortest verified path to a real working result; link to a dedicated quickstart/tutorial if longer than ~20 lines).
3. **Key capabilities & compatibility** (supported consumer runtime/OS ranges from package metadata when external users need them; avoid duplicating dev-only tool pins already declared in `mise.toml` or lockfiles).
4. **Documentation map** (links by Diátaxis category).
5. **Contributing, security, & license** (short one-line pointers to `CONTRIBUTING.md`, `SECURITY.md`, and `LICENSE`—never paste full policies into `README.md`).

## 2. Quickstart

Goal: get a new reader to one visible working outcome in minutes without conceptual detours.

- **Title:** `Quickstart` or `Get started with <Product>`
- **Prerequisites:** exact tools, accounts, or versions needed
- **Steps:** single happy-path numbered sequence (verb-led, copy-pasteable commands, expected output)
- **Next steps:** 2–3 targeted links (tutorial, how-to, or reference)

## 3. Tutorial (Learning-oriented)

Goal: teach a beginner practical competence through a safe, repeatable, end-to-end lesson.

- **Overview:** what the learner will build and learn (no deep theory)
- **Before you start:** exact environment and zero hidden assumptions
- **Lesson sections:** managed path with explicit intermediate checkpoints so learners know every step succeeded
- **Summary & next steps:** recap what was practiced and link to conceptual explanations or how-to guides

Do not branch into edge cases, configuration matrices, or alternate options; keep one reliable path.

## 4. How-to guide (Task-oriented)

Goal: guide a user with baseline familiarity through **one specific real-world goal**.

````markdown
# <Bare-infinitive task title, e.g., Configure database backups>

## Overview

<1-2 sentences stating the goal and when to perform this task.>

## Before you start

- <Prerequisite 1>
- <Prerequisite 2>

## <Bare-infinitive task heading>

1. <Verb-led single-action step.>
2. If <condition>, <action>.
3. Verify <expected observable result>:

   ```sh
   <verified check command>
   ```

## See also

- [<Related reference or concept>](<relative-link>)
````

Rules:

- Address one goal per page.
- Chunk complex procedures into sub-sections of **at most 10 numbered steps** (aim for 5–8) and keep sub-steps at one indent level (<= 4 sub-steps).
- Mark optional steps as `Optional: <action>.`
- Keep conceptual explanations out; link to `docs/concepts/` instead.

## 5. Concept / Explanation (Understanding-oriented)

Goal: clarify **why** a system works the way it does—architecture, mental models, ownership boundaries, trade-offs, and alternatives.

- **Overview:** what the concept is and why it matters
- **Core model / architecture:** concise prose plus an ASCII or Mermaid diagram when relationships serialize poorly in text
- **Trade-offs & boundaries:** constraints, invariants, and what this design intentionally does not do
- **Related reading:** links to how-to guides and reference specs

Do not embed step-by-step setup procedures or exhaustive parameter tables.

## 6. Reference (Information-oriented)

Goal: accurate, complete, scannable facts for lookup (CLI commands, Taskfile targets, config schemas, API endpoints, environment variables, exit codes).

- **Overview:** scope and source of truth (name the owning module/schema once so drift can be audited)
- **Structured tables:** group logically with consistent columns (`Name`, `Type`, `Default`, `Required`, `Description` or `Exit code`, `Meaning`, `Action`)
- **Minimal usage examples:** terse invocation snippets showing exact syntax, never tutorial narratives

If an authoritative generated spec exists (OpenAPI, CLI `--help`, JSON Schema), treat it as the single home for exhaustive field lists and document conventions, examples, and semantics rather than duplicating raw schemas by hand.

## 7. Troubleshooting

Goal: fast recovery when something breaks. Organize strictly by **observable symptom**, not internal subsystem names.

```markdown
# Troubleshooting

## <Exact error message or user-visible symptom>

**Symptom:** <What the user sees—exact error string, exit code, or behavior.>

**Cause:** <Concrete root cause(s).>

**Solution:**

1. <Actionable diagnostic or recovery step with verified command.>
2. <Verification step confirming recovery.>
```

## 8. Runbook (Operational procedure under pressure)

Goal: repeatable execution of maintenance, deployment, or incident procedures by an operator under time pressure.

- **Purpose & scope:** what the procedure changes, blast radius, and safe-vs-live distinction
- **Prerequisites & permissions:** required roles, credentials, tools, and pre-flight health checks
- **Procedure:** numbered, copy-pasteable steps with explicit expected outputs and risk callouts before destructive actions
- **Verification:** objective post-change checks confirming healthy state
- **Rollback:** explicit, tested reversal steps (mandatory for mutating procedures)
- **Escalation / contacts:** omit or mark `**[source wanted: ...]**` if no real owner/channel is on record

## 9. Changelog & Release Notes (Public OSS / versioned projects)

- **`CHANGELOG.md` (Keep a Changelog):** human-readable reverse-chronological log (never raw `git log` dumps). Use `[Unreleased]` and versioned `[X.Y.Z] - YYYY-MM-DD` headings grouped strictly under `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, and `Security`.
- **Release notes (major/user-facing releases):** lead with user-visible highlights, call out **Breaking changes** with concrete migration steps and rollback guidance, summarize bug fixes/security patches, and link to the full changelog diff.
- Skip both on unversioned personal repos unless the user asks for them.
