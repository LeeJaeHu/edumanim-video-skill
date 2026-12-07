"""Extract keyframe PNGs and build a labeled 2x3 visual QA Contact Sheet (qa_sheet.png).

Usage:
    python extract_qa.py --video work/ch1_preview.mp4 --out-dir work/qa [--timeline work/timeline.json] [--max-frames 6]
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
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


def pick_sample_points(tl_path: pathlib.Path | None, vid_dur: float, max_frames: int) -> list[tuple[float, str]]:
    if tl_path and tl_path.exists():
        tl = json.loads(tl_path.read_text(encoding="utf-8"))
        cues = tl.get("cues", [])
        if cues:
            # Sample evenly across cues, targeting ~65% into each cue (visual peak)
            if len(cues) <= max_frames:
                selected = cues
            else:
                idxs = [round(i * (len(cues) - 1) / (max_frames - 1)) for i in range(max_frames)]
                selected = [cues[i] for i in idxs]
            pts = []
            for c in selected:
                t = float(c["local_start"]) + float(c["dur"]) * 0.65
                t = min(max(0.2, t), max(0.2, vid_dur - 0.15))
                pts.append((t, c["id"]))
            return pts
    # Fallback: evenly spaced across video duration
    return [
        (vid_dur * (i + 0.5) / max_frames, f"f{i+1:02d}")
        for i in range(max_frames)
    ]


def build_contact_sheet(frames: list[tuple[pathlib.Path, str, float]], out_sheet: pathlib.Path):
    from PIL import Image, ImageDraw, ImageFont

    if not frames:
        return
    sample = Image.open(frames[0][0])
    is_portrait = sample.height > sample.width

    cols = 3
    rows = math.ceil(len(frames) / cols)
    thumb_w = 420 if is_portrait else 640
    thumb_h = int(thumb_w * (sample.height / sample.width))
    pad = 16
    hdr_h = 34

    sheet_w = cols * thumb_w + (cols + 1) * pad
    sheet_h = rows * (thumb_h + hdr_h) + (rows + 1) * pad
    sheet = Image.new("RGB", (sheet_w, sheet_h), (11, 15, 23))
    draw = ImageDraw.Draw(sheet)

    try:
        font = ImageFont.truetype("arial.ttf", 18)
    except Exception:
        font = ImageFont.load_default()

    for idx, (img_p, cid, ts) in enumerate(frames):
        r = idx // cols
        c = idx % cols
        x0 = pad + c * (thumb_w + pad)
        y0 = pad + r * (thumb_h + hdr_h + pad)

        # Header strip
        draw.rectangle([x0, y0, x0 + thumb_w, y0 + hdr_h], fill=(22, 29, 44))
        mm = int(ts // 60)
        ss = ts % 60
        draw.text((x0 + 10, y0 + 7), f"#{idx+1}  {cid}  |  {mm:02d}:{ss:04.1f}", fill=(243, 244, 246), font=font)

        # Thumbnail with crisp border
        im = Image.open(img_p).convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        sheet.paste(im, (x0, y0 + hdr_h))
        draw.rectangle([x0, y0, x0 + thumb_w, y0 + hdr_h + thumb_h], outline=(51, 65, 85), width=2)

    sheet.save(out_sheet)
    print(f"Contact sheet ready -> {out_sheet} ({sheet_w}x{sheet_h}, {len(frames)} frames)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True, help="Rendered preview MP4")
    ap.add_argument("--out-dir", required=True, help="Output directory for PNG frames & qa_sheet.png")
    ap.add_argument("--timeline", default=None, help="Optional timeline.json for cue-aware sampling")
    ap.add_argument("--max-frames", type=int, default=6)
    ap.add_argument("--times", default=None, help="Optional comma-separated seconds (overrides timeline)")
    args = ap.parse_args()

    vid_p = pathlib.Path(args.video)
    out_dir = pathlib.Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    dur = ffprobe_dur(vid_p)

    if args.times:
        pts = [(float(x.strip()), f"t{i+1:02d}") for i, x in enumerate(args.times.split(",")) if x.strip()]
    else:
        pts = pick_sample_points(pathlib.Path(args.timeline) if args.timeline else None, dur, args.max_frames)

    extracted = []
    for i, (t, label) in enumerate(pts, 1):
        out_png = out_dir / f"{i:02d}_{label}.png"
        subprocess.run(
            ["ffmpeg", "-y", "-ss", f"{t:.2f}", "-i", str(vid_p), "-frames:v", "1", str(out_png)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        extracted.append((out_png, label, t))
        print(f"  Frame {i:02d}: {out_png.name} (t={t:.2f}s)")

    try:
        build_contact_sheet(extracted, out_dir / "qa_sheet.png")
    except ImportError:
        print("Note: Pillow not installed; skipped qa_sheet.png (individual PNGs ready).")


if __name__ == "__main__":
    main()
