"""Stitch multiple chapter outputs into full_preview.mp4, full_nosub.mp4, and unified full.srt.

Usage:
    python stitch_episode.py --chapters work/ch0 work/ch1 work/ch2 --out-dir work/final [--aspect 16:9|9:16]
"""
from __future__ import annotations

import argparse
import pathlib
import re
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")


def ffprobe_dur(path: pathlib.Path) -> float:
    return float(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
            text=True,
        ).strip()
    )


def has_audio_stream(path: pathlib.Path) -> bool:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(path)],
        text=True,
    ).strip()
    return bool(out)


def parse_srt_time(ts: str) -> float:
    h, m, rest = ts.split(":")
    s, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def fmt_srt_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",")


def parse_srt(path: pathlib.Path) -> list[tuple[float, float, str]]:
    if not path.exists():
        return []
    raw = path.read_text(encoding="utf-8").strip()
    if not raw:
        return []
    out = []
    for b in re.split(r"\n\s*\n", raw):
        lines = [ln.rstrip() for ln in b.splitlines() if ln.strip()]
        if len(lines) >= 3 and "-->" in lines[1]:
            st_s, en_s = [x.strip() for x in lines[1].split("-->")]
            out.append((parse_srt_time(st_s), parse_srt_time(en_s), "\n".join(lines[2:])))
    return out


def normalize_clip(src: pathlib.Path, dst: pathlib.Path, w: int, h: int, need_audio: bool):
    vf = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,fps=30,format=yuv420p"
    src_has_a = has_audio_stream(src)
    if need_audio and not src_has_a:
        dur = ffprobe_dur(src)
        cmd = [
            "ffmpeg", "-y", "-i", str(src),
            "-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo",
            "-vf", vf, "-map", "0:v", "-map", "1:a",
            "-c:v", "libx264", "-crf", "18", "-preset", "fast",
            "-c:a", "aac", "-b:a", "192k", "-shortest", str(dst),
        ]
    elif need_audio and src_has_a:
        cmd = [
            "ffmpeg", "-y", "-i", str(src),
            "-vf", vf, "-af", "aresample=48000,aformat=channel_layouts=stereo",
            "-c:v", "libx264", "-crf", "18", "-preset", "fast",
            "-c:a", "aac", "-b:a", "192k", str(dst),
        ]
    else:
        cmd = [
            "ffmpeg", "-y", "-i", str(src),
            "-vf", vf, "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-an", str(dst),
        ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def find_mp4(ch_dir: pathlib.Path, suffix: str) -> pathlib.Path:
    hits = sorted(ch_dir.glob(f"*{suffix}.mp4"))
    if not hits:
        raise FileNotFoundError(f"No *{suffix}.mp4 found in {ch_dir}")
    return hits[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chapters", nargs="+", required=True, help="Ordered list of chapter directories")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--aspect", choices=["16:9", "9:16"], default="16:9")
    ap.add_argument("--name", default="episode_full")
    args = ap.parse_args()

    out_dir = pathlib.Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp = out_dir / "_stitch_tmp"
    tmp.mkdir(exist_ok=True)

    w, h = (1080, 1920) if args.aspect == "9:16" else (1920, 1080)
    ch_dirs = [pathlib.Path(c) for c in args.chapters]
    prev_srcs = [find_mp4(d, "_preview") for d in ch_dirs]
    nosub_srcs = [find_mp4(d, "_nosub") for d in ch_dirs]
    any_audio = any(has_audio_stream(p) for p in prev_srcs)

    norm_prev, norm_nosub, durs = [], [], []
    for idx, (p_src, n_src) in enumerate(zip(prev_srcs, nosub_srcs)):
        p_dst = tmp / f"prev_{idx:02d}.mp4"
        n_dst = tmp / f"nosub_{idx:02d}.mp4"
        normalize_clip(p_src, p_dst, w, h, any_audio)
        normalize_clip(n_src, n_dst, w, h, any_audio)
        d = ffprobe_dur(p_dst)
        norm_prev.append(p_dst)
        norm_nosub.append(n_dst)
        durs.append(d)
        print(f"  Chapter {idx:02d} ({ch_dirs[idx].name}): {d:.2f}s")

    prev_list = tmp / "prev.txt"
    prev_list.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in norm_prev) + "\n", encoding="utf-8")
    full_prev = out_dir / f"{args.name}_preview.mp4"
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(prev_list), "-c", "copy", str(full_prev)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    nosub_list = tmp / "nosub.txt"
    nosub_list.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in norm_nosub) + "\n", encoding="utf-8")
    full_nosub = out_dir / f"{args.name}_nosub.mp4"
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(nosub_list), "-c", "copy", str(full_nosub)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Unified SRT
    all_srt = []
    cursor = 0.0
    for d_dir, seg_d in zip(ch_dirs, durs):
        for st, en, text in parse_srt(d_dir / "subtitles.srt"):
            all_srt.append((cursor + st, cursor + en, text))
        cursor += seg_d

    full_srt = out_dir / f"{args.name}.srt"
    with full_srt.open("w", encoding="utf-8") as f:
        for i, (st, en, text) in enumerate(all_srt, 1):
            f.write(f"{i}\n{fmt_srt_time(st)} --> {fmt_srt_time(en)}\n{text}\n\n")

    shutil.rmtree(tmp, ignore_errors=True)
    total_d = ffprobe_dur(full_prev)
    print(f"\nDONE! {full_prev.name} = {total_d:.2f}s ({int(total_d//60)}m {total_d%60:.1f}s) | {len(all_srt)} SRT cues")


if __name__ == "__main__":
    main()
