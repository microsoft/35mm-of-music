# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

# mypy: ignore-errors

"""Mutable compatibility facade for the extracted application settings."""

import copy as _copy
import pathlib as _pathlib
import sys as _sys

from asa_35mm_of_music import _config_compatibility as __compat
from asa_35mm_of_music.config.rendering import (
    LEGACY_CONSTANTS as _RENDERING_DEFAULTS,
    derive_legacy_compatibility_values as _derive_rendering_compatibility_values,
)
from asa_35mm_of_music.config.visuals import (
    derive_legacy_compatibility_values as _derive_visual_compatibility_values,
)

QUICK_DEMO = _copy.deepcopy(_RENDERING_DEFAULTS["QUICK_DEMO"])
__rendering_values = _derive_rendering_compatibility_values(QUICK_DEMO)
__visual_values = _derive_visual_compatibility_values(QUICK_DEMO)
QUICK_RATIO = _copy.deepcopy(__rendering_values["QUICK_RATIO"])
OUTPUT_DIR = _copy.deepcopy(__rendering_values["OUTPUT_DIR"])
VIDEO_NAME = _copy.deepcopy(__rendering_values["VIDEO_NAME"])
DPI = _copy.deepcopy(__rendering_values["DPI"])
N_SEGMENTS = _copy.deepcopy(__visual_values["N_SEGMENTS"])

