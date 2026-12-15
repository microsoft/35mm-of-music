# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

# mypy: ignore-errors

"""Compatibility facade for extracted credits and outro rendering."""

from asa_35mm_of_music import _credits_compatibility as __compat

F_CAMERA = __compat.F_CAMERA
F_COLLAPSE = __compat.F_COLLAPSE
F_COLOR = __compat.F_COLOR
F_CROSSFADE = __compat.F_CROSSFADE
F_FADE = __compat.F_FADE
F_FADE_BODY = __compat.F_FADE_BODY
F_HOLD = __compat.F_HOLD
F_OVERLAP = __compat.F_OVERLAP
F_REFOLD = __compat.F_REFOLD
F_SHATTER = __compat.F_SHATTER
N_SECTIONS = __compat.N_SECTIONS
TOTAL_OUTRO_FRAMES = __compat.TOTAL_OUTRO_FRAMES
_B1 = __compat._B1
_B2 = __compat._B2
_B3 = __compat._B3
_B4 = __compat._B4
_B5 = __compat._B5
_B6 = __compat._B6
_B7 = __compat._B7
_B8 = __compat._B8
_B9 = __compat._B9
_BG = __compat._BG
_BODY_PARAS = __compat._BODY_PARAS
_BYLINE_TEXT = __compat._BYLINE_TEXT
_CASING_ALPHA = __compat._CASING_ALPHA
_CASING_COL = __compat._CASING_COL
_CASING_LW_APEX = __compat._CASING_LW_APEX
_CASING_LW_BASE = __compat._CASING_LW_BASE
_CMAP = __compat._CMAP
_COLLAPSE_X = __compat._COLLAPSE_X
_COLLAPSE_Y = __compat._COLLAPSE_Y
_COL_TEXT_SEC = __compat._COL_TEXT_SEC
_COMPATIBILITY_ARTIST = __compat._COMPATIBILITY_ARTIST
_CREDITS_PARAGRAPHS = __compat._CREDITS_PARAGRAPHS
_DPI = __compat._DPI
_FIGSIZE = __compat._FIGSIZE
_FONT_STAMP = __compat._FONT_STAMP
_FONT_TITLE = __compat._FONT_TITLE
_GLOW_ALPHA = __compat._GLOW_ALPHA
_GLOW_LW = __compat._GLOW_LW
_HELIX_PAD = __compat._HELIX_PAD
_HELIX_R_MAX = __compat._HELIX_R_MAX
_LIM_HELIX = __compat._LIM_HELIX
_LIM_LINE = __compat._LIM_LINE
_LINES = __compat._LINES
_LINE_PAD = __compat._LINE_PAD
_N_SEGMENTS = __compat._N_SEGMENTS
_PARA_GAP = __compat._PARA_GAP
_QR = __compat._QR
_QUICK = __compat._QUICK
_SECTION_COLORS = __compat._SECTION_COLORS
_SECTION_INDICES = __compat._SECTION_INDICES
_SETTINGS = __compat._SETTINGS
_SETTLED_TOP = __compat._SETTLED_TOP
_SHATTER = __compat._SHATTER
_SHATTER_PIECES = __compat._SHATTER_PIECES
_SHATTER_SPREAD = __compat._SHATTER_SPREAD
_SLOWDOWN = __compat._SLOWDOWN
_TEXT_Y_BYLINE = __compat._TEXT_Y_BYLINE
_TEXT_Y_TITLE = __compat._TEXT_Y_TITLE
_TITLE_COLOR = __compat._TITLE_COLOR
_TITLE_GLOW_COL = __compat._TITLE_GLOW_COL
_TITLE_TEXT = __compat._TITLE_TEXT
_cl = __compat._cl
_cur = __compat._cur
_cy = __compat._cy
display = __compat.display
is_sec = __compat.is_sec
is_sub = __compat.is_sub
li = __compat.li
line = __compat.line
ly = __compat.ly
para = __compat.para
pi = __compat.pi
rec = __compat.rec


def _qf(s):
    """Converts seconds to legacy credits frame counts."""

    return __compat._qf(s)


def _smoothstep(t):
    """Retains the legacy smoothstep helper signature."""

    return __compat._smoothstep(t)


