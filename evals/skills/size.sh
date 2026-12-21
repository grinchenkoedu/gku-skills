#!/usr/bin/env bash
# Skill body byte cap, asserted: run it from anywhere.
#
#   bash evals/skills/size.sh
#
# Antigravity truncates SKILL.md bodies at 24,000 bytes, silently cutting off
# Rules and Edge cases at the bottom. Every skill's body (after the YAML
# frontmatter) must stay under 24,000 bytes; bulky secondary sections belong
# in sibling progressive-disclosure files beside SKILL.md.
#
# Exits 0 when every skill is under the cap, 1 otherwise.

set -u

root="$(cd "$(dirname "$0")/../.." && pwd)"
skills="$root/plugins/gku/skills"
limit=24000

fails=0
checked=0
note() { printf 'FAIL  %s\n' "$1"; fails=$((fails + 1)); }

for f in "$skills"/*/SKILL.md; do
  [ -f "$f" ] || continue
  checked=$((checked + 1))
  name="$(basename "$(dirname "$f")")"
  body_bytes="$(awk '
    NR == 1 && $0 == "---" { in_fm = 1; next }
    in_fm && $0 == "---" { in_fm = 0; next }
    !in_fm { print }
  ' "$f" | wc -c | tr -d ' ')"
  if [ "$body_bytes" -ge "$limit" ]; then
    note "$name/SKILL.md body is $body_bytes bytes (limit: $limit)"
  fi
done

[ "$checked" -gt 0 ] || { printf 'no skills found under %s\n' "$skills" >&2; exit 1; }

if [ "$fails" -eq 0 ]; then
  printf 'size: all %s skills have body < %s bytes\n' "$checked" "$limit"
else
  printf 'size: %s skill(s) over %s bytes\n' "$fails" "$limit" >&2
fi
exit $((fails > 0))
