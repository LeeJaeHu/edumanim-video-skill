"""EduManim Video Skill — Shared 16:9 & 9:16 Visual Design System.

Safe-zone-aware 2D Manim CE design system:
- Pure pitch-black (#000000) background, flat 2D Scene only
- Pretendard font (system-installed; NEVER call register_font inside sandbox)
- Safe Zones for both 16:9 (1920x1080) and 9:16 Shorts (1080x1920)
- User screenshot/image framing (`image_stage`) + region highlight (`highlight_region`)
- Non-washing card glow (`rim_flash`) & nested-group opacity scaling (`scale_group_opacity`)
- Sentence-locked synchronization base class (`EduScene`)
"""
from __future__ import annotations

import json
import pathlib
import numpy as np
from manim import *

# ---------------------------------------------------------------------------
# Color Palette (High-contrast Obsidian Dark)
# ---------------------------------------------------------------------------
BG_BLACK = "#000000"
PANEL_BG = "#0A0D14"
PANEL_BORDER = "#262D3D"
GRID_LINE = "#161C26"
AXIS_LINE = "#2E374A"

C_WHITE = "#F3F4F6"
C_BLUE = "#60A5FA"     # Primary concept / Key / Input
C_AMBER = "#FBBF24"    # Attention / Query / Contrast accent
C_MINT = "#34D399"     # Output / Value / Positive result
C_PURPLE = "#A78BFA"   # Function / Neural layer / Model
C_RED = "#F87171"      # Limitation / Rejection / Error
C_MUTED = "#6B7280"    # Secondary labels / Inactive
C_DIM_DOT = "#374151"  # Subtle background points

FONT = "Pretendard"

# ---------------------------------------------------------------------------
# Safe Zone Specifications (Manim scene units)
#   16:9 -> pixel 1920x1080, default frame_width=14.222, frame_height=8.0
#   9:16 -> pixel 1080x1920, configure frame_width=8.0, frame_height=14.222
#           Accounts for YouTube Shorts/Reels right action rail & bottom caption!
# ---------------------------------------------------------------------------
SAFE_ZONES = {
    "16:9": {
        "frame_w": 14.222,
        "frame_h": 8.0,
        "header_y": 3.38,
        "stage_center": np.array([0.0, 0.18, 0.0]),
        "stage_max_w": 11.4,
        "stage_max_h": 5.0,
        "subtitle_top_y": -2.65,  # Keep visual elements above y = -2.45
    },
    "9:16": {
        "frame_w": 8.0,
        "frame_h": 14.222,
        "header_y": 5.55,          # Below top status bar / Shorts header
        "stage_center": np.array([-0.25, 0.85, 0.0]),  # Slight left bias avoids right action icons
        "stage_max_w": 6.4,        # Leaves ~1.1 unit margin on right for Shorts like/comment icons
        "stage_max_h": 8.2,        # Plenty of vertical room for 2-3 stacked cards
        "subtitle_top_y": -3.55,   # Leaves bottom ~25% clear for Shorts title + ASS subtitles
    },
}


def configure_aspect(mode: str = "16:9"):
    """Apply Manim camera frame dimensions for '16:9' or '9:16'."""
    sz = SAFE_ZONES.get(mode, SAFE_ZONES["16:9"])
    config.frame_width = sz["frame_w"]
    config.frame_height = sz["frame_h"]
    if mode == "9:16":
        config.pixel_width = 1080
        config.pixel_height = 1920
    else:
        config.pixel_width = 1920
        config.pixel_height = 1080


def txt(s: str, size: float = 28, color=C_WHITE, weight=NORMAL) -> Text:
    return Text(s, font=FONT, font_size=size, color=color, weight=weight)


def header_bar(step_tag: str, title: str, accent=C_BLUE, mode: str = "16:9") -> VGroup:
    """Clean top header locked to the aspect mode's safe top position."""
    sz = SAFE_ZONES.get(mode, SAFE_ZONES["16:9"])
    pill_fs = 18 if mode == "16:9" else 20
    title_fs = 30 if mode == "16:9" else 28
    pill_txt = txt(step_tag, size=pill_fs, color=BG_BLACK, weight=BOLD)
    pill_bg = RoundedRectangle(
        width=pill_txt.width + 0.34,
        height=0.38 if mode == "16:9" else 0.44,
        corner_radius=0.19,
        fill_color=accent,
        fill_opacity=1.0,
        stroke_width=0,
    )
    pill = VGroup(pill_bg, pill_txt)
    t = txt(title, size=title_fs, color=C_WHITE, weight=BOLD)
    grp = VGroup(pill, t).arrange(RIGHT, buff=0.20)
    if grp.width > sz["stage_max_w"]:
        grp.scale_to_fit_width(sz["stage_max_w"])
    grp.move_to(UP * sz["header_y"])
    return grp


