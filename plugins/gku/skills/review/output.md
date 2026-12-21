# Review output format and edge cases (`/gku:review` step 6)

Read this file when formatting the review output in step 6 or handling special diff shapes.

## Criteria table and findings format

When step 2b ran, the criteria come right after the verdict line, before any finding — one row
each:

| Criterion | Status | Shown by |
|---|---|---|
| <the criterion, shortened> | met / partly / missing / not yet | `<path:line>` or the command |

Then, per finding, one bullet: absolute `path:line`, one sentence on the problem, one
sentence on the fix, and the line of evidence. Group by severity, blockers first. Collapse
nits into a single short list.

**When a finding is a kind of mistake this repository will make again** — the same defect in a
second place, or a rule the standards doc does not state and this diff broke — propose one line
for `.gku/learned.md`, dated, about the repository rather than this change:

> Proposed for `.gku/learned.md`: `<date> — <the rule, in one line>`

Propose it; do not write it. `/gku:fix` records it when it fixes the finding. Most reviews have
nothing to propose; say nothing then.

Close with one line naming what you checked and did not find problems in — conventions, lint,
tests, data safety, wiring, **and the security pass by its parts** (injection, escaping,
login and permission checks, CSRF, secrets, files, outbound requests — whichever applied to
this diff) — so a clean review reads as *covered*, not *skipped*. Name any file you judged from
the diff alone, say so if the lint step was skipped, and say so if any part of the security
pass was not done and why. A review with no security line is an unfinished review.

## Next-step routing

- **blockers or warnings** → `/gku:fix` applies them, one commit each, re-checking every finding
  against the code first. It asks how far down the list to go, nits included, so do not decide
  that here.
- **nits only, or clean** → `/gku:pr` opens the pull request; `/gku:verify` first if the change
  needs proving rather than re-reading.

## Edge cases

- **Only lock files changed** (or lock files in the diff) → review the dependency delta; a
  major version jump is a WARNING, transitive-only changes are informational. Run the
  ecosystem's read-only audit (`composer audit`, `npm audit --omit=dev`, `pip-audit`) through
  `exec.prefix` when available and online, quoting its summary line (note that it contacts the
  network; if offline, report it as skipped).
- **Schema changes** (`db/install.xml`, `db/upgrade.php`, migrations, `schema.sql`) → extra
  scrutiny: a dropped column or table, a new `NOT NULL` with no backfill, or a removed index
  with no replacement is a BLOCKER. For Moodle, the `version.php` bump is mandatory.
- **Generated or built files in the diff** (`amd/build/`, compiled assets) → note whether they
  match their sources; do not review them line by line.
- **Fixtures or seed data** → real names, real emails, real student records are a BLOCKER.
  Test data should be obviously fake.
- **Very large diff** → still review, risk-ranked, and say plainly how much you covered.
  Suggest splitting only when the bulk is modifications to existing code; a large pile of new
  self-contained files with tests is fine.
