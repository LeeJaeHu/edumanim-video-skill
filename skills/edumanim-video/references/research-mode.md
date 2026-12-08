# Step 0 Reference: Research Subagent & Visual Asset Discovery

Use this workflow whenever the user provides a **topic, paper, or learning goal** instead of a finished script.

## 1. Why Delegate Research to a Subagent?
Web searches, paper abstracts, and technical blogs quickly bloat the main video-authoring context. Delegating Step 0 to a dedicated **Research Subagent** (e.g., `invoke_subagent` with `research` / `self`, or Claude Code / Codex subagent) keeps the main context clean and focused on visual design and Manim code.
- *Fallback*: If the host environment has no subagent tool, perform targeted web/paper search directly and write the same `research_brief.md`.

## 2. Adaptive Depth & Scope (Ask Lightly, Infer First)

Do **not** force a rigid academic paper template (background → benchmarks) when the user only wants to grasp a core mechanism quickly.
If the user's prompt already hints at depth (e.g., *"쉽게 이해하고 싶어"* → `intuition`), proceed directly; otherwise ask in one short line alongside aspect/voice:

| Depth Preset | Focus | Include Background / Benchmarks? |
|---|---|---|
| `intuition` *(default)* | **One piercing visual perspective** + 2D intuition; minimal formulas | Only if contrast directly clarifies the core idea |
| `engineer` | Core mechanism + tensor shapes (`[L, d]`) + concise 4–6 line code trace | Brief practical trade-offs |
| `paper` | Full paper arc: bottleneck → core insight → color-locked equation → key experiment results | Yes (with source citations) |

## 3. Subagent Task Prompt Template

Provide the subagent with:
- **Topic / Question**: what the user wants to learn or explain
- **Depth Preset**: `intuition` / `engineer` / `paper`
- **Purpose**: `personal_study` or `youtube_publish`
- **Target Length & Aspect**: e.g. `45s 9:16 Shorts` or `1m 16:9 Landscape`
- **Expected Deliverable**: write `<work_dir>/research_brief.md` containing:
  1. **One Piercing Visual Perspective (1–2 sentences)**: the single unifying mental model that unlocks the concept (visual-first, minimal text).
  2. **Verified Facts, Shapes & Numbers**: exact definitions, tensor shapes, or paper metrics with `[source URL / citation]`. Clearly separate real cited metrics from illustrative toy numbers (`가상 값`).
  3. **Proven Visual Metaphors**: how the best papers or explainers illustrate this mechanism so Manim 2D diagrams stay crystal clear.
  4. **Candidate Figures / Diagrams**: URLs or local paths to high-clarity existing diagrams, noting **license/origin** and **which sub-region to spotlight**.

## 4. Licensing & Image Usage Rules

| Purpose | arXiv / Open-License Paper Figures & Official Docs | Third-Party Blog / Textbook Images (Unclear License) |
|---|---|---|
| **Personal Study** (`personal_study`) | Download to `<work_dir>/assets/`, inspect via `read_file`, embed via `[이미지: ... \| 캡션: ... (출처: ...)]` | May embed for private study with clear source caption, OR redraw in Manim |
| **YouTube Publishing** (`youtube_publish`) | Embed only when license allows (e.g., CC-BY arXiv figures, public domain, official open assets) **with mandatory source attribution in caption** | **Do NOT copy raw image** — study its layout and **recreate an original 2D Manim diagram** inspired by the concept |

## 5. Integrating Discovered Figures into the Script

1. Save approved figures to `<work_dir>/assets/<name>.png` (convert SVG/PDF figures to crisp PNG if needed).
2. **Always inspect every image with `read_file`** before writing the script or Manim code to verify readability on a dark `#000000` canvas and identify exact spotlight regions `(rx, ry, rw, rh)`.
3. Wire figures directly into `<work_dir>/script.txt` using inline tags:
   ```text
   [이미지: assets/jit_arch.png | 캡션: JiT 순수 트랜스포머 구조 (출처: Li & He, 2025) | 강조: 픽셀 패치 직접 예측] [여백: 1.4s]
   기존 모델처럼 잠재 공간으로 압축하지 않고, 이미지 패치에서 원본 픽셀을 바로 예측합니다.
   ```
4. Present `<work_dir>/research_brief.md` (short summary) + `<work_dir>/script.txt` draft to the user for **confirmation/edits** before entering Step 1.

## 6. Post-Delivery Follow-Up Questions (Chat Only)

When delivering a completed topic/learning video, keep the video itself clean and append **2–3 concise follow-up questions in the chat reply** (e.g., *"이어서 파고들어 볼까요?"*). If the user picks one, inherit the exact color palette and terminology from the previous `visual_plan.md` to generate a seamless 30–45s follow-up clip.
