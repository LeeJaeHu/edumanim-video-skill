---
name: edumanim-video
description: >-
  Produce 16:9 landscape educational videos and 9:16 vertical Shorts from scripts
  or learning topics using Manim CE, optional research subagent grounding with
  paper/web diagrams, sentence-locked timelines, orphan-free monochrome subtitles,
  pluggable TTS or user voice recordings, user screenshot framing, and visual QA
  contact sheets. Use when the user asks to turn a script or topic they want to
  learn into an animated explainer video or Shorts, re-edit a chapter, or add
  narration/subtitles.
---

# EduManim Video Production Skill

Turn an educational script — or a raw topic/paper the user wants to learn — into a polished 2D Manim CE video with frame-locked subtitles and mandatory visual QA.

> Let `<skill_dir>` denote the directory containing this `SKILL.md` (e.g., `.agents/skills/edumanim-video`, `.claude/skills/edumanim-video`, or `~/.claude/skills/edumanim-video`). Always invoke the bundled scripts via `<skill_dir>/scripts/...`.
> Read [visual-style-guide.md](./references/visual-style-guide.md) and [manim-pitfalls.md](./references/manim-pitfalls.md) before writing Manim code. Consult [tts-providers.md](./references/tts-providers.md) for narration and [research-mode.md](./references/research-mode.md) when starting from a topic instead of a script.

## Step 0 (Optional): Topic Research Subagent & Grounded Script Drafting

Skip to **Step 1** whenever the user already provides a script.
When the user gives a **topic, paper, or "I want to learn X"** instead of a script:
1. Read [research-mode.md](./references/research-mode.md). Infer depth (`intuition` / `engineer` / `paper`) and purpose (`personal_study` / `youtube_publish`) from the user's prompt if stated; otherwise ask in one brief line alongside aspect/voice. Do **not** force background or benchmark sections when the user just wants the core mechanism quickly.
2. **Delegate research to a Research Subagent** (if available; otherwise search directly) to uncover **one piercing visual perspective** plus verified facts, citations, and candidate diagrams in `<work_dir>/research_brief.md`.
3. For any high-clarity paper/web diagram permitted under the licensing rules in [research-mode.md](./references/research-mode.md), save it to `<work_dir>/assets/`, inspect it with `read_file`, and attach it via `[이미지: assets/... | 캡션: ... (출처: ...) | 강조: ...]`. For unclear-license blog figures in `youtube_publish` mode, recreate an original 2D Manim diagram instead.
4. Draft `<work_dir>/script.txt` (1 concise spoken sentence per line, **visual-first / minimal on-screen text**, inline `[여백]`, `[강조]`, `[시각화]`, `[이미지]` directives grounded in `research_brief.md`).
5. **Stop and ask the user to review/edit the draft script & chosen figures** before proceeding to Step 1.

## Step 1: Preflight & Production Setup

1. Run the environment diagnostic first ([preflight.py](./scripts/preflight.py)):
   ```powershell
   python <skill_dir>/scripts/preflight.py
   ```
   If `manim` or `ffmpeg` is missing, report the printed fix hints and stop.
