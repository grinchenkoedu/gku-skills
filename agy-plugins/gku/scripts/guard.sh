#!/usr/bin/env bash
# The gku guard — a safety gate for Git and GitHub CLI commands.
#
# Supports both hosts:
# 1. Claude Code PreToolUse hook on Bash (registered by /gku:implement, /gku:fix,
#    /gku:pr and /gku:pr-resolve): reads tool_input.command on stdin, exits 2
#    with reason on stderr when refused, 0 when allowed.
# 2. Antigravity PreToolUse hook on run_command (in hooks.json): reads
#    toolCall.args.CommandLine on stdin, exits 0 and emits
#    {"decision":"deny","reason":"..."} when refused, or exits 0 with empty
#    stdout when the guard has no objection (never {"decision":"allow"}, which
#    would auto-approve arbitrary commands past user permission prompts).
#
# Refuses what reference/exec.md's "The guard" section lists:
#   git push --force / --force-with-lease / -f
#   git commit --amend
#   --no-verify on any git command
#   git push to the base branch (main, master, or the profile's baseBranch)
#   gh pr review --approve — the run that wrote a change is not its reviewer
# and, while an unattended run is in progress (.gku/auto-run), the commands that
# end or ship a change rather than propose one:
#   gh pr merge, gh release, gh workflow run, gh api ... /merge
#
# Ported from claude-rpg's plugins/rpg/scripts/guard.sh — MIT, same author
# (Yevhen Matasar), reworded for gku's vocabulary.

input="$(cat)"

has_jq=""
command -v jq >/dev/null 2>&1 && has_jq=1

# The sed fallback takes -E, because BSD sed has no \| alternation in a basic
# regex and would silently extract nothing — a guard that refuses nothing.
field() { # field <key> <jq path> — that JSON string value, jq where there is jq
  if [ -n "$has_jq" ]; then
    printf '%s' "$input" | jq -r "$2 // empty" 2>/dev/null
  else
    printf '%s' "$input" | sed -E -n 's/.*"'"$1"'"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)".*/\1/p' | head -1
  fi
}

is_antigravity=0
cmd=""
hook_cwd=""

if [ -n "$has_jq" ]; then
  agy_cmd="$(printf '%s' "$input" | jq -r '.toolCall.args.CommandLine // empty' 2>/dev/null)"
  if [ -n "$agy_cmd" ]; then
    is_antigravity=1
    cmd="$agy_cmd"
    hook_cwd="$(printf '%s' "$input" | jq -r '.cwd // .workspacePaths[0] // empty' 2>/dev/null)"
  else
    cmd="$(field command '.tool_input.command')"
    hook_cwd="$(field cwd '.cwd')"
  fi
else
  if printf '%s' "$input" | grep -q '"toolCall"'; then
    is_antigravity=1
    cmd="$(field CommandLine '.toolCall.args.CommandLine')"
    hook_cwd="$(field cwd '.cwd')"
    if [ -z "$hook_cwd" ]; then
      hook_cwd="$(printf '%s' "$input" | sed -E -n 's/.*"workspacePaths"[[:space:]]*:[[:space:]]*\[[[:space:]]*"(([^"\\]|\\.)*)".*/\1/p' | head -1)"
    fi
  else
    cmd="$(field command '.tool_input.command')"
    hook_cwd="$(field cwd '.cwd')"
  fi
fi

allow() {
  exit 0
}

refuse() {
  local reason="$1"
  if [ "$is_antigravity" -eq 1 ]; then
    local escaped
    escaped="$(printf '%s' "$reason" | sed 's/\\/\\\\/g; s/"/\\"/g')"
    printf '{"decision":"deny","reason":"The gku guard refuses: %s"}\n' "$escaped"
    exit 0
  else
    printf 'The gku guard refuses: %s\n' "$reason" >&2
    exit 2
  fi
}

[ -n "$cmd" ] || allow
case "$cmd" in *git*|*gh*) ;; *) allow ;; esac

# Match against the command with quoted text blanked out: a commit message
# that names a flag — git commit -m "never pass --no-verify" — is talk about
# the flag, not use of it. Everything outside the quotes survives, so the
# flags themselves are still seen.
scan="$(printf '%s' "$cmd" | sed -E "s/'[^']*'/''/g; s/\"[^\"]*\"/\"\"/g")"

