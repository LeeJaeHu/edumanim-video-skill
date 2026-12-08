"""Narration adapter for EduManim Video Skill.

Supports:
  --mode edge       : Free Microsoft Edge Neural TTS (per-cue WAV + stitched narration.wav)
  --mode openai     : OpenAI TTS API (requires OPENAI_API_KEY)
  --mode elevenlabs : ElevenLabs TTS API (requires ELEVENLABS_API_KEY)
  --mode google     : Google Cloud TTS REST API (requires GOOGLE_API_KEY)
  --mode local      : Offline Windows SAPI TTS
  --mode recording  : Normalize user's recorded audio (--input-audio file.m4a)
  --mode silent     : No audio (writes empty manifest for silent tempo preview)
  --audition TEXT   : Generate 5s comparison clips for top Korean Edge TTS voices

Usage:
    python narrate.py --mode edge --script work/script.txt --out-dir work --chapter-id c1 [--voice ko-KR-InJoonNeural] [--rate +0%]
    python narrate.py --mode recording --input-audio my_voice.m4a --out-dir work
    python narrate.py --audition "테스트 문장입니다." --out-dir work/audition
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import pathlib
import subprocess
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from build_timeline import parse_script_file  # noqa: E402
from preflight import find_python_with, find_repo_root  # noqa: E402


def ffprobe_dur(path: pathlib.Path) -> float:
    return float(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
            text=True,
        ).strip()
    )


def normalize_to_wav(src: pathlib.Path, dst_wav: pathlib.Path):
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(src),
            "-af", "highpass=f=80,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,aformat=channel_layouts=stereo",
            "-c:a", "pcm_s16le", str(dst_wav),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def synth_edge(text: str, out_mp3: pathlib.Path, voice: str, rate: str, edge_py: str):
    code = "\n".join([
        "import asyncio, sys, edge_tts",
        "async def run():",
        "    c = edge_tts.Communicate(sys.argv[1], sys.argv[2], rate=sys.argv[3])",
        "    await c.save(sys.argv[4])",
        "asyncio.run(run())",
    ])
    subprocess.run([edge_py, "-c", code, text, voice, rate, str(out_mp3)], check=True)


def synth_openai(text: str, out_mp3: pathlib.Path, voice: str):
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY environment variable is not set.")
    payload = json.dumps({"model": "gpt-4o-mini-tts", "voice": voice, "input": text}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.openai.com/v1/audio/speech",
        data=payload,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        out_mp3.write_bytes(resp.read())


def synth_elevenlabs(text: str, out_mp3: pathlib.Path, voice_id: str):
    api_key = os.environ.get("ELEVENLABS_API_KEY")
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY environment variable is not set.")
    payload = json.dumps({"text": text, "model_id": "eleven_multilingual_v2"}).encode("utf-8")
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
        data=payload,
        headers={"xi-api-key": api_key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        out_mp3.write_bytes(resp.read())


def synth_google(text: str, out_mp3: pathlib.Path, voice: str):
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("GOOGLE_API_KEY environment variable is not set.")
    payload = json.dumps({
        "input": {"text": text},
        "voice": {"languageCode": "ko-KR", "name": voice},
        "audioConfig": {"audioEncoding": "MP3"},
    }).encode("utf-8")
    req = urllib.request.Request(
        f"https://texttospeech.googleapis.com/v1/text:synthesize?key={api_key}",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        out_mp3.write_bytes(base64.b64decode(data["audioContent"]))


def synth_local_sapi(text: str, out_wav: pathlib.Path):
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.SetOutputToWaveFile('{str(out_wav)}'); "
        f"$s.Speak('{text.replace(chr(39), chr(39)*2)}'); "
        "$s.Dispose()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)


def stitch_cue_audio(timeline_path: pathlib.Path, out_wav: pathlib.Path):
    """Place per-cue WAV clips at their exact local_sub_start timestamps into one chapter narration.wav."""
    tl = json.loads(timeline_path.read_text(encoding="utf-8"))
    total_dur = float(tl["duration"])
    cues_with_audio = [c for c in tl["cues"] if c.get("audio_path") and pathlib.Path(c["audio_path"]).exists()]
    if not cues_with_audio:
        return

    cmd = ["ffmpeg", "-y", "-f", "lavfi", "-t", f"{total_dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
    filters = []
    mix_inputs = ["[0:a]"]
    for idx, c in enumerate(cues_with_audio, 1):
        cmd.extend(["-i", str(c["audio_path"])])
        delay_ms = int(round(float(c["local_sub_start"]) * 1000))
        filters.append(f"[{idx}:a]adelay={delay_ms}|{delay_ms}[a{idx}]")
        mix_inputs.append(f"[a{idx}]")

    filters.append(f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:normalize=0:duration=first[out]")
    cmd.extend(["-filter_complex", ";".join(filters), "-map", "[out]", "-c:a", "pcm_s16le", str(out_wav)])
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"Stitched narration audio -> {out_wav} ({total_dur:.2f}s)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["edge", "openai", "elevenlabs", "google", "local", "recording", "silent"], default="edge")
    ap.add_argument("--script", default=None, help="Path to script file for TTS modes")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--chapter-id", default="c1")
    ap.add_argument("--voice", default=None, help="Provider-specific voice name/ID")
    ap.add_argument("--rate", default="+0%", help="Edge TTS speaking rate (e.g. -5%, +0%, +5%)")
    ap.add_argument("--input-audio", default=None, help="User recording file for --mode recording")
    ap.add_argument("--stitch-from-timeline", default=None, help="Stitch per-cue WAVs aligned to timeline.json")
    ap.add_argument("--audition", default=None, help="Generate 5s sample clips for top Korean Edge TTS voices")
    args = ap.parse_args()

    out_dir = pathlib.Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    repo = find_repo_root()

    if args.stitch_from_timeline:
        stitch_cue_audio(pathlib.Path(args.stitch_from_timeline), out_dir / "narration.wav")
        return

    if args.audition:
        edge_py = find_python_with("edge_tts", repo)
        if not edge_py:
            print("ERROR: edge-tts not found. Run: pip install edge-tts", file=sys.stderr)
            sys.exit(1)
        voices = [
            ("InJoon_male_calm", "ko-KR-InJoonNeural"),
            ("SunHi_female_clear", "ko-KR-SunHiNeural"),
            ("Hyunsu_multilingual", "ko-KR-HyunsuMultilingualNeural"),
        ]
        for label, vid in voices:
            mp3 = out_dir / f"audition_{label}.mp3"
            synth_edge(args.audition, mp3, vid, args.rate, edge_py)
            print(f"  Created {mp3} ({ffprobe_dur(mp3):.2f}s) [{vid}]")
        return

    if args.mode == "silent":
        manifest = {"mode": "silent", "cues": []}
        (out_dir / "audio_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Silent mode manifest written.")
        return

    if args.mode == "recording":
        if not args.input_audio:
            print("ERROR: --input-audio is required for --mode recording", file=sys.stderr)
            sys.exit(1)
        dst = out_dir / "narration.wav"
        normalize_to_wav(pathlib.Path(args.input_audio), dst)
        dur = ffprobe_dur(dst)
        manifest = {"mode": "recording", "chapter_audio": str(dst), "chapter_duration": round(dur, 2), "cues": []}
        (out_dir / "audio_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Normalized recording -> {dst} ({dur:.2f}s)")
        return

    # Per-cue TTS generation
    if not args.script:
        print("ERROR: --script is required for TTS modes", file=sys.stderr)
        sys.exit(1)
    entries = parse_script_file(pathlib.Path(args.script))
    audio_dir = out_dir / "audio_cues"
    audio_dir.mkdir(exist_ok=True)

    edge_py = find_python_with("edge_tts", repo) if args.mode == "edge" else None
    if args.mode == "edge" and not edge_py:
        print("ERROR: edge-tts not installed. Run: pip install edge-tts", file=sys.stderr)
        sys.exit(1)

    default_voices = {
        "edge": "ko-KR-InJoonNeural",
        "openai": "alloy",
        "elevenlabs": "pNInz6obpgDQGcFmaJgB",
        "google": "ko-KR-Neural2-C",
        "local": "default",
    }
    voice = args.voice or default_voices[args.mode]

    cues_meta = []
    for idx, (text, _) in enumerate(entries, 1):
        cid = f"{args.chapter_id}_s{idx:02d}"
        raw_out = audio_dir / f"{cid}.raw.{'wav' if args.mode == 'local' else 'mp3'}"
        final_wav = audio_dir / f"{cid}.wav"
        if args.mode == "edge":
            synth_edge(text, raw_out, voice, args.rate, edge_py)
        elif args.mode == "openai":
            synth_openai(text, raw_out, voice)
        elif args.mode == "elevenlabs":
            synth_elevenlabs(text, raw_out, voice)
        elif args.mode == "google":
            synth_google(text, raw_out, voice)
        elif args.mode == "local":
            synth_local_sapi(text, raw_out)
        normalize_to_wav(raw_out, final_wav)
        raw_out.unlink(missing_ok=True)
        d = round(ffprobe_dur(final_wav), 2)
        cues_meta.append({"id": cid, "audio_path": str(final_wav), "duration": d})
        print(f"  [{cid}] {d:.2f}s | {text[:36]}")

    manifest = {"mode": args.mode, "voice": voice, "cues": cues_meta}
    (out_dir / "audio_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"TTS manifest ready: {len(cues_meta)} cues ({args.mode} / {voice})")


if __name__ == "__main__":
    main()
