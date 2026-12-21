#!/usr/bin/env bash
# Antigravity plugin build & invariants, asserted: run it from anywhere.
#
#   bash evals/agy/build.sh
#
# Verifies that agy-plugins/gku is up to date with plugins/gku, that every
# generated SKILL.md body stays under Antigravity's 24,000-byte cap, that no
# Claude-only inline shell injections (!`...`) or CLAUDE.md references leaked
# into agy-plugins/gku/skills/, and that agy plugin validate --strict passes
# when agy is installed.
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

for f in "$agy_dir"/skills/*/SKILL.md; do
  [ -f "$f" ] || continue
  name="$(basename "$(dirname "$f")")"
  if grep -qE '!\`[^`]+\`' "$f"; then
    note "agy skills/$name/SKILL.md still contains Claude inline shell injection !\`...\`"
  fi
  if grep -q 'CLAUDE\.md' "$f"; then
    note "agy skills/$name/SKILL.md still references CLAUDE.md"
  fi
  body_bytes="$(awk '
    NR == 1 && $0 == "---" { in_fm = 1; next }
    in_fm && $0 == "---" { in_fm = 0; next }
    !in_fm { print }
  ' "$f" | wc -c | tr -d ' ')"
  if [ "$body_bytes" -ge 24000 ]; then
    note "agy skills/$name/SKILL.md body is $body_bytes bytes (limit: 24000)"
  fi
done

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
