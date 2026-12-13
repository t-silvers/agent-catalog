# Information Architecture, Audits, and Splitting Docs

Apply the Diátaxis compass to structure new documentation trees and untangle bloated or mixed existing docs.

## 1. The Diátaxis Quadrant Compass

Classify every page by asking two questions—**action vs. cognition** and **learning vs. applying**:

```text
                       PRACTICAL (Action)
                              |
       TUTORIAL               |              HOW-TO GUIDE
  (Learning by doing)         |        (Solving a concrete goal)
  Beginner-safe lesson        |        Goal-focused recipe
  One managed happy path      |        Assumes baseline skill
                              |
  LEARNING -------------------+------------------- APPLYING
 (Acquisition)                |                  (Application)
                              |
      EXPLANATION             |               REFERENCE
  (Deepening understanding)   |         (Looking up exact facts)
  Why, context, trade-offs    |         Dry, structured, complete
  Architecture & mental model |         Tables, flags, schemas
                              |
                     THEORETICAL (Cognition)
```

- **Entry & operational wrappers** complement the four quadrants without replacing them:
  - `README.md` — landing page + navigation map (keep short; push depth into `docs/`).
  - `quickstart` — minimal happy-path bridge from zero to first success.
  - `troubleshooting.md` — symptom -> cause -> solution recovery catalog.
  - `runbooks/` — high-stakes operational procedures with verification and rollback.

## 2. Recommended Categorized `docs/` Tree

Scale directory structure to actual doc volume—do not create empty folders prematurely:

```text
README.md                   # Entry point & navigation map
docs/
  concepts/                 # Explanation pages (why, architecture, boundaries)
  how-to/                   # Task-oriented procedures (one goal per file)
  reference/                # Scannable tables (CLI, config, schemas, exit codes)
  troubleshooting.md        # Symptom / Cause / Solution entries
  runbooks/                 # Only when operational/on-call procedures exist
```

Keep OpenSpec planning (`openspec/specs/`, `openspec/changes/`) separate when present; never mirror it under `docs/product-specs/` or `docs/exec-plans/`.

## 3. Auditing & Splitting Existing Documentation

When auditing an existing doc or docs tree, work in strict severity order (**accuracy -> architecture -> structure -> prose**):

1. **Accuracy & drift first:** Compare documented commands, paths, defaults, and behaviors against current code and tests. Flag contradictions explicitly before polishing prose.
2. **Detect quadrant mixing:** Look for classic anti-patterns:
   - _Tutorial bloat:_ a getting-started lesson interrupted by 3 pages of architecture theory or exhaustive flag tables -> move theory to `docs/concepts/` and flags to `docs/reference/`.
   - _How-to drift:_ a procedure that tries to solve four unrelated goals -> split into one focused how-to per goal.
   - _Reference narrative:_ a CLI or config reference padded with conversational walkthroughs -> convert into scannable tables and move workflows to `docs/how-to/`.
   - _Monolithic README:_ a 500-line README acting as manual, changelog, and troubleshooting guide -> trim README to landing/bootstrap essentials and extract categorized `docs/` pages.
3. **Check posture leakage:** On personal/internal repos, strip unsolicited OSS boilerplate (badges, contributing, CoC, support sections, empty changelogs). On public OSS repos, ensure strangers have prerequisites, install steps, compatibility scope, and links to community health files.
4. **Check duplication & single home:** Identify duplicated tables or command lists across pages; keep one authoritative home and replace copies with relative links.
5. **Polish style last:** Apply `references/style-and-grounding.md` (voice, headings, first-use acronyms, anti-filler) only after accuracy and structure are sound.

## 4. Mechanical Hygiene Checklist

Before completing any docs edit:

- Every relative Markdown link between `README.md` and `docs/` resolves to an existing file and valid heading anchor.
- All filenames are descriptive kebab-case matching their titles.
- Every tracked Markdown file passes the repository's configured formatter/linter (for example Biome, markdownlint, or Vale) when present, honoring repo exclusions (`.agents/`, `openspec/`, `.qmd`) without forcing Biome onto repos that intentionally omit it.
- Code blocks specify language tags (`sh`, `yaml`, `json`, `python`, `text`) and contain no hardcoded credentials or machine-local personal paths.
