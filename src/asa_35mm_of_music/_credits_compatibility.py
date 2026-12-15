# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

# ruff: noqa
# mypy: ignore-errors

"""Compatibility facade for the extracted credits and outro renderer."""

from pathlib import Path

import matplotlib
import numpy as np

from asa_35mm_of_music.config import SettingsLoader
from asa_35mm_of_music.geometry import unfold_helix as _unfold_geometry
from asa_35mm_of_music.math_utils import lerp as _lerp_value
from asa_35mm_of_music.math_utils import smoothstep as _smoothstep_value
from asa_35mm_of_music.models import HelixGeometry
from asa_35mm_of_music.visuals.credits import CreditsArtist

import utils.poc_helix_unfolding_cfg as cfg

_SETTINGS = SettingsLoader.load(cfg)
_QUICK = _SETTINGS.rendering.quick_demo
_SLOWDOWN = 1.0 if _QUICK else _SETTINGS.phases.slowdown
_QR = _SETTINGS.rendering.quick_ratio


def _qf(s):
    """Retains the legacy seconds-to-frame compatibility helper."""
    return max(1, int(round(s * _QR * _SETTINGS.rendering.fps * _SLOWDOWN)))


F_COLOR = (
    _qf(_SETTINGS.credits.outro_color_seconds) if _SETTINGS.credits.outro_color_seconds > 0.0 else 0
)
F_FADE_BODY = (
    _qf(_SETTINGS.credits.outro_fade_body_seconds)
    if _SETTINGS.credits.outro_fade_body_seconds > 0.0
    else 0
)
F_COLLAPSE = _qf(_SETTINGS.credits.outro_collapse_seconds)
F_CROSSFADE = _qf(_SETTINGS.credits.outro_crossfade_seconds)
F_OVERLAP = min(
    _qf(_SETTINGS.credits.outro_crossfade_overlap_seconds),
    F_CROSSFADE,
)
F_REFOLD = _qf(_SETTINGS.credits.outro_refold_seconds)
F_CAMERA = (
    _qf(_SETTINGS.credits.outro_camera_seconds) if _SETTINGS.credits.outro_enable_side_view else 0
)
F_HOLD = _qf(_SETTINGS.credits.outro_hold_seconds)
_SHATTER = _SETTINGS.credits.outro_enable_shatter
F_SHATTER = _qf(_SETTINGS.credits.outro_shatter_seconds) if _SHATTER else 0
F_FADE = _qf(_SETTINGS.credits.outro_fade_seconds) if not _SHATTER else 0

_B1 = F_COLOR
_B2 = _B1 + F_FADE_BODY
_B3 = _B2 + F_COLLAPSE - F_OVERLAP
_B4 = _B3 + F_CROSSFADE
_B5 = _B4 + F_REFOLD
_B6 = _B5 + F_CAMERA
_B7 = _B6 + F_HOLD
_B8 = _B7 + F_SHATTER
_B9 = _B8 + F_FADE

TOTAL_OUTRO_FRAMES = _B9

_CMAP = matplotlib.colormaps[_SETTINGS.visuals.colormap_name]
_COMPATIBILITY_ARTIST = CreditsArtist(
    _SETTINGS,
    _CMAP,
    None,  # type: ignore[arg-type]
)
_CREDITS_PARAGRAPHS = [
    list(paragraph) for paragraph in _COMPATIBILITY_ARTIST._parse_paragraphs(_SETTINGS.credits.text)
]
_BODY_PARAS = _CREDITS_PARAGRAPHS[1:]
_PARA_GAP = _SETTINGS.credits.line_spacing * _SETTINGS.credits.paragraph_gap_multiplier
_SETTLED_TOP = _SETTINGS.credits.body_top_y
_LINES = [
    {
        "text": line.text,
        "x": line.x,
        "y": line.y,
        "is_section": line.is_section,
        "para_idx": line.paragraph_index,
        "line_idx": line.line_index,
    }
    for line in _COMPATIBILITY_ARTIST._lines
]
_SECTION_INDICES = list(_COMPATIBILITY_ARTIST._section_indices)
N_SECTIONS = len(_SECTION_INDICES)
_SECTION_COLORS = list(_COMPATIBILITY_ARTIST._section_colors)
_COLLAPSE_Y = _SETTINGS.credits.outro_collapse_y
_COLLAPSE_X = list(_COMPATIBILITY_ARTIST._collapse_x)
_GLOW_LW = _SETTINGS.visuals.glow_widths
_GLOW_ALPHA = _SETTINGS.visuals.glow_alpha
_N_SEGMENTS = _SETTINGS.visuals.segment_count
_CASING_COL = _SETTINGS.visuals.casing_color
_CASING_LW_BASE = _SETTINGS.visuals.casing_line_width_base
_CASING_LW_APEX = _SETTINGS.visuals.casing_line_width_apex
_CASING_ALPHA = _SETTINGS.credits.outro_casing_alpha
_SHATTER_PIECES = _SETTINGS.credits.outro_shatter_pieces
_SHATTER_SPREAD = _SETTINGS.credits.outro_shatter_spread
_TITLE_TEXT = _SETTINGS.visuals.title_text
_TITLE_COLOR = _SETTINGS.visuals.title_color
_TITLE_GLOW_COL = _SETTINGS.visuals.title_glow_color
_FONT_TITLE = _SETTINGS.visuals.font_title
_TEXT_Y_TITLE = _SETTINGS.visuals.text_y_title
_TEXT_Y_BYLINE = _TEXT_Y_TITLE - _SETTINGS.visuals.text_row_step
_BYLINE_TEXT = _SETTINGS.visuals.byline_text
_FONT_STAMP = _SETTINGS.visuals.font_stamp
_COL_TEXT_SEC = _SETTINGS.visuals.text_secondary_color
_BG = _SETTINGS.visuals.background
_FIGSIZE = _SETTINGS.rendering.figsize
_DPI = _SETTINGS.rendering.dpi
_HELIX_R_MAX = _SETTINGS.geometry.radius_scale + _SETTINGS.geometry.radius_minimum
_HELIX_PAD = _HELIX_R_MAX * _SETTINGS.geometry.helix_limit_padding_fraction
_LIM_HELIX = dict(_COMPATIBILITY_ARTIST._helix_limits)
_LINE_PAD = _SETTINGS.geometry.cochlea_length_mm * _SETTINGS.geometry.line_limit_padding_fraction
_LIM_LINE = dict(_COMPATIBILITY_ARTIST._line_limits)
_cl = _SETTINGS.credits.text.splitlines()[-1]
_cur = _CREDITS_PARAGRAPHS[-1]
_cy = _SETTLED_TOP
for para in _BODY_PARAS:
    _cy -= len(para) * _SETTINGS.credits.line_spacing + _PARA_GAP
