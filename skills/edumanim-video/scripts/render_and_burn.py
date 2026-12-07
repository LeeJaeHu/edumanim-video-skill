"""Render a Manim scene (16:9 or 9:16), mux narration audio if present, and burn ASS subtitles.

Outputs into --out-dir:
  - <name>_nosub.mp4    (clean video + audio if present, zero subtitles)
  - <name>_preview.mp4  (video + audio if present + monochrome Pretendard ASS subtitles)

Usage:
    python render_and_burn.py --scene work/scene.py --class-name MyScene --out-dir work [--name ch1] [--aspect 16:9|9:16]
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
RESOURCES_DIR = SKILL_ROOT / "resources"
sys.path.insert(0, str(SCRIPT_DIR))
from preflight import find_executable, find_repo_root  # noqa: E402


def escape_ass_filter_path(p: pathlib.Path, cwd: pathlib.Path) -> str:
    """Return an ffmpeg-safe relative path for the ass= filter on Windows/POSIX."""
    try:
        rel = p.resolve().relative_to(cwd.resolve()).as_posix()
        return rel
    except ValueError:
        # Fallback: escape drive colon and backslashes
        s = p.resolve().as_posix()
        return s.replace(":", r"\:")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True, help="Path to Manim scene .py file")
    ap.add_argument("--class-name", required=True, help="Manim Scene subclass name")
    ap.add_argument("--out-dir", required=True, help="Chapter working directory (contains timeline.json, subtitles.ass)")
    ap.add_argument("--name", default="chapter", help="Output filename prefix")
    ap.add_argument("--aspect", choices=["16:9", "9:16"], default=None, help="Auto-detected from timeline.json if omitted")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--audio", default=None, help="Optional narration audio (.wav/.m4a); defaults to <out-dir>/narration.wav if present")
    args = ap.parse_args()

    repo = find_repo_root()
    manim_bin = find_executable("manim", repo)
    if not manim_bin:
        print("ERROR: manim executable not found. Run preflight.py for fix hints.", file=sys.stderr)
        sys.exit(1)

    out_dir = pathlib.Path(args.out_dir).resolve()
    scene_p = pathlib.Path(args.scene).resolve()
    media_dir = out_dir / "media"

    # Detect aspect from timeline.json if not passed
    aspect = args.aspect
    tl_path = out_dir / "timeline.json"
    if aspect is None and tl_path.exists():
        aspect = json.loads(tl_path.read_text(encoding="utf-8")).get("aspect", "16:9")
    aspect = aspect or "16:9"
    res = "1080,1920" if aspect == "9:16" else "1920,1080"
    res_folder = f"1920p{args.fps}" if aspect == "9:16" else f"1080p{args.fps}"

    env = os.environ.copy()
    existing_pp = env.get("PYTHONPATH", "")
    pp_parts = [str(RESOURCES_DIR), str(out_dir)]
    if existing_pp:
        pp_parts.append(existing_pp)
    env["PYTHONPATH"] = os.pathsep.join(pp_parts)

    cmd = [
        manim_bin, "render",
        "-r", res, "--fps", str(args.fps),
        "--media_dir", str(media_dir),
        str(scene_p), args.class_name,
    ]
    print(f"Rendering {args.class_name} ({aspect}, {res}@{args.fps}fps)...")
    res_proc = subprocess.run(cmd, env=env, cwd=str(repo))
    if res_proc.returncode != 0:
        sys.exit(res_proc.returncode)

    # Locate rendered MP4
    rendered = media_dir / "videos" / scene_p.stem / res_folder / f"{args.class_name}.mp4"
    if not rendered.exists():
        matches = list((media_dir / "videos" / scene_p.stem).rglob(f"{args.class_name}.mp4"))
        if not matches:
            print(f"ERROR: Rendered MP4 not found under {media_dir}", file=sys.stderr)
            sys.exit(1)
        rendered = matches[0]

    nosub_mp4 = out_dir / f"{args.name}_nosub.mp4"
    preview_mp4 = out_dir / f"{args.name}_preview.mp4"

    # Resolve optional audio track
    audio_p = pathlib.Path(args.audio).resolve() if args.audio else (out_dir / "narration.wav")
    has_audio = audio_p.exists()

    # 1. Produce clean nosub MP4 (with audio muxed if present)
    if has_audio:
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", str(rendered),
                "-i", str(audio_p),
                "-map", "0:v", "-map", "1:a",
                "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k",
                "-shortest",
                str(nosub_mp4),
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    else:
        shutil.copy2(rendered, nosub_mp4)

    # 2. Burn ASS subtitles if subtitles.ass exists (run with cwd=out_dir so ass=subtitles.ass never hits Windows colon/unicode issues!)
    ass_p = out_dir / "subtitles.ass"
    if ass_p.exists():
        ff_cmd = [
            "ffmpeg", "-y", "-i", str(nosub_mp4),
            "-vf", f"ass={ass_p.name}",
            "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-pix_fmt", "yuv420p",
        ]
        if has_audio:
            ff_cmd.extend(["-c:a", "copy"])
        else:
            ff_cmd.append("-an")
        ff_cmd.append(str(preview_mp4))
        subprocess.run(ff_cmd, cwd=str(out_dir), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        shutil.copy2(nosub_mp4, preview_mp4)

    print(f"DONE:\n  nosub   -> {nosub_mp4}\n  preview -> {preview_mp4} (audio={'YES' if has_audio else 'silent'})")


if __name__ == "__main__":
    main()
