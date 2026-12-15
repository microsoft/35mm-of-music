# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Credits configuration defaults and typed settings."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


def load_default_credits_text() -> str:
    """Loads the default credits text lazily from the legacy text file."""

    credits_path = Path(__file__).resolve().parents[3] / "utils" / "credits.txt"
    return credits_path.read_text(encoding="utf-8")


@dataclass(frozen=True, slots=True)
class CreditsSettings:
    """Groups credits text, credits layout, and outro animation settings."""

    text: str
    scroll_seconds: float
    final_hold_seconds: float
    line_spacing: float
    paragraph_gap_multiplier: float
    top_y: float
    body_top_y: float
    font_title: int
    font_section: int
    font_body: int
    indent_x: float
    outro_color_seconds: float
    outro_fade_body_seconds: float
    outro_collapse_seconds: float
    outro_crossfade_seconds: float
    outro_crossfade_overlap_seconds: float
    outro_refold_seconds: float
    outro_camera_seconds: float
    outro_hold_seconds: float
    outro_fade_seconds: float
    outro_collapse_y: float
    outro_collapse_x_left: float
    outro_collapse_x_right: float
    outro_font_shrink: float
    outro_casing_alpha: float
    outro_enable_side_view: bool
    outro_enable_shatter: bool
    outro_shatter_seconds: float
    outro_shatter_pieces: int
    outro_shatter_spread: float


LEGACY_CONSTANTS = {
    "OUTRO_COLOR_S": 0.0,
    "OUTRO_FADE_BODY_S": 0.0,
    "OUTRO_COLLAPSE_S": 1.00,
    "OUTRO_CROSSFADE_S": 0.5,
    "OUTRO_CROSSFADE_OVERLAP_S": 0.25,
    "OUTRO_REFOLD_S": 1.024,
    "OUTRO_CAMERA_S": 2.0,
    "OUTRO_HOLD_S": 0.0,
    "OUTRO_FADE_S": 0.5,
    "OUTRO_COLLAPSE_Y": 0.47,
    "OUTRO_COLLAPSE_X_LEFT": 0.24,
    "OUTRO_COLLAPSE_X_RIGHT": 0.88,
    "OUTRO_FONT_SHRINK": 0.55,
    "OUTRO_CASING_ALPHA": 0.11,
    "OUTRO_ENABLE_SIDE_VIEW": False,
    "OUTRO_ENABLE_SHATTER": True,
    "OUTRO_SHATTER_S": 1.6,
    "OUTRO_SHATTER_PIECES": 16,
    "OUTRO_SHATTER_SPREAD": 10.0,
    # Legacy phase slots now cover fade-in/blue pause and color transition, not holds.
    "CREDITS_SCROLL_S": 1.75,
    "CREDITS_FINAL_HOLD_S": 0.25,
    "CREDITS_LINE_SPACING": 0.023,
    "CREDITS_PARA_GAP_MULT": 0.75,
    "CREDITS_TOP_Y": 0.92,
    "CREDITS_BODY_TOP_Y": 0.87,
    "CREDITS_FONT_TITLE": 28,
    "CREDITS_FONT_SECTION": 19,
    "CREDITS_FONT_BODY": 15,
    "CREDITS_INDENT_X": 0.30,
}


__all__ = [
    "LEGACY_CONSTANTS",
    "CreditsSettings",
    "load_default_credits_text",
]
