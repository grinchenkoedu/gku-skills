#!/usr/bin/env bash
# Antigravity plugin build & invariants, asserted: run it from anywhere.
#
#   bash evals/agy/build.sh
#
# Verifies that agy-plugins/gku is up to date with plugins/gku, that every
# generated SKILL.md body stays under Antigravity's 24,000-byte cap, that no
# Claude-only syntax or stale hook/agent names leaked into agy-plugins/gku/,
# that trust gates still protect both .claude/ and .gemini/, and that
# agy plugin validate --strict passes when agy is installed.
#
# Exits 0 when all checks pass, 1 otherwise.

set -u

root="$(cd "$(dirname "$0")/../.." && pwd)"
agy_dir="$root/agy-plugins/gku"
fails=0
note() { printf 'FAIL  %s\n' "$1"; fails=$((fails + 1)); }

if ! python3 "$root/scripts/build-agy.py" --check >/dev/null 2>&1; then
  note 'agy-plugins/gku is out of date with plugins/gku (run python3 scripts/build-agy.py)'
fi

[ -f "$agy_dir/plugin.json" ] || note 'missing agy-plugins/gku/plugin.json'
[ -f "$agy_dir/hooks.json" ]  || note 'missing agy-plugins/gku/hooks.json'

for f in "$agy_dir"/skills/*/*.md; do
  [ -f "$f" ] || continue
  rel="${f#"$agy_dir/"}"
  if grep -qE '!`[^`]+`' "$f"; then
    note "agy $rel still contains Claude inline shell injection !\`...\`"
  fi
  if grep -q 'gathered before this skill ran' "$f"; then
    note "agy $rel still claims branch/status was gathered before the skill ran"
  fi
  if grep -qE '\bgku:(reviewer|runner|scout)\b' "$f"; then
    note "agy $rel still dispatches Claude-namespaced gku:<agent> instead of reviewer/runner/scout"
  fi
  if [ "$(basename "$f")" = "SKILL.md" ]; then
    body_bytes="$(awk '
      NR == 1 && $0 == "---" { in_fm = 1; next }
      in_fm && $0 == "---" { in_fm = 0; next }
      !in_fm { print }
    ' "$f" | wc -c | tr -d ' ')"
    if [ "$body_bytes" -ge 24000 ]; then
      note "agy $rel body is $body_bytes bytes (limit: 24000)"
    fi
  fi
done

# Review skill on Antigravity must distinguish caller vs dispatched reviewer,
# keep "You never offer a second opinion" in agents/reviewer.md, and carry Step 6b.
rev="$agy_dir/skills/review/SKILL.md"
grep -q 'invoke_subagent' "$rev" || note 'agy review/SKILL.md does not instruct dispatching reviewer via invoke_subagent'
grep -q 'dispatched as `reviewer`' "$rev" || note 'agy review/SKILL.md does not tell dispatched reviewer to skip re-dispatching itself'
grep -q '## Step 6b — Offer a second opinion' "$rev" || note 'agy review/SKILL.md is missing Step 6b second-opinion offer'
grep -q 'You never offer a second opinion' "$agy_dir/agents/reviewer.md" || note 'agy agents/reviewer.md dropped "You never offer a second opinion" rule'
for f in "$rev" "$agy_dir/reference/second-opinion.md"; do
  rel="${f#"$agy_dir/"}"
  grep -q 'second-opinion-offer.sh' "$f" && note "agy $rel still references unshipped second-opinion-offer.sh"
  grep -q 'review-report.sh' "$f" && note "agy $rel still references unshipped review-report.sh"
done

# Trust gates must protect both .claude/ and .gemini/ (and CLAUDE.md + GEMINI.md).
for rel in reference/untrusted-input.md skills/fix/SKILL.md skills/pr-resolve/SKILL.md skills/pr-review/SKILL.md; do
  f="$agy_dir/$rel"
  grep -q '\.claude/' "$f" || note "agy $rel dropped .claude/ from trust gates"
  grep -q 'CLAUDE\.md' "$f" || note "agy $rel dropped CLAUDE.md from trust gates"
  grep -q '\.gemini/' "$f" || note "agy $rel missing .gemini/ in trust gates"
  grep -q 'GEMINI\.md' "$f" || note "agy $rel missing GEMINI.md in trust gates"
done

# Always-on Antigravity guard must be documented in agy exec.md.
grep -q 'hooks.json' "$agy_dir/reference/exec.md" || note 'agy reference/exec.md does not document plugin-wide hooks.json guard'

# Antigravity helper invocations must set GKU_HOST=agy and resolve installed plugin bin/ path.
grep -q 'GKU_HOST=agy' "$agy_dir/skills/pr-review/SKILL.md" || note 'agy pr-review/SKILL.md does not set GKU_HOST=agy when calling gku-agents'
grep -q 'GKU_HOST=agy' "$agy_dir/reference/second-opinion.md" || note 'agy reference/second-opinion.md does not set GKU_HOST=agy when calling gku-agents'
grep -q 'plugins/gku/bin/gku-survey' "$agy_dir/skills/init/SKILL.md" || note 'agy init/SKILL.md does not resolve installed plugins/gku/bin/gku-survey'
grep -q 'plugins/gku/bin/gku-survey' "$agy_dir/reference/repo-profile.md" || note 'agy reference/repo-profile.md does not resolve installed plugins/gku/bin/gku-survey'

if command -v agy >/dev/null 2>&1; then
  if ! agy plugin validate "$agy_dir" --strict >/dev/null 2>&1; then
    note 'agy plugin validate agy-plugins/gku --strict failed'
  fi
fi

if [ "$fails" -eq 0 ]; then
  printf 'agy-build: agy-plugins/gku is up to date, valid, and under 24000 bytes\n'
else
  printf 'agy-build: %s problem(s)\n' "$fails" >&2
fi
exit $((fails > 0))
