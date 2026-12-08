# Visual Style Guide & Layout Rules

Battle-tested rules derived from Episode 01 production. Follow these strictly to guarantee clean, readable educational animations.

## 1. Core Aesthetic (Do / Don't)

> **Golden Principle — Visual-First, Minimal Text, One Piercing Perspective**:
> Never turn a Manim scene into a bullet-point PowerPoint slide. Keep on-screen text to crisp 2–5 word labels, let narration carry the full sentences, and anchor every video around **one unifying visual perspective** (e.g., *"context = directional movement in coordinate space"*).

| Dimension | Do | Don't |
|---|---|---|
| Background | Pure `#000000` black canvas | Gradients, noisy patterns, bright backgrounds |
| Camera | Flat 2D `Scene` (`EduScene`) | 3D camera tilt (`ThreeDScene`) unless explicitly requested |
| Text Density | **Visual-first, minimal text** (short 2–5 word labels + diagrams/motion) | Paragraph bullets or prose walls on screen |
| Stage Density | **Single hero stage**, max **3 columns** (16:9) or **3 vertical tiers** (9:16) | 4–5 crowded columns or split competing panels |
| Math & Symbols | **Color-lock** symbols (`Q`, `K`, `V`, `x_0`) 1:1 with their visual shapes; label illustrative numbers `(가상 값)` | Unlabeled synthetic numbers or monochrome walls of equations |
| Subtitles | Monochrome white `Pretendard` ASS burned via `ffmpeg` | Multi-color Vrew keyword highlights or subtitles drawn inside Manim |
| Copy Tone | Calm, understated explainer tone | Over-hyped YouTube clickbait phrasing |
| Color Semantics | `C_BLUE` primary/input · `C_AMBER` focus/attention · `C_MINT` output/result · `C_PURPLE` model/layer · `C_RED` limit/error | Random rainbow colors |

## 2. Pacing & Breathing Pauses

Educational viewers need time to absorb diagrams *after* hearing a sentence.

- **Default narration speed (silent estimation)**: `6.2` chars/sec (Korean including spaces) — matches natural human explainer speech (~4.9 non-space chars/sec).
- **Normal sentence-to-sentence pad**: `0.55s – 0.70s`
- **Major concept / screen transition pad**: `1.10s – 1.50s` (e.g., moving from intuition to diagram, or Screen 1 → Screen 2 in a 2-step calculation)
- **Scene ending tail gap**: `0.80s – 1.20s`

## 3. Aspect Modes & Safe Zones

### 16:9 Landscape (`1920 × 1080`, Manim `14.22 × 8.0`)
- Top Header: `y = +3.38`
- Main Stage: `x ∈ [-5.7, +5.7]`, `y ∈ [-2.35, +2.70]`
- Bottom ASS Subtitle Reserve: `y < -2.55` (`MarginV = 46`, Fontsize `46`, `MAX_CHUNK = 54`, `MAX_LINE = 28`)

### 9:16 Vertical Shorts (`1080 × 1920`, Manim `8.0 × 14.22`)
YouTube Shorts / Reels overlays cover the top status bar, the right-side action rail (like/comment/share), and the bottom ~25% title area.
- Top Header: `y = +5.55` (clear of top status bar)
- Main Stage: centered around `x = -0.25, y = +0.85`, width `≤ 6.4` (keeps right edge `≤ +2.95`, safe from right-side icons!), height `≤ 8.2` (`y ∈ [-3.25, +4.95]`)
- Layout Strategy: **Vertical stack** (top → middle → bottom flow with downward arrows) instead of wide horizontal rows
- Bottom ASS Subtitle Reserve: `MarginV = 340` (sits cleanly *above* the Shorts description overlay while staying below the main stage!), Fontsize `52`, `MAX_CHUNK = 34`, `MAX_LINE = 17`

## 4. Inline Script Direction Tags

Users can write inline bracket directives directly inside their script. `build_timeline.py` **strips tags from spoken/subtitle text** and stores them in `timeline.json` under each cue's `directives` field:

| Tag Syntax | Effect |
|---|---|
| `[여백: 1.5s]` or `[pause: 1.5]` | Overrides post-sentence breathing pause to `1.5s` |
| `[강조: 어텐션]` | Recorded in `directives.emphasis` for visual emphasis |
| `[시각화: 2화면 분리]` | Recorded in `directives.visual` for `visual_plan.md` & Manim scene |
| `[이미지: assets/foo.png \| 캡션: RAG 구조 \| 강조: 우측 검색기]` | Recorded in `directives.image` (`path`, `caption`, `focus`) — render with `image_stage()` + `highlight_region()` |

Example script line:
```text
[이미지: assets/rag_flow.png | 캡션: RAG 전체 흐름 | 강조: 검색 단계] [여백: 1.4s]
질문이 들어오면 먼저 관련 문서를 벡터 데이터베이스에서 찾아옵니다.
```

## 5. Incorporating User Screenshots & Images

When a cue includes a user image (via `[이미지: ...]` or user attachment):
1. **Always inspect the image first with `read_file`** to understand its aspect ratio, content, and where the target region sits.
2. Frame it cleanly using `stage = image_stage(path, caption=..., mode=self.aspect_mode)` — never drop raw unframed `ImageMobject` over subtitles.
3. Choose the matching presentation pattern:
   - **Single showcase**: `FadeIn(stage, scale=0.96)`
   - **Region spotlight**: overlay `highlight_region(stage[1], rx, ry, rw, rh, label=..., color=C_AMBER)` using relative `[0..1]` image coordinates
   - **Zoom-in**: `stage[1].animate.scale(1.25)` inside a clean framing or focus shift
   - **Side-by-side / Top-bottom compare**: two `image_stage(..., max_w=..., max_h=...)` objects arranged horizontally (16:9) or vertically (9:16)
