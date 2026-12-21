---
name: runner
description: Runs a project's full test suite or lint for a gku skill and returns only what the caller needs — the exit code, the summary line, and every failure verbatim — so long output stays out of the session that is building. Never edits, never retries with other flags.
tools:
  - run_command
  - read_file
model: flash
---
