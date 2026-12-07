# Narration & TTS Providers Reference

`scripts/narrate.py` supports multiple narration modes and outputs a unified `audio_manifest.json` that feeds directly into `scripts/build_timeline.py`.

## Mode Comparison

| Mode (`--mode`) | Cost (5-min video, ~1,600 chars) | Requirements | Best For |
|---|---:|---|---|
| `edge` *(default TTS)* | **$0 (Free)** | `edge-tts` (`pip install edge-tts`), internet | Fast, natural Korean neural voices; great for drafts & production |
| `recording` | **$0 (Free)** | User's `.m4a` / `.wav` / `.mp3` files + `ffmpeg` | Authentic personal voice; auto loudness-normalized (`-16 LUFS`) |
| `silent` | **$0 (Free)** | None | Fast visual & tempo prototyping before choosing a voice |
| `openai` | ~$0.03 – $0.06 | `OPENAI_API_KEY`, `openai` package | Controllable tone (`gpt-4o-mini-tts` instructions) |
| `google` | $0 (free tier) ~ $0.04 | `GOOGLE_APPLICATION_CREDENTIALS` or `GOOGLE_API_KEY` | Clean YouTube-style Chirp3 HD / Neural2 Korean |
| `elevenlabs` | ~$0.30 – $0.50 | `ELEVENLABS_API_KEY` | Top-tier natural storytelling tone |
| `local` | **$0 (Free, Offline)** | Windows SAPI (PowerShell) | Fully offline environments |

## Recommended Korean Voices (Edge TTS — Free)

| Voice ID | Gender | Tone | Suggested Rate |
|---|---|---|---|
| `ko-KR-InJoonNeural` | Male | Calm, crisp explainer (recommended default) | `+0%` or `-5%` |
| `ko-KR-SunHiNeural` | Female | Clear, friendly narrator | `+0%` or `-5%` |
| `ko-KR-HyunsuMultilingualNeural` | Male | Natural conversational Korean/English mix (great for LLM/RAG terms!) | `+0%` |

## Audition Command (5-second preview before full render)
```powershell
python .agents/skills/edumanim-video/scripts/narrate.py --audition "이번 영상에서는 LLM이 어떻게 다음 단어를 출력하는지 알아보겠습니다." --out-dir work/audition
```
Generates short `.mp3`/`.wav` clips for each recommended Korean Edge TTS voice so the user can listen and pick their favorite before generating the full chapter.
