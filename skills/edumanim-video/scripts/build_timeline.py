"""Build sentence-locked timeline.json, orphan-free subtitles (.ass/.srt), and visual_plan_template.md.

Features:
- Parses inline direction tags and strips them from spoken/subtitle text:
    [여백: 1.5s] or [pause: 1.5]
    [강조: ...]  or [emphasis: ...]
    [시각화: ...] or [visual: ...]
    [이미지: path | 캡션: ... | 강조: ...] or [image: ...]
- Supports 16:9 (1920x1080) and 9:16 Shorts (1080x1920, Safe Zone MarginV=340)
- Balanced midpoint subtitle chunking (prevents 4-5 char orphan tail subtitles)
- Locks cue durations to real TTS/recording audio durations when --audio-manifest or --chapter-audio is provided

Usage:
    python .agents/skills/edumanim-video/scripts/build_timeline.py ^
        --script work/script.txt --out-dir work --chapter-id c1 --title "1. 주제" ^
        [--aspect 16:9|9:16] [--cps 6.2] [--audio-manifest work/audio_manifest.json]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")

ASPECT_PRESETS = {
    "16:9": {
        "res_x": 1920,
        "res_y": 1080,
        "font_size": 46,
        "margin_lr": 160,
        "margin_v": 46,
        "max_chunk": 54,
        "max_line": 28,
        "min_side": 14,
    },
    "9:16": {
        "res_x": 1080,
        "res_y": 1920,
        "font_size": 52,
        "margin_lr": 90,
        "margin_v": 340,   # Above YouTube Shorts / Reels bottom overlay!
        "max_chunk": 34,
        "max_line": 17,
        "min_side": 9,
    },
}

TAG_RE = re.compile(r"\[([^\[\]]+)\]")


def parse_directives(raw_line: str) -> tuple[str, dict]:
    """Extract inline [...] directives and return (clean_spoken_text, directives_dict)."""
    directives: dict = {}

    def _consume(match: re.Match) -> str:
        body = match.group(1).strip()
        if ":" not in body:
            return match.group(0)
        key, val = [x.strip() for x in body.split(":", 1)]
        kl = key.lower()
        if kl in ("여백", "pause", "pad"):
            m = re.search(r"[\d.]+", val)
            if m:
                directives["pause"] = float(m.group(0))
            return ""
        if kl in ("강조", "emphasis", "focus"):
            directives.setdefault("emphasis", []).append(val)
            return ""
        if kl in ("시각화", "visual", "viz"):
            directives["visual"] = val
            return ""
        if kl in ("이미지", "image", "img"):
            # Format: path | 캡션: ... | 강조: ...
            parts = [p.strip() for p in val.split("|")]
            img_info = {"path": parts[0]}
            for extra in parts[1:]:
                if ":" in extra:
                    ek, ev = [x.strip() for x in extra.split(":", 1)]
                    ekl = ek.lower()
                    if ekl in ("캡션", "caption"):
                        img_info["caption"] = ev
                    elif ekl in ("강조", "focus", "highlight"):
                        img_info["focus"] = ev
                    else:
                        img_info[ekl] = ev
            directives["image"] = img_info
            return ""
        # Unknown bracket tag — preserve in text
        return match.group(0)

    cleaned = TAG_RE.sub(_consume, raw_line)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    return cleaned, directives


def parse_script_file(path: pathlib.Path) -> list[tuple[str, dict]]:
    """Read script lines; supports consecutive directive-only lines attached to the next spoken line."""
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    entries: list[tuple[str, dict]] = []
    pending_dir: dict = {}

    for raw in lines:
        s = raw.strip()
        if not s or s.startswith("#") or s.startswith("<!--") or s.startswith("---"):
            continue
        # Strip leading markdown bullets or timestamps like "[00:00.0 ~ 00:05.3]"
        s = re.sub(r"^[-*]\s+", "", s)
        s = re.sub(r"^\[[\d:.]+\s*[~\-]\s*[\d:.]+\]\s*", "", s)
        clean, dirs = parse_directives(s)
        if dirs:
            for k, v in dirs.items():
                if k == "emphasis":
                    pending_dir.setdefault("emphasis", []).extend(v)
                else:
                    pending_dir[k] = v
        if clean:
            entries.append((clean, pending_dir))
            pending_dir = {}
    return entries


def split_balanced(text: str, max_chunk: int, min_side: int) -> list[str]:
    text = text.strip()
    if len(text) <= max_chunk:
        return [text]
    mid = len(text) // 2
    comma_cuts = [m.end() for m in re.finditer(r",\s+", text) if min_side <= m.end() <= len(text) - min_side]
    if comma_cuts:
        def score_comma(i: int) -> float:
            prev_tok = text[:i].rstrip(", ").split()[-1] if text[:i].strip() else ""
            in_list = (len(prev_tok) <= 2 and "," in text[max(0, i - 10):i - 2])
            return abs(i - mid) + (12 if in_list else 0)
        cut = min(comma_cuts, key=score_comma)
    else:
        space_cuts = [m.start() for m in re.finditer(" ", text) if min_side <= m.start() <= len(text) - min_side]
        cut = min(space_cuts, key=lambda i: abs(i - mid)) if space_cuts else mid
    return split_balanced(text[:cut].strip(), max_chunk, min_side) + split_balanced(text[cut:].strip(), max_chunk, min_side)


def split_chunks(text: str, max_chunk: int, min_side: int) -> list[str]:
    text = text.strip()
    if len(text) <= max_chunk:
        return [text]
    sents = [s.strip() for s in re.findall(r"[^.?!]+(?:[.?!]+[\"'”’)]*)?", text) if s.strip()]
    out = []
    for s in sents:
        out.extend(split_balanced(s, max_chunk, min_side))
    return out


def wrap_line(text: str, max_line: int) -> list[str]:
    if len(text) <= max_line:
        return [text]
    mid = len(text) // 2
    spaces = [m.start() for m in re.finditer(" ", text)]
    cut = min(spaces, key=lambda i: abs(i - mid)) if spaces else mid
    return [text[:cut].strip(), text[cut:].strip()]


def fmt_ts(sec: float, ass: bool) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    if ass:
        return f"{h:d}:{m:02d}:{s:05.2f}"
    return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",")


def ffprobe_dur(path: pathlib.Path) -> float:
    return float(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
            text=True,
        ).strip()
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True, help="Path to chapter script (.txt or .md)")
    ap.add_argument("--out-dir", required=True, help="Output directory for timeline.json & subtitles")
    ap.add_argument("--chapter-id", default="c1", help="Cue ID prefix (e.g. c0, c1, c2)")
    ap.add_argument("--title", default="Chapter", help="Chapter title")
    ap.add_argument("--aspect", choices=["16:9", "9:16"], default="16:9")
    ap.add_argument("--cps", type=float, default=6.2, help="Estimated Korean chars/sec when no audio")
    ap.add_argument("--default-pad", type=float, default=0.65, help="Default post-sentence breathing pad (sec)")
    ap.add_argument("--tail-gap", type=float, default=0.80, help="Chapter end hold (sec)")
    ap.add_argument("--audio-manifest", default=None, help="Optional audio_manifest.json from narrate.py")
    ap.add_argument("--chapter-audio", default=None, help="Optional single chapter audio file to match total duration")
    args = ap.parse_args()

    out_dir = pathlib.Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    preset = ASPECT_PRESETS[args.aspect]

    entries = parse_script_file(pathlib.Path(args.script))
    if not entries:
        print("ERROR: No spoken lines found in script.", file=sys.stderr)
        sys.exit(1)

    # Load per-cue audio durations if available
    audio_map: dict[str, dict] = {}
    if args.audio_manifest and pathlib.Path(args.audio_manifest).exists():
        manifest = json.loads(pathlib.Path(args.audio_manifest).read_text(encoding="utf-8"))
        for item in manifest.get("cues", []):
            audio_map[item["id"]] = item

    # Compute initial read durations
    raw_reads = []
    for idx, (text, dirs) in enumerate(entries, 1):
        cid = f"{args.chapter_id}_s{idx:02d}"
        if cid in audio_map and audio_map[cid].get("duration"):
            r_dur = round(float(audio_map[cid]["duration"]), 2)
        else:
            r_dur = round(max(2.2, len(text) / args.cps), 2)
        raw_reads.append(r_dur)

    # Optional proportional scaling when a single chapter recording is supplied
    if args.chapter_audio and pathlib.Path(args.chapter_audio).exists():
        target_aud = ffprobe_dur(pathlib.Path(args.chapter_audio))
        total_pads = sum(dirs.get("pause", args.default_pad) for _, dirs in entries) + 0.25 + args.tail_gap
        avail_speech = max(2.0, target_aud - total_pads)
        scale = avail_speech / max(0.1, sum(raw_reads))
        raw_reads = [round(max(1.2, d * scale), 2) for d in raw_reads]

    t = 0.0
    cues_out = []
    sub_cues = []

    for idx, ((text, dirs), read_dur) in enumerate(zip(entries, raw_reads), 1):
        cid = f"{args.chapter_id}_s{idx:02d}"
        lead = 0.25 if idx == 1 else 0.15
        pad = float(dirs.get("pause", args.default_pad))
        dur = round(lead + read_dur + pad, 2)

        chunks = split_chunks(text, preset["max_chunk"], preset["min_side"])
        total_chars = max(1, sum(len(c) for c in chunks))
        sub_t = t + lead
        chunk_meta = []
        for ch_txt in chunks:
            c_dur = read_dur * (len(ch_txt) / total_chars)
            st = sub_t
            en = max(st + 0.45, sub_t + c_dur - 0.05)
            sub_cues.append((st, en, wrap_line(ch_txt, preset["max_line"])))
            chunk_meta.append({"text": ch_txt, "start": round(st, 2), "end": round(en, 2)})
            sub_t += c_dur

        cue_obj = {
            "id": cid,
            "text": text,
            "lead": lead,
            "read_dur": read_dur,
            "pad": pad,
            "dur": dur,
            "local_start": round(t, 2),
            "local_sub_start": round(t + lead, 2),
            "local_end": round(t + dur, 2),
            "directives": dirs,
            "chunks": chunk_meta,
        }
        if cid in audio_map and audio_map[cid].get("audio_path"):
            cue_obj["audio_path"] = audio_map[cid]["audio_path"]
        cues_out.append(cue_obj)
        t += dur

    total_dur = round(t + args.tail_gap, 2)
    tl = {
        "version": "edumanim-skill-v1",
        "chapter_id": args.chapter_id,
        "title": args.title,
        "aspect": args.aspect,
        "duration": total_dur,
        "cues": cues_out,
    }
    (out_dir / "timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")

    # SRT
    with (out_dir / "subtitles.srt").open("w", encoding="utf-8") as f:
        for i, (st, en, lns) in enumerate(sub_cues, 1):
            f.write(f"{i}\n{fmt_ts(st, False)} --> {fmt_ts(en, False)}\n" + "\n".join(lns) + "\n\n")

    # ASS (16:9 or 9:16 Safe Zone tuned)
    ass_head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {preset['res_x']}
PlayResY: {preset['res_y']}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Narr,Pretendard,{preset['font_size']},&H00FFFFFF,&H00FFFFFF,&H00000000,&H88000000,0,0,0,0,100,100,0,0,4,14,0,2,{preset['margin_lr']},{preset['margin_lr']},{preset['margin_v']},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    with (out_dir / "subtitles.ass").open("w", encoding="utf-8") as f:
        f.write(ass_head)
        for st, en, lns in sub_cues:
            f.write(f"Dialogue: 0,{fmt_ts(st, True)},{fmt_ts(en, True)},Narr,,0,0,0,," + r"\N".join(lns) + "\n")

    # Starter Visual Plan Template (preserves all inline directives for user review)
    vp_lines = [
        f"# 시각화 설계서 — {args.title} ({args.aspect})",
        "",
        f"- **예상 길이**: {total_dur:.1f}초 ({len(cues_out)}개 문장 큐, {len(sub_cues)}개 자막 덩어리)",
        f"- **레이아웃 모드**: `{args.aspect}` (2D 평면, 검정 배경 `#000000`, 단색 Pretendard 자막)",
        "",
        "| 큐 ID | 시간 | 대본 | 사용자 메모/이미지 | 시각화 연출안 |",
        "|---|---|---|---|---|",
    ]
    for c in cues_out:
        d_parts = []
        if c["directives"].get("image"):
            im = c["directives"]["image"]
            d_parts.append(f"이미지 `{im['path']}`" + (f" (강조: {im['focus']})" if im.get("focus") else ""))
        if c["directives"].get("emphasis"):
            d_parts.append("강조: " + ", ".join(c["directives"]["emphasis"]))
        if c["directives"].get("visual"):
            d_parts.append("시각화: " + c["directives"]["visual"])
        if c["directives"].get("pause") is not None:
            d_parts.append(f"여백: {c['directives']['pause']}s")
        note = " / ".join(d_parts) if d_parts else "—"
        vp_lines.append(
            f"| `{c['id']}` | {c['local_start']:.1f}s~{c['local_end']:.1f}s | {c['text']} | {note} | *(연출안 작성)* |"
        )
    (out_dir / "visual_plan_template.md").write_text("\n".join(vp_lines) + "\n", encoding="utf-8")

    print(f"Timeline ready ({args.aspect}): {total_dur:.2f}s | {len(cues_out)} cues | {len(sub_cues)} sub chunks -> {out_dir}")


if __name__ == "__main__":
    main()
