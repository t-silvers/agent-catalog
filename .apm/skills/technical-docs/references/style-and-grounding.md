# Editorial Style & Code-First Truth Grounding

Distilled from the Google Developer Documentation Style Guide (80/20 high-impact rules), The Good Docs Project `writing-tips.md` (MIT-0), and truth-grounding discipline inspired by `riekelt/technical-writer` (`truth.md` / `style.md`, MIT).

## 1. Voice, Tense, and Sentence Mechanics

- **Address the reader directly (`you`):** Write _"You can override the port with `PORT`"_ instead of _"The user can..."_ or _"We can..."_.
- **Active voice with a named actor:** Write _"The validator rejects duplicate keys"_ instead of _"Duplicate keys are rejected"_. Name the actual module, CLI, test, or person acting—do not anthropomorphize (_"the framework wants..."_).
- **Present tense and timeless prose:** Write _"Running `task check` validates..."_ rather than _"will validate"_. Avoid relative dates (_"recently"_, _"currently"_, _"new in this sprint"_)—use exact versions or dates when time matters.
- **Condition before action:** Put the `if` clause first so readers who do not match can skip the step: _"If you run macOS on Apple Silicon, install..."_ instead of _"Install... if you run macOS"_.
- **One claim per sentence (one action per procedural step):** Target ~15–25 words per sentence; break long semicolon chains into crisp sentences or bullet lists.

## 2. Formatting, Naming, and Scannability

- **Sentence case for headings and titles:** Capitalize only the first word and proper nouns (`Configure local backups`, not `Configure Local Backups`).
- **Descriptive kebab-case filenames:** Match the page title and goal (`add-a-repository.md`, not `guide2.md` or `AddRepo.md`).
- **Spell out acronyms on first use per document:** Write _"Agent Package Manager (APM)"_ first, then `APM` afterward (skip universally basic terms like `URL`, `JSON`, `HTTP`, `CLI` only when standard for the audience).
- **Consistent inline semantics:**
  - `monospace` for commands, file paths, flags, env vars, code identifiers, and literal config values.
  - **bold** for UI labels/buttons or strong lead-in keys in lists.
  - Clear link text naming the destination (write _"See the configuration reference"_ linked to `config.md`, never _"click here"_).
- **Lead with the conclusion:** Put the core answer, command, or summary at the top of the document or section before background caveats.

## 3. Anti-AI-Filler & Word List

Cut hollow filler, hedging, and condescending qualifiers:

| Avoid                                                               | Replace with                                                 |
| ------------------------------------------------------------------- | ------------------------------------------------------------ |
| `simply`, `just`, `easily`, `obviously`, `trivial`                  | Delete the word (nothing is "simple" when a reader is stuck) |
| `leverage`, `utilize`, `facilitate`, `empower`                      | `use`, `enable`, `run`                                       |
| `seamlessly`, `robust`, `powerful`, `cutting-edge`, `comprehensive` | State the concrete measurable property or delete             |
| `in order to`                                                       | `to`                                                         |
| `please note that`, `it is important to note that`                  | State the fact directly                                      |
| `delve into`, `dive deep`, `comprehensive overview`                 | Direct topic statement                                       |
| `e.g.` / `i.e.` / `etc.` in dense prose                             | `for example`, `that is`, or list exact items                |

## 4. Code-First Truth & Sourcing Rules

1. **Verify every load-bearing technical fact against the repository:** Check CLI flags, subcommands, defaults, config keys, file paths, environment variables, and exit codes in actual source code, schemas, tests, or command output—never assume an existing README or comment is still accurate.
2. **Never invent missing facts:** When an operational owner, SLA, URL, secret name, or deployment detail does not exist in the repo or user prompt, do not guess—insert an explicit placeholder `**[source wanted: <what and from whom>]**` and list it in your summary.
3. **One authoritative home per fact:** Avoid copying the same flag table, version matrix, or metric across three pages. Give one reference page ownership and link to it from READMEs and how-to guides.
4. **Verify code blocks and commands:** Make examples self-contained, mark placeholder inputs visibly (`<project-dir>`), avoid embedding secrets/tokens, and confirm quoted command flags actually exist.
5. **Reconcile counts and metrics cleanly:** When citing repository counts (supported commands, rules, packages), verify them from committed/current code rather than estimating, and prefer linking to generated listings when counts churn frequently.