def badge(label: str, color=C_MUTED, font_size: float = 16) -> VGroup:
    t = txt(label, size=font_size, color=color, weight=MEDIUM)
    bg = RoundedRectangle(
        width=t.width + 0.34,
        height=t.height + 0.18,
        corner_radius=(t.height + 0.18) / 2,
        fill_color="#111622",
        fill_opacity=0.94,
        stroke_color=color if color != C_MUTED else "#2A3244",
        stroke_width=1.2,
    )
    return VGroup(bg, t)


def card(title: str, subtitle: str = "", tag: str = "", accent=C_BLUE,
         width: float = 3.3, height: float = 2.0) -> VGroup:
    """Clean rounded card with optional top tag, bold white title, and muted subtitle."""
    bg = RoundedRectangle(
        width=width, height=height, corner_radius=0.18,
        fill_color="#0E1420", fill_opacity=1.0,
        stroke_color=accent, stroke_width=2.0,
    )
    parts = []
    if tag:
        parts.append(txt(tag, size=15, color=accent, weight=BOLD))
    parts.append(txt(title, size=24, color=C_WHITE, weight=BOLD))
    if subtitle:
        parts.append(txt(subtitle, size=16, color="#94A3B8"))
    inner = VGroup(*parts).arrange(DOWN, buff=0.18)
    if inner.width > width - 0.36:
        inner.scale_to_fit_width(width - 0.36)
    inner.move_to(bg)
    return VGroup(bg, inner)


def token_chip(word: str, color=C_BLUE, width=None, height=0.62, font_size=26) -> VGroup:
    t = txt(word, size=font_size, color=C_WHITE, weight=MEDIUM)
    w = width if width is not None else max(t.width + 0.42, 0.78)
    box = RoundedRectangle(
        width=w, height=height, corner_radius=0.12,
        fill_color="#101521", fill_opacity=1.0,
        stroke_color=color, stroke_width=1.8,
    )
    return VGroup(box, t)


def vector_strip(values: list[float], color=C_BLUE, cell_w=0.34, cell_h=0.36, show_nums=False) -> VGroup:
    """Visual 1D vector strip (colored intensity cells)."""
    cells = VGroup()
    for v in values:
        intensity = min(1.0, max(0.12, abs(v)))
        fill = color if v >= 0 else C_PURPLE
        rect = Rectangle(
            width=cell_w, height=cell_h,
            fill_color=fill, fill_opacity=0.18 + 0.68 * intensity,
            stroke_color="#1F2937", stroke_width=0.9,
        )
        if show_nums:
            num = txt(f"{v:+.1f}", size=11, color=C_WHITE)
            cells.add(VGroup(rect, num))
        else:
            cells.add(rect)
    cells.arrange(RIGHT, buff=0.02)
    frame = SurroundingRectangle(cells, buff=0.02, color=color, stroke_width=1.2, corner_radius=0.05)
    return VGroup(cells, frame)


def rim_flash(border_mobj: VMobject, color=C_AMBER, width: float = 5.2, run_time: float = 0.80):
    """Crisp neon rim highlight around a card/box without washing out fill or hiding text."""
    outline = border_mobj.copy().set_fill(opacity=0).set_stroke(color, width=width, opacity=1.0)
    return ShowPassingFlash(outline, time_width=0.55, run_time=run_time)


def scale_group_opacity(mobj: VMobject, factor: float):
    """Scale opacity of nested VGroups (like vector_strip) while preserving relative per-cell shading."""
    for m in mobj.family_members_with_points():
        if m.get_fill_opacity() > 0:
            m.set_fill(opacity=m.get_fill_opacity() * factor)
        if m.get_stroke_opacity() > 0:
            m.set_stroke(opacity=m.get_stroke_opacity() * factor)
    return mobj


