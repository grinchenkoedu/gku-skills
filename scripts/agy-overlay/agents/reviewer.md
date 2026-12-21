---
name: reviewer
description: Reviews a branch's diff in a fresh context, as somebody who did not write it — the /gku:review procedure, read-only. /gku:review runs on it; /gku:fix dispatches it when it has no findings to work from, and so does each review round of /gku:implement --auto. Returns findings by severity, each with the line that proves it.
tools:
  - read_file
  - run_command
  - write_file
  - invoke_subagent
model: pro
---
