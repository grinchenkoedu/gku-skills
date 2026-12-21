#!/usr/bin/env python3
"""Build the native Antigravity plugin (agy-plugins/gku) from plugins/gku.

Usage:
  python3 scripts/build-agy.py          # regenerate agy-plugins/gku in place
  python3 scripts/build-agy.py --check  # exit non-zero if agy-plugins/gku is out of date
"""

from __future__ import annotations

import argparse
import os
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


def strip_claude_frontmatter(text: str) -> str:
    """Keep only name and description in SKILL.md YAML frontmatter."""
    if not text.startswith("---\n"):
        return text
    end = text.find("\n---\n", 4)
    if end == -1:
        return text
    fm_lines = text[4:end].splitlines()
    body = text[end + 5 :]

    kept: list[str] = []
    keep_block = False
    for line in fm_lines:
        if re.match(r"^[A-Za-z0-9_-]+:", line):
            key = line.split(":", 1)[0]
            keep_block = key in ("name", "description")
            if keep_block:
                kept.append(line)
        elif keep_block and (line.startswith(" ") or line.startswith("\t") or line == ""):
            kept.append(line)
    return "---\n" + "\n".join(kept) + "\n---\n" + body


def transform_markdown(text: str, is_skill_md: bool) -> str:
    if is_skill_md:
        text = strip_claude_frontmatter(text)

    # Antigravity does not preprocess Claude's !`cmd` inline shell injections.
    text = re.sub(r"!`([^`]+)`", r"`\1`", text)

    # Map Claude-specific host paths and docs to Antigravity equivalents.
    text = text.replace(".claude/repo-profile.json", ".gemini/repo-profile.json")
    text = text.replace(".claude/", ".gemini/")
    text = text.replace("CLAUDE.md", "GEMINI.md")
    # Avoid duplicated GEMINI.md when a list already named both.
    text = text.replace("GEMINI.md, GEMINI.md", "GEMINI.md")
    text = text.replace("GEMINI.md / GEMINI.md", "GEMINI.md")

    # Map Claude tool names to Antigravity tool names.
    text = text.replace("AskUserQuestion", "ask_question")
    text = text.replace("with the Agent tool", "with `invoke_subagent`")
    text = text.replace("the Agent tool", "`invoke_subagent`")
    text = text.replace("with the Write tool", "with `write_file`")
    text = text.replace("`WebSearch`, `WebFetch`", "`search_web`")
    return text


def body_byte_size(text: str) -> int:
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return len(text[end + 5 :].encode("utf-8"))
    return len(text.encode("utf-8"))


def build_into(out_dir: Path) -> None:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    # 1. Copy Antigravity overlays (plugin.json, hooks.json, agents/*.md).
    shutil.copytree(OVERLAY, out_dir, dirs_exist_ok=True)

    # 2. Copy shared executable scripts (bin/* and scripts/guard.sh).
    shutil.copytree(SRC / "bin", out_dir / "bin")
    (out_dir / "scripts").mkdir(parents=True, exist_ok=True)
    shutil.copy2(SRC / "scripts" / "guard.sh", out_dir / "scripts" / "guard.sh")

    # 3. Copy and transform markdown trees (skills, reference, templates).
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
                raw = src_file.read_text(encoding="utf-8")
                rendered = transform_markdown(raw, is_skill_md=(src_file.name == "SKILL.md"))
                if src_file.name == "SKILL.md":
                    sz = body_byte_size(rendered)
                    if sz >= BODY_LIMIT:
                        raise SystemExit(
                            f"ERROR: generated {sub}/{rel} body is {sz} bytes (limit {BODY_LIMIT})"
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