def _lerp(a, b, t):
    """Retains the legacy interpolation helper signature."""

    return __compat._lerp(a, b, t)


def _lerp_lims(la, lb, t):
    """Retains the legacy axis-limit interpolation helper."""

    return __compat._lerp_lims(la, lb, t)


def _unfold_helix(x_h, y_h, z_h, progress):
    """Retains the legacy array-oriented unfold helper."""

    return __compat._unfold_helix(x_h, y_h, z_h, progress)


def get_frame_count():
    """Returns the enabled Phase 10 frame count."""

    return __compat.get_frame_count()


def _draw_glowing_helix(ax, x, y, z, t_id, glow_alpha=1.0, casing_alpha=0.0):
    """Delegates the historical glow helper to the extracted artist."""

    return __compat._draw_glowing_helix(
        ax, x, y, z, t_id, glow_alpha=glow_alpha, casing_alpha=casing_alpha
    )


def _draw_shattered_helix(
    ax,
    x,
    y,
    z,
    t_id,
    shatter_t,
    glow_alpha=1.0,
    casing_alpha=1.0,
):
    """Delegates the historical shatter helper to the extracted artist."""

    return __compat._draw_shattered_helix(
        ax,
        x,
        y,
        z,
        t_id,
        shatter_t,
        glow_alpha=glow_alpha,
        casing_alpha=casing_alpha,
    )


def _style_3d(ax, lims, elev, azim, zoom=1.0):
    """Delegates the historical axes-style helper to the extracted artist."""

    return __compat._style_3d(ax, lims, elev, azim, zoom=zoom)


def _draw_title(fig, alpha=1.0):
    """Delegates the historical title helper to the extracted artist."""

    return __compat._draw_title(fig, alpha)


def render_frame(frame_idx, outro_frame, x_h, y_h, z_h, t_id, output_dir):
    """Adapts the historical Phase 10 call to the state renderer."""

    return __compat.render_frame(
        frame_idx, outro_frame, x_h, y_h, z_h, t_id, output_dir
    )


# Explicit compatibility surface. Legacy callers and the facades read these module
# attributes, including historical underscore-prefixed names, so they are exported
# deliberately.
# fmt: off
__all__ = [
    "F_CAMERA", "F_COLLAPSE", "F_COLOR", "F_CROSSFADE", "F_FADE", "F_FADE_BODY", "F_HOLD",
    "F_OVERLAP", "F_REFOLD", "F_SHATTER", "N_SECTIONS", "TOTAL_OUTRO_FRAMES", "_B1", "_B2",
    "_B3", "_B4", "_B5", "_B6", "_B7", "_B8", "_B9", "_BG", "_BODY_PARAS", "_BYLINE_TEXT",
    "_CASING_ALPHA", "_CASING_COL", "_CASING_LW_APEX", "_CASING_LW_BASE", "_CMAP",
    "_COLLAPSE_X", "_COLLAPSE_Y", "_COL_TEXT_SEC", "_COMPATIBILITY_ARTIST",
    "_CREDITS_PARAGRAPHS", "_DPI", "_FIGSIZE", "_FONT_STAMP", "_FONT_TITLE", "_GLOW_ALPHA",
    "_GLOW_LW", "_HELIX_PAD", "_HELIX_R_MAX", "_LIM_HELIX", "_LIM_LINE", "_LINES", "_LINE_PAD",
    "_N_SEGMENTS", "_PARA_GAP", "_QR", "_QUICK", "_SECTION_COLORS", "_SECTION_INDICES",
    "_SETTINGS", "_SETTLED_TOP", "_SHATTER", "_SHATTER_PIECES", "_SHATTER_SPREAD", "_SLOWDOWN",
    "_TEXT_Y_BYLINE", "_TEXT_Y_TITLE", "_TITLE_COLOR", "_TITLE_GLOW_COL", "_TITLE_TEXT", "_cl",
    "_cur", "_cy", "_draw_glowing_helix", "_draw_shattered_helix", "_draw_title", "_lerp",
    "_lerp_lims", "_qf", "_smoothstep", "_style_3d", "_unfold_helix", "display",
    "get_frame_count", "is_sec", "is_sub", "li", "line", "ly", "para", "pi", "rec",
    "render_frame",
]
# fmt: on
