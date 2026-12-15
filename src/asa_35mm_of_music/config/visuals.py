# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Visual configuration defaults and typed settings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast


@dataclass(frozen=True, slots=True)
class VisualSettings:
    """Groups plotting, styling, keyboard, and tuning-curve settings."""

    segment_count: int
    background: str
    colormap_name: str
    apex_color: str
    base_color: str
    glow_widths: tuple[float, ...]
    glow_alpha: tuple[float, ...]
    dot_size: int
    casing_color: str
    casing_line_width_base: int
    casing_line_width_apex: int
    casing_alpha: float
    font_base: int
    font_title: int
    font_subtitle: int
    font_badge: int
    font_legend: int
    font_stamp: int
    text_y_title: float
    text_row_step: float
    legend_y_apex: float
    legend_y_base: float
    axes_rect: tuple[float, float, float, float]
    title_text: str
    title_color: str
    title_glow_color: str
    byline_text: str
    text_primary_color: str
    text_secondary_color: str
    ruler_tick_step_mm: int
    ruler_fade_start: float
    millimeter_ruler_fade_start: float
    millimeter_ruler_fade_end: float
    x_ruler_label_y_figure: float
    millimeter_label_y_figure: float
    ruler_tick_height_figure: float
    greenwood_label_y_figure: float
    frequency_bands_hz: list[int]
    frequency_ticks_hz: list[int]
    frequency_min_gap_mm: float
    frequency_label_use_k: bool
    hair_cell_count: int
    hair_cell_height_figure: float
    hair_cell_bristles: int
    hair_cell_spread: float
    hair_cell_color: str
    hair_cell_line_width: float
    hair_cell_staircase_fraction: float
    hair_micro_amplitude_x: float
    hair_micro_amplitude_height: float
    hair_micro_omega: float
    hair_micro_k: float
    piano_y_figure: float
    piano_key_height_figure: float
    piano_black_key_height_fraction: float
    piano_white_color: str
    piano_black_color: str
    piano_edge_color: str
    piano_glow_alpha: float
    piano_soundfont_credit: str
    tuning_curve_sigma_soft_apical_hf: float
    tuning_curve_sigma_soft_apical_lf: float
    tuning_curve_sigma_soft_basal_hf: float
    tuning_curve_sigma_soft_basal_lf: float
    tuning_curve_sigma_loud_apical_hf: float
    tuning_curve_sigma_loud_apical_lf: float
    tuning_curve_sigma_loud_basal_hf: float
    tuning_curve_sigma_loud_basal_lf: float
    tuning_curve_peak_soft_hf_figure: float
    tuning_curve_peak_soft_lf_figure: float
    tuning_curve_peak_loud_hf_figure: float
    tuning_curve_peak_loud_lf_figure: float
    tuning_curve_fill_alpha: float
    tuning_curve_line_alpha: float
    tuning_curve_glow_multiplier: float
    tuning_curve_tail_threshold: float
    tuning_curve_shape_exaggeration: float
    hair_cell_height_multiplier: float
    hair_cell_sway_multiplier: float
    afterglow_alpha: float
    tuning_curve_use_ode: bool
    tuning_curve_ode_q_passive: float
    tuning_curve_ode_active_gain: float
    tuning_curve_ode_active_sigma: float


