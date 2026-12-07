# EduManim Video Skill (`edumanim-video`)

> **Turn a script — or any topic you want to learn — into a polished 2D Manim CE educational video (16:9) or vertical Short (9:16) with sentence-locked timing, orphan-free Korean/English subtitles, pluggable narration, screenshot highlighting, and visual QA contact sheets.**

Works across **Antigravity**, **Claude Code**, and **Codex CLI** with zero extra video-generation API fees (`$0` local rendering + free Edge Neural TTS).

---

## Visual Preview (Generated & Verified by the Skill)

### 16:9 Landscape (Cards + User Screenshot Framing & Region Highlight)
![16:9 Contact Sheet QA](examples/qa_sheet_16x9.png)

### 9:16 Vertical Shorts (Safe Zone for YouTube Shorts / Reels + Dedicated Subtitles)
![9:16 Contact Sheet QA](examples/qa_sheet_9x16.png)

---

## Quick Install (For Users & AI Agents)

### Option 1 — Ask your AI coding agent directly
Paste this repository URL into **Antigravity**, **Claude Code**, or **Codex** and say:
> *"https://github.com/LeeJaeHu/edumanim-video-skill 이 스킬 설치해줘"*

### Option 2 — Install via `skills` CLI
```bash
npx skills add LeeJaeHu/edumanim-video-skill
```

### Option 3 — Manual / Agent Installation Commands
```bash
git clone https://github.com/LeeJaeHu/edumanim-video-skill.git
cd edumanim-video-skill

# 1) Install the skill globally for Antigravity, Claude Code, and Codex
python skills/edumanim-video/scripts/install_skill.py --scope global

# 2) Install Python dependencies (manim, edge-tts, pillow)
pip install -r skills/edumanim-video/requirements.txt

# 3) Verify environment (checks manim, ffmpeg, ffprobe, edge-tts, Pillow, Pretendard font)
python skills/edumanim-video/scripts/preflight.py
```
> **System prerequisites**: `ffmpeg` (`winget install Gyan.FFmpeg` / `brew install ffmpeg`) and the `Pretendard` font installed system-wide (for crisp Korean typography).

---

## Key Features

- **Dual Entry Modes**
  - **Script Mode**: Paste your own script (with optional inline direction tags) and go straight to visual design & rendering.
  - **Topic / Learning Mode (Step 0 Research Subagent)**: Give only a topic or paper you want to learn — a research subagent gathers verified facts, citations, and open-license diagrams into `research_brief.md` and drafts a grounded script for your review.
- **Inline Script Direction Tags** *(stripped automatically from TTS & subtitles)*
  - `[여백: 1.4s]` — custom breathing pause after a sentence
  - `[강조: 핵심 키워드]` — visual emphasis hint
  - `[시각화: 2화면 분리]` — layout/metaphor instruction
  - `[이미지: assets/fig.png | 캡션: 구조도 | 강조: 우측 영역]` — embeds your screenshot or paper figure via `image_stage()` + `highlight_region()`
- **Pluggable Narration Sources (`scripts/narrate.py`)**
  - Free **Microsoft Edge Neural TTS** (`--mode edge`, includes 5s voice `--audition`)
  - **User Voice Recordings** (`--mode recording`, auto `-16 LUFS` loudness normalization + duration sync)
  - Optional paid APIs (`openai`, `google`, `elevenlabs`) or `--mode silent` tempo preview
- **Orphan-Free Subtitles & 3-Way Deliverables**
  - Balanced midpoint splitting (no 4–5 char tail orphans like `"했습니다."`)
  - Always outputs `*_preview.mp4` (subtitled + audio), `*_nosub.mp4` (100% subtitle-free master), and `*.srt` (YouTube subtitles)
- **16:9 Landscape & 9:16 Vertical Shorts Safe Zones**
  - Dedicated vertical coordinates and elevated subtitle placement (`MarginV=340`) that clear YouTube Shorts / Reels right action icons and bottom caption overlays.
- **Mandatory Visual QA Contact Sheets (`scripts/extract_qa.py`)**
  - Extracts keyframes per cue and compiles a timestamped 2×3 `qa_sheet.png` so the agent inspects overlaps, clipping, or washouts before delivery.

---

## Usage Examples

```text
# 1) Create a 16:9 explainer from a topic (personal study)
$edumanim-video 스킬을 써서 디퓨전(Diffusion) 모델 원리를 초급~중급 눈높이로
쉽게 이해할 수 있는 1분 내외 16:9 교육 영상을 만들어 줘.
나레이션은 무료 Edge TTS(ko-KR-InJoonNeural)로 하고,
Step 0 리서치·대본 초안과 시각화 설계서를 먼저 보여 준 뒤 진행해 줘.

# 2) Create a 9:16 vertical Short from your own script
$edumanim-video 스킬로 examples/sample_9x16_shorts.txt 대본을 9:16 쇼츠로 만들어 줘.
```

---

## Repository Layout

```text
edumanim-video-skill/
├── README.md
├── LICENSE
├── skills/
│   └── edumanim-video/
│       ├── SKILL.md                  # Main agent runbook (Step 0 -> Step 5)
│       ├── requirements.txt          # manim, edge-tts, pillow
│       ├── scripts/                  # Deterministic CLI tools
│       │   ├── preflight.py          # Environment auto-diagnostics
│       │   ├── narrate.py            # TTS / recording / silent / audition adapter
│       │   ├── build_timeline.py     # Inline tag parser + orphan-free ASS/SRT
│       │   ├── render_and_burn.py    # 16:9 & 9:16 render + audio/ASS burn
│       │   ├── extract_qa.py         # Keyframes + 2x3 qa_sheet.png generator
│       │   ├── stitch_episode.py     # Multi-chapter concat + unified SRT
│       │   └── install_skill.py      # Cross-agent installer (Antigravity/Claude/Codex)
│       ├── resources/
│       │   └── theme.py              # 16:9 & 9:16 Safe Zone design system
│       └── references/               # Progressive-disclosure guides
│           ├── visual-style-guide.md
│           ├── manim-pitfalls.md
│           ├── tts-providers.md
│           └── research-mode.md
└── examples/
    ├── sample_16x9_script.txt
    ├── sample_9x16_shorts.txt
    ├── qa_sheet_16x9.png
    └── qa_sheet_9x16.png
```

## License

MIT License — see [LICENSE](./LICENSE).
