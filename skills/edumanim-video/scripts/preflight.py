"""Auto environment diagnostics for EduManim Video Skill.

Checks: manim, ffmpeg, ffprobe, edge-tts, Pillow, Pretendard font, optional TTS API keys.
Usage:
    python .agents/skills/edumanim-video/scripts/preflight.py [--json]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")


def find_repo_root() -> pathlib.Path:
    cur = pathlib.Path(__file__).resolve().parent
    for p in [cur, *cur.parents]:
        if (p / ".git").exists() or (p / "AGENTS.md").exists():
            return p
    return pathlib.Path.cwd()


def find_executable(name: str, repo: pathlib.Path) -> str | None:
    hit = shutil.which(name)
    if hit:
        return hit
    candidates = [
        repo / "samples/01/.venv/Scripts" / f"{name}.exe",
        repo / ".venv/Scripts" / f"{name}.exe",
        repo / "venv/Scripts" / f"{name}.exe",
        repo / ".venv/bin" / name,
        repo / "venv/bin" / name,
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    return None


def find_python_with(module_name: str, repo: pathlib.Path) -> str | None:
    if importlib.util.find_spec(module_name):
        return sys.executable
    py_candidates = [
        repo / "samples/01/.venv/Scripts/python.exe",
        repo / ".venv/Scripts/python.exe",
        repo / "venv/Scripts/python.exe",
        repo / ".venv/bin/python",
        repo / "venv/bin/python",
    ]
    for py in py_candidates:
        if py.exists():
            r = subprocess.run(
                [str(py), "-c", f"import importlib.util, sys; sys.exit(0 if importlib.util.find_spec('{module_name}') else 1)"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            if r.returncode == 0:
                return str(py)
    return None


def check_font(font_name: str = "Pretendard") -> bool:
    # Check standard Windows & Linux/macOS font folders
    dirs = [
        pathlib.Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts",
        pathlib.Path.home() / "AppData/Local/Microsoft/Windows/Fonts",
        pathlib.Path.home() / ".local/share/fonts",
        pathlib.Path("/usr/share/fonts"),
        pathlib.Path.home() / "Library/Fonts",
    ]
    needle = font_name.lower()
    for d in dirs:
        if d.exists():
            for f in d.rglob("*"):
                if f.is_file() and needle in f.name.lower():
                    return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    args = ap.parse_args()

    repo = find_repo_root()
    manim_bin = find_executable("manim", repo)
    ffmpeg_bin = find_executable("ffmpeg", repo)
    ffprobe_bin = find_executable("ffprobe", repo)
    edge_py = find_python_with("edge_tts", repo)
    pil_py = find_python_with("PIL", repo)
    has_pretendard = check_font("Pretendard")

    api_keys = {
        "OPENAI_API_KEY": bool(os.environ.get("OPENAI_API_KEY")),
        "ELEVENLABS_API_KEY": bool(os.environ.get("ELEVENLABS_API_KEY")),
        "GOOGLE_API_KEY": bool(os.environ.get("GOOGLE_API_KEY") or os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")),
    }

    report = {
        "ok": bool(manim_bin and ffmpeg_bin and ffprobe_bin),
        "tools": {
            "manim": manim_bin,
            "ffmpeg": ffmpeg_bin,
            "ffprobe": ffprobe_bin,
        },
        "python_modules": {
            "edge_tts_python": edge_py,
            "pillow_python": pil_py,
        },
        "font_pretendard": has_pretendard,
        "optional_tts_keys": api_keys,
        "missing_fix_hints": [],
    }

    if not manim_bin:
        report["missing_fix_hints"].append("pip install manim")
    if not ffmpeg_bin or not ffprobe_bin:
        report["missing_fix_hints"].append("Install ffmpeg (winget install Gyan.FFmpeg / brew install ffmpeg)")
    if not edge_py:
        report["missing_fix_hints"].append("pip install edge-tts  (for free Edge Neural TTS)")
    if not pil_py:
        report["missing_fix_hints"].append("pip install pillow    (for 2x3 QA contact sheet)")
    if not has_pretendard:
        report["missing_fix_hints"].append("Install Pretendard font system-wide (fallback: Malgun Gothic / Noto Sans KR)")

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("=== EduManim Preflight Check ===")
        print(f"  manim      : {'OK -> ' + manim_bin if manim_bin else 'MISSING'}")
        print(f"  ffmpeg     : {'OK -> ' + ffmpeg_bin if ffmpeg_bin else 'MISSING'}")
        print(f"  ffprobe    : {'OK -> ' + ffprobe_bin if ffprobe_bin else 'MISSING'}")
        print(f"  edge-tts   : {'OK -> ' + edge_py if edge_py else 'NOT FOUND (optional for TTS)'}")
        print(f"  Pillow     : {'OK -> ' + pil_py if pil_py else 'NOT FOUND (optional for QA sheet)'}")
        print(f"  Pretendard : {'OK (system-installed)' if has_pretendard else 'NOT FOUND'}")
        print(f"  Paid TTS   : " + ", ".join(f"{k}={'SET' if v else 'unset'}" for k, v in api_keys.items()))
        if report["missing_fix_hints"]:
            print("\nFix hints:")
            for h in report["missing_fix_hints"]:
                print(f"  - {h}")
        print(f"\nOverall status: {'READY' if report['ok'] else 'BLOCKED'}")

    sys.exit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
