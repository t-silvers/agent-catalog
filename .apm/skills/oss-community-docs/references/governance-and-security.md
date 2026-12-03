# Security, Code of Conduct, Governance, and SPDX Licensing

Distilled from The Good Docs Project (`gitlab.com/tgdp/templates`, MIT-0), OpenSSF baseline repository health guidance, and SPDX licensing hygiene.

## 1. Security Policy (`SECURITY.md`)

High-value even on small public repositories because it prevents accidental public disclosure of vulnerabilities.

```markdown
# Security Policy

## Supported versions

| Version | Supported |
| --- | --- |
| `<latest major/minor>` | Yes |
| `<older versions>` | No |

## Reporting a vulnerability

Do not report security vulnerabilities through public GitHub issues.

- **Preferred channel:** **[maintainer confirmation needed: enable GitHub Private Vulnerability Reporting or provide security contact email]**
- **What to include:** affected version, reproduction steps or proof of concept, and impact assessment.
- **Response target:** **[maintainer confirmation needed: acknowledgement window, or state best-effort volunteer review]**
```

Never invent a security email address, PGP key, bug bounty program, or guaranteed response SLA.

## 2. Code of Conduct (`CODE_OF_CONDUCT.md`)

- **Standard public projects:** Adopt an established standard (such as Contributor Covenant v2.1) rather than authoring custom legal/policy text from scratch, and mark the enforcement contact explicitly as `**[maintainer confirmation needed: enforcement email/contact]**` unless already configured in the repo.
- **TGDP response/incident/remediation records (full tier, opt-in only):** Create separate Code of Conduct response plan, incident record, and remediation record templates **only** when explicitly requested for a multi-maintainer community with an active enforcement team. Keep private incident/remediation records out of public Git commits.

## 3. Governance (`GOVERNANCE.md`)

Only add for multi-maintainer or organization-backed projects (skip for solo projects):

- **Roles & decision rights:** contributor, committer/maintainer, release manager
- **Decision process:** lazy consensus vs. formal vote and tie-breaking rule
- **Maintainer onboarding & emeritus transition:** transparent criteria for adding or stepping down maintainers
- **Conflict of interest & succession:** bus-factor plan if lead maintainers become inactive

## 4. SPDX License & Attribution Hygiene

When preparing a repository for public open-source release or auditing an existing one:

1. **Match `LICENSE` and manifest metadata:** Ensure root `LICENSE` text matches the exact SPDX identifier declared in `package.json`, `pyproject.toml`, `Cargo.toml`, or `apm.yml` (for example `MIT`, `Apache-2.0`, `MIT-0`, `BSD-3-Clause`).
2. **Choose deliberately (confirm with the maintainer—never switch licenses unilaterally):**
   - `MIT`: simple permissive default for code.
   - `Apache-2.0`: permissive code license with explicit patent grant and `NOTICE` support.
   - `MIT-0`: permissive no-attribution license well-suited for templates and boilerplate.
   - `CC-BY-4.0`: common for standalone prose/documentation works (avoid for source code).
3. **Check third-party & vendored assets:** Preserve upstream copyright notices and license headers (`THIRD_PARTY_NOTICES` or `NOTICE` when required by Apache-2.0 / CC-BY) and flag any vendored code or skill lacking a clear license before publishing.
4. **Never commit secrets or private internal paths:** Audit docs, templates, and example configs for private hostnames, org URLs, tokens, or local machine paths before making a repository public.
