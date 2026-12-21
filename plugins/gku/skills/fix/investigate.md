# Investigating a symptom (`/gku:fix` step 3)

Read this file when `/gku:fix` was handed a symptom (a sentence or a file describing what went
wrong rather than listing findings).

A sentence is a report, not a finding. *The export blows up when a department has no head*
names something that happened; it does not name a line. Editing the first plausible-looking
thing is how you change working code and leave the actual bug in place.

So investigate it properly — this is `/gku:plan` steps 1 to 3, at the scale the request
deserves.

**1. Classify it.** The words people use do not always match what they need:

| It is really a | What you do |
|---|---|
| **bug** — "wrong", "broken", "should not", a description of something that happened | prove the cause, then fix it. This is what this skill is for |
| **feature** — "add", "support", "we need to be able to" | not a fix. Hand it to `/gku:implement`, or `/gku:plan` if it is substantial, and stop |
| **question** — "how many", "why does", "can we" | answer it with evidence and stop. Usually no code changes |
| **data fix** — "these records are wrong", "recalculate", "stuck" | how many rows and why, then a correction under the data-safety rules — dry-run first, always |

**2. Find the code.** Take two to four distinctive terms from the sentence and search for them.
Read the entry point, the class involved, and the tests that already cover the area. Read the
profile's `standardsDoc` for the conventions the fix has to follow.

**Check whether there is anything to do at all.** Already fixed on this branch, handled by a
guard you had not read, or working as intended — that is the best outcome available, and it
costs one paragraph instead of a diff. Look before you edit.

**3. Prove the cause.** A cause you have not verified is a guess, and a fix built on a guess is
a second bug stacked on the first.

- **Reproduce it** where the project allows: the failing test, the CLI call, the request, the
  query. Run it through the profile's `exec.prefix` — the project's container, not your machine.
  Quote what you actually saw.
- **Cannot reproduce it?** Say so, and say plainly which you are acting on: a **proven cause**
  or a **hypothesis**. Label it in the report either way. Never present a hypothesis as a
  diagnosis — that is the one thing that makes this skill worse than useless.
- **Local data only.** Never point anything at production. Anything you write to investigate
  reads and does not write. When only production data would reproduce it, reason from the code,
  label the cause a hypothesis, and put the exact read-only command in the report for a person
  to run.

**4. Write it down as a finding** — `path:line`, one sentence on what is wrong, one on the fix,
and the line of evidence. From here it is indistinguishable from a finding a review produced,
and it goes through the rest of this skill unchanged. Severity as `/gku:review` would assign it.

**Then act. Do not stop to present a plan.** That is the whole difference between this and
`/gku:plan`: when the cause is proven and the fix is clear, say what you found in two or three
lines and go fix it. The full account belongs in the report at the end, not in a checkpoint that
makes the developer approve their own bug report.

**Ask only when the answer changes the fix.** One question, batched with anything else
outstanding, and only for:

- more than one defensible fix, with a real trade-off between them;
- the cause sitting in code this branch never touched, where fixing it widens the change
  materially;
- what was described as a fix turning out to be a feature or a redesign;
- a data fix whose scope is not obvious from the code.

**A question you could answer by reading more code is not a question.** Read the code.

**Scale the investigation to the request.** A missing null check needs a grep and a test run;
a report of corrupted records needs the row count and the cause before anything is written. The
cost discipline in `reference/repo-profile.md` still holds — five files read in full, and no
sub-agent but the reviewer and the runner this skill names.

With `--dry-run`, stop here: report the diagnosis, the evidence, and the fix you would make.
