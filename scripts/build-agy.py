#!/usr/bin/env python3
"""Build the native Antigravity plugin (agy-plugins/gku) from plugins/gku.

Usage:
  python3 scripts/build-agy.py          # regenerate agy-plugins/gku in place
  python3 scripts/build-agy.py --check  # exit non-zero if agy-plugins/gku is out of date
"""

from __future__ import annotations

import argparse
import re
import shutil
import stat
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "plugins" / "gku"
OVERLAY = ROOT / "scripts" / "agy-overlay"
DEST = ROOT / "agy-plugins" / "gku"
BODY_LIMIT = 24000

AGY_SURVEY_CMD = (
    '`if command -v gku-survey >/dev/null 2>&1; then gku-survey; '
    'elif [ -x "$HOME/.gemini/config/plugins/gku/bin/gku-survey" ]; then '
    '"$HOME/.gemini/config/plugins/gku/bin/gku-survey"; fi 2>/dev/null || true`'
)
AGY_AGENTS_CMD = (
    '`if command -v gku-agents >/dev/null 2>&1; then GKU_HOST=agy gku-agents; '
    'elif [ -x "$HOME/.gemini/config/plugins/gku/bin/gku-agents" ]; then '
    'GKU_HOST=agy "$HOME/.gemini/config/plugins/gku/bin/gku-agents"; fi 2>/dev/null || true`'
)

AGY_REVIEW_STEP_6B = """## Step 6b — Offer a second opinion (caller session only)

Skip this step when you were dispatched as `reviewer` (the reviewer stops after step 6).
In the caller session, after a direct interactive `/gku:review` (not an unattended `--auto`
or cold `/gku:fix` run), run:

```bash
if command -v gku-agents >/dev/null 2>&1; then GKU_HOST=agy gku-agents; elif [ -x "$HOME/.gemini/config/plugins/gku/bin/gku-agents" ]; then GKU_HOST=agy "$HOME/.gemini/config/plugins/gku/bin/gku-agents"; fi 2>/dev/null || true
```

If the list is empty or the findings include a committed secret, stop here. Otherwise call
`ask_question` (multi-select: one option per agent listed plus `None`, as section 1 of
`reference/second-opinion.md` says) — never ask in plain prose."""

TRUST_GATE_FILES = {
    "reference/untrusted-input.md",
    "skills/implement/auto.md",
    "skills/fix/SKILL.md",
    "skills/pr-resolve/SKILL.md",
    "skills/pr-review/SKILL.md",
}


def sub_required(pattern: str, repl: str, text: str, label: str) -> str:
    """Apply regex substitution and fail loudly if the canonical text moved or changed."""
    out, count = re.subn(pattern, repl, text)
    if count == 0:
        raise SystemExit(f"ERROR: build-agy.py required transform matched 0 times: {label}")
    return out


def split_frontmatter(text: str) -> tuple[str, str]:
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[: end + 5], text[end + 5 :]
    return "", text


def parse_and_strip_frontmatter(text: str) -> tuple[str, dict[str, str]]:
    """Keep only name and description in SKILL.md YAML frontmatter; return stripped flags."""
    meta: dict[str, str] = {}
    fm, body = split_frontmatter(text)
    if not fm:
        return text, meta
    fm_lines = fm[4:-5].splitlines()

    kept: list[str] = []
    keep_block = False
    for line in fm_lines:
        if re.match(r"^[A-Za-z0-9_-]+:", line):
            key, val = line.split(":", 1)
            meta[key.strip()] = val.strip()
            keep_block = key in ("name", "description")
            if keep_block:
                kept.append(line)
        elif keep_block and (line.startswith(" ") or line.startswith("\t") or line == ""):
            kept.append(line)
    return "---\n" + "\n".join(kept) + "\n---\n" + body, meta


