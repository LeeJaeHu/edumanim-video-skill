# Step 0 Reference: Research Subagent & Visual Asset Discovery

Use this workflow whenever the user provides a **topic, paper, or learning goal** instead of a finished script.

## 1. Why Delegate Research to a Subagent?
Web searches, paper abstracts, and technical blogs quickly bloat the main video-authoring context. Delegating Step 0 to a dedicated **Research Subagent** (e.g., `invoke_subagent` with `research` / `self`, or Claude Code / Codex subagent) keeps the main context clean and focused on visual design and Manim code.
- *Fallback*: If the host environment has no subagent tool, perform targeted web/paper search directly and write the same `research_brief.md`.

## 2. Subagent Task Prompt Template

Provide the subagent with:
- **Topic / Question**: what the user wants to learn or explain
- **Target Audience & Difficulty**: beginner / intermediate / advanced
- **Purpose**: `personal_study` or `youtube_publish`
- **Target Length & Aspect**: e.g. `45s 9:16 Shorts` or `3m 16:9 Landscape`
- **Expected Deliverable**: write `<work_dir>/research_brief.md` containing:
  1. **Core Intuition (3–5 bullets)**: plain-language mental model before math.
  2. **Verified Facts & Numbers**: exact definitions, equations, or benchmarks with `[source URL / paper citation]`. Never invent numbers.
  3. **Proven Visual Metaphors**: how the best papers or explainers (e.g., 3Blue1Brown, Jay Alammar, Lil'Log, original paper figures) illustrate this concept so Manim 2D diagrams reuse proven pedagogy.
  4. **Candidate Figures / Diagrams**: URLs or local paths to high-clarity existing diagrams, noting **license/origin** and **which sub-region to highlight**.

## 3. Licensing & Image Usage Rules

| Purpose | arXiv / Open-License Paper Figures & Official Docs | Third-Party Blog / Textbook Images (Unclear License) |
|---|---|---|
| **Personal Study** (`personal_study`) | Download to `<work_dir>/assets/`, inspect via `read_file`, embed via `[이미지: ... \| 캡션: ... (출처: ...)]` | May embed for private study with clear source caption, OR redraw in Manim |
| **YouTube Publishing** (`youtube_publish`) | Embed only when license allows (e.g., CC-BY arXiv figures, public domain, official open assets) **with mandatory source attribution in caption** | **Do NOT copy raw image** — study its layout and **recreate an original 2D Manim diagram** inspired by the concept |

## 4. Integrating Discovered Figures into the Script

1. Save approved figures to `<work_dir>/assets/<name>.png` (convert SVG/PDF figures to crisp PNG if needed).
2. **Always inspect every image with `read_file`** before writing the script or Manim code to verify readability on a dark `#000000` canvas and identify exact highlight regions `(rx, ry, rw, rh)`.
3. Wire figures directly into `<work_dir>/script.txt` using inline tags:
   ```text
   [이미지: assets/jit_arch.png | 캡션: JiT 순수 트랜스포머 구조 (출처: Li & He, 2025) | 강조: 픽셀 패치 직접 예측] [여백: 1.4s]
   기존 모델처럼 잠재 공간으로 압축하지 않고, 이미지 패치에서 원본 픽셀을 바로 예측합니다.
   ```
4. Present `<work_dir>/research_brief.md` (short summary) + `<work_dir>/script.txt` draft to the user for **confirmation/edits** before entering Step 1.
