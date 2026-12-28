# Community Templates (Contributing, Issues, PRs, Support)

Distilled from The Good Docs Project (`gitlab.com/tgdp/templates`, MIT-0) `community` pack and trimmed for lean, truthful open-source repositories.

## 1. Contributing Guide (`CONTRIBUTING.md`)

Keep `CONTRIBUTING.md` focused on **how external contributors submit accepted changes**. Link back to `README.md` for product overview rather than duplicating it.

```markdown
# Contributing to <Project Name>

## Before opening a pull request

- Check existing issues and pull requests to avoid duplicate work.
- For substantial behavior changes, open an issue first to confirm scope.

## Local development setup

1. Fork and clone the repository.
2. Install dependencies: `<verified install command>`
3. Run the verification suite before pushing: `<verified test/lint command>`

## Pull request checklist

- Keep changes focused on one issue or feature.
- Add or update tests and user-facing documentation for behavior changes.
- Ensure CI checks pass cleanly.

## Reporting bugs and requesting features

Use the repository issue templates and include minimal reproduction steps, expected versus actual behavior, and environment versions.
```

Rules:

- Verify every command against the repository's actual task runner or CI workflow.
- Mention commit conventions (such as Conventional Commits or Developer Certificate of Origin sign-off) **only** if enforced in the repository.
- Include a one-line link to `CODE_OF_CONDUCT.md` only if that file exists.

## 2. Bug Report Template (`.github/ISSUE_TEMPLATE/bug_report.yml` or `.md`)

Prefer structured GitHub YAML issue forms (`.yml`) when the repo uses GitHub Issues; fall back to clean Markdown (`.md`) when platform-neutral templates are requested.

Essential fields (keep short so reporters actually complete them):

1. **Summary / problem description** (what broke)
2. **Steps to reproduce** (minimal commands, input, or config)
3. **Expected vs. actual behavior**
4. **Environment** (OS, runtime/tool version, package version)
5. **Logs / error output** (remind reporters to redact secrets/tokens)

Omit enterprise triage fields (priority matrices, severity tiers, customer IDs) on small libraries.

## 3. Pull Request Template (`.github/pull_request_template.md`)

Only add when the repository receives regular external pull requests:

```markdown
## Summary

<!-- What changed and why? Link related issue(s): Fixes # -->

## Verification

- [ ] Ran `<verified test/lint command>`
- [ ] Updated docs/tests where applicable
```

## 4. Support Guide (`SUPPORT.md`)

Only create when the project has real support channels distinct from bug reports (for example GitHub Discussions vs. Issues):

- **Where to ask usage questions:** link to verified channel or mark `**[maintainer confirmation needed: support channel URL]**`
- **Where to report bugs:** link to the repository issue tracker
- **Where to report security vulnerabilities:** point to `SECURITY.md` (never public issues)
- **Scope & response expectations:** state clearly whether support is best-effort volunteer maintenance; never invent guaranteed SLAs