def inject_skill_guardrails(text: str, meta: dict[str, str]) -> str:
    notes: list[str] = []
    if meta.get("disable-model-invocation") == "true":
        notes.append("Invoke only when explicitly requested by the developer.")
    if "Edit" in meta.get("disallowed-tools", ""):
        notes.append("Read-only: never edit existing repository files.")
    if not notes:
        return text
    banner = "> " + " ".join(notes) + "\n\n"
    return re.sub(r"(^# [^\n]+\n\n)", r"\1" + banner, text, count=1, flags=re.MULTILINE)


def transform_markdown(text: str, rel_posix: str, is_skill_md: bool) -> str:
    meta: dict[str, str] = {}
    if is_skill_md:
        text, meta = parse_and_strip_frontmatter(text)
        text = inject_skill_guardrails(text, meta)

    # Rewrite Claude inline-shell lead-ins so Antigravity actually runs the commands.
    text = re.sub(
        r"gathered before this skill ran — read them here rather than\s+asking git again\.",
        "run these commands now and read their output.",
        text,
    )
    text = re.sub(
        r"gathered before this skill ran — read it here rather than\s+running the survey again:",
        "run this command now and read its output:",
        text,
    )
    text = text.replace(
        "The survey, gathered before this skill ran — read it here, and run `gku-survey` again only",
        "Run the survey command below now — and run it again only",
    )
    text = text.replace("gathered before this skill ran", "run now to gather current state")

    # Antigravity does not put plugin bin/ on PATH or export PLUGIN_ROOT in skill shells.
    text = text.replace("!`gku-survey 2>/dev/null || true`", AGY_SURVEY_CMD)
    text = text.replace("!`gku-agents 2>/dev/null || true`", AGY_AGENTS_CMD)
    text = re.sub(r"!`([^`]+)`", r"`\1`", text)

    # Map Claude-namespaced subagents to Antigravity's registered plugin agent names.
    text = re.sub(r"\bgku:(reviewer|runner|scout)\b", r"\1", text)

    # Preserve both hosts' files in trust gates and standards-doc lists; map elsewhere.
    if rel_posix in TRUST_GATE_FILES:
        text = text.replace("`.claude/`", "`.claude/`, `.gemini/`")
        text = text.replace("`CLAUDE.md`", "`CLAUDE.md`, `GEMINI.md`")
        text = text.replace(".claude/repo-profile.json", ".gemini/repo-profile.json")
    else:
        text = text.replace(".claude/repo-profile.json", ".gemini/repo-profile.json")
        text = text.replace(".claude/", ".gemini/")
        if rel_posix == "reference/repo-profile.md":
            text = text.replace("`CLAUDE.md`", "`GEMINI.md` (or `CLAUDE.md`)")
        else:
            text = text.replace("CLAUDE.md", "GEMINI.md")
        text = text.replace("GEMINI.md, GEMINI.md", "GEMINI.md")
        text = text.replace("GEMINI.md / GEMINI.md", "GEMINI.md")

    # Map Claude tool names to Antigravity tool names.
    text = text.replace("AskUserQuestion", "ask_question")
    text = text.replace("with the Agent tool", "with `invoke_subagent`")
    text = text.replace("the Agent tool", "`invoke_subagent`")
    text = text.replace("with the Write tool", "with `write_file`")
    text = text.replace("`WebSearch`, `WebFetch`", "`search_web`")

    # File-specific Antigravity runtime adjustments (fail loudly if source prose moves).
    if rel_posix == "reference/exec.md":
        text = sub_required(
            r"`/gku:implement`, `/gku:fix`, `/gku:pr` and `/gku:pr-resolve` register `scripts/guard\.sh` on\s+Bash for the rest of the session\.",
            "In Antigravity, `hooks.json` wires `scripts/guard.sh` plugin-wide on `run_command` whenever the `gku` plugin is enabled.",
            text,
            "exec.md guard paragraph",
        )
    elif rel_posix == "reference/repo-profile.md":
        text = sub_required(
            r"It ships in this plugin's `bin/`, which Claude Code puts on\s+`PATH`, so it is called by name — `/gku:init` has its output injected before the skill runs;",
            "In Antigravity, invoke it via " + AGY_SURVEY_CMD + " — `/gku:init` runs it at step 1;",
            text,
            "repo-profile.md gku-survey PATH note",
        )
    elif rel_posix == "reference/second-opinion.md":
        text = sub_required(
            r"- for `/gku:review`, the plugin's hook `scripts/second-opinion-offer\.sh` gives the offer to the\s+session that started the review, because the forked reviewer drops a closing line;",
            "- for `/gku:review`, the caller session makes the offer at step 6b after `reviewer` returns;",
            text,
            "second-opinion.md review hook note",
        )
        text = sub_required(
            r"Run\s+`gku-agents` first when the list you hold is older than this turn\.",
            "Run " + AGY_AGENTS_CMD + " first when the list you hold is older than this turn.",
            text,
            "second-opinion.md gku-agents invocation",
        )
    elif rel_posix == "skills/review/SKILL.md":
        text = sub_required(
            r"\*\*It runs in a fresh context\*\*, on the plugin's `reviewer` agent: it does not see the\s+conversation that wrote the change",
            "**Run in a fresh context**: on a direct `/gku:review`, the caller dispatches `reviewer` with `invoke_subagent` (passing this file's path, the base branch, and any matching task file), waits for its review, and then runs step 6b. When you were dispatched as `reviewer`, skip dispatching `reviewer` again, run steps 1–6 directly, and stop after step 6 — you do not see the conversation that wrote the change",
            text,
            "review/SKILL.md fresh-context role split",
        )
        text = sub_required(
            r"— `scripts/review-report\.sh` to send a blocker review back for its\s+report, `scripts/second-opinion-offer\.sh` to make the offer —",
            "— downstream tools and scripts parse that keyword —",
            text,
            "review/SKILL.md verdict hook note",
        )
        text = sub_required(
            r"\*\*Do not offer a second opinion yourself\.\*\* The plugin's hook,\s+`scripts/second-opinion-offer\.sh`, makes sure the session that started this review asks the\s+developer once your answer is back, naming the agents installed\. A line from you would only\s+repeat it\.",
            AGY_REVIEW_STEP_6B,
            text,
            "review/SKILL.md step 6b replacement",
        )

    return text