# ---------------------------------------------------------------------------
# User Screenshot / Image Stage Helpers
# ---------------------------------------------------------------------------
def image_stage(
    img_path: str | pathlib.Path,
    caption: str = "",
    mode: str = "16:9",
    max_w: float | None = None,
    max_h: float | None = None,
    accent=PANEL_BORDER,
    center=None,
) -> Group:
    """Frame a user-supplied screenshot/diagram cleanly inside the Safe Zone.

    Returns a Group: [frame_bg, img_mobj, caption_txt (optional)].
    Access the framed ImageMobject as `stage[1]` for `highlight_region(...)`.
    """
    sz = SAFE_ZONES.get(mode, SAFE_ZONES["16:9"])
    mw = max_w if max_w is not None else sz["stage_max_w"] * 0.88
    mh = max_h if max_h is not None else sz["stage_max_h"] * (0.82 if caption else 0.90)
    pos = np.array(center, dtype=float) if center is not None else sz["stage_center"].copy()

    img = ImageMobject(str(img_path))
    # Fit inside (mw, mh) while preserving original aspect ratio
    if img.width / max(img.height, 1e-6) >= mw / max(mh, 1e-6):
        img.scale_to_fit_width(mw)
    else:
        img.scale_to_fit_height(mh)

    img.move_to(pos + (UP * 0.16 if caption else ORIGIN))
    frame = RoundedRectangle(
        width=img.width + 0.16,
        height=img.height + 0.16,
        corner_radius=0.14,
        fill_color=PANEL_BG,
        fill_opacity=1.0,
        stroke_color=accent,
        stroke_width=2.0,
    ).move_to(img)

    items = [frame, img]
    if caption:
        cap = txt(caption, size=18 if mode == "16:9" else 19, color="#CBD5E1", weight=MEDIUM)
        if cap.width > mw:
            cap.scale_to_fit_width(mw)
        cap.next_to(frame, DOWN, buff=0.22)
        items.append(cap)
    return Group(*items)


def highlight_region(
    img_mobj: ImageMobject,
    rx: float,
    ry: float,
    rw: float,
    rh: float,
    label: str = "",
    color=C_AMBER,
    label_dir=UP,
) -> VGroup:
    """Create a crisp callout rectangle over a normalized sub-region of an ImageMobject.

    Args:
        img_mobj: The ImageMobject (e.g. `stage[1]` from `image_stage`).
        rx, ry: Normalized top-left corner in [0, 1] (rx=0 left -> 1 right; ry=0 top -> 1 bottom).
        rw, rh: Normalized width and height in (0, 1].
        label: Optional floating badge anchored outside the highlight box.
    """
    left = img_mobj.get_left()[0]
    top = img_mobj.get_top()[1]
    w = img_mobj.width * rw
    h = img_mobj.height * rh
    cx = left + img_mobj.width * (rx + rw / 2.0)
    cy = top - img_mobj.height * (ry + rh / 2.0)

    rect = RoundedRectangle(
        width=w, height=h, corner_radius=0.08,
        fill_color=color, fill_opacity=0.10,
        stroke_color=color, stroke_width=3.0,
    ).move_to([cx, cy, 0])

    if not label:
        return VGroup(rect)
    lbl = badge(label, color=color, font_size=16).next_to(rect, label_dir, buff=0.14)
    return VGroup(rect, lbl)


def spotlight_region(
    img_mobj: ImageMobject,
    rx: float,
    ry: float,
    rw: float,
    rh: float,
    label: str = "",
    color=C_AMBER,
    label_dir=UP,
    dim_opacity: float = 0.58,
) -> VGroup:
    """Dim the surrounding area of a screenshot/paper figure while spotlighting one sub-region."""
    left, right = img_mobj.get_left()[0], img_mobj.get_right()[0]
    top, bottom = img_mobj.get_top()[1], img_mobj.get_bottom()[1]
    iw, ih = img_mobj.width, img_mobj.height

    x1 = left + iw * rx
    x2 = left + iw * (rx + rw)
    y1 = top - ih * ry
    y2 = top - ih * (ry + rh)

    def _mask(xa, xb, ya, yb):
        w, h = max(0.0, xb - xa), max(0.0, ya - yb)
        if w < 1e-4 or h < 1e-4:
            return None
        return Rectangle(width=w, height=h, fill_color=BG_BLACK, fill_opacity=dim_opacity, stroke_width=0).move_to(
            [(xa + xb) / 2, (ya + yb) / 2, 0]
        )

    masks = [m for m in (
        _mask(left, right, top, y1),
        _mask(left, right, y2, bottom),
        _mask(left, x1, y1, y2),
        _mask(x2, right, y1, y2),
    ) if m is not None]

    hl = highlight_region(img_mobj, rx, ry, rw, rh, label=label, color=color, label_dir=label_dir)
    return VGroup(*masks, hl)