2. Confirm three quick choices with the user (use sensible defaults if already stated):
   - **Aspect Ratio**: `16:9` (1920×1080 landscape, default) or `9:16` (1080×1920 Shorts with Safe Zone).
   - **Narration Source**:
     - `edge` (free Microsoft Edge Neural TTS, default `ko-KR-InJoonNeural`),
     - `recording` (user's `.m4a`/`.wav` file),
     - `silent` (tempo preview at `6.2` chars/sec before choosing voice),
     - or paid API (`openai`, `google`, `elevenlabs`) if the matching API key is set.
   - **User Assets**: Any screenshots/diagrams the user wants embedded (inspect each image with `read_file` before planning).
3. Save the chapter script to `<work_dir>/script.txt`. Inline directives (`[여백: 1.5s]`, `[강조: ...]`, `[시각화: ...]`, `[이미지: path | 캡션: ... | 강조: ...]`) are parsed automatically and stripped from speech/subtitles.

## Step 2: Narration, Sentence-Locked Timeline & Visual Plan Gate

1. Generate or normalize narration ([narrate.py](./scripts/narrate.py); skip if `silent`):
   ```powershell
   # TTS mode (per-cue WAV + audio_manifest.json)
   python <skill_dir>/scripts/narrate.py --mode edge --script <work_dir>/script.txt --out-dir <work_dir> --chapter-id c1

   # OR user recording mode (normalizes loudness to -16 LUFS)
   python <skill_dir>/scripts/narrate.py --mode recording --input-audio <user_audio> --out-dir <work_dir>
   ```
   *(Optional: run `--audition "<sample sentence>"` to let the user compare voices first.)*
2. Build `timeline.json`, orphan-free `subtitles.ass`/`.srt`, and `visual_plan_template.md` ([build_timeline.py](./scripts/build_timeline.py)):
   ```powershell
   python <skill_dir>/scripts/build_timeline.py `
     --script <work_dir>/script.txt --out-dir <work_dir> --chapter-id c1 --title "<Title>" `
     --aspect 16:9 --audio-manifest <work_dir>/audio_manifest.json
   ```
   *(For a single chapter recording, pass `--chapter-audio <work_dir>/narration.wav` instead of `--audio-manifest`.)*
3. If per-cue TTS was generated, stitch the aligned chapter narration track:
   ```powershell
   python <skill_dir>/scripts/narrate.py --stitch-from-timeline <work_dir>/timeline.json --out-dir <work_dir>
   ```
4. Fill in `<work_dir>/visual_plan.md` from `visual_plan_template.md` (mapping each `cX_sYY` cue to a concrete 2D visual beat, user image placement, and breathing pause). **Present the plan briefly or let the user edit it** before writing Manim code on new/complex chapters.

## Step 3: Author Manim Scene & Self-Healing Render

1. Write `<work_dir>/scene.py` subclassing `EduScene` from [theme.py](./resources/theme.py):
   - Always call `configure_aspect("16:9")` or `configure_aspect("9:16")` at module level when rendering Shorts.
   - Lock every beat strictly with `self.at("cX_sYY")` and `self.until_end("cX_sYY")` and close with `self.finish()`.
   - Use `header_bar(...)`, `card(...)`, `rim_flash(...)`, `scale_group_opacity(...)`, and for user screenshots `image_stage(...)` + `highlight_region(...)`.
   - Never violate [manim-pitfalls.md](./references/manim-pitfalls.md) (no `register_font`, no `Indicate` on filled cards, no `set_opacity(1.0)` on translucent icons, no subtitles inside Manim).
2. Render, mux audio, and burn subtitles ([render_and_burn.py](./scripts/render_and_burn.py)):
   ```powershell
   python <skill_dir>/scripts/render_and_burn.py `
     --scene <work_dir>/scene.py --class-name <SceneClass> --out-dir <work_dir> --name ch1
   ```
3. If Manim exits non-zero, read the traceback, fix `<work_dir>/scene.py`, and re-run (up to 3 self-healing retries).

## Step 4: Mandatory Visual QA (Contact Sheet + Full-Res Inspection)

Never deliver an uninspected video.

1. Extract keyframe PNGs and build the 2×3 Contact Sheet (`qa_sheet.png`) ([extract_qa.py](./scripts/extract_qa.py)):
   ```powershell
   python <skill_dir>/scripts/extract_qa.py `
     --video <work_dir>/ch1_preview.mp4 --timeline <work_dir>/timeline.json --out-dir <work_dir>/qa
   ```
2. Open `<work_dir>/qa/qa_sheet.png` using `read_file` and inspect every cell for:
   - Text/label overlap or clipping outside the Safe Zone (especially right rail & bottom subtitle zone in `9:16`)
   - Cards washed out by highlights or hollow nested vector strips
   - Screenshot framing/highlight alignment
   - Subtitle readability (no orphan 4–5 char tails, no collision with lower visuals)
3. Inspect individual full-res PNGs in `<work_dir>/qa/` for any dense or suspect frame. If any defect exists, fix `scene.py`, re-render, and re-verify `qa_sheet.png` before delivery.

## Step 5: Stitch Multi-Chapter Episode & Partial Re-Edits

When multiple chapters are approved (or after re-rendering just one edited chapter) ([stitch_episode.py](./scripts/stitch_episode.py)):
```powershell
python <skill_dir>/scripts/stitch_episode.py `
  --chapters work/ch0 work/ch1 work/ch2 --out-dir work/final --aspect 16:9 --name ep01_full
```
Deliver clickable links to:
- `*_preview.mp4` (subtitled + audio),
- `*_nosub.mp4` (100% subtitle-free master),
- `*.srt` (YouTube subtitles), and
- `qa/qa_sheet.png` (visual QA summary).

In topic/learning mode, also append **2–3 concise follow-up questions in the chat reply** (never inside the video) so the user can immediately spawn a 30–45s follow-up clip inheriting the same visual colors and terms.