LEGACY_CONSTANTS = {
    "N_SEGMENTS": 28,
    "BG": "#09090f",
    "CMAP": "plasma",
    "COL_APEX": "#f5f4ae",
    "COL_BASE": "#4444ff",
    "GLOW_LW": (50, 20, 8, 2.5),
    "GLOW_ALPHA": (0.03, 0.10, 0.30, 1.00),
    "DOT_SIZE": 110,
    "CASING_COL": "#d4b896",
    "CASING_LW_BASE": 110,
    "CASING_LW_APEX": 25,
    "CASING_ALPHA": 0.14,
    "FONT_BASE": 26,
    "FONT_TITLE": 26,
    "FONT_SUBTITLE": 18,
    "FONT_BADGE": 18,
    "FONT_LEGEND": 18,
    "FONT_STAMP": 18,
    "TEXT_Y_TITLE": 0.945,
    "TEXT_ROW_STEP": 0.040,
    "LEGEND_Y_APEX": 0.60,
    "LEGEND_Y_BASE": 0.56,
    "AX_RECT": [0.0, 0.03, 1.0, 0.85],
    "TITLE_TEXT": "35 Millimeters of Music",
    "TITLE_COLOR": "#5599ff",
    "TITLE_GLOW_COLOR": "#2255aa",
    "BYLINE_TEXT": (
        "Dancing acoustic curves · presented by Dimitra Emmanouilidou · "
        "ASA Gallery of Acoustics · April 2026"
    ),
    "COL_TEXT_PRIMARY": "#708bf6",
    "COL_TEXT_SECONDARY": "#a8a8ca",
    "X_RULER_TICK_STEP": 5,
    "X_RULER_FADE_START": 0.5,
    "MM_RULER_FADE_START": 0.10,
    "MM_RULER_FADE_END": 0.60,
    "X_RULER_LABEL_Y_FIG": 0.40,
    "MM_LABEL_Y_FIG": 0.36,
    "RULER_TICK_H_FIG": 0.013,
    "GREENWOOD_LABEL_Y_FIG": 0.32,
    "FREQ_BANDS": [20000, 10000, 5000, 2000, 1000, 500, 250, 20],
    "FREQ_TICKS_HZ": [20000, 10000, 5000, 2000, 1000, 500, 250, 20],
    "FREQ_MIN_GAP_MM": 2.5,
    "FREQ_LABEL_USE_K": True,
    "HAIR_CELL_N": 55,
    "HAIR_CELL_H_FIG": 0.018,
    "HAIR_CELL_BRISTLES": 3,
    "HAIR_CELL_SPREAD": 0.0012,
    "HAIR_CELL_COL": "#00eedd",
    "HAIR_CELL_LW": 0.8,
    "HAIR_CELL_STAIRCASE": 0.18,
    "HAIR_MICRO_AMP_X": 0.00165,
    "HAIR_MICRO_AMP_H": 0.132,
    "HAIR_MICRO_OMEGA": 0.0275,
    "HAIR_MICRO_K": 2.5,
    "PIANO_Y_FIG": 0.115,
    "PIANO_KEY_H_FIG": 0.085,
    "PIANO_BLACK_H_FRAC": 0.62,
    "PIANO_WHITE_COL": "#ccd0d8",
    "PIANO_BLACK_COL": "#181820",
    "PIANO_EDGE_COL": "#505060",
    "PIANO_GLOW_ALPHA": 0.90,
    "PIANO_SF2_CREDIT": "Salamander C5 Light sf2\nYamaha C5 grand piano  ·  88 keys",
    "TC_SIGMA_SOFT_APICAL_HF": 0.55,
    "TC_SIGMA_SOFT_APICAL_LF": 1.04,
    "TC_SIGMA_SOFT_BASAL_HF": 2.0,
    "TC_SIGMA_SOFT_BASAL_LF": 3.0,
    "TC_SIGMA_LOUD_APICAL_HF": 1.6,
    "TC_SIGMA_LOUD_APICAL_LF": 2.8,
    "TC_SIGMA_LOUD_BASAL_HF": 2.2,
    "TC_SIGMA_LOUD_BASAL_LF": 3.3,
    "TC_PEAK_SOFT_HF_FIG": 0.12,
    "TC_PEAK_SOFT_LF_FIG": 0.07,
    "TC_PEAK_LOUD_HF_FIG": 0.044,
    "TC_PEAK_LOUD_LF_FIG": 0.036,
    "TC_FILL_ALPHA": 0.75,
    "TC_LINE_ALPHA": 0.90,
    "TC_GLOW_MULT": 3.0,
    "TC_TAIL_THRESH": 0.01,
    "TC_SHAPE_EXAG": 1.2,
    "HC_HEIGHT_MULT": 2.8,
    "HC_SWAY_MULT": 3.5,
    "TC_AFTERGLOW_ALPHA": 0.35,
    "TC_USE_ODE": False,
    "TC_ODE_Q_PASSIVE": 10.0,
    "TC_ODE_ACTIVE_GAIN": 0.85,
    "TC_ODE_ACTIVE_SIGMA": 1.0,
}


def derive_legacy_compatibility_values(quick_demo: bool) -> dict[str, int]:
    """Returns the legacy quick/full derived visual settings for the selected mode."""

    return {"N_SEGMENTS": 8 if quick_demo else cast(int, LEGACY_CONSTANTS["N_SEGMENTS"])}


__all__ = ["LEGACY_CONSTANTS", "VisualSettings"]