pi = len(_BODY_PARAS) - 1
para = _BODY_PARAS[pi]
li = len(para) - 1
line = para[li]
ly = _LINES[-1]["y"]
is_sec = line.strip().startswith("───")
is_sub = line.startswith(" ")
display = f"• {line.strip()}" if is_sub else line
rec = _LINES[-1]


def _smoothstep(t):
    """Retain the legacy smoothstep helper signature."""
    return _smoothstep_value(t)


def _lerp(a, b, t):
    """Retain the legacy interpolation helper signature."""
    return _lerp_value(a, b, t)


def _lerp_lims(la, lb, t):
    """Retain the legacy axis-limit interpolation helper."""
    return _COMPATIBILITY_ARTIST._lerp_limits(la, lb, t)


def _unfold_helix(x_h, y_h, z_h, progress):
    """Retain the legacy array-oriented unfold helper."""
    geometry = HelixGeometry(
        x=x_h,
        y=y_h,
        z=z_h,
        arc_length=np.linspace(0.0, 1.0, len(x_h)),
        cochlea_length_mm=_SETTINGS.geometry.cochlea_length_mm,
    )
    unfolded = _unfold_geometry(geometry, progress)
    return unfolded.x, unfolded.y, unfolded.z


def get_frame_count():
    """Return the enabled Phase 10 frame count."""
    if not _SETTINGS.phases.enable_phase_10_outro:
        return 0
    return TOTAL_OUTRO_FRAMES


def _draw_glowing_helix(ax, x, y, z, t_id, glow_alpha=1.0, casing_alpha=0.0):
    """Delegate the historical glow helper to the extracted artist."""
    _COMPATIBILITY_ARTIST._helix_artist.draw_glow(
        ax,
        x,
        y,
        z,
        t_id,
        glow_alpha_scale=glow_alpha,
        casing_alpha=casing_alpha,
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
    """Delegate the historical shatter helper to the extracted artist."""
    geometry = HelixGeometry(
        x=x,
        y=y,
        z=z,
        arc_length=t_id,
        cochlea_length_mm=_SETTINGS.geometry.cochlea_length_mm,
    )
    _COMPATIBILITY_ARTIST._draw_shattered_helix(
        ax,
        geometry,
        shatter_t,
        glow_alpha=glow_alpha,
        casing_alpha=casing_alpha,
    )


def _style_3d(ax, lims, elev, azim, zoom=1.0):
    """Delegate the historical axes-style helper to the extracted artist."""
    _COMPATIBILITY_ARTIST._helix_artist.style_axes(
        ax,
        lims,
        elev,
        azim,
        zoom=zoom,
    )


def _draw_title(fig, alpha=1.0):
    """Delegate the historical title helper to the extracted artist."""
    _COMPATIBILITY_ARTIST._draw_title(fig, alpha)


def render_frame(frame_idx, outro_frame, x_h, y_h, z_h, t_id, output_dir):
    """Adapt the historical Phase 10 call to the state-driven frame renderer."""
    from asa_35mm_of_music import _legacy_compatibility as legacy

    geometry = HelixGeometry(
        x=x_h,
        y=y_h,
        z=z_h,
        arc_length=t_id,
        cochlea_length_mm=_SETTINGS.geometry.cochlea_length_mm,
    )
    phase = legacy.__TIMELINE.phase("10")
    state = legacy._PhaseStateResolver(
        legacy.__TIMELINE_SETTINGS,
        legacy.__TIMELINE,
    ).resolve(phase.start_frame + outro_frame, geometry)
    legacy.__FRAME_RENDERER.render(
        frame_idx,
        geometry,
        state,
        Path(output_dir) / f"frame_{frame_idx:04d}.png",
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