def transform_agent_body(body: str, name: str) -> str:
    """Adapt canonical plugins/gku/agents/<name>.md body for Antigravity while keeping all rules."""
    body = re.sub(r"\bgku:(reviewer|runner|scout)\b", r"\1", body)
    body = body.replace("Use Bash only", "Use `run_command` only")
    body = body.replace("with the Write tool", "with `write_file`")
    if name == "reviewer.md":
        body = sub_required(
            r"You never offer a second opinion: the\s+plugin's hook has the session that started `/gku:review` ask, and a dispatched run has nobody to\s+ask\.",
            "You never offer a second opinion: the caller session runs step 6b after you return, and an unattended or cold run has nobody to ask.",
            body,
            "agents/reviewer.md second-opinion rule",
        )
    return body


def body_byte_size(text: str) -> int:
    _, body = split_frontmatter(text)
    return len(body.encode("utf-8"))


def build_into(out_dir: Path) -> None:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    # 1. Copy root Antigravity overlays (plugin.json, hooks.json).
    for name in ("plugin.json", "hooks.json"):
        shutil.copy2(OVERLAY / name, out_dir / name)

    # 2. Build agents from overlay YAML frontmatter + canonical plugins/gku/agents/*.md bodies.
    (out_dir / "agents").mkdir(parents=True, exist_ok=True)
    for src_agent in sorted((SRC / "agents").glob("*.md")):
        overlay_agent = OVERLAY / "agents" / src_agent.name
        if not overlay_agent.exists():
            raise SystemExit(f"ERROR: missing Antigravity agent overlay: {overlay_agent}")
        agy_fm = overlay_agent.read_text(encoding="utf-8")
        _, canonical_body = split_frontmatter(src_agent.read_text(encoding="utf-8"))
        rendered_body = transform_agent_body(canonical_body, src_agent.name)
        (out_dir / "agents" / src_agent.name).write_text(agy_fm + rendered_body, encoding="utf-8")

    # 3. Copy shared executable scripts (bin/* and scripts/guard.sh).
    shutil.copytree(SRC / "bin", out_dir / "bin")
    (out_dir / "scripts").mkdir(parents=True, exist_ok=True)
    shutil.copy2(SRC / "scripts" / "guard.sh", out_dir / "scripts" / "guard.sh")

    # 4. Copy and transform markdown trees (skills, reference, templates).
    for sub in ("skills", "reference", "templates"):
        src_sub = SRC / sub
        dst_sub = out_dir / sub
        for src_file in sorted(src_sub.rglob("*")):
            rel = src_file.relative_to(src_sub)
            dst_file = dst_sub / rel
            if src_file.is_dir():
                dst_file.mkdir(parents=True, exist_ok=True)
                continue
            dst_file.parent.mkdir(parents=True, exist_ok=True)
            if src_file.suffix == ".md":
                rel_posix = f"{sub}/{rel.as_posix()}"
                raw = src_file.read_text(encoding="utf-8")
                rendered = transform_markdown(raw, rel_posix, is_skill_md=(src_file.name == "SKILL.md"))
                if src_file.name == "SKILL.md":
                    sz = body_byte_size(rendered)
                    if sz >= BODY_LIMIT:
                        raise SystemExit(
                            f"ERROR: generated {rel_posix} body is {sz} bytes (limit {BODY_LIMIT})"
                        )
                dst_file.write_text(rendered, encoding="utf-8")
            else:
                shutil.copy2(src_file, dst_file)

    # Ensure executable bits on scripts and bin helpers.
    for exe_dir in (out_dir / "bin", out_dir / "scripts"):
        for f in exe_dir.iterdir():
            if f.is_file():
                f.chmod(f.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def tree_snapshot(base: Path) -> dict[str, tuple[bytes, bool]]:
    snap: dict[str, tuple[bytes, bool]] = {}
    if not base.exists():
        return snap
    for p in sorted(base.rglob("*")):
        if p.is_file():
            rel = p.relative_to(base).as_posix()
            is_exec = bool(p.stat().st_mode & stat.S_IXUSR)
            snap[rel] = (p.read_bytes(), is_exec)
    return snap


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify agy-plugins/gku matches build")
    args = parser.parse_args()

    if args.check:
        with tempfile.TemporaryDirectory() as tmp:
            expected_dir = Path(tmp) / "gku"
            build_into(expected_dir)
            want = tree_snapshot(expected_dir)
            got = tree_snapshot(DEST)
            if want != got:
                missing = sorted(set(want) - set(got))
                extra = sorted(set(got) - set(want))
                changed = sorted(k for k in set(want) & set(got) if want[k] != got[k])
                print("agy-plugins/gku is out of date. Run: python3 scripts/build-agy.py", file=sys.stderr)
                if missing:
                    print(f"  missing: {', '.join(missing[:10])}", file=sys.stderr)
                if extra:
                    print(f"  extra:   {', '.join(extra[:10])}", file=sys.stderr)
                if changed:
                    print(f"  changed: {', '.join(changed[:10])}", file=sys.stderr)
                return 1
        print("build-agy: agy-plugins/gku is up to date")
        return 0

    build_into(DEST)
    skill_count = len(list((DEST / "skills").glob("*/SKILL.md")))
    print(f"build-agy: wrote {DEST.relative_to(ROOT)} ({skill_count} skills)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
