# Coverage Ledger & Incremental Reconstruction

Track what has been verified, what remains undocumented, and which non-repository facts require maintainer input during a codebase documentation campaign.

## 1. Coverage Ledger Format

Keep one concise ledger (in the working summary or a temporary campaign note—only commit a ledger file if the user wants it tracked) covering every surveyed surface:

```markdown
| Surface | State | Depth | Target doc | Source anchor(s) | Status | Gaps / Notes |
| --- | --- | --- | --- | --- | --- | --- |
| CLI `sync` command | Live | High | `docs/reference/cli.md` | `src/cli.py:42` | Verified | — |
| Legacy endpoint `/v1/import` | Dead | None | *(excluded)* | `src/routes/legacy.py` | Verified dead | Logged in findings |
| Nightly S3 export | Dormant | Medium | `docs/runbooks/export.md` | `src/jobs/export.py:18` | Drafted | `[source wanted: prod bucket owner]` |
| Export spec mismatch | Live | High | `docs/reference/cli.md` | `src/cli.py:42`, `openspec/specs/export/spec.md` | Drift logged | Spec still cites `--format yaml` |
```

Recommended status values: `Surveyed`, `In progress`, `Drafted`, `Verified`, `Verified dead`, `Blocked (source wanted)`.

## 2. Drift Anchors & Single-Owner Truth

- **Name the source once in the doc opening:** Begin each reconstructed reference or architecture doc with a brief source anchor (for example, _"Covers the CLI entry points in `src/cli.py` and config schema in `src/config.py`."_) instead of scattering brittle line numbers through every paragraph. Keep exact `file:line` citations in the coverage ledger and findings log.
- **One home per fact:** Put authoritative flag tables, env vars, or schemas in one `docs/reference/` page and cross-link from `README.md` and `docs/how-to/` so future drift has a single repair point.
- **Explicit gap markers:** When an answer lives only in human memory, chat, or external infrastructure (on-call owner, external SaaS dashboard, secret rotation cadence, historical rationale), never invent or stall—write `**[source wanted: <specific fact and likely owner>]**` and surface all markers together at the end.

## 3. Incremental Campaign Sequencing

Reconstruct documentation in dependency order so later pages link cleanly to verified foundations:

1. **Inventory & findings first:** Complete the surface survey, reachability checks (`live`/`dormant`/`dead`), and initial coverage ledger; confirm posture (personal/internal vs. public OSS) and target docs tree with the maintainer when the scope is large.
2. **Reference ground truth second:** Document verified CLI commands, config keys, env vars, schemas, and external contracts (`docs/reference/`) first—other docs link here rather than repeating facts.
3. **Architecture & concepts third:** Document verified system topology, data flow, and boundaries (`docs/concepts/`).
4. **Operational how-tos & troubleshooting fourth:** Document verified setup, runbooks, and `Symptom`/`Cause`/`Solution` recovery entries (`docs/how-to/`, `docs/troubleshooting.md`).
5. **Entry point last:** Update `README.md` last so it stays terse and links cleanly to every verified doc without broken paths.
6. **Final review:** Confirm every relative link resolves, every `[source wanted: ...]` item is listed clearly, and all spec/doc drift and dead/dormant code findings are summarized for the maintainer.
