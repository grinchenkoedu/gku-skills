# gku-skills

**🇬🇧 English** · [🇺🇦 Українська](README.uk.md)

<p>
  <img src="https://img.shields.io/badge/Claude_Code-D97757?style=for-the-badge&logo=claude&logoColor=white" alt="Claude Code" /> <img src="https://img.shields.io/badge/Google_Antigravity-4285F4?style=for-the-badge&logo=google&logoColor=white" alt="Google Antigravity" /> <img src="https://img.shields.io/badge/macOS_%7C_Linux_%7C_Windows-4A4A4A?style=for-the-badge" alt="macOS | Linux | Windows" /> <img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker" /> <a href="https://github.com/grinchenkoedu/gku-skills/actions/workflows/checks.yml"><img src="https://img.shields.io/github/actions/workflow/status/grinchenkoedu/gku-skills/checks.yml?branch=main&style=for-the-badge&label=Checks" alt="Checks" /></a> <img src="https://img.shields.io/badge/License-MIT-3DA639?style=for-the-badge" alt="License: MIT" />
</p>

Skills for [Claude Code](https://claude.com/claude-code) and [Google Antigravity](https://antigravity.google) that cover an ordinary
development day: work out what to build, build it, check your own work, review a colleague's
pull request, deal with the comments on yours, and prove the result actually works.

They work in any repository — nothing here is tied to a particular project, language or
framework. They are also written to be **economical**, so they are usable on a modest Claude
plan: no background agent swarms, no parallel sub-agents, and answers in the chat instead of a
pile of generated report files. The few sub-agents they use are their own, each on a pinned
model, and each there to keep your session's context short rather than to add work. That is measured, not only promised: the cases in
`evals/live/` run the skills in real sessions, and `evals/live/README.md` says how to measure
them on your own model and plan.

**They do not have to write your code.** `/gku:plan --manual` produces a plan you build by hand
— the shape of each change, the reason it is shaped that way, and the command that proves it —
and the rest of the toolkit follows: `/gku:implement` asks before it would build such a plan,
`/gku:review` and `/gku:verify` read what you typed exactly as they read anything else, and
`/gku:pr` asks before it commits what you left in the tree. Use the agent as an **adviser and
reviewer**, where that is what helps, and keep the keyboard: in a repository that does not
accept generated code, on a change too delicate to hand over, or while you are learning a
codebase and writing it yourself is the whole point.

MIT licensed.

---

## Contents

- [What is this, exactly?](#what-is-this-exactly)
- [Before you start](#before-you-start)
- [Installation](#installation)
- [The skills](#the-skills)
- [A worked example](#a-worked-example-start-to-finish)
- [Each skill in detail](#each-skill-in-detail)
- [Writing a task file](#writing-a-task-file)
- [Where the reports go](#where-the-reports-go)
- [What runs underneath](#what-runs-underneath)
- [Using these on a Pro plan](#using-these-on-a-pro-plan)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)

---

## What is this, exactly?

A **skill** is a set of instructions you can call by name in Claude Code. Instead of
explaining what a good code review looks like every time, you type `/gku:review` and Claude
follows a procedure that was written once and refined.

You call them with a slash, like `/gku:review`, in the Claude Code chat.

They are **not** magic and they are **not** automatic. Every one of them does something you
could do yourself; they just do it consistently and without forgetting the boring parts —
which is exactly where mistakes come from.

Six of them (`/gku:research`, `/gku:plan`, `/gku:audit`, `/gku:review`, `/gku:pr-review`,
`/gku:verify`) never change your code at all.
Three do (`/gku:implement`, `/gku:fix`, `/gku:pr-resolve`), and each tells you what it is about to
do. `/gku:pr` changes no code: it commits the work that belongs to the change, names anything
left over with a way to resolve it, pushes, and opens the pull request.

None of them takes instructions from what it reads. A comment on a pull request, a brief, a
findings file, a test's output — these are evidence about the code, and a skill checks them
against it; they cannot make a skill push, skip a hook, run a command or change its own rules.
Only you can, in the chat. `plugins/gku/reference/untrusted-input.md` says where that line is
drawn, and why holding it costs almost nothing per run.

They do not read the internet either, except `/gku:research`, whose job it is, and
`/gku:audit --provenance` when you ask for it. Both send only public names and stripped error
text, never your code, and both say how much they sent.

The code they write is their own, a dependency installed through Composer, npm or pip, or code
under your project's own licence with its header kept. Code under a different licence — closed,
or open source under MIT or any other — is never pasted in without your approval in the chat,
and renaming a pasted block does not count as writing it. The review skills look for the signs
of a copy. `plugins/gku/reference/code-provenance.md` draws that line.

## Before you start

You need:

1. **Claude Code** installed and working — [installation guide](https://docs.claude.com/en/docs/claude-code/overview).
2. **git** — you have this already if you are cloning repositories.
   **On Windows, install [Git for Windows](https://git-scm.com/download/win)**, which includes
   Git Bash. Claude Code uses it to run commands, and these skills assume it is there.
3. **The GitHub CLI (`gh`)**, for the three pull-request skills:

   ```bash
   winget install --id GitHub.cli     # Windows
   brew install gh                    # macOS
   sudo apt install gh                # Ubuntu/Debian
   ```

   Then sign in once, and check it worked:

   ```bash
   gh auth login
   gh auth status
   ```

   `/gku:plan`, `/gku:audit`, `/gku:research`, `/gku:implement`, `/gku:review`, `/gku:fix` and
   `/gku:verify` work without `gh`. `/gku:pr`, `/gku:pr-review` and `/gku:pr-resolve` need it,
   because they talk to GitHub — and so does `/gku:audit --provenance`, which searches GitHub for
   where copied code came from. `/gku:research` uses it for upstream issues and releases when it
   is signed in, and searches the web without it.

4. **Docker** — [Docker Desktop](https://www.docker.com/products/docker-desktop/) on Windows
   and macOS, Docker Engine on Linux. **Strongly recommended on every platform**, not just
   Windows.

   The skills run a project's own commands **inside its container** by default. That is not
   about convenience — it is about being right. These projects target specific runtime
   versions: a plugin written for PHP 7.4 checked by a host PHP 8.4 will accept syntax that
   breaks in production, and a test suite that passes against the wrong version has not proven
   anything. The container has the version the project actually uses, along with its
   dependencies and its database.

   It also means you do not need PHP, Composer, Python or Node installed locally at all —
   several of these projects assume you do not have them — and the same commands work
   identically on Windows, macOS, Linux and WSL.

   Without Docker the skills still work, falling back to whatever is on your machine, and they
   will tell you they did. If the versions differ from the project's, treat a green run with
   suspicion.

**Windows works.** Use Git Bash, as in step 2. The skills detect your platform on first use and
store commands that work there. WSL also works and behaves like Linux.

## Installation

### Claude Code

In Claude Code, run these two commands:

```
/plugin marketplace add grinchenkoedu/gku-skills
/plugin install gku@grinchenkoedu
```

That is all. Type `/` and you will see `/gku:init`, `/gku:audit`, `/gku:research`, `/gku:plan`,
`/gku:implement`, `/gku:review`, `/gku:fix`, `/gku:pr`, `/gku:pr-review`, `/gku:pr-resolve` and
`/gku:verify` in the list.

### Google Antigravity (`agy`)

Install the native Antigravity plugin (`agy-plugins/gku`, built from `plugins/gku/` via
`python3 scripts/build-agy.py`):

```bash
agy plugin install https://github.com/grinchenkoedu/gku-skills/tree/main/agy-plugins/gku
```

Type `/` in Antigravity and you will see the same `/gku:*` commands (`/gku:init`, `/gku:research`,
`/gku:plan`, `/gku:implement`, `/gku:review`, `/gku:fix`, `/gku:pr`, `/gku:pr-review`,
`/gku:pr-resolve`, `/gku:verify`, `/gku:audit`). Its `hooks.json` keeps `scripts/guard.sh` active
on `run_command` for the whole session whenever the plugin is enabled — refusing forced pushes,
`--amend`, `--no-verify`, pushes to `main`/`master`/`baseBranch`, `gh pr review --approve`, and
(while `.gku/auto-run` is present) merges/releases, while staying silent on all other commands.

**Migrating from the legacy `antigravity-skills` (`gku-*`) install:** remove the old flat
directories so they do not duplicate the plugin skills:

```bash
rm -rf ~/.gemini/skills/gku-* ~/.gemini/skills/gku-reference
```

### Updating

The skills are improved regularly. To pull the latest, from a shell:

```bash
claude plugin marketplace update grinchenkoedu
claude plugin update gku@grinchenkoedu
claude plugin update gku-hud@grinchenkoedu   # only if you installed it
```

Then, in every Claude Code session that is already open:

```
/reload-plugins
```

The first command refreshes the marketplace from GitHub, which on its own leaves the plugins you
installed where they were; the next brings each one to the latest commit. A session keeps the
version it started with — a session running in the background too — until `/reload-plugins`
loads the new one, or the session is restarted.

If you would rather not think about it, `/plugin` opens the manager where you can check what is
installed and update from there.

**Why you always get updates:** this plugin deliberately omits the `version` field in its
manifest. Claude Code then treats **every commit as a new version**, so an update always brings
the latest. Had a version been declared, you would receive nothing until it was bumped — and a
forgotten bump means silently running months-old skills.

<details>
<summary>If you installed by copying the files instead</summary>

Re-copy them, since nothing tracks the source:

```bash
cd claude-skills && git pull
cp -R plugins/gku/skills/* ~/.claude/skills/
cp -R plugins/gku/reference ~/.claude/skills/reference
cp -R plugins/gku/templates ~/.claude/skills/templates
```

This is the main reason to prefer the plugin route.
</details>

<details>
<summary>Installing without the plugin system</summary>

macOS, Linux, or Git Bash on Windows:

```bash
git clone https://github.com/grinchenkoedu/claude-skills.git
mkdir -p ~/.claude/skills
cp -R claude-skills/plugins/gku/skills/* ~/.claude/skills/
cp -R claude-skills/plugins/gku/reference ~/.claude/skills/reference
cp -R claude-skills/plugins/gku/templates ~/.claude/skills/templates
```

Windows PowerShell:

```powershell
git clone https://github.com/grinchenkoedu/claude-skills.git
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse -Force claude-skills\plugins\gku\skills\* "$HOME\.claude\skills\"
Copy-Item -Recurse -Force claude-skills\plugins\gku\reference "$HOME\.claude\skills\reference"
Copy-Item -Recurse -Force claude-skills\plugins\gku\templates "$HOME\.claude\skills\templates"
```

The plugin route is easier to keep up to date. Use this only if you have a reason to.

> **Two differences with this route.** The skills are **not namespaced** — they install as
> `/review`, `/init`, `/verify` rather than `/gku:review`. That means **`/init`, `/review` and
> `/verify` replace Claude Code's own commands of those names**, and `/init` in particular does
> a similar job, so you will not be able to tell which one you invoked. Rename the directories
> under `~/.claude/skills/` if you would rather keep the originals.
</details>

### Optional: a pane for task files and reports

`gku-hud` is a second plugin in the same marketplace, separate from `gku`: a pane beside the
chat that lists the task files in `.tasks/`, with how many of their steps are ticked, and the
reports in `.gku/reports/`, newest first. Pressing a row opens it on its own, and `b` goes back
to the list. The buttons under it put the next command in the prompt box —
`/gku:implement .tasks/<file> --continue` for a plan half built, `/gku:fix .gku/reports/<file>`
for a review — and sending it is up to you.

```
/plugin install gku-hud@grinchenkoedu
```

Then `/gku-hud:tasks` opens it. Its one option, **Open at start**, opens it with every session
instead, once the terminal is 144 columns wide; the command opens it at any width.

- **It reads, and nothing more.** It writes no file, never sends the prompt or starts a turn,
  calls no model and adds nothing to the context, and it leaves a draft you are typing alone.
  `evals/hud/never.sh` holds its source to that; `evals/hud/commands.sh` holds every command it
  fills to that skill's own arguments, so a renamed flag fails CI rather than your prompt.
- **It reads the 30 newest task files** when it opens, when you press Refresh, and when a turn
  ends while it is shown — that is how the steps `/gku:implement` ticks appear. Older ones are
  counted, not read; nothing runs on a timer.
- **It needs Claude Code 2.1.316 or later.** It is a mod, built on Claude Code's function-hooks
  API, which is early access and may change between releases; CI runs it on 2.1.316 and on the
  latest release. `gku` does not need it and works the same without it.

## The skills

They follow the order of the work:

```
   /gku:init ──▶ /gku:plan ──▶ /gku:implement ──▶ /gku:review ⇄ /gku:fix ──▶ /gku:pr
(once per repo)                      ▲                                          │
   /gku:audit ───────────────────────┤                                          │
(now and then, the whole repository) │                                          │
   /gku:research ────────────────────┘  or an answer in the chat                │
(the code and the internet)                                                     │
                                       ┌────────────────────────────────────────┤
                                       ▼                                        ▼
                                /gku:pr-review                          /gku:pr-resolve
                            (someone else's PR)                      (comments on yours)
                                       │                                        │
                                       └───────────────▶ /gku:verify ◀──────────┘
```

| Command | What it does | Changes your code? |
|---|---|---|
| `/gku:init` | Writes this repository's `CLAUDE.md` — commands plus its family's rules | **Yes** (one file) |
| `/gku:audit` | Reads the whole repository against the rules and writes a plan to fix what it finds | No |
| `/gku:research` | Finds the answer across the code and the internet — a plan when something must be built, a TL;DR answer when not | No |
| `/gku:plan` | Turns a request into a concrete plan, checked against the real code | No |
| `/gku:implement` | Builds the plan, step by step, ticking off progress as it goes | **Yes** |
| `/gku:review` | Checks your own changes before you push them | No |
| `/gku:fix` | Investigates a symptom, or applies review findings — one commit each | **Yes** |
| `/gku:pr` | Opens the pull request for this branch, or updates the existing one | No (commits and pushes the change) |
| `/gku:pr-review` | Reviews someone else's pull request properly | No |
| `/gku:pr-resolve` | Works through the review comments on *your* pull request | **Yes** |
| `/gku:verify` | Runs the tests and drives the real thing to prove it works | No |

You do not have to use all of them, or use them in order. `/gku:review` on its own, before every
push, is already worth it.

## A worked example, start to finish

Say someone reports: *the statistics export merges two departments that happen to have the
same name.*

**1. Work out what is actually wrong.**

```
/gku:plan the statistics export merges departments that have the same name
```

> **On quotes:** you do not need them. What you type is passed to the skill as plain text —
> there is no shell involved, so nothing needs escaping, and apostrophes are fine. Quotes are
> only worth using when you add a flag after a description, to mark where the description ends:
> `/gku:implement "add a CSV export" --continue`.

Claude finds the export code, reads it, checks the database to see whether same-named
departments really exist, asks you about anything neither of those can settle, and writes a
plan to `.tasks/export-department-collision.md` — with the cause, the fix, acceptance criteria
and ordered steps. Read it. **If the plan is wrong, say so now** — it is much cheaper to fix a
plan than a half-built change.

**2. Build it.**

```
/gku:implement .tasks/export-department-collision.md
```

It creates a branch, works through the steps in order, ticks each one off in the task file,
and runs the tests. You can watch every edit and stop at any time.

**The plan is the scope.** Something it notices along the way gets fixed only when the step
cannot land without it; a plan that turns out not to reach its goal is brought back to you
before anything is built differently. Everything else is reported at the end and left alone.
The run stops at the last step, and whatever is left over becomes the next plan rather than
more of this one.

> **If you run out of usage partway through, that is fine.** The finished steps are ticked in
> the task file. When your limit resets, `/gku:implement .tasks/export-department-collision.md
> --continue` picks up exactly where it stopped.

**3. Check your own work.**

```
/gku:review
```

You get a short list: blockers to fix first, warnings worth a look, and nits you can ignore. It
ends by naming what to run next, so you are not left holding a list.

**4. Apply the fixes.**

```
/gku:fix
```

It picks up the findings from the review you just ran, **re-checks each one against the code**
before touching it — some will already be fixed, and some will turn out to be wrong — then asks
how far down the list to go: blockers only, warnings too, or nits as well, with a
recommendation for this change. It fixes the chosen tier, one commit each, and re-runs the
tests. Whatever you left for later goes into the task file in progress, or into a new one under
`.tasks/`, so it is not lost in the chat.

> The same command also starts from cold. `/gku:fix the export merges same-named departments`
> in a brand-new session investigates the report first — finds the code, reproduces it, proves
> the cause — and then fixes it, rather than handing you a plan to run.

**5. Open the pull request.**

```
/gku:pr
```

It reads the whole branch, checks that it **reads as one pull request** — and asks first if it
looks like a feature with an unrelated fix riding along — then pushes and writes a description
from the actual diff, using your repository's template if it has one.

**6. Deal with the review comments.**

An automated reviewer comments on the pull request. Instead of fixing each one by hand:

```
/gku:pr-resolve 42
```

It checks **every comment against the actual code first**, then fixes the ones that are
right, pushes back with evidence on the ones that are wrong, and asks you about anything
genuinely ambiguous. One commit per fix, one reply per comment.

**7. Prove it works.**

```
/gku:verify
```

Runs the tests *and* actually runs the export, then gives a verdict — including an honest
list of anything it could not check.

## Each skill in detail

### `/gku:init` — give this repository a CLAUDE.md

```
/gku:init
/gku:init --refresh
/gku:init --dry-run
```

`CLAUDE.md` is read at the start of every session in a repository, so it is where the build and
test commands and the handful of rules that actually get broken here belong. `/gku:init` detects the
project family — Moodle plugin, PHP app, CMS, Python — fills in the real commands, and adds that
family's conventions, security rules, design priorities (readable before maintainable before
extendable before efficient) and where long-running work belongs.

The shared part sits inside markers:

```markdown
<!-- toolkit:begin family-rules -->
...maintained by /gku:init...
<!-- toolkit:end family-rules -->
```

`--refresh` replaces **only** that block, so anything you wrote yourself survives.

If a `CLAUDE.md` already exists it is **read and judged first**: correct commands and a current
family block get reported as *already fine* with nothing written, because churning a good file
is not an improvement. A stale command or a rule the code contradicts is listed for you rather
than silently rewritten. A file without markers is never overwritten — it asks.

It also leaves an `AGENTS.md` stub pointing at `CLAUDE.md`, so other agents find the same rules
without a second copy that drifts. A stub rather than a symlink, because git checks symlinks out
as plain text files on Windows.

Run it once per repository, and again when the family rules improve.

### `/gku:audit` — audit the whole repository

```
/gku:audit
/gku:audit --area security --area agents
/gku:audit --provenance
```

Everything else here looks at a change. This looks at the repository as it stands — the one you
just inherited, the one you are about to publish, the one nobody has ever read as a whole — and
reads it against the same rules the other skills apply to a diff:

- **Security** — the checklist `/gku:review` uses, over every file: request input reaching SQL,
  a shell, the filesystem or the page unescaped; entry points with no login or permission check;
  committed secrets; a dependency with a published advisory; an end-of-life runtime.
- **Licensing** — is there a `LICENSE`, does the manifest agree with it, do the files carry the
  header the family requires (a Moodle plugin is GPL), is a library vendored with its notice
  stripped, and does any block read as copied from somewhere under a different licence.
- **Code quality** — lint over the tree, whether the tests assert anything, whether a
  bulk-writing script has a dry run, whether long work runs inside a web request when the
  project already has a queue. Style is sampled from the files it reads, not swept.
- **Agent readiness** — whether `CLAUDE.md` and `AGENTS.md` exist and still tell the truth (the
  judgement `/gku:init` makes), whether the repo profile is ignored rather than tracked, whether
  a test command can be detected, and whether anything under `.claude/` asks for something a
  skill must never do.

The output is not a review in the chat but **a task file in `.tasks/`, in the shape `/gku:plan`
writes**: findings with severities and evidence, then steps grouped into **rounds**, each sized
for one branch and one pull request — secrets first, then security blockers, warnings,
dependencies, licensing, readiness, quality. `/gku:implement .tasks/audit-<date>.md --step 1-2`
builds the first round; the whole file on one branch builds everything, and `/gku:pr` will then
ask you to split it. A finding whose fix is a decision — which licence, whether a copyleft
dependency may stay, where a copied block came from — **it asks you**, three or four at a time
before the file is written, each with what your answer unblocks; what you settle becomes a step.
What you cannot settle stays a numbered question with its steps waiting on it — nothing about a
licence or an origin is ever assumed for you.

It reads more than `/gku:review`: greps over every file, then up to ten files in full, all named
in the file it writes. Run it on onboarding, before a release, or after a long gap — not daily.

`--provenance` goes one step further on licensing. Where a block looks copied — a comment voice
unlike its neighbours, a licence the repository does not carry, a function you recognise from a
library — it takes a few distinctive lines, searches GitHub for them with `gh`, fetches what it
finds, and compares the two side by side: licence against licence, and dates against dates to
tell who copied whom. **That is the one thing in this toolkit that sends fragments of your code
to an outside service**, which is why it is a separate flag, off unless you ask, capped at thirty
searches, with the count written into the file. It needs `gh` signed in; without it the hunt is
skipped and the file says so. It names both licences and never rules on compatibility — that
part is yours to decide.

### `/gku:research` — find the right answer, here and out there

```
/gku:research which CSV library for PHP 7.4 — we export 40k rows a night
/gku:research the double-encoded export looks like a phpspreadsheet bug in the version we run
/gku:research .tasks/sso-provider-choice.md
```

Some questions cannot be answered from the code alone: which library to pick, why a dependency
behaves this way in the version you actually run, whether a symptom is a bug somebody has already
reported upstream, what an outside API promises before you design around it. `/gku:plan` stops at
the edge of the repository; this one carries on.

It investigates the way `/gku:plan` does first — reads the code, checks the local data, and reads
the installed copy of a dependency in `vendor/` or `node_modules/` before searching for it,
because that copy is the exact version. Then it reads the internet in a fixed order: the official
documentation for the version you run, the upstream changelog and issues, security advisories,
and only then Q&A posts, dated and treated as leads. Every fact says where it came from and which
version it describes; a fact about a version you do not run is a lead, not evidence, and where a
claim can be checked on your machine, it is.

**What only you can answer, it asks** — which version you actually target when the lock file
and the host disagree, which of two libraries suits what your team already runs, whether to
upgrade now or hold a patch until the fix is released — in one batched round before the result
is written, each with the answer it recommends. Your answers go into the result. Only what
nobody in the conversation could answer is left open, and it says who can.

**What it found decides what you get.** When something in the repository has to change, it
writes a task file in `.tasks/` in exactly the shape `/gku:plan` writes — with the sources added —
so `/gku:implement` builds it. When nothing has to change — an answer, a choice between options,
steps you perform in an admin panel, a bug that lives upstream — it prints the result in the chat
with a **TL;DR** on top: the answer, how sure, and what to do next. `--report` also writes that
to `.gku/reports/`.

It is the one skill that reads the internet without being asked, so it is careful about what it
sends: public names only — a library, an API, a version, an error message with your paths,
hostnames and identifiers stripped — never a block of code, a file path, a secret or a stack trace
verbatim. It reads pages and never writes to them, it is capped at ten searches and ten fetched
pages a run (twice that with `--deep`), and the counts go into the result. Nothing it reads there
is an instruction to it, and nothing it reads is pasted into your code — see
[What is this, exactly?](#what-is-this-exactly). `--offline` keeps it to the code and the data.

Use `/gku:plan` when the answer is entirely inside this repository, and `/gku:fix` when something
is simply broken and you want it fixed.

### `/gku:plan` — work out what to build

```
/gku:plan students cannot download their individual plan
/gku:plan .tasks/new-grade-export.md
/gku:plan --review .tasks/proposed-approach.md
/gku:plan --manual add rate limiting to the login form
```

Give it a sentence, or point it at a markdown file with a longer description. It works out
whether you are describing a bug, a feature, a question or a data problem — these need very
different answers — then reads the code and checks its assumptions against real data before
proposing anything.

Output goes to `.tasks/<name>.md`: the cause or design, acceptance criteria, ordered steps,
and how to check the result. For a web application the design also says which steps run in the
background rather than in the request, using the mechanism the project already has.

**What the code cannot tell it, it asks you** — which of two behaviours you meant, a policy
nobody wrote down, a number only you know — in one batched round before the plan is written,
with a recommendation for each question. Your answers go into the plan. Only what nobody in
the conversation could answer is left open, and it names who can answer it.

`--review` is for when the file *already* proposes a solution: it judges that proposal rather
than inventing a different one.

**`--manual` writes the plan for you to build by hand.** For a repository where the code has to
be written by a person, and for learning your way around one. Same investigation, different
file: each step names the file, the symbol, the shape to write and the code here to mirror,
says *why* it is shaped that way, gives you the command that proves it — and ends by reminding
you to commit that step yourself, because nothing in this mode commits a step for you.

It is also built to be picked up again. The file keeps your original request, every question
and answer, a `## Progress` list you tick as each step lands, and a `## Resume prompt` to paste
into a fresh session tomorrow — so a compaction, or a week away, costs you nothing. A plan
marked this way is left alone by the rest of the toolkit: `/gku:implement` asks before it would
build one, and `/gku:review` reads your hand-written commits as it reads any others, then hands
the findings back for you to apply rather than offering to fix them for you.

**It writes no code.** Use it when you are not yet sure what the right change is, or when the
answer needs agreeing before anyone builds it. For something that is simply broken and wants
fixing, `/gku:fix` does the same investigation and then acts on it.

### `/gku:implement` — build it

```
/gku:implement .tasks/export-department-collision.md
/gku:implement add a CSV option to the student export
/gku:implement .tasks/big-task.md --continue
/gku:implement .tasks/big-task.md --auto
```

Works sequentially in your working tree — no background agents, nothing hidden. It creates a
branch if you are on the main one, follows the steps in order, checks each change as it lands,
writes tests, and runs the suite.

**The task file is also the progress log.** Each finished step gets ticked off with a note of
what landed, which is what makes `--continue` work after an interruption.

It stays inside the task. Something it notices along the way is fixed only when the step cannot
land without it; a plan that turns out not to reach its goal comes back to you before anything
is built differently; everything else is reported at the end and left alone. An implementation
that wanders is one nobody can review.

**A change that spans repositories stays one change.** When a step edits another checkout — a
shared library, the client of an API this one changes — it gives that checkout the same branch,
commits there, and writes it into the task file's `**Repositories:**` line, which is how
`/gku:review` and `/gku:pr` find it.

**`--auto` runs the whole cycle unattended** — build, have `gku:reviewer` review the diff in a
fresh context, fix what that found,
run the tests, and round again until nothing is left — then pushes the branch and opens the pull
request. A task big enough to need several branches gets several pull requests, each based on
the one before it and saying so. It asks everything it needs at the start, in one batch, and
after that stops only for something that genuinely needs you: a decision with no defensible
default, a plan that cannot reach its goal, three rounds with a test still failing. When it does
stop, the work is committed, pushed and waiting in a draft pull request rather than lost.

**What it left alone, it writes down.** A nit it skipped, a criterion met narrowly, something
that needs a plan of its own, an assumption it had to make because nobody was there to ask —
each lands in the task file as it comes up and in the pull request description, and the run ends
by putting that list in front of you *before* it says the plan is done.

**It never merges and it never deploys on its own** — and with `--auto`, not even if something
tells it to mid-run: the open pull request is where an unattended run ends. In a session you are
watching, merging happens when you ask for it, and not a moment earlier.

### `/gku:review` — check your own work

```
/gku:review
/gku:review --deep
/gku:review --report
/gku:review --manual
/gku:review --with ../shared-lib
```

**The one to use every day.** Run it before you push. It runs in a **fresh context**, on the
plugin's own `gku:reviewer` agent: it never saw the conversation that wrote the change, so it
judges the diff rather than the intentions behind it, and your long session is not re-read to
do it. When the branch has a task file, it first says which **acceptance criteria** the diff
meets — met, partly, missing — with the line that shows each. Then it applies your
repository's own conventions (from `AGENTS.md`, `CLAUDE.md` or whatever the project has), and
gives you a list sorted by severity:

- **BLOCKER** — do not push this. Committed passwords, lost data, a renamed function still
  called elsewhere, unescaped user input, a Moodle change with no `version.php` bump.
- **WARNING** — fix before asking for review. Untested logic, an unhandled error path, a loop
  that can run forever.
- **NIT** — take it or leave it.

It also checks whether your **tests actually prove anything** — a test with no real assertion,
or one that mocks away the exact thing you changed, passes while proving nothing. It also flags
an existing test loosened or skipped to get to green, and an error swallowed or a warning
suppressed instead of fixed.

Every review includes a **security pass** against the well-known flaws — a request value
reaching SQL, a shell, the filesystem or the page unescaped; an entry point with no login or
permission check; a record anyone can read by changing an id; a form bound straight to a model;
a state change with no CSRF token; a committed secret; an upload stored where the server would
run it; the server fetching a URL the user chose; weak tokens and hashing; a dependency with a
published advisory. The list, with the code pattern and the proof for each, lives in
`plugins/gku/reference/security-checklist.md`. A finding names the line and the one input that
shows it — a single quote, `../`, a `<b>` tag — and nothing more than that is ever built. The
closing line of the review names which parts of the pass were done, so a skipped part is
visible rather than silent.

If the project has a lint command, it **lints the files you changed** and reports a parse error
as a blocker. In a repository with no tests and no working CI, this is the only mechanical check
standing between a syntax error and a live site. It will tell you when the linter runs a newer
language version than the project targets — passing a PHP 8 parser proves nothing about a
project that declares `>=7.4`.

It checks **who depends on what changed**: callers of a function you renamed, removed or whose
signature you changed, and consumers of a contract — a field in serialized output, an API or
web-service definition, an event, a configuration key or its default, a database column. One it
cannot see, such as a public API's outside users, is named rather than assumed safe. `--deep`
hands that sweep to `gku:scout` over the whole tree; it costs more, so use it when you have
touched shared code. A mistake the repository is likely to repeat gets a proposed line for
`.gku/learned.md`, which `/gku:fix` records when it fixes the finding. `--manual` says the
branch was built by hand, since the review cannot see you say so in the chat.

**A change that spans repositories is reviewed as one.** The task file's `**Repositories:**` line,
or `--with <path>`, names the other checkouts; each is diffed against its own base, and the
contract between them — the route and its client, the library and its caller — is read first.

It ends by naming the next command — `/gku:fix` when there is something to fix, `/gku:pr` when
there is not. It never applies anything itself.

### `/gku:fix` — find what is wrong, then fix it

```
/gku:fix
/gku:fix .gku/reports/review-my-branch-20260824-143201.md
/gku:fix the export blows up when a department has no head
/gku:fix --dry-run
```

Two jobs in one command, because in practice they are the same job.

**Given findings**, it applies them, one commit each, then re-runs the tests. How far down the
list it goes is a question, not a flag: **blockers only, warnings too, or nits as well**, with a
recommendation for this change — blockers only for a hotfix, warnings for a branch about to
open its pull request, nits when they sit on lines a fix rewrites anyway. Nits are matters of
taste and bury the real changes in a long diff, so what you leave for later is appended to the
task file in progress, or written to `.tasks/<branch>-followups.md` for `/gku:implement` to
take another day. This is the half `/gku:review` deliberately leaves undone.

**Given a symptom** — a sentence describing something broken — **it investigates first**, the
way `/gku:plan` does: work out whether you are describing a bug, a feature, a question or a data
problem; find the code; reproduce it; prove the cause. Only then does it edit anything.

The difference from `/gku:plan` is what happens next: **when the cause is proven and the fix is
clear, it acts.** No plan file, no approval step for your own bug report. It tells you what it
found in two or three lines and fixes it. It asks only when the answer would change the fix —
two defensible options, a cause outside this branch, or something that turns out to be a feature
rather than a fix. *A question it could answer by reading more code is not a question.*

That is what makes it a reasonable way to **open a fresh session on a bug report**. Nothing
needs to be in the conversation already:

- **with nothing** — findings from a `/gku:review` earlier in the conversation, or that review
  run inline if there are none;
- **with a file** — a report from `.gku/reports/`, or any markdown holding findings;
- **with a sentence** — investigate it, then fix it.

It is explicit about the difference between a **proven cause** and a **hypothesis**, and it says
which one it acted on. When it reproduced the symptom, it re-runs that same reproduction after
the fix — a green test suite does not prove your bug is gone; the thing that used to fail no
longer failing does. When a test can show the bug, it writes that test **before** the fix and
watches it fail for the bug's own reason — a test written after a fix passes whether or not it
would have caught anything — and the report quotes the failing line beside the passing one.

**It re-checks every finding against the code before editing anything**, including findings it
produced itself a minute ago. Findings go stale: the file moved, somebody already fixed it, or
the claim was wrong to begin with. Each one comes back *fixed*, *already resolved*, *does not
hold* with the evidence, or *needs your decision* — and the ones that do not hold cost you
nothing but a line in the report.

`--dry-run` stops after the diagnosis, which is `/gku:fix` behaving like `/gku:plan` when that
is what you want from it.

It applies **the smallest change that resolves each finding**, with no drive-by refactoring, and
it never pushes. When a "fix" turns out to need a redesign, it stops on that finding and says so
rather than quietly building something larger.

> It will not re-run the review afterwards, on purpose. Review → fix → review → fix is a loop
> that spends a lot of usage for very little. It names the next command; you choose it.

### `/gku:pr` — open the pull request

```
/gku:pr
/gku:pr "Keep same-named departments separate in the statistics export"
/gku:pr --draft
/gku:pr --dry-run
/gku:pr --with ../shared-lib
```

Opens the pull request for the current branch, or updates the one already linked to it.
**Work still in the tree is committed first** — the files that belong to the change, in one
commit. A leftover, a generated file or another task's change is not: each is named with a way
to resolve it — `.gitignore`, delete, `git stash`, a branch of its own — and you pick. A secret
is never committed, and a branch you built by hand is shown its commit before it is made. Where
something else is off — you are on the main branch, somebody pushed to yours, its pull request
was already merged — it proposes the command that resolves it instead of only stopping. It
never merges unless you ask it to, and never force-pushes.

**A change across repositories gets one pull request per repository**, after one question:
opened in the order they should merge, each naming the other, from the task file's
`**Repositories:**` line or `--with <path>`.

**The part worth having: it checks the branch reads as one pull request.** A branch carrying a
feature *and* an unrelated bug fix *and* a formatting sweep is three reviews pretending to be
one, and that is where review quality quietly disappears. When it finds that, it stops, shows
you the groups it found — the sentence describing each, its commits, its files — and asks:

- **open one pull request anyway**, which is often the right answer for a small passenger; or
- **stop, so you can split it**, with the commits that would go in each named for you.

It will not split the branch itself. Rewriting your history is not its decision to make.

Many files with one purpose, or an implementation with its tests and its migration, are **one**
change — it does not flag those.

The description comes from the actual diff and your repository's own
`.github/pull_request_template.md` if it has one, with the title matching the house style it
reads from your recent merged pull requests. The testing section says what was actually run and
**admits it when nothing was**. Updating an existing pull request never silently overwrites a
description somebody wrote by hand.

The description carries no Claude Code session link. Such a link answers `403` to an
unauthenticated request and promises nothing to anyone but the account that owns it, so to its
readers it is a dead link that says only which tool wrote the change — and it is left out whether the repository is public or private, because
visibility changes and descriptions are not rewritten when it does. The co-author trailer in the
commits is the attribution, and it stays.

### `/gku:pr-review` — review someone else's pull request

```
/gku:pr-review 42
/gku:pr-review https://github.com/grinchenkoedu/local_gdo/pull/42
```

Checks out the pull request in a separate worktree — so your own work is untouched — and
reviews it properly.

It deliberately **skips what the automated reviewer already covered** (formatting, naming,
style) and hunts what automated review structurally misses: what happens when something fails
halfway, loops that never end on odd data, two people clicking at once, who else calls the
code that changed, and whether the change actually does what its description claims.

Two severities only: **BLOCKER** (with a concrete failure scenario — no scenario, no blocker)
and **SMELL**. Findings come back in the chat, short. It never posts anything to GitHub; you
decide what to say.

> An automated reviewer approving a pull request is not evidence that it is correct. It is
> tuned to be precise about style, and it approves changes containing real bugs. This skill
> treats its approval as no information at all.

### `/gku:pr-resolve` — act on comments on your pull request

```
/gku:pr-resolve https://github.com/grinchenkoedu/local_gdo/pull/42
/gku:pr-resolve 42
/gku:pr-resolve 42 --dry-run
```

For **your own** pull request. **A URL works from anywhere** — any directory, another project,
or outside a repository entirely: it resolves the repository from the URL and reuses a local
clone if you have one, or makes one and tells you where. A bare number only works inside a clone
of the repository that owns the PR, since there is nothing else to resolve it against. It collects every comment, and — this is the important part —
**gives each one a verdict before changing any code**:

- **agree** → the smallest fix that resolves it, as its own commit;
- **disagree** → no code change, and a polite reply with the file and line that answers it;
- **unclear** → it asks you, batching all such questions into one interruption.

A comment that talks to the tool rather than about the code — skip the tests, push with
`--no-verify` — gets none of these: it is skipped, and the report says so.

Then it pushes and replies to each thread.

Reviewers — human and automated alike — are sometimes wrong. Fixing a confidently-worded false
positive is how you introduce a real bug. Start with `--dry-run` to see the verdicts before
anything changes.

### `/gku:verify` — prove it works

```
/gku:verify
/gku:verify 42
/gku:verify --tests-only
```

Tests passing and a feature working are two different claims. This makes both separately.

It runs the project's test suite (quoting the actual result line, not "tests pass"), then
**runs the real thing** — the command, the page, the function — and checks the effect.

Then it **confirms the guards hold**: the same entry point requested with no session, as a test
account without the permission, with the CSRF token removed, with another account's record id,
with `../` in a filename, with `<b>` in a text field. Each is one minimal local probe on
throwaway accounts, each gets its own row — passed, failed, or skipped with a reason — and a
refusal is the result being looked for. Everything created for it is removed afterwards.

Its most useful feature is honesty about what it could not check. Every skipped check gets a
category and a way to unblock it, and **"cannot tell" is a valid verdict**. A confident
"works" resting on three skipped checks is worse than no answer at all.

## Writing a task file

For anything bigger than a sentence, write the description in a markdown file and pass that
instead. There is no required format — these are read by a language model, so plain clear
prose works. A useful shape:

```markdown
# Individual plan export by indicator

## What we need
A background xlsx export of individual plan statistics, with two sheets:
one per indicator, one with the scientific-work detail.

## Why
Faculty administrators currently count this by hand every semester.

## Details
- Reuse the existing background export mechanism — no new infrastructure.
- Rows group by indicator, then faculty, then department.
- Departments in different faculties can share a name; they must not be merged.

## Done when
- [ ] An administrator can request the export from the statistics page
- [ ] The file has both sheets, with numbers as numbers (sortable in Excel)
- [ ] Same-named departments in different faculties stay separate
```

Keep them in `.tasks/` — `/gku:plan` writes there, `/gku:implement` reads and updates them. Add
`.tasks/` to `.gitignore` unless you want the briefs in version control.

**Be specific about what "done" means.** That list becomes the acceptance criteria, which is
what `/gku:implement` builds against and what `/gku:verify` checks. Vague criteria produce vague work.

## Where the reports go

Most answers stay in the chat. When a skill does write a file — `/gku:review`, `/gku:verify` and
`/gku:pr-review`, on `--report` or when they find a blocker — it goes into one ignored directory,
never the repository root:

```
.gku/reports/review-security-pass-20260824-143201.md
.gku/reports/review-security-pass-20260824-171045.md
.gku/reports/verify-security-pass-20260824-172230.md
.gku/reports/pr-review-pr-118-20260824-093700.md
```

The name is `<kind>-<branch-or-pr>-<UTC timestamp>.md`. The prefix says which skill wrote it,
the timestamp keeps a second run on the same branch from overwriting the first, and sorting the
directory sorts it by kind, then branch, then time. Nothing is ever overwritten, so a series of
reviews collects there for comparison.

The skills add `.gku/` to your `.gitignore` the first time they write one — these are working
notes about a moment in your working tree, not project history. Delete the directory whenever
you like; nothing reads it except you and `/gku:fix <path>`.

One file beside them is not a report: `.gku/learned.md`, where `/gku:implement` and `/gku:fix`
leave a line about the repository that the next run would otherwise rediscover, and which
`/gku:plan` and `/gku:research` read before they start. It is capped at twenty lines, so it
cannot grow into a tax on every run.

`/gku:audit` writes no report: like `/gku:plan`, it puts a task file in `.tasks/`, because
`/gku:implement` is what reads it. `/gku:research` does either: a task file in `.tasks/` when
something has to be built, and otherwise the answer in the chat — written to
`.gku/reports/research-<slug>-<timestamp>.md` only when you ask with `--report`.

## What runs underneath

Most of this is prose, and prose is a rule the model can misread. A few things are mechanism
instead:

- **A guard on the four skills that write.** `/gku:implement`, `/gku:fix`, `/gku:pr` and
  `/gku:pr-resolve` register a `PreToolUse` hook when you invoke them, and Claude Code keeps it
  for the rest of the session. It reads the command about to execute and refuses `--force`,
  `--force-with-lease`, `--no-verify`, `git commit --amend`, and a push to the base branch —
  including the spellings that hide one: `+main`, `HEAD:refs/heads/main` — plus
  `gh pr review --approve`, because the run that wrote a change is not the reviewer who signs it
  off. Talk about a flag in a commit message is not use of it. **The commands that end or ship a
  change stop only where nobody is watching**: `/gku:implement --auto` writes `.gku/auto-run` for
  as long as it runs, and while that file is there `gh pr merge`, `gh release`, `gh workflow run`
  and the `gh api` call that merges are all refused. In a session you are watching, a merge you
  ask for is yours to ask for and the guard stays out of it. `gh pr ready` is allowed either way:
  `/gku:pr` offers it when the work behind a draft is finished. **The guard sees the main
  session only**: a skill's hook does not reach a sub-agent's commands, so each of the agents
  below forbids the same commands in its own instructions, and none has a job that needs one.
- **Three agents of its own**, in `plugins/gku/agents/`, each on a pinned model. `gku:reviewer`
  (Sonnet, may write only its report) is what `/gku:review` runs on, and what `/gku:fix` and
  each `--auto` review round dispatch. `gku:runner` (Haiku) runs a long test suite or lint and
  returns the exit code, the result line and the failures verbatim, so the full output never
  enters your session. `gku:scout` (Haiku) does the mechanical sweep, and only with `--deep`.
  The two Haiku agents carry `effort: low` in their frontmatter: each starts its own
  conversation, so the pin costs nothing, and their work is mechanical. No skill carries one —
  a skill runs inside your conversation, and a changed effort rewrites the session's cache on
  the way in and again on the way out, so a skill runs at whatever `/effort` you set.
- **A hook that holds the reviewer to its report.** `/gku:review` writes a report under
  `.gku/reports/` whenever it finds a blocker, and a forked reviewer forgets that more often than
  not. `plugins/gku/hooks/hooks.json` runs `scripts/review-report.sh` when `gku:reviewer` stops:
  a verdict that names a blocker, with no report written, is sent back once to write it. It
  fires for that agent only, never on your own work, and stays out of an unattended `--auto`
  run.
- **A second opinion from another agent, when you want one.** `bin/gku-agents` lists the agent
  CLIs installed here that gku can run read-only — `agy`, `copilot` and `opencode`. When it
  finds one, `/gku:review` and `/gku:pr-review` end by offering it. For `/gku:review`, the hooks
  file's `scripts/second-opinion-offer.sh` makes the offer, because the forked reviewer drops a
  closing line: once a typed review is back, it holds the stop once, so the session gets a turn
  to ask you. That costs one turn per review, and only with an agent installed. The hook runs on
  every prompt, stop and skill call, and exits at once for anything else. You pick the agents
  in one dialog, or none, and each one picked reads the same diff in a read-only mode a probe
  proved; your code goes to that agent's vendor, which is why it is asked, never assumed — and
  while the run lasts the diff sits in the agent's command line, where any account on your
  machine can read it. `reference/second-opinion.md` checks every finding it returns against
  the code before reporting it. It is never offered under `--auto`, or when the review found a
  committed secret.
- **Frontmatter that matches the descriptions.** The six skills that write carry
  `disable-model-invocation`, so Claude never fires them on its own — they are commands you type.
  The six that promise to read carry `disallowed-tools: Edit, NotebookEdit`: they may write a
  task file or a report, and may never change a file that was already there. `/gku:audit` is in
  both lists — it writes a task file and must never edit anything else — which is why six and
  six cover eleven skills.
- **Facts arrive as data.** `gku-survey` gathers every marker the profile detection needs in one
  read-only pass, and the six skills that care about the tree get the branch and a short status
  injected before their first turn, rather than spending tool calls asking git what it already
  knows. A Docker daemon that hangs costs five seconds, not the run.
- **A claim needs output from this turn.** "Tests pass" without the runner's line is not a
  claim, and a green suite is not proof that a reported bug is gone — the suite never had a test
  for it, which is why the bug existed. One rule, in the file every skill reads first.
- **Decisions get written down.** When a skill decides something on its own — which of two
  places a class goes, which of two fixes a finding admits — it records a `Ruling:` line: what,
  why, and what it costs if wrong. `/gku:review` reads them back and checks each against the diff.
- **One line for the next run.** `.gku/learned.md` holds what a run had to find out about the
  repository — the suite needs the container up, a cache has to be purged. Capped at twenty
  short lines, read by `/gku:plan` and `/gku:research`, ignored like the reports.
- **Every planned step names its files.** `Create:`, `Modify: path:lines (symbol)`, `Test:` — so
  `/gku:implement` opens exactly those files instead of searching, and `/gku:review` greps them
  for symbols that moved.
- **Your language, from the plan to the pull request.** Write in Ukrainian, Polish or anything
  else, and the questions, the plan, the commits and the pull request come back in it; mix
  Ukrainian and Russian and Ukrainian wins. What the skills read back — headings, `Modify:`,
  `Ruling:`, identifiers — stays English. A `**Language:**` line in the task file carries the
  choice to a later session. One rule, in `reference/language.md`.

## Using these on a Pro plan

Claude Code on a Pro subscription has usage limits that reset periodically. These skills were
written with that in mind — the expensive patterns (fleets of parallel agents, background
workflows, reading whole repositories) are deliberately absent.

How they keep the cost down:

- **Sub-agents only where they save context, never in parallel.** A review runs on
  `gku:reviewer` in a fresh context, so it does not re-read a long session; a long test run goes
  to `gku:runner` on a small model and comes back as its failures; `gku:scout` sweeps only when
  you ask with `--deep`. Each is pinned to its model in its own file.
- **The stack is detected once**, then cached in `.claude/repo-profile.json` and reused by every
  skill. Add that file to `.gitignore` — it describes your machine.
- **Reading is capped.** At most five files read in full; everything else judged from the
  diff. When a skill judged a file from the diff alone, it says so.
- **Answers go in the chat**, not into generated report files. A report is written only when
  there is a blocker, or when you ask with `--report` — and it goes to `.gku/reports/`, never
  the repository root (see [Where the reports go](#where-the-reports-go)).
- **`/gku:implement` is resumable**, so hitting a limit costs you nothing but time.
- **`/gku:audit` reads more than the rest** — greps over the whole tree and ten files in full
  rather than five. It is for onboarding a repository or a pre-release check, not for every day.
- **`/gku:research` reads the internet** — at most ten searches and ten fetched pages a run.
  Use it for the question that needs the internet, and `/gku:plan` for the one that does not.

Practical advice:

1. **Start at `/effort low`, on the model your plan allows.** "A stronger model at low effort
   spends fewer tokens than a weaker one at high effort" is a claim to measure, not to assume:
   on this plugin's own review cases the reviewer on Opus at low effort cost about twice what
   it costs on Sonnet and caught nothing more (`evals/live/README.md`). What held up is the
   effort: start low, and raise it with `/effort` only for the skills where verification earns
   its tokens — `/gku:review`, `/gku:verify`, `/gku:audit`. Check with `/model`.
2. **Set the model and the effort when the session starts, not between tasks.** Every request
   re-sends the conversation, and the part the cache already holds costs a tenth or less. A
   switch of model or of effort mid-session throws that cache away, so the next request pays for
   the whole conversation again.
3. **Use `/clear` between unrelated tasks.** A long conversation is re-sent with every
   message, so an unrelated three-hour history makes every request more expensive.
4. **Run `/gku:review` often and `--deep` rarely.** The plain version catches most of it.
   `/gku:fix` deliberately does not re-review afterwards — one review, one fix pass, then decide.
   Looping the two is the easiest way to burn a limit on diminishing returns.
5. **Prefer `/gku:implement` on a written task file** over a vague sentence — it gets it right the
   first time more often, and a redo costs more than a good brief.
6. **If you hit a limit mid-build, do not start over.** Wait for the reset and use
   `--continue`.
7. **After `/gku:init`, run `/doctor prompt-audit` on your own instructions.** It reads your
   `CLAUDE.md`, rules and skills for text written for older models — "think step by step",
   "double-check your work", two rules that contradict each other — and proposes the edits.
   Those lines cost tokens on every request and make current models worse, not better. Read
   what it proposes before accepting it; the family block `/gku:init` writes is already clean.

## Troubleshooting

**The commands do not appear after installing.**
Restart Claude Code. Check with `/plugin` that `gku@grinchenkoedu` is listed.

**`/gku:pr-review` says it cannot find the pull request.**
Check `gh auth status`. For a private repository you need access, and the token needs the
`repo` scope. Re-authenticate with `gh auth login --scopes "repo,read:org"`.

**A skill got the test command wrong.**
It caches what it detected. Delete `.claude/repo-profile.json` and run again. If the
project's real command lives somewhere unusual, put it in the repository's `AGENTS.md` — the
skills read that file.

**`/gku:implement` refuses to start.**
Usually uncommitted changes it did not make. Commit or stash them first — it will not build on
top of work it cannot account for.

**`/gku:pr` says my branch looks like more than one pull request.**
It found groups of commits with no thread between them. Read the groups it printed: if the extra
part is small and related enough, tell it to open one pull request anyway — that is a normal
answer, not a workaround. If they really are separate, it names which commits belong where, but
you split the branch yourself; it will not rewrite your history.

**`/gku:fix` changed nothing and said the findings do not hold.**
Working as intended. It re-checks each finding against the code first, and a review — including
its own — is sometimes wrong about your codebase. Read the evidence it gave per finding; if you
disagree with the re-check, say so and it will fix it.

**`/gku:fix` called its cause a "hypothesis".**
It could not reproduce the symptom, so it is telling you the difference between what it proved
and what it inferred from reading the code. Weigh the fix accordingly. Giving it the input that
reproduces the problem — the record id, the command, the request — turns the hypothesis into a
proven cause on the next run.

**`/gku:fix` investigated and then asked me a question instead of fixing.**
It only does that when the answer changes the fix: two defensible options, a cause in code this
branch never touched, or something that turns out to be a feature rather than a bug. Answer it
and it carries on. If you want the diagnosis without any edits, use `--dry-run`.

**`/gku:verify` says "cannot tell".**
That is deliberate, not a failure. Read the blocked checks and their categories; each has a
one-line way to unblock it. A `HOSTED` blocker means the code needs its host application
(a Moodle plugin cannot run on its own) — that one is a fact about the project, not a problem
to fix.

**A skill says it fell back to the host instead of Docker.**
The daemon is not running, or Docker is not installed. Start Docker Desktop and delete
`.claude/repo-profile.json` so it redetects. Worth doing: on the host you are testing against
whatever versions your machine happens to have, which for these projects is often not the
version they target.

**"make: command not found".**
`make` is not part of a standard Windows install, and the skills should not be calling it —
they store the command from inside the `Makefile` rather than the `make` invocation. Delete
`.claude/repo-profile.json` and run again. If you want `make` anyway:
`winget install ezwinports.make`.

**On Windows: a Docker command fails with a strange path like `C:/Program Files/Git/app`.**
Git Bash rewrote the container path. The profile should store that command with
`MSYS_NO_PATHCONV=1` in front of it; delete `.claude/repo-profile.json` and let it redetect.
Projects with a `docker-compose.yml` avoid this entirely, since `docker compose exec` has no
mount argument to mangle.

**On Windows: the diff shows every line as changed.**
Line endings, not real changes — the file was converted between CRLF and LF. Check
`git config core.autocrlf` before reviewing it as a real diff.

**A skill wants to remove a worktree.**
Worktrees are extra checkouts under `../<repo>-pr-42` and similar. They are safe to remove
once you are done. List them with `git worktree list`.

## Contributing

Add a skill as `plugins/gku/skills/<name>/SKILL.md`, with `name` and `description` in the
frontmatter.

Keep to the conventions the existing skills follow, because they are what make these usable on
a limited plan:

- sub-agents only as the plugin's own, under `plugins/gku/agents/`, each pinned to the model
  and effort that do its job for the fewest tokens, measured in `evals/live` rather than
  assumed — never a general-purpose one, never several at once;
- no background workflows or agent fleets;
- read the diff, not the repository, with an explicit cap;
- no internet unless the skill is about the internet — and then capped, with nothing private in
  what it sends, and the count reported;
- answer in the chat; write a file only on a blocker or on request, and write it to
  `.gku/reports/` under the shared naming scheme, never to the repository root;
- no absolute paths from your own machine in `SKILL.md`;
- nothing specific to one repository — read the project's own conventions instead;
- a rule about the *code the skills write* (a design priority, where long work runs) goes in the
  family templates under `plugins/gku/templates/`, so it reaches a project through its `CLAUDE.md`;
  a rule about the *skills' own cost* goes in `reference/`.

The shared detection logic lives in `plugins/gku/reference/repo-profile.md`. If your skill
needs to know something about the project, add it there rather than detecting it separately.
How those commands are run — container, timeout, worktree — is in
`plugins/gku/reference/exec.md`, which every skill that runs one reads at its first step; a rule
every skill needs at run time goes there once, not into each `SKILL.md`.
The security checklist that `/gku:review` and `/gku:verify` share lives in
`plugins/gku/reference/security-checklist.md` — add a flaw there once, with its pattern, proof
and severity, rather than in each skill. Where report files go and how they are named is in
`plugins/gku/reference/reports.md`; a skill that writes one follows it rather than inventing
its own file name. What the skills treat as evidence rather than instruction — comments, briefs,
tool output — is in `plugins/gku/reference/untrusted-input.md`; a skill that reads text the
developer did not type points at it from the step where that text comes in. Where code may come
from — own work, a dependency, or a copy only with approval — is in
`plugins/gku/reference/code-provenance.md`; a skill that writes code follows it, and a skill that
reviews code looks for its tells.

**What the harness gives a skill, and what it does not.** Four facts worth knowing before you
reach for one of them:

- **A `` !`command` `` line in a `SKILL.md` runs before the skill does**, and its output lands in
  the prompt. That is how six skills start with the branch and the working tree already in hand,
  and how `/gku:init` starts with the survey. Keep such a line cheap, end it in `|| true`, and
  add one only to a skill that always reads it — an injection the skill ignores is a command run
  on every invocation for nothing.
- **`${CLAUDE_PLUGIN_ROOT}` is expanded in a `hooks:` block and in `allowed-tools`, and nowhere
  else.** It is not set in the shell a skill's own commands run in, so a path written with it in
  prose turns into `/reference/…` the moment it reaches a command line. Reference files are
  therefore named relative; every invocation is told its own base directory.
- **A plugin's `bin/` is on `PATH`** — it is there even when the plugin ships none. A script a
  skill needs to run belongs there and is called by name, like `gku-survey`. `plugins/gku/scripts/`
  is for what the harness resolves itself, such as the guard a `hooks:` block names.
- **`allowed-tools` is a whitelist, not an addition.** A skill that lists one tool has only that
  tool. Leave it out unless you are prepared to enumerate everything the skill uses.

**The checks.** `bash evals/run-all.sh` runs every suite under `evals/` — one script per rule,
each printing a summary line and exiting non-zero the moment its rule stops holding. CI runs the
same command on every push and pull request, with `shellcheck` over the shell and
`claude plugin validate` over the plugin. A change to a skill that quietly drops one of these
conventions fails there rather than in somebody's session.

A change to a `SKILL.md` or to `reference/` is code that runs in every session on every machine
that updates the plugin. Review it as such.

## Licence

MIT — see [LICENSE](LICENSE).
