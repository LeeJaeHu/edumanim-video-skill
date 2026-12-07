"""Portable installer for the edumanim-video skill across Antigravity, Claude Code, and Codex.

Usage:
  # Install globally for ALL projects on this machine (Antigravity + Claude Code + Codex)
  python install_skill.py --scope global

  # Install into a specific project directory
  python install_skill.py --scope project --dir /path/to/my-project

  # Choose specific agents
  python install_skill.py --scope global --agents claude codex
"""
from __future__ import annotations

import argparse
import pathlib
import shutil
import sys

sys.stdout.reconfigure(encoding="utf-8")

SKILL_SRC = pathlib.Path(__file__).resolve().parent.parent
SKILL_NAME = SKILL_SRC.name  # "edumanim-video"


def copy_skill(dst: pathlib.Path):
    if dst.resolve() == SKILL_SRC.resolve():
        print(f"  [SKIP] Already source directory: {dst}")
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.is_symlink() or dst.exists():
        if dst.is_symlink():
            dst.unlink()
        else:
            shutil.rmtree(dst)
    shutil.copytree(SKILL_SRC, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    print(f"  [OK] Installed -> {dst}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scope", choices=["global", "project"], default="global")
    ap.add_argument("--dir", default=".", help="Target project root when --scope project")
    ap.add_argument("--agents", nargs="+", choices=["antigravity", "claude", "codex"],
                    default=["antigravity", "claude", "codex"])
    args = ap.parse_args()

    home = pathlib.Path.home()
    if args.scope == "global":
        targets = {
            "antigravity": home / ".gemini/config/skills" / SKILL_NAME,
            "claude": home / ".claude/skills" / SKILL_NAME,
            "codex": home / ".codex/skills" / SKILL_NAME,
        }
    else:
        root = pathlib.Path(args.dir).resolve()
        targets = {
            "antigravity": root / ".agents/skills" / SKILL_NAME,
            "claude": root / ".claude/skills" / SKILL_NAME,
            "codex": root / ".codex/skills" / SKILL_NAME,
        }

    print(f"Installing '{SKILL_NAME}' (scope={args.scope})...")
    for ag in args.agents:
        copy_skill(targets[ag])
    print("\nNext on a fresh machine:")
    print(f"  1) pip install -r <installed_skill_dir>/requirements.txt")
    print(f"  2) Ensure ffmpeg & Pretendard font are installed")
    print(f"  3) python <installed_skill_dir>/scripts/preflight.py")


if __name__ == "__main__":
    main()