AUDIO_ATTACK_S = _copy.deepcopy(__compat.AUDIO_ATTACK_S)
AUDIO_DECAY_S = _copy.deepcopy(__compat.AUDIO_DECAY_S)
AUDIO_HARMONICS = _copy.deepcopy(__compat.AUDIO_HARMONICS)
AUDIO_HARMONIC_DECAY = _copy.deepcopy(__compat.AUDIO_HARMONIC_DECAY)
AUDIO_MASTER_VOL = _copy.deepcopy(__compat.AUDIO_MASTER_VOL)
AUDIO_NORM_PEAK = _copy.deepcopy(__compat.AUDIO_NORM_PEAK)
AUDIO_RELEASE_DECAY_EXP = _copy.deepcopy(__compat.AUDIO_RELEASE_DECAY_EXP)
AUDIO_RELEASE_S = _copy.deepcopy(__compat.AUDIO_RELEASE_S)
AUDIO_SAMPLE_RATE = _copy.deepcopy(__compat.AUDIO_SAMPLE_RATE)
AUDIO_SUSTAIN_LEVEL = _copy.deepcopy(__compat.AUDIO_SUSTAIN_LEVEL)
AUDIO_USE_SF2 = _copy.deepcopy(__compat.AUDIO_USE_SF2)
AVAILABLE_MELODIES = _copy.deepcopy(__compat.AVAILABLE_MELODIES)
AXIS_GAP_BETWEEN_S = _copy.deepcopy(__compat.AXIS_GAP_BETWEEN_S)
AXIS_GREENWOOD_DELAY_S = _copy.deepcopy(__compat.AXIS_GREENWOOD_DELAY_S)
AXIS_GREENWOOD_WITH_HZ = _copy.deepcopy(__compat.AXIS_GREENWOOD_WITH_HZ)
AXIS_LABEL_REVEAL_S = _copy.deepcopy(__compat.AXIS_LABEL_REVEAL_S)
AXIS_REVEAL_ORDER = _copy.deepcopy(__compat.AXIS_REVEAL_ORDER)
AXIS_SPINE_LEAD_S = _copy.deepcopy(__compat.AXIS_SPINE_LEAD_S)
AXIS_TICK_REVEAL_S = _copy.deepcopy(__compat.AXIS_TICK_REVEAL_S)
AX_RECT = _copy.deepcopy(__compat.AX_RECT)
AZIM_SIDE = _copy.deepcopy(__compat.AZIM_SIDE)
AZIM_TOP = _copy.deepcopy(__compat.AZIM_TOP)
BG = _copy.deepcopy(__compat.BG)
BYLINE_TEXT = _copy.deepcopy(__compat.BYLINE_TEXT)
CASING_ALPHA = _copy.deepcopy(__compat.CASING_ALPHA)
CASING_COL = _copy.deepcopy(__compat.CASING_COL)
CASING_LW_APEX = _copy.deepcopy(__compat.CASING_LW_APEX)
CASING_LW_BASE = _copy.deepcopy(__compat.CASING_LW_BASE)
CMAP = _copy.deepcopy(__compat.CMAP)
COL_APEX = _copy.deepcopy(__compat.COL_APEX)
COL_BASE = _copy.deepcopy(__compat.COL_BASE)
COL_TEXT_PRIMARY = _copy.deepcopy(__compat.COL_TEXT_PRIMARY)
COL_TEXT_SECONDARY = _copy.deepcopy(__compat.COL_TEXT_SECONDARY)
CREDITS_BODY_TOP_Y = _copy.deepcopy(__compat.CREDITS_BODY_TOP_Y)
CREDITS_FINAL_HOLD_S = _copy.deepcopy(__compat.CREDITS_FINAL_HOLD_S)
CREDITS_FONT_BODY = _copy.deepcopy(__compat.CREDITS_FONT_BODY)
CREDITS_FONT_SECTION = _copy.deepcopy(__compat.CREDITS_FONT_SECTION)
CREDITS_FONT_TITLE = _copy.deepcopy(__compat.CREDITS_FONT_TITLE)
CREDITS_INDENT_X = _copy.deepcopy(__compat.CREDITS_INDENT_X)
CREDITS_LINE_SPACING = _copy.deepcopy(__compat.CREDITS_LINE_SPACING)
CREDITS_PARA_GAP_MULT = _copy.deepcopy(__compat.CREDITS_PARA_GAP_MULT)
CREDITS_SCROLL_S = _copy.deepcopy(__compat.CREDITS_SCROLL_S)
CREDITS_TEXT = _copy.deepcopy(__compat.CREDITS_TEXT)
CREDITS_TOP_Y = _copy.deepcopy(__compat.CREDITS_TOP_Y)
DEFAULT_MELODY = _copy.deepcopy(__compat.DEFAULT_MELODY)
DOT_SIZE = _copy.deepcopy(__compat.DOT_SIZE)
DPOAE_BOTH_FADEIN_S = _copy.deepcopy(__compat.DPOAE_BOTH_FADEIN_S)
DPOAE_BOTH_STEADY_S = _copy.deepcopy(__compat.DPOAE_BOTH_STEADY_S)
DPOAE_DP_COLOR = _copy.deepcopy(__compat.DPOAE_DP_COLOR)
DPOAE_DP_DELAY_S = _copy.deepcopy(__compat.DPOAE_DP_DELAY_S)
DPOAE_DP_GAIN = _copy.deepcopy(__compat.DPOAE_DP_GAIN)
DPOAE_NOTES = _copy.deepcopy(__compat.DPOAE_NOTES)
DPOAE_ONSET_DELAY_S = _copy.deepcopy(__compat.DPOAE_ONSET_DELAY_S)
DPOAE_SUBPHASE_GAP_S = _copy.deepcopy(__compat.DPOAE_SUBPHASE_GAP_S)
DPOAE_TO_DANCE_GAP_S = _copy.deepcopy(__compat.DPOAE_TO_DANCE_GAP_S)
ELEV_SIDE = _copy.deepcopy(__compat.ELEV_SIDE)
ELEV_TOP = _copy.deepcopy(__compat.ELEV_TOP)
ENABLE_AXIS_REVEAL = _copy.deepcopy(__compat.ENABLE_AXIS_REVEAL)
ENABLE_PHASE_10_OUTRO = _copy.deepcopy(__compat.ENABLE_PHASE_10_OUTRO)
ENABLE_PHASE_2_ROTATE = _copy.deepcopy(__compat.ENABLE_PHASE_2_ROTATE)
ENABLE_PHASE_3_UNFOLD = _copy.deepcopy(__compat.ENABLE_PHASE_3_UNFOLD)
ENABLE_PHASE_4_HOLD = _copy.deepcopy(__compat.ENABLE_PHASE_4_HOLD)
ENABLE_PHASE_5_HAIR = _copy.deepcopy(__compat.ENABLE_PHASE_5_HAIR)
ENABLE_PHASE_6_MICRO = _copy.deepcopy(__compat.ENABLE_PHASE_6_MICRO)
ENABLE_PHASE_7_PIANO = _copy.deepcopy(__compat.ENABLE_PHASE_7_PIANO)
ENABLE_PHASE_8_DPOAE = _copy.deepcopy(__compat.ENABLE_PHASE_8_DPOAE)
ENABLE_PHASE_9_CREDITS = _copy.deepcopy(__compat.ENABLE_PHASE_9_CREDITS)
EXCITATION_FREQS = _copy.deepcopy(__compat.EXCITATION_FREQS)
EXCITATION_NAMES = _copy.deepcopy(__compat.EXCITATION_NAMES)
FADE_TO_BLACK_S = _copy.deepcopy(__compat.FADE_TO_BLACK_S)
FIGSIZE = _copy.deepcopy(__compat.FIGSIZE)
FONT_BADGE = _copy.deepcopy(__compat.FONT_BADGE)
FONT_BASE = _copy.deepcopy(__compat.FONT_BASE)
FONT_LEGEND = _copy.deepcopy(__compat.FONT_LEGEND)
FONT_STAMP = _copy.deepcopy(__compat.FONT_STAMP)
FONT_SUBTITLE = _copy.deepcopy(__compat.FONT_SUBTITLE)
FONT_TITLE = _copy.deepcopy(__compat.FONT_TITLE)
FPS = _copy.deepcopy(__compat.FPS)
FREQ_BANDS = _copy.deepcopy(__compat.FREQ_BANDS)
FREQ_LABEL_USE_K = _copy.deepcopy(__compat.FREQ_LABEL_USE_K)
FREQ_MIN_GAP_MM = _copy.deepcopy(__compat.FREQ_MIN_GAP_MM)
FREQ_TICKS_HZ = _copy.deepcopy(__compat.FREQ_TICKS_HZ)
GLOW_ALPHA = _copy.deepcopy(__compat.GLOW_ALPHA)
GLOW_LW = _copy.deepcopy(__compat.GLOW_LW)
GREENWOOD_LABEL_Y_FIG = _copy.deepcopy(__compat.GREENWOOD_LABEL_Y_FIG)
HAIR_CELL_BRISTLES = _copy.deepcopy(__compat.HAIR_CELL_BRISTLES)
HAIR_CELL_COL = _copy.deepcopy(__compat.HAIR_CELL_COL)
HAIR_CELL_H_FIG = _copy.deepcopy(__compat.HAIR_CELL_H_FIG)
HAIR_CELL_LW = _copy.deepcopy(__compat.HAIR_CELL_LW)
HAIR_CELL_N = _copy.deepcopy(__compat.HAIR_CELL_N)
HAIR_CELL_SPREAD = _copy.deepcopy(__compat.HAIR_CELL_SPREAD)
HAIR_CELL_STAIRCASE = _copy.deepcopy(__compat.HAIR_CELL_STAIRCASE)
HAIR_MICRO_AMP_H = _copy.deepcopy(__compat.HAIR_MICRO_AMP_H)
HAIR_MICRO_AMP_X = _copy.deepcopy(__compat.HAIR_MICRO_AMP_X)
HAIR_MICRO_K = _copy.deepcopy(__compat.HAIR_MICRO_K)
HAIR_MICRO_OMEGA = _copy.deepcopy(__compat.HAIR_MICRO_OMEGA)
HC_HEIGHT_MULT = _copy.deepcopy(__compat.HC_HEIGHT_MULT)
HC_SWAY_MULT = _copy.deepcopy(__compat.HC_SWAY_MULT)
HELIX_H = _copy.deepcopy(__compat.HELIX_H)
HELIX_LEN = _copy.deepcopy(__compat.HELIX_LEN)
HELIX_LIM_PAD_FRAC = _copy.deepcopy(__compat.HELIX_LIM_PAD_FRAC)
HELIX_R0 = _copy.deepcopy(__compat.HELIX_R0)
HELIX_REXP = _copy.deepcopy(__compat.HELIX_REXP)
HELIX_RMIN = _copy.deepcopy(__compat.HELIX_RMIN)
HELIX_VIEW_DIST = _copy.deepcopy(__compat.HELIX_VIEW_DIST)
HELIX_ZOOM = _copy.deepcopy(__compat.HELIX_ZOOM)
INTRO_NOTES = _copy.deepcopy(__compat.INTRO_NOTES)
JIGGLE_AZIM_AMP = _copy.deepcopy(__compat.JIGGLE_AZIM_AMP)
JIGGLE_ELEV_AMP = _copy.deepcopy(__compat.JIGGLE_ELEV_AMP)
JIGGLE_SPEED = _copy.deepcopy(__compat.JIGGLE_SPEED)
LEGEND_Y_APEX = _copy.deepcopy(__compat.LEGEND_Y_APEX)
LEGEND_Y_BASE = _copy.deepcopy(__compat.LEGEND_Y_BASE)
LINE_LIM_PAD_FRAC = _copy.deepcopy(__compat.LINE_LIM_PAD_FRAC)
LINE_STRETCH_FACTOR = _copy.deepcopy(__compat.LINE_STRETCH_FACTOR)
LINE_STRETCH_LEFT_FIG = _copy.deepcopy(__compat.LINE_STRETCH_LEFT_FIG)
LINE_STRETCH_RIGHT_FIG = _copy.deepcopy(__compat.LINE_STRETCH_RIGHT_FIG)
LINE_VIEW_DIST = _copy.deepcopy(__compat.LINE_VIEW_DIST)
LINE_Y_HALF = _copy.deepcopy(__compat.LINE_Y_HALF)
LINE_ZOOM = _copy.deepcopy(__compat.LINE_ZOOM)
LINE_Z_HALF = _copy.deepcopy(__compat.LINE_Z_HALF)
MELODY_NAME = _copy.deepcopy(__compat.MELODY_NAME)
MELODY_REGISTRY = _copy.deepcopy(__compat.MELODY_REGISTRY)
MM_LABEL_Y_FIG = _copy.deepcopy(__compat.MM_LABEL_Y_FIG)
MM_RULER_FADE_END = _copy.deepcopy(__compat.MM_RULER_FADE_END)
MM_RULER_FADE_START = _copy.deepcopy(__compat.MM_RULER_FADE_START)
NUM_TURNS = _copy.deepcopy(__compat.NUM_TURNS)
N_HELIX = _copy.deepcopy(__compat.N_HELIX)
N_INTRO_NOTES = _copy.deepcopy(__compat.N_INTRO_NOTES)
OUTPUT_AV_DIR = _copy.deepcopy(__compat.OUTPUT_AV_DIR)
OUTRO_CAMERA_S = _copy.deepcopy(__compat.OUTRO_CAMERA_S)
OUTRO_CASING_ALPHA = _copy.deepcopy(__compat.OUTRO_CASING_ALPHA)
OUTRO_COLLAPSE_S = _copy.deepcopy(__compat.OUTRO_COLLAPSE_S)
OUTRO_COLLAPSE_X_LEFT = _copy.deepcopy(__compat.OUTRO_COLLAPSE_X_LEFT)
OUTRO_COLLAPSE_X_RIGHT = _copy.deepcopy(__compat.OUTRO_COLLAPSE_X_RIGHT)
OUTRO_COLLAPSE_Y = _copy.deepcopy(__compat.OUTRO_COLLAPSE_Y)
OUTRO_COLOR_S = _copy.deepcopy(__compat.OUTRO_COLOR_S)
OUTRO_CROSSFADE_OVERLAP_S = _copy.deepcopy(__compat.OUTRO_CROSSFADE_OVERLAP_S)
OUTRO_CROSSFADE_S = _copy.deepcopy(__compat.OUTRO_CROSSFADE_S)
OUTRO_ENABLE_SHATTER = _copy.deepcopy(__compat.OUTRO_ENABLE_SHATTER)
OUTRO_ENABLE_SIDE_VIEW = _copy.deepcopy(__compat.OUTRO_ENABLE_SIDE_VIEW)
OUTRO_FADE_BODY_S = _copy.deepcopy(__compat.OUTRO_FADE_BODY_S)
OUTRO_FADE_S = _copy.deepcopy(__compat.OUTRO_FADE_S)
OUTRO_FONT_SHRINK = _copy.deepcopy(__compat.OUTRO_FONT_SHRINK)
OUTRO_HOLD_S = _copy.deepcopy(__compat.OUTRO_HOLD_S)
OUTRO_REFOLD_S = _copy.deepcopy(__compat.OUTRO_REFOLD_S)
OUTRO_SHATTER_PIECES = _copy.deepcopy(__compat.OUTRO_SHATTER_PIECES)
OUTRO_SHATTER_S = _copy.deepcopy(__compat.OUTRO_SHATTER_S)
OUTRO_SHATTER_SPREAD = _copy.deepcopy(__compat.OUTRO_SHATTER_SPREAD)
PHASE_ANATOMY_PAUSE_S = _copy.deepcopy(__compat.PHASE_ANATOMY_PAUSE_S)
PHASE_DOTS_S = _copy.deepcopy(__compat.PHASE_DOTS_S)
PHASE_HAIR_S = _copy.deepcopy(__compat.PHASE_HAIR_S)
PHASE_HELIX_S = _copy.deepcopy(__compat.PHASE_HELIX_S)
PHASE_HOLD_S = _copy.deepcopy(__compat.PHASE_HOLD_S)
PHASE_MICRO_S = _copy.deepcopy(__compat.PHASE_MICRO_S)
PHASE_PIANO_FADEIN_S = _copy.deepcopy(__compat.PHASE_PIANO_FADEIN_S)
PHASE_ROTATE_S = _copy.deepcopy(__compat.PHASE_ROTATE_S)
PHASE_SIDE_S = _copy.deepcopy(__compat.PHASE_SIDE_S)
PHASE_STRETCH_S = _copy.deepcopy(__compat.PHASE_STRETCH_S)
PHASE_TITLE_S = _copy.deepcopy(__compat.PHASE_TITLE_S)
PHASE_TRAIL_S = _copy.deepcopy(__compat.PHASE_TRAIL_S)
PHASE_UNFOLD_S = _copy.deepcopy(__compat.PHASE_UNFOLD_S)
PIANO_BLACK_COL = _copy.deepcopy(__compat.PIANO_BLACK_COL)
PIANO_BLACK_H_FRAC = _copy.deepcopy(__compat.PIANO_BLACK_H_FRAC)
PIANO_EDGE_COL = _copy.deepcopy(__compat.PIANO_EDGE_COL)
PIANO_GLOW_ALPHA = _copy.deepcopy(__compat.PIANO_GLOW_ALPHA)
PIANO_KB_DELAY_NOTES = _copy.deepcopy(__compat.PIANO_KB_DELAY_NOTES)
PIANO_KB_FADEIN_S = _copy.deepcopy(__compat.PIANO_KB_FADEIN_S)
PIANO_KEY_H_FIG = _copy.deepcopy(__compat.PIANO_KEY_H_FIG)
PIANO_NOTE_PLAY_S = _copy.deepcopy(__compat.PIANO_NOTE_PLAY_S)
PIANO_SF2_CREDIT = _copy.deepcopy(__compat.PIANO_SF2_CREDIT)
PIANO_WHITE_COL = _copy.deepcopy(__compat.PIANO_WHITE_COL)
PIANO_Y_FIG = _copy.deepcopy(__compat.PIANO_Y_FIG)
RESUME_FROM_FRAME = _copy.deepcopy(__compat.RESUME_FROM_FRAME)
RULER_TICK_H_FIG = _copy.deepcopy(__compat.RULER_TICK_H_FIG)
SECTION_PAUSE_S = _copy.deepcopy(__compat.SECTION_PAUSE_S)
SF2_BANK = _copy.deepcopy(__compat.SF2_BANK)
SF2_PATH = _copy.deepcopy(__compat.SF2_PATH)
SF2_PRESET = _copy.deepcopy(__compat.SF2_PRESET)
SLOWDOWN = _copy.deepcopy(__compat.SLOWDOWN)
TC_AFTERGLOW_ALPHA = _copy.deepcopy(__compat.TC_AFTERGLOW_ALPHA)
TC_AFTERGLOW_S = _copy.deepcopy(__compat.TC_AFTERGLOW_S)
TC_FILL_ALPHA = _copy.deepcopy(__compat.TC_FILL_ALPHA)
TC_GLOW_MULT = _copy.deepcopy(__compat.TC_GLOW_MULT)
TC_LINE_ALPHA = _copy.deepcopy(__compat.TC_LINE_ALPHA)
TC_ODE_ACTIVE_GAIN = _copy.deepcopy(__compat.TC_ODE_ACTIVE_GAIN)
TC_ODE_ACTIVE_SIGMA = _copy.deepcopy(__compat.TC_ODE_ACTIVE_SIGMA)
TC_ODE_Q_PASSIVE = _copy.deepcopy(__compat.TC_ODE_Q_PASSIVE)
TC_PEAK_LOUD_HF_FIG = _copy.deepcopy(__compat.TC_PEAK_LOUD_HF_FIG)
TC_PEAK_LOUD_LF_FIG = _copy.deepcopy(__compat.TC_PEAK_LOUD_LF_FIG)
TC_PEAK_SOFT_HF_FIG = _copy.deepcopy(__compat.TC_PEAK_SOFT_HF_FIG)
TC_PEAK_SOFT_LF_FIG = _copy.deepcopy(__compat.TC_PEAK_SOFT_LF_FIG)
TC_SHAPE_EXAG = _copy.deepcopy(__compat.TC_SHAPE_EXAG)
TC_SIGMA_LOUD_APICAL_HF = _copy.deepcopy(__compat.TC_SIGMA_LOUD_APICAL_HF)
TC_SIGMA_LOUD_APICAL_LF = _copy.deepcopy(__compat.TC_SIGMA_LOUD_APICAL_LF)
TC_SIGMA_LOUD_BASAL_HF = _copy.deepcopy(__compat.TC_SIGMA_LOUD_BASAL_HF)
TC_SIGMA_LOUD_BASAL_LF = _copy.deepcopy(__compat.TC_SIGMA_LOUD_BASAL_LF)
TC_SIGMA_SOFT_APICAL_HF = _copy.deepcopy(__compat.TC_SIGMA_SOFT_APICAL_HF)
TC_SIGMA_SOFT_APICAL_LF = _copy.deepcopy(__compat.TC_SIGMA_SOFT_APICAL_LF)
TC_SIGMA_SOFT_BASAL_HF = _copy.deepcopy(__compat.TC_SIGMA_SOFT_BASAL_HF)
TC_SIGMA_SOFT_BASAL_LF = _copy.deepcopy(__compat.TC_SIGMA_SOFT_BASAL_LF)
TC_TAIL_THRESH = _copy.deepcopy(__compat.TC_TAIL_THRESH)
TC_USE_ODE = _copy.deepcopy(__compat.TC_USE_ODE)
TEXT_ROW_STEP = _copy.deepcopy(__compat.TEXT_ROW_STEP)
TEXT_Y_TITLE = _copy.deepcopy(__compat.TEXT_Y_TITLE)
TITLE_COLOR = _copy.deepcopy(__compat.TITLE_COLOR)
TITLE_GLOW_COLOR = _copy.deepcopy(__compat.TITLE_GLOW_COLOR)
TITLE_TEXT = _copy.deepcopy(__compat.TITLE_TEXT)
UNFOLD_PCT_END = _copy.deepcopy(__compat.UNFOLD_PCT_END)
X_RULER_FADE_START = _copy.deepcopy(__compat.X_RULER_FADE_START)
X_RULER_LABEL_Y_FIG = _copy.deepcopy(__compat.X_RULER_LABEL_Y_FIG)
X_RULER_TICK_STEP = _copy.deepcopy(__compat.X_RULER_TICK_STEP)
_BACH_FINAL_HOLD_S = _copy.deepcopy(__compat._BACH_FINAL_HOLD_S)
_BACH_NOTE_FAST_S = _copy.deepcopy(__compat._BACH_NOTE_FAST_S)
_BACH_NOTE_S = _copy.deepcopy(__compat._BACH_NOTE_S)
_DPOAE_PAIRS = _copy.deepcopy(__compat._DPOAE_PAIRS)
_SECTIONS = _copy.deepcopy(__compat._SECTIONS)
_SECTIONS_INTRO = _copy.deepcopy(__compat._SECTIONS_INTRO)
_S_BACH_FULL = _copy.deepcopy(__compat._S_BACH_FULL)
_S_CODA = _copy.deepcopy(__compat._S_CODA)
_S_DANCE_DELAY = _copy.deepcopy(__compat._S_DANCE_DELAY)
_S_FINALE = _copy.deepcopy(__compat._S_FINALE)
_S_INTRO = _copy.deepcopy(__compat._S_INTRO)
_S_PAUSE = _copy.deepcopy(__compat._S_PAUSE)
_active_melody = _copy.deepcopy(__compat._active_melody)
_b1 = _copy.deepcopy(__compat._b1)
_b2 = _copy.deepcopy(__compat._b2)
_b3 = _copy.deepcopy(__compat._b3)
_b4 = _copy.deepcopy(__compat._b4)
_dpoae_both_steady_s = _copy.deepcopy(__compat._dpoae_both_steady_s)
_dpoae_p1 = _copy.deepcopy(__compat._dpoae_p1)
_dpoae_p2 = _copy.deepcopy(__compat._dpoae_p2)
_dpoae_p3 = _copy.deepcopy(__compat._dpoae_p3)