# ---------------------------------------------------------------------------
# Lightweight Technical / Paper Visual Primitives
# ---------------------------------------------------------------------------
def tensor_matrix(
    rows: int = 4,
    cols: int = 4,
    cell: float = 0.34,
    color=C_BLUE,
    title: str = "",
    shape_label: str = "",
    highlight_cells: set[tuple[int, int]] | None = None,
) -> VGroup:
    """Clean 2D tensor/matrix grid with optional title & shape tag (e.g. '[L, d]')."""
    hl_set = highlight_cells or set()
    grid = VGroup()
    for r in range(rows):
        for c in range(cols):
            is_hl = (r, c) in hl_set
            rect = Rectangle(
                width=cell, height=cell,
                fill_color=C_AMBER if is_hl else color,
                fill_opacity=0.62 if is_hl else 0.22 + 0.10 * ((r + c) % 3),
                stroke_color="#1F2937", stroke_width=0.9,
            )
            rect.move_to([c * (cell + 0.03), -r * (cell + 0.03), 0])
            grid.add(rect)
    grid.move_to(ORIGIN)
    frame = SurroundingRectangle(grid, buff=0.05, color=color, stroke_width=1.5, corner_radius=0.06)
    items = [VGroup(grid, frame)]
    if title:
        items.insert(0, txt(title, size=18, color=color, weight=BOLD).next_to(frame, UP, buff=0.14))
    if shape_label:
        items.append(txt(shape_label, size=15, color=C_MUTED, weight=MEDIUM).next_to(frame, DOWN, buff=0.12))
    return VGroup(*items)


def bar_compare(
    rows_data: list[tuple[str, float, str, str]],
    max_val: float = 100.0,
    bar_w: float = 3.2,
    bar_h: float = 0.34,
    row_gap: float = 0.24,
) -> VGroup:
    """Clean dark horizontal comparison bars: list of (label, value, value_text, color)."""
    rows = VGroup()
    for lbl_s, val, val_s, col in rows_data:
        lbl = txt(lbl_s, size=17, color=C_WHITE, weight=BOLD)
        bg = RoundedRectangle(width=bar_w, height=bar_h, corner_radius=0.08,
                              fill_color="#111827", fill_opacity=1.0, stroke_color="#263144", stroke_width=1.0)
        fw = max(0.18, bar_w * min(1.0, max(0.0, val / max(max_val, 1e-6))))
        fg = RoundedRectangle(width=fw, height=bar_h, corner_radius=0.08,
                              fill_color=col, fill_opacity=0.90, stroke_width=0).align_to(bg, LEFT)
        vt = txt(val_s, size=17, color=col, weight=BOLD)
        row = VGroup(lbl, VGroup(bg, fg), vt).arrange(RIGHT, buff=0.22)
        rows.add(row)
    rows.arrange(DOWN, aligned_edge=RIGHT, buff=row_gap)
    return rows


