# Manim CE & Windows Production Pitfalls (Verified Checklist)

Every item below was hit and fixed during real production. Avoid repeating them.

## 1. Fonts & Sandbox
- **NEVER call `register_font(...)`** on Windows when `Pretendard` (or another font) is already installed system-wide. Inside restricted sandboxes it throws `AssertionError`. Just pass `font="Pretendard"` to `Text(...)`.
- Always pass `--media_dir <chapter_work_dir>/media` so Manim caches stay tidy and don't clutter the repository root.

## 2. Card Highlights (`Indicate` Trap!)
- **NEVER call `Indicate(card_vgroup, color=...)` on a filled card!** `Indicate` temporarily fills both the card rectangle and its text with the highlight color, making the text unreadable mid-animation.
- **DO use `rim_flash(card[0], color=C_AMBER)`** from `theme.py` (uses `ShowPassingFlash` on an unfilled stroke copy), or call `Indicate` only on bare text / unfilled lines.

## 3. Restoring & Scaling Opacity
- **NEVER restore a faded VGroup with `.animate.set_opacity(1.0)`** if any child has translucent fill (e.g., `fill_opacity=0.12` on icons). `set_opacity(1.0)` forces every child's fill to opaque `1.0`, turning line-art icons into solid blobs!
  - **Fix**: call `mobj.save_state()` before dimming, then `Restore(mobj)`.
- **NEVER iterate `for child in nested_vgroup: child.set_fill(opacity=child.get_fill_opacity() * k)`** on nested groups like `vector_strip()`. Container `VGroup`s report `get_fill_opacity() == 0`, making children hollow!
  - **Fix**: use `scale_group_opacity(mobj, factor)` from `theme.py`, which iterates `mobj.family_members_with_points()`.

## 4. Text Morphing & Layout Overlaps
- **Avoid slow `ReplacementTransform(text_a, text_b)` (> 0.6s)** between unrelated Korean strings — intermediate bezier shapes look garbled. Prefer fast `FadeOut(a, run_time=0.25)` + `FadeIn(b, run_time=0.30)`.
- **Clean up old overlays before moving hero dots**: e.g., when points converge to a weighted average and a new label appears, `FadeOut` old `%` pills first so text never collides with pills underneath.
- **Check Bezier under-arc lowest points**: a `CubicBezier` with control handles `DOWN * d` drops `0.75 * d` below its endpoints. Compute mid-pills from `arc.get_bottom()[1]`, not from the text baseline.
- **Never render subtitles inside Manim** if you are burning ASS subtitles with `ffmpeg` — double subtitles break `*_nosub.mp4`.

## 5. Orphan Subtitles
- Greedy left-cutting at a fixed character count creates ugly 4–5 char tail subtitles (`"했습니다."`, `"커집니다."`).
- Always generate `.ass`/`.srt` via `scripts/build_timeline.py`, which uses balanced midpoint splitting (`MAX_CHUNK = 54` for 16:9, `34` for 9:16) and avoids cutting inside short enumerations.

## 6. ffmpeg Subtitle Burning on Windows
- `ffmpeg`'s `ass=` filter breaks on raw Windows drive colons (`C:\...`). Always run `ffmpeg` with `cwd` at the project root and pass a **relative forward-slash path** (e.g. `-vf ass=work/subtitles.ass`), or let `scripts/render_and_burn.py` handle escaping automatically.