del _RENDERING_DEFAULTS
del _derive_rendering_compatibility_values
del _derive_visual_compatibility_values
del _copy


def _dpoae_to_pairs(notes):
    """Converts legacy DPOAE note triplets into pair dictionaries."""

    return __compat._dpoae_to_pairs(notes)


def _intro_to_sections(notes):
    """Converts legacy introduction notes into flat section tuples."""

    return __compat._intro_to_sections(notes)


def _bach_sec(bars):
    """Flattens legacy Bach bars and applies the final-note hold."""

    return __compat._bach_sec(bars)


def _flatten(sections):
    """Flattens melody sections into frequency, name, and duration lists."""

    return __compat._flatten(sections)


# Explicit compatibility surface. Legacy callers and the facades read these module
# attributes, including historical underscore-prefixed names, so they are exported
# deliberately.
# fmt: off
__all__ = [
    "AUDIO_ATTACK_S", "AUDIO_DECAY_S", "AUDIO_HARMONICS", "AUDIO_HARMONIC_DECAY",
    "AUDIO_MASTER_VOL", "AUDIO_NORM_PEAK", "AUDIO_RELEASE_DECAY_EXP", "AUDIO_RELEASE_S",
    "AUDIO_SAMPLE_RATE", "AUDIO_SUSTAIN_LEVEL", "AUDIO_USE_SF2", "AVAILABLE_MELODIES",
    "AXIS_GAP_BETWEEN_S", "AXIS_GREENWOOD_DELAY_S", "AXIS_GREENWOOD_WITH_HZ",
    "AXIS_LABEL_REVEAL_S", "AXIS_REVEAL_ORDER", "AXIS_SPINE_LEAD_S", "AXIS_TICK_REVEAL_S",
    "AX_RECT", "AZIM_SIDE", "AZIM_TOP", "BG", "BYLINE_TEXT", "CASING_ALPHA", "CASING_COL",
    "CASING_LW_APEX", "CASING_LW_BASE", "CMAP", "COL_APEX", "COL_BASE", "COL_TEXT_PRIMARY",
    "COL_TEXT_SECONDARY", "CREDITS_BODY_TOP_Y", "CREDITS_FINAL_HOLD_S", "CREDITS_FONT_BODY",
    "CREDITS_FONT_SECTION", "CREDITS_FONT_TITLE", "CREDITS_INDENT_X", "CREDITS_LINE_SPACING",
    "CREDITS_PARA_GAP_MULT", "CREDITS_SCROLL_S", "CREDITS_TEXT", "CREDITS_TOP_Y",
    "DEFAULT_MELODY", "DOT_SIZE", "DPI", "DPOAE_BOTH_FADEIN_S", "DPOAE_BOTH_STEADY_S",
    "DPOAE_DP_COLOR", "DPOAE_DP_DELAY_S", "DPOAE_DP_GAIN", "DPOAE_NOTES", "DPOAE_ONSET_DELAY_S",
    "DPOAE_SUBPHASE_GAP_S", "DPOAE_TO_DANCE_GAP_S", "ELEV_SIDE", "ELEV_TOP",
    "ENABLE_AXIS_REVEAL", "ENABLE_PHASE_10_OUTRO", "ENABLE_PHASE_2_ROTATE",
    "ENABLE_PHASE_3_UNFOLD", "ENABLE_PHASE_4_HOLD", "ENABLE_PHASE_5_HAIR",
    "ENABLE_PHASE_6_MICRO", "ENABLE_PHASE_7_PIANO", "ENABLE_PHASE_8_DPOAE",
    "ENABLE_PHASE_9_CREDITS", "EXCITATION_FREQS", "EXCITATION_NAMES", "FADE_TO_BLACK_S",
    "FIGSIZE", "FONT_BADGE", "FONT_BASE", "FONT_LEGEND", "FONT_STAMP", "FONT_SUBTITLE",
    "FONT_TITLE", "FPS", "FREQ_BANDS", "FREQ_LABEL_USE_K", "FREQ_MIN_GAP_MM", "FREQ_TICKS_HZ",
    "GLOW_ALPHA", "GLOW_LW", "GREENWOOD_LABEL_Y_FIG", "HAIR_CELL_BRISTLES", "HAIR_CELL_COL",
    "HAIR_CELL_H_FIG", "HAIR_CELL_LW", "HAIR_CELL_N", "HAIR_CELL_SPREAD", "HAIR_CELL_STAIRCASE",
    "HAIR_MICRO_AMP_H", "HAIR_MICRO_AMP_X", "HAIR_MICRO_K", "HAIR_MICRO_OMEGA",
    "HC_HEIGHT_MULT", "HC_SWAY_MULT", "HELIX_H", "HELIX_LEN", "HELIX_LIM_PAD_FRAC", "HELIX_R0",
    "HELIX_REXP", "HELIX_RMIN", "HELIX_VIEW_DIST", "HELIX_ZOOM", "INTRO_NOTES",
    "JIGGLE_AZIM_AMP", "JIGGLE_ELEV_AMP", "JIGGLE_SPEED", "LEGEND_Y_APEX", "LEGEND_Y_BASE",
    "LINE_LIM_PAD_FRAC", "LINE_STRETCH_FACTOR", "LINE_STRETCH_LEFT_FIG",
    "LINE_STRETCH_RIGHT_FIG", "LINE_VIEW_DIST", "LINE_Y_HALF", "LINE_ZOOM", "LINE_Z_HALF",
    "MELODY_NAME", "MELODY_REGISTRY", "MM_LABEL_Y_FIG", "MM_RULER_FADE_END",
    "MM_RULER_FADE_START", "NUM_TURNS", "N_HELIX", "N_INTRO_NOTES", "N_SEGMENTS",
    "OUTPUT_AV_DIR", "OUTPUT_DIR", "OUTRO_CAMERA_S", "OUTRO_CASING_ALPHA", "OUTRO_COLLAPSE_S",
    "OUTRO_COLLAPSE_X_LEFT", "OUTRO_COLLAPSE_X_RIGHT", "OUTRO_COLLAPSE_Y", "OUTRO_COLOR_S",
    "OUTRO_CROSSFADE_OVERLAP_S", "OUTRO_CROSSFADE_S", "OUTRO_ENABLE_SHATTER",
    "OUTRO_ENABLE_SIDE_VIEW", "OUTRO_FADE_BODY_S", "OUTRO_FADE_S", "OUTRO_FONT_SHRINK",
    "OUTRO_HOLD_S", "OUTRO_REFOLD_S", "OUTRO_SHATTER_PIECES", "OUTRO_SHATTER_S",
    "OUTRO_SHATTER_SPREAD", "PHASE_ANATOMY_PAUSE_S", "PHASE_DOTS_S", "PHASE_HAIR_S",
    "PHASE_HELIX_S", "PHASE_HOLD_S", "PHASE_MICRO_S", "PHASE_PIANO_FADEIN_S", "PHASE_ROTATE_S",
    "PHASE_SIDE_S", "PHASE_STRETCH_S", "PHASE_TITLE_S", "PHASE_TRAIL_S", "PHASE_UNFOLD_S",
    "PIANO_BLACK_COL", "PIANO_BLACK_H_FRAC", "PIANO_EDGE_COL", "PIANO_GLOW_ALPHA",
    "PIANO_KB_DELAY_NOTES", "PIANO_KB_FADEIN_S", "PIANO_KEY_H_FIG", "PIANO_NOTE_PLAY_S",
    "PIANO_SF2_CREDIT", "PIANO_WHITE_COL", "PIANO_Y_FIG", "QUICK_DEMO", "QUICK_RATIO",
    "RESUME_FROM_FRAME", "RULER_TICK_H_FIG", "SECTION_PAUSE_S", "SF2_BANK", "SF2_PATH",
    "SF2_PRESET", "SLOWDOWN", "TC_AFTERGLOW_ALPHA", "TC_AFTERGLOW_S", "TC_FILL_ALPHA",
    "TC_GLOW_MULT", "TC_LINE_ALPHA", "TC_ODE_ACTIVE_GAIN", "TC_ODE_ACTIVE_SIGMA",
    "TC_ODE_Q_PASSIVE", "TC_PEAK_LOUD_HF_FIG", "TC_PEAK_LOUD_LF_FIG", "TC_PEAK_SOFT_HF_FIG",
    "TC_PEAK_SOFT_LF_FIG", "TC_SHAPE_EXAG", "TC_SIGMA_LOUD_APICAL_HF",
    "TC_SIGMA_LOUD_APICAL_LF", "TC_SIGMA_LOUD_BASAL_HF", "TC_SIGMA_LOUD_BASAL_LF",
    "TC_SIGMA_SOFT_APICAL_HF", "TC_SIGMA_SOFT_APICAL_LF", "TC_SIGMA_SOFT_BASAL_HF",
    "TC_SIGMA_SOFT_BASAL_LF", "TC_TAIL_THRESH", "TC_USE_ODE", "TEXT_ROW_STEP", "TEXT_Y_TITLE",
    "TITLE_COLOR", "TITLE_GLOW_COLOR", "TITLE_TEXT", "UNFOLD_PCT_END", "VIDEO_NAME",
    "X_RULER_FADE_START", "X_RULER_LABEL_Y_FIG", "X_RULER_TICK_STEP", "_BACH_FINAL_HOLD_S",
    "_BACH_NOTE_FAST_S", "_BACH_NOTE_S", "_DPOAE_PAIRS", "_SECTIONS", "_SECTIONS_INTRO",
    "_S_BACH_FULL", "_S_CODA", "_S_DANCE_DELAY", "_S_FINALE", "_S_INTRO", "_S_PAUSE",
    "_active_melody", "_b1", "_b2", "_b3", "_b4", "_bach_sec", "_dpoae_both_steady_s",
    "_dpoae_p1", "_dpoae_p2", "_dpoae_p3", "_dpoae_to_pairs", "_flatten", "_intro_to_sections",
    "_pathlib", "_sys",
]
# fmt: on