# ---------------------------------------------------------------------------
# 2D Coordinate Space Canvas
# ---------------------------------------------------------------------------
class CoordCanvas:
    """Minimalist 2D coordinate canvas with subtle grid and optional semantic regions."""

    def __init__(self, width=7.2, height=4.6, center=ORIGIN, show_regions=False, seed=42):
        self.width = width
        self.height = height
        self.center = np.array(center, dtype=float)

        self.panel = RoundedRectangle(
            width=width, height=height, corner_radius=0.18,
            fill_color=PANEL_BG, fill_opacity=1.0,
            stroke_color=PANEL_BORDER, stroke_width=1.5,
        ).move_to(self.center)

        grid = VGroup()
        for frac in np.linspace(-0.4, 0.4, 5):
            x = self.center[0] + frac * width
            grid.add(Line([x, self.center[1] - height / 2 + 0.05, 0],
                          [x, self.center[1] + height / 2 - 0.05, 0],
                          color=GRID_LINE, stroke_width=0.9))
        for frac in np.linspace(-0.36, 0.36, 5):
            y = self.center[1] + frac * height
            grid.add(Line([self.center[0] - width / 2 + 0.05, y, 0],
                          [self.center[0] + width / 2 - 0.05, y, 0],
                          color=GRID_LINE, stroke_width=0.9))
        ax_x = Line([self.center[0] - width / 2 + 0.08, self.center[1], 0],
                    [self.center[0] + width / 2 - 0.08, self.center[1], 0],
                    color=AXIS_LINE, stroke_width=1.2)
        ax_y = Line([self.center[0], self.center[1] - height / 2 + 0.08, 0],
                    [self.center[0], self.center[1] + height / 2 - 0.08, 0],
                    color=AXIS_LINE, stroke_width=1.2)
        self.grid = VGroup(grid, ax_x, ax_y)

        self.regions = VGroup()
        if show_regions:
            hw, hh = width / 2 - 0.04, height / 2 - 0.04
            cx, cy = self.center[0], self.center[1]
            p1 = Polygon([cx - hw * 0.15, cy + hh, 0], [cx + hw, cy + hh, 0],
                         [cx + hw, cy - hh * 0.25, 0], [cx - hw * 0.15, cy - hh * 0.05, 0],
                         fill_color=C_BLUE, fill_opacity=0.075, stroke_width=0)
            p2 = Polygon([cx - hw, cy + hh * 0.25, 0], [cx - hw * 0.15, cy - hh * 0.05, 0],
                         [cx + hw * 0.15, cy - hh, 0], [cx - hw, cy - hh, 0],
                         fill_color=C_AMBER, fill_opacity=0.075, stroke_width=0)
            sep = DashedLine([cx - hw * 0.15, cy + hh, 0], [cx + hw * 0.15, cy - hh, 0],
                             dash_length=0.10, color="#334155", stroke_width=1.1, stroke_opacity=0.6)
            self.regions = VGroup(p1, p2, sep)

        rng = np.random.default_rng(seed)
        cloud = VGroup()
        for _ in range(52):
            nx, ny = rng.uniform(-0.88, 0.88), rng.uniform(-0.86, 0.86)
            if abs(nx) < 0.12 and abs(ny) < 0.12:
                continue
            cloud.add(Dot(self.pt(nx, ny), radius=0.030, color=C_DIM_DOT, fill_opacity=0.55))
        self.cloud = cloud
        self.group = VGroup(self.panel, self.regions, self.grid, self.cloud)

    def pt(self, nx: float, ny: float) -> np.ndarray:
        return self.center + np.array([nx * (self.width * 0.44), ny * (self.height * 0.43), 0.0])

    def token_dot(self, nx: float, ny: float, label: str, color=C_BLUE, label_dir=UP, radius=0.085, font_size=19) -> VGroup:
        p = self.pt(nx, ny)
        glow = Dot(p, radius=radius * 1.9, color=color, fill_opacity=0.18)
        dot = Dot(p, radius=radius, color=color, fill_opacity=1.0)
        lbl = txt(label, size=font_size, color=color, weight=MEDIUM).next_to(dot, label_dir, buff=0.12)
        return VGroup(glow, dot, lbl)


# ---------------------------------------------------------------------------
# Sentence-Locked Base Scene (works with build_timeline.py output)
# ---------------------------------------------------------------------------
class EduScene(Scene):
    """Base Scene synchronized 1:1 to a chapter timeline JSON file.

    Subclasses set:
        timeline_file: str | pathlib.Path  (path to timeline.json)
        aspect_mode: str = "16:9"          ("16:9" or "9:16")
    """

    timeline_file: str | pathlib.Path = "timeline.json"
    aspect_mode: str = "16:9"

    def setup(self):
        self.camera.background_color = BG_BLACK
        tl_path = pathlib.Path(self.timeline_file)
        if not tl_path.is_absolute():
            tl_path = pathlib.Path.cwd() / tl_path
        self.tl = json.loads(tl_path.read_text(encoding="utf-8"))
        self.aspect_mode = self.tl.get("aspect", self.aspect_mode)
        self.cue_map = {c["id"]: c for c in self.tl["cues"]}
        self.safe = SAFE_ZONES.get(self.aspect_mode, SAFE_ZONES["16:9"])

    def cue(self, cid: str) -> dict:
        return self.cue_map[cid]

    def sync_to(self, target_t: float):
        rem = target_t - self.renderer.time
        if rem > 0.03:
            self.wait(rem)

    def at(self, cid: str, offset: float = 0.0):
        self.sync_to(self.cue(cid)["local_start"] + offset)

    def until_end(self, cid: str, margin: float = 0.0):
        self.sync_to(self.cue(cid)["local_end"] - margin)

    def finish(self):
        self.sync_to(self.tl["duration"])