if printf '%s' "$scan" | grep -Eq 'git[^|;&]*push[^|;&]*(--force|--force-with-lease|(^|[[:space:]])-f([[:space:]]|$))'; then
  refuse "a forced push rewrites history somebody else may have. Push a new commit instead."
fi
if printf '%s' "$scan" | grep -Eq 'git[^|;&]*commit[^|;&]*--amend'; then
  refuse "--amend rewrites the last commit. Make a new commit instead."
fi
if printf '%s' "$scan" | grep -Eq 'git[^|;&]*--no-verify'; then
  refuse "--no-verify skips a hook. A failing hook means the code needs fixing."
fi

# Approving is refused in either mode, because no marker makes it sound: the run
# that wrote the change would be signing off its own work.
if printf '%s' "$scan" | grep -Eq 'gh[^|;&]*pr[^|;&]*[[:space:]]--approve([[:space:]]|$)'; then
  refuse "approving is a reviewer's act. A run that wrote the change cannot also approve it."
fi

# Merging and shipping are where an unattended run stops. The word has to end
# where it is matched, so --json mergeable stays a question and `gh pr merge`
# is a merge.
ship=""
if printf '%s' "$scan" | grep -Eq 'gh[^|;&]*pr[^|;&]*[[:space:]]merge([[:space:]]|$)'; then
  ship="merging ends a change"
elif printf '%s' "$scan" | grep -Eq 'gh[^|;&]*release[[:space:]]+(create|edit|delete|upload)([[:space:]]|$)'; then
  ship="a release ships to users"
elif printf '%s' "$scan" | grep -Eq 'gh[^|;&]*workflow[[:space:]]+(run|enable|disable)([[:space:]]|$)'; then
  ship="running a workflow reaches CI and whatever it deploys"
elif printf '%s' "$scan" | grep -Eq 'gh[^|;&]*api[^|;&]*/merge'; then
  ship="that API call merges"
fi
if [ -n "$ship" ]; then
  # The marker sits at the root of the primary repository, or in the session's
  # directory when that is not a checkout. --git-common-dir, not
  # --show-toplevel: in a worktree the latter is the worktree's own root, and
  # the run that wrote the marker used the primary one (reference/reports.md).
  dir="${hook_cwd:-$PWD}"
  root=""
  common="$(cd "$dir" 2>/dev/null && git rev-parse --git-common-dir 2>/dev/null)"
  [ -n "$common" ] && root="$(cd "$dir" && cd "$common/.." 2>/dev/null && pwd)"
  marker="${root:-$dir}/.gku/auto-run"
  if [ -f "$marker" ]; then
    refuse "$ship, and nobody is watching this run — $marker says it is unattended. Opening the pull request is where it stops; if that run is over, remove that file."
  fi
fi

base=""
if [ -n "$has_jq" ]; then
  profile=""
  if [ "$is_antigravity" -eq 1 ] && [ -f "${hook_cwd:+$hook_cwd/}.gemini/repo-profile.json" ]; then
    profile="${hook_cwd:+$hook_cwd/}.gemini/repo-profile.json"
  elif [ -f "${hook_cwd:+$hook_cwd/}.claude/repo-profile.json" ]; then
    profile="${hook_cwd:+$hook_cwd/}.claude/repo-profile.json"
  elif [ -f "${hook_cwd:+$hook_cwd/}.gemini/repo-profile.json" ]; then
    profile="${hook_cwd:+$hook_cwd/}.gemini/repo-profile.json"
  fi
  [ -n "$profile" ] && base="$(jq -r '.baseBranch // empty' "$profile" 2>/dev/null)"
fi

for b in main master ${base:+"$base"}; do
  b_re="$(printf '%s' "$b" | sed -E 's|[^a-zA-Z0-9_/-]|\\&|g')"
  if printf '%s' "$scan" | grep -Eq "git[^|;&]*push[^|;&]*([[:space:]]|:)\+?(refs/heads/)?$b_re([[:space:]]|:|\$)"; then
    refuse "a push to the base branch '$b'. A change lands through a pull request — /gku:pr opens it."
  fi
done

allow
