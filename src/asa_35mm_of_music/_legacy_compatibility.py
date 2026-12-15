# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

# ruff: noqa
# mypy: ignore-errors

"""
POC 1 – Cochlea Helix Unfolding
════════════════════════════════
Renders sequential PNG frames to  frames/helix_unfolding/
Each frame is a single 14×10in figure — string them together in any
video editor or with FFmpeg to get a smooth animation.

Sequence
  Phase 1   Intro hold at top view      (coiled cochlea from above — snail coil)
  Phase 2   Camera rotates top → side   (3-D perspective)
  Phase 3   Helix unfolds + cam rotates (coil → straight line, side → top)
  Phase 4   Hold on straight line       (final unfolded state)
  Phase 5   Hair cells fade in          (OHC stereocilia bundles)
  Phase 6   Hair cell micro-movements   (gentle oscillation)
  Phase 7a  Function: Frequency Tuning  (tuning curves + piano)
  Phase 7b  Function: DPOAE             (distortion-product OAE)
  Phase 8   Let's Dance!                (Bach Prelude + outro)
  Phase 9   Credits scroll              (movie-style scrolling credits)

Run
  python poc_helix_unfolding.py

Make video (FFmpeg)
  ffmpeg -framerate 30 -i frames/helix_unfolding/frame_%04d.png \\
         -c:v libx264 -crf 18 -pix_fmt yuv420p {OUTPUT_VIDEO_PATH}
"""

import time
import json
import subprocess
from dataclasses import replace as _dataclass_replace
from pathlib import Path
import numpy as np
import matplotlib
import matplotlib.colors as _mcolors
from asa_35mm_of_music import geometry as geometry_module
from asa_35mm_of_music import math_utils as math_utils_module
from asa_35mm_of_music import phases as phase_module
import asa_35mm_of_music.timeline as timeline_module
from asa_35mm_of_music.audio import (
    AdditiveSynthesizer as _AdditiveSynthesizer,
    AudioRenderer as _AudioRenderer,
    SoundFontSynthesizer as _SoundFontSynthesizer,
    try_load_fluidsynth as _audio_try_load_fluidsynth,
)
from asa_35mm_of_music.config import SettingsLoader
from asa_35mm_of_music.encoding import (
    VideoEncoder as _VideoEncoder,
    VideoEncodingError as _VideoEncodingError,
)
from asa_35mm_of_music.orchestrator import (
    OutputPathFactory as _OutputPathFactory,
    RenderOrchestrator as _RenderOrchestrator,
)
from asa_35mm_of_music.reporting import report as _report
from asa_35mm_of_music.phases import PhaseStateResolver as _PhaseStateResolver
from asa_35mm_of_music.models import (
    AlphaState,
    CameraState,
    FrameState,
    HairCellModulation,
    HelixGeometry,
    HelixParameters,
    RenderMode as _RenderMode,
    RenderRequest as _RenderRequest,
)
from asa_35mm_of_music.visuals import (
    CreditsArtist,
    DpoaeArtist,
    FrameRenderer,
    HelixArtist,
    KeyboardArtist,
    OverlayArtist,
    OverlayRenderContext,
    TuningCurveArtist,
)
import utils.poc_helix_unfolding_cfg as cfg
import utils.credits_outro as _outro

# ── Mode ──────────────────────────────────────────────────────────────────────
QUICK_DEMO = cfg.QUICK_DEMO  # edit cfg_helix_unfolding.py to toggle preview/full
# RESUME_FROM_FRAME is set by --resume CLI arg at the bottom of this file;
# initialised to 0 here so the rest of the module can import cleanly.
RESUME_FROM_FRAME = cfg.RESUME_FROM_FRAME
# FRAME_START / FRAME_END limit rendering to a sub-range (set by --frames).
# None means 0 / TOTAL-1 respectively; resolved inside main().
FRAME_START = None  # type: ignore[assignment]
FRAME_END = None  # type: ignore[assignment]
PHASE_GROUP_NAME = None  # set by --phase; names: anatomy, physiology, function, dance

# ── Output ────────────────────────────────────────────────────────────────────
OUTPUT_DIR = Path(cfg.OUTPUT_DIR)
OUTPUT_AV_DIR = Path(cfg.OUTPUT_AV_DIR)
TIME_DATE_STR = ""
_video_prefix = cfg.VIDEO_NAME
OUTPUT_VIDEO_PATH = OUTPUT_AV_DIR / f"{_video_prefix}.mp4"

# ── Cochlea geometry ──────────────────────────────────────────────────────────
N_HELIX = cfg.N_HELIX
N_SEGMENTS = cfg.N_SEGMENTS
NUM_TURNS = cfg.NUM_TURNS
HELIX_LEN = cfg.HELIX_LEN
HELIX_R0 = cfg.HELIX_R0
HELIX_RMIN = cfg.HELIX_RMIN
HELIX_REXP = cfg.HELIX_REXP
HELIX_H = cfg.HELIX_H

# ── Visual style ──────────────────────────────────────────────────────────────
FPS = cfg.FPS
FIGSIZE = cfg.FIGSIZE
DPI = cfg.DPI
BG = cfg.BG


# Build a Greenwood-banded colormap: sample cfg.CMAP (e.g. 'plasma') at even
# color steps, but anchor those color stops at the Greenwood arc-fractions of
# FREQ_BANDS.  Transitions in the rendered line will then visually mark the
# exact mm positions of the chosen audiogram frequencies.
def _greenwood_arc(f):
    """Greenwood arc-fraction for f (Hz): 0 = base (high), 1 = apex (low)."""
    return math_utils_module.greenwood_arc(f)


_base_cmap = matplotlib.colormaps[cfg.CMAP]
_band_arcs = sorted(_greenwood_arc(f) for f in cfg.FREQ_BANDS)
_band_arcs[0] = 0.0  # clamp to exact [0, 1] as required by from_list
_band_arcs[-1] = 1.0
# First stop = COL_BASE, last stop = COL_APEX; intermediates sampled from the base cmap.
_n_bands = len(_band_arcs)
_band_colors = [_base_cmap(i / (_n_bands - 1)) for i in range(_n_bands)]
_band_colors[0] = _mcolors.to_rgba(cfg.COL_BASE)
_band_colors[-1] = _mcolors.to_rgba(cfg.COL_APEX)
CMAP = _mcolors.LinearSegmentedColormap.from_list(
    "greenwood_" + cfg.CMAP, list(zip(_band_arcs, _band_colors))
)
COL_APEX = cfg.COL_APEX
COL_BASE = cfg.COL_BASE
GLOW_LW = cfg.GLOW_LW
GLOW_ALPHA = cfg.GLOW_ALPHA
DOT_SIZE = cfg.DOT_SIZE
FONT_TITLE = cfg.FONT_TITLE
FONT_SUBTITLE = cfg.FONT_SUBTITLE
FONT_BADGE = cfg.FONT_BADGE
FONT_LEGEND = cfg.FONT_LEGEND
FONT_STAMP = cfg.FONT_STAMP
# Header text positions: subtitle/badge derived from anchor + step
# so the whole block shifts together when TEXT_Y_TITLE changes.
TEXT_Y_TITLE = cfg.TEXT_Y_TITLE
TEXT_Y_BYLINE = cfg.TEXT_Y_TITLE - 1 * cfg.TEXT_ROW_STEP  # byline row
TEXT_Y_TRAIL = [  # one row per narrative group
    cfg.TEXT_Y_TITLE - 2 * cfg.TEXT_ROW_STEP - 0.01,  # row 0: Anatomy
    cfg.TEXT_Y_TITLE - 3 * cfg.TEXT_ROW_STEP - 0.01,  # row 1: Physiology
    cfg.TEXT_Y_TITLE - 4 * cfg.TEXT_ROW_STEP - 0.01,  # row 2: Function: Frequency Tuning
    cfg.TEXT_Y_TITLE - 5 * cfg.TEXT_ROW_STEP - 0.01,  # row 3: Function: DPOAE
    cfg.TEXT_Y_TITLE - 6 * cfg.TEXT_ROW_STEP - 0.01,  # row 4: Let's Dance!
    cfg.TEXT_Y_TITLE - 7 * cfg.TEXT_ROW_STEP - 0.01,  # row 5: DPOAE detail (sub-line)
]
# keep legacy names pointing at first two rows for any other code that references them
TEXT_Y_FORMULA = TEXT_Y_TRAIL[0]
TEXT_Y_BADGE = TEXT_Y_TRAIL[1]
TEXT_Y_GREENWOOD = cfg.TEXT_Y_TITLE - 6 * cfg.TEXT_ROW_STEP  # Greenwood formula
LEGEND_Y_APEX = cfg.LEGEND_Y_APEX
LEGEND_Y_BASE = cfg.LEGEND_Y_BASE
AX_RECT = cfg.AX_RECT
X_RULER_TICK_STEP = cfg.X_RULER_TICK_STEP
X_RULER_FADE_START = cfg.X_RULER_FADE_START
X_RULER_LABEL_Y_FIG = cfg.X_RULER_LABEL_Y_FIG
MM_LABEL_Y_FIG = cfg.MM_LABEL_Y_FIG
RULER_TICK_H_FIG = cfg.RULER_TICK_H_FIG
GREENWOOD_LABEL_Y_FIG = cfg.GREENWOOD_LABEL_Y_FIG
HAIR_CELL_N = cfg.HAIR_CELL_N
HAIR_CELL_H_FIG = cfg.HAIR_CELL_H_FIG
HAIR_CELL_BRISTLES = cfg.HAIR_CELL_BRISTLES
HAIR_CELL_SPREAD = cfg.HAIR_CELL_SPREAD
HAIR_CELL_COL = cfg.HAIR_CELL_COL
HAIR_CELL_LW = cfg.HAIR_CELL_LW
HAIR_CELL_STAIRCASE = cfg.HAIR_CELL_STAIRCASE
HAIR_MICRO_AMP_X = cfg.HAIR_MICRO_AMP_X
HAIR_MICRO_AMP_H = cfg.HAIR_MICRO_AMP_H
HAIR_MICRO_OMEGA = cfg.HAIR_MICRO_OMEGA
HAIR_MICRO_K = cfg.HAIR_MICRO_K
EXCITATION_FREQS = cfg.EXCITATION_FREQS
# Derive each excitation color from the Greenwood colormap at the frequency's arc-fraction.
EXCITATION_COLS = [_mcolors.to_hex(CMAP(_greenwood_arc(f))) for f in EXCITATION_FREQS]
EXCITATION_NAMES = cfg.EXCITATION_NAMES
PIANO_NOTE_PLAY_S = cfg.PIANO_NOTE_PLAY_S
PHASE_PIANO_FADEIN_S = cfg.PHASE_PIANO_FADEIN_S
PIANO_Y_FIG = cfg.PIANO_Y_FIG
PIANO_KEY_H_FIG = cfg.PIANO_KEY_H_FIG
PIANO_BLACK_H_FRAC = cfg.PIANO_BLACK_H_FRAC
PIANO_WHITE_COL = cfg.PIANO_WHITE_COL
PIANO_BLACK_COL = cfg.PIANO_BLACK_COL
PIANO_EDGE_COL = cfg.PIANO_EDGE_COL
PIANO_GLOW_ALPHA = cfg.PIANO_GLOW_ALPHA
PIANO_SF2_CREDIT = cfg.PIANO_SF2_CREDIT
TC_SIGMA_SOFT_APICAL_HF = cfg.TC_SIGMA_SOFT_APICAL_HF
TC_SIGMA_SOFT_APICAL_LF = cfg.TC_SIGMA_SOFT_APICAL_LF
TC_SIGMA_SOFT_BASAL_HF = cfg.TC_SIGMA_SOFT_BASAL_HF
TC_SIGMA_SOFT_BASAL_LF = cfg.TC_SIGMA_SOFT_BASAL_LF
TC_SIGMA_LOUD_APICAL_HF = cfg.TC_SIGMA_LOUD_APICAL_HF
TC_SIGMA_LOUD_APICAL_LF = cfg.TC_SIGMA_LOUD_APICAL_LF
TC_SIGMA_LOUD_BASAL_HF = cfg.TC_SIGMA_LOUD_BASAL_HF
TC_SIGMA_LOUD_BASAL_LF = cfg.TC_SIGMA_LOUD_BASAL_LF
TC_PEAK_SOFT_HF_FIG = cfg.TC_PEAK_SOFT_HF_FIG
TC_PEAK_SOFT_LF_FIG = cfg.TC_PEAK_SOFT_LF_FIG
TC_PEAK_LOUD_HF_FIG = cfg.TC_PEAK_LOUD_HF_FIG
TC_PEAK_LOUD_LF_FIG = cfg.TC_PEAK_LOUD_LF_FIG
TC_FILL_ALPHA = cfg.TC_FILL_ALPHA
TC_LINE_ALPHA = cfg.TC_LINE_ALPHA
TC_GLOW_MULT = cfg.TC_GLOW_MULT
TC_TAIL_THRESH = cfg.TC_TAIL_THRESH
TC_SHAPE_EXAG = cfg.TC_SHAPE_EXAG
HC_HEIGHT_MULT = cfg.HC_HEIGHT_MULT
HC_SWAY_MULT = cfg.HC_SWAY_MULT
TC_AFTERGLOW_ALPHA = cfg.TC_AFTERGLOW_ALPHA
TC_USE_ODE = cfg.TC_USE_ODE
TC_ODE_Q_PASSIVE = cfg.TC_ODE_Q_PASSIVE
TC_ODE_ACTIVE_GAIN = cfg.TC_ODE_ACTIVE_GAIN
TC_ODE_ACTIVE_SIGMA = cfg.TC_ODE_ACTIVE_SIGMA
if TC_USE_ODE:
    from utils.cochlea_ode import cochlea_bm_response as _ode_bm_response
AUDIO_SAMPLE_RATE = cfg.AUDIO_SAMPLE_RATE
AUDIO_HARMONICS = cfg.AUDIO_HARMONICS
AUDIO_ATTACK_S = cfg.AUDIO_ATTACK_S
AUDIO_DECAY_S = cfg.AUDIO_DECAY_S
AUDIO_SUSTAIN_LEVEL = cfg.AUDIO_SUSTAIN_LEVEL
AUDIO_RELEASE_S = cfg.AUDIO_RELEASE_S
AUDIO_MASTER_VOL = cfg.AUDIO_MASTER_VOL
AUDIO_HARMONIC_DECAY = cfg.AUDIO_HARMONIC_DECAY
AUDIO_RELEASE_DECAY_EXP = cfg.AUDIO_RELEASE_DECAY_EXP
AUDIO_USE_SF2 = cfg.AUDIO_USE_SF2
SF2_PATH = Path(cfg.SF2_PATH) if not Path(cfg.SF2_PATH).is_absolute() else Path(cfg.SF2_PATH)
if not SF2_PATH.is_absolute():
    SF2_PATH = Path(__file__).resolve().parents[2] / SF2_PATH
SF2_BANK = cfg.SF2_BANK
SF2_PRESET = cfg.SF2_PRESET


def _try_load_fluidsynth():
    """Load FluidSynth with the legacy Windows DLL search compatibility patch."""
    return _audio_try_load_fluidsynth()


# Retain legacy globals without probing the optional backend during import.
_fluidsynth = None
_SF2_READY = False
FREQ_TICKS_HZ = cfg.FREQ_TICKS_HZ
FREQ_MIN_GAP_MM = cfg.FREQ_MIN_GAP_MM
FREQ_LABEL_USE_K = cfg.FREQ_LABEL_USE_K

# ── Phase 1 sub-phase & title style ───────────────────────────────────────────
TITLE_TEXT = cfg.TITLE_TEXT
TITLE_COLOR = cfg.TITLE_COLOR
TITLE_GLOW_COLOR = cfg.TITLE_GLOW_COLOR
BYLINE_TEXT = cfg.BYLINE_TEXT
COL_TEXT_PRIMARY = cfg.COL_TEXT_PRIMARY  # phase names, byline, piano labels, BM axis
COL_TEXT_SECONDARY = cfg.COL_TEXT_SECONDARY  # descriptions, mm/Hz labels, Greenwood, SF2 credit
JIGGLE_ELEV_AMP = cfg.JIGGLE_ELEV_AMP
JIGGLE_AZIM_AMP = cfg.JIGGLE_AZIM_AMP
JIGGLE_SPEED = cfg.JIGGLE_SPEED

# Helper: seconds → frame count, applying QUICK_RATIO (1.0 for full quality).
__TIMELINE_SETTINGS = SettingsLoader.load(cfg)


def _qf(seconds):
    """Convert a duration in seconds to a frame count."""
    return timeline_module.quantize_frames(seconds, __TIMELINE_SETTINGS)


ENABLE_AXIS_REVEAL = getattr(cfg, "ENABLE_AXIS_REVEAL", False)


def __resolve_dpoae_color(frequency_hz: float) -> str:
    return _mcolors.to_hex(CMAP(_greenwood_arc(frequency_hz)))


__TIMELINE_SNAPSHOT = timeline_module.TimelineBuilder(
    credits_outro_frame_count=_outro.get_frame_count(),
    dpoae_key_color_resolver=__resolve_dpoae_color,
).build_legacy_snapshot(__TIMELINE_SETTINGS)
globals().update(__TIMELINE_SNAPSHOT.globals)
__TIMELINE = __TIMELINE_SNAPSHOT.timeline

# ── Phase 9 credits compatibility constants ──────────────────────────────────
CREDITS_LINE_SPACING = cfg.CREDITS_LINE_SPACING
CREDITS_TOP_Y = cfg.CREDITS_TOP_Y
CREDITS_BODY_TOP_Y = cfg.CREDITS_BODY_TOP_Y
CREDITS_FONT_TITLE = cfg.CREDITS_FONT_TITLE
CREDITS_FONT_SECTION = cfg.CREDITS_FONT_SECTION
CREDITS_FONT_BODY = cfg.CREDITS_FONT_BODY
CREDITS_INDENT_X = cfg.CREDITS_INDENT_X

LINE_STRETCH_FACTOR = cfg.LINE_STRETCH_FACTOR
UNFOLD_PCT_END = cfg.UNFOLD_PCT_END
LINE_STRETCH_LEFT_FIG = cfg.LINE_STRETCH_LEFT_FIG
LINE_STRETCH_RIGHT_FIG = cfg.LINE_STRETCH_RIGHT_FIG

# ── Camera bookmarks ──────────────────────────────────────────────────────────
ELEV_SIDE, AZIM_SIDE = cfg.ELEV_SIDE, cfg.AZIM_SIDE
ELEV_TOP, AZIM_TOP = cfg.ELEV_TOP, cfg.AZIM_TOP
HELIX_VIEW_DIST = cfg.HELIX_VIEW_DIST
LINE_VIEW_DIST = cfg.LINE_VIEW_DIST
HELIX_ZOOM = cfg.HELIX_ZOOM
LINE_ZOOM = cfg.LINE_ZOOM

# ── Axis-limit bookmarks ──────────────────────────────────────────────────────
# LIM_HELIX is derived from the actual max radius so it can never be too tight.
_HELIX_R_MAX = HELIX_R0 + HELIX_RMIN
_HELIX_PAD = _HELIX_R_MAX * cfg.HELIX_LIM_PAD_FRAC
LIM_HELIX = dict(
    x=(-(_HELIX_R_MAX + _HELIX_PAD), _HELIX_R_MAX + _HELIX_PAD),
    y=(-(_HELIX_R_MAX + _HELIX_PAD), _HELIX_R_MAX + _HELIX_PAD),
    z=(-0.2, HELIX_H + 0.5),
)
_LINE_PAD = HELIX_LEN * cfg.LINE_LIM_PAD_FRAC
LIM_LINE = dict(
    x=(-(HELIX_LEN / 2 + _LINE_PAD), HELIX_LEN / 2 + _LINE_PAD),
    y=(-cfg.LINE_Y_HALF, cfg.LINE_Y_HALF),
    z=(-cfg.LINE_Z_HALF, cfg.LINE_Z_HALF),
)
_LINE_STRETCHED_X = HELIX_LEN / 2 * LINE_STRETCH_FACTOR
LIM_LINE_STRETCHED = dict(
    x=(
        -(_LINE_STRETCHED_X + _LINE_PAD * LINE_STRETCH_FACTOR),
        _LINE_STRETCHED_X + _LINE_PAD * LINE_STRETCH_FACTOR,
    ),
    y=LIM_LINE["y"],
    z=LIM_LINE["z"],
)


# ── Maths helpers ───────────────────────────────────────────────────────────────────────────


def smoothstep(t):
    """Smooth S-curve easing [0, 1] → [0, 1].  Vectorised or scalar."""
    return math_utils_module.smoothstep(t)


def phase_t(frame, start, length):
    """Smoothstepped progress within a phase, clamped to [0, 1]."""
    return math_utils_module.phase_progress(frame, start, length)


def lerp(a, b, t):
    return math_utils_module.lerp(a, b, t)


def lerp_lims(la, lb, t):
    """Linearly interpolate two axis-limit dicts."""
    return {k: (lerp(la[k][0], lb[k][0], t), lerp(la[k][1], lb[k][1], t)) for k in ("x", "y", "z")}


def greenwood_to_mm(freq):
    """
    Greenwood function: frequency (Hz) → x position (mm) on the unfolded line.
    f = 165.4 * (10^(2.1*x) - 0.88),  x in [0, 1] from apex (0) to base (1).
    Our unfolded line: apex = left (−), base = right (+).
    """
    return math_utils_module.greenwood_to_mm(freq, HELIX_LEN)


def _piano_mm_to_figx(x_mm):
    """Map a cochlear mm position to figure-x fraction in the fully-stretched state."""
    frac = (x_mm + HELIX_LEN / 2.0) / HELIX_LEN
    return LINE_STRETCH_LEFT_FIG + frac * (LINE_STRETCH_RIGHT_FIG - LINE_STRETCH_LEFT_FIG)


def _midi_to_freq(midi_note):
    """MIDI note number → frequency in Hz.  A4 = MIDI 69 = 440 Hz."""
    return math_utils_module.midi_to_frequency(midi_note)


def _format_freq(f):
    """Format Hz value. If FREQ_LABEL_USE_K: 1000 → '1k', 20000 → '20k'. Otherwise comma-separated integer."""
    return math_utils_module.format_frequency(f, FREQ_LABEL_USE_K)


def _active_freq_ticks():
    """Return FREQ_TICKS_HZ filtered so no two ticks are closer than FREQ_MIN_GAP_MM."""
    items = sorted((greenwood_to_mm(f), f) for f in FREQ_TICKS_HZ)
    kept, last_x = [], -np.inf
    for x_mm, f in items:
        if x_mm - last_x >= FREQ_MIN_GAP_MM:
            kept.append(f)
            last_x = x_mm
    return kept


# Pre-computed once at import time (HELIX_LEN is already set above).
_FREQ_TICKS_ACTIVE = _active_freq_ticks()

# Figure-x of the right-hand ruler label column ("(mm)" / "(Hz)" labels).
# Used to anchor the Apex/Base legend so it stays left-aligned with that column.
_LEGEND_X = _piano_mm_to_figx(greenwood_to_mm(_FREQ_TICKS_ACTIVE[-1])) + 0.04

__HELIX_ARTIST = HelixArtist(__TIMELINE_SETTINGS.visuals, CMAP)
__OVERLAY_ARTIST = OverlayArtist(
    __TIMELINE_SETTINGS.visuals,
    CMAP,
    greenwood_to_mm,
    _greenwood_arc,
    tuple(_FREQ_TICKS_ACTIVE),
    (LINE_STRETCH_LEFT_FIG, LINE_STRETCH_RIGHT_FIG),
)
__KEYBOARD_ARTIST = KeyboardArtist(
    __TIMELINE_SETTINGS.visuals,
    EXCITATION_FREQS,
    EXCITATION_NAMES,
    EXCITATION_COLS,
    HELIX_LEN,
    (LINE_STRETCH_LEFT_FIG, LINE_STRETCH_RIGHT_FIG),
)
(
    _MIDI_RANGE,
    _WHITE_MASK,
    _WHITE_KEYS,
    _BLACK_KEYS,
    _KEY_FIGX,
    _WHITE_FIGX,
    _EXCIT_MIDI,
) = __KEYBOARD_ARTIST.legacy_layout()
__TUNING_CURVE_ARTIST = TuningCurveArtist(
    __TIMELINE_SETTINGS.visuals,
    EXCITATION_FREQS,
    EXCITATION_COLS,
    HELIX_LEN,
    (LINE_STRETCH_LEFT_FIG, LINE_STRETCH_RIGHT_FIG),
    ode_response=_ode_bm_response if TC_USE_ODE else None,
)
__DPOAE_ARTIST = DpoaeArtist(
    __TIMELINE_SETTINGS.visuals,
    __TUNING_CURVE_ARTIST,
    CMAP,
    HELIX_LEN,
    (LINE_STRETCH_LEFT_FIG, LINE_STRETCH_RIGHT_FIG),
    DPOAE_F1,
    DPOAE_F2,
    DPOAE_DP_GAIN,
    DPOAE_DP_COLOR,
)
__CREDITS_ARTIST = CreditsArtist(
    __TIMELINE_SETTINGS,
    matplotlib.colormaps[cfg.CMAP],
    __OVERLAY_ARTIST,
)
_CREDITS_PARAGRAPHS = [
    list(paragraph)
    for paragraph in __CREDITS_ARTIST._parse_paragraphs(__TIMELINE_SETTINGS.credits.text)
]
_cur_para = _CREDITS_PARAGRAPHS[-1]
_cl = __TIMELINE_SETTINGS.credits.text.splitlines()[-1]
_N_CREDITS_PARAS = __CREDITS_ARTIST.paragraph_count
__FRAME_RENDERER = FrameRenderer(
    __TIMELINE_SETTINGS,
    __HELIX_ARTIST,
    __OVERLAY_ARTIST,
    __KEYBOARD_ARTIST,
    __TUNING_CURVE_ARTIST,
    __DPOAE_ARTIST,
    __CREDITS_ARTIST,
)
__OVERLAY_HEADER_BASE_STATE = _PhaseStateResolver(
    __TIMELINE_SETTINGS,
    __TIMELINE,
).resolve(
    0,
    geometry_module.build_helix(__TIMELINE_SETTINGS.geometry.to_parameters()),
)


# ── Geometry ──────────────────────────────────────────────────────────────────


def build_helix(n=N_HELIX):
    """
    Returns (x, y, z, t_id).
    t_id in [0, 1]: 0 = base (high freq, outer) … 1 = apex (low freq, centre).
    t_id is the cumulative arc-fraction so colour bands are equally spaced
    along the tube in physical distance, and correspond to Greenwood positions.
    """
    geometry = geometry_module.build_helix(
        HelixParameters(
            point_count=n,
            num_turns=NUM_TURNS,
            cochlea_length_mm=HELIX_LEN,
            radius_scale=HELIX_R0,
            radius_minimum=HELIX_RMIN,
            radius_exponent=HELIX_REXP,
            height=HELIX_H,
        )
    )
    return geometry.x, geometry.y, geometry.z, geometry.arc_length


def unfold_helix(x_h, y_h, z_h, progress):
    """
    Morph helix → straight horizontal line.
    progress in [0, 1] (already eased by caller).

    Convention: low freq (apex) on the LEFT, high freq (base) on the RIGHT.
    Matches standard frequency-axis orientation and piano keyboard layout.
    """
    geometry = geometry_module.unfold_helix(
        HelixGeometry(
            x=x_h,
            y=y_h,
            z=z_h,
            arc_length=np.linspace(0.0, 1.0, len(x_h)),
            cochlea_length_mm=HELIX_LEN,
        ),
        progress,
    )
    return geometry.x, geometry.y, geometry.z


# ── Cochlea casing (thick glow behind the helix = bony shell) ─────────────────
# Extra-wide, bone-coloured glow layers drawn behind each helix segment.
# Width tapers from base (thick) to apex (thin) — same as the real cochlea.
# Uses the helix's own geometry, so no alignment artifacts.
_CASING_COL = cfg.CASING_COL
_CASING_LW_BASE = cfg.CASING_LW_BASE
_CASING_LW_APEX = cfg.CASING_LW_APEX
_CASING_ALPHA = cfg.CASING_ALPHA


# ── Drawing ───────────────────────────────────────────────────────────────────


def draw_glowing_helix(ax, x, y, z, t_id, glow_alpha_scale=1.0, casing_alpha=0.0):
    """Draw the coloured glow line only (no endpoint dots -- those are
    rendered as figure-level overlays for consistent size everywhere).
    casing_alpha > 0 adds extra-wide bone-coloured layers = cochlear shell."""
    __HELIX_ARTIST.draw_glow(
        ax,
        x,
        y,
        z,
        t_id,
        glow_alpha_scale=glow_alpha_scale,
        casing_alpha=casing_alpha,
    )


def style_3d(ax, lims, elev, azim, pane_alpha=1.0, zoom=1.0):
    """Apply camera angle, dark style, and clean up 3-D clutter."""
    __HELIX_ARTIST.style_axes(
        ax,
        lims,
        elev,
        azim,
        pane_alpha=pane_alpha,
        zoom=zoom,
    )


def add_overlay(
    fig, ax, frame_idx, phase_str, title_alpha=1.0, trail_alpha=1.0, helix_alpha=1.0, dot_alpha=1.0
):
    """Add titles and frame counter as figure-level text.

    title_alpha  : opacity of the main title + byline  (0 = hidden, 1 = full)
    trail_alpha  : opacity of the phase-trail text
    helix_alpha  : opacity of the helix glow  (tracks helix visibility)
    dot_alpha    : opacity of the endpoint legend  (tracks dot visibility)
    """
    unfold_phase = __TIMELINE.phase("3")
    unfold_progress = min(
        1.0,
        max(
            0.0,
            (frame_idx - unfold_phase.start_frame) / max(unfold_phase.frame_count - 1, 1),
        ),
    )
    state = _dataclass_replace(
        __OVERLAY_HEADER_BASE_STATE,
        phase_label=__TIMELINE.phase_at(frame_idx).name,
        unfold_progress=unfold_progress,
        overlay=phase_module.resolve_overlay_state(
            __TIMELINE_SETTINGS,
            __TIMELINE,
            frame_idx,
            unfold_progress,
        ),
    )
    state = _dataclass_replace(
        state,
        phase_trail=tuple(phase_str),
        alpha=_dataclass_replace(
            state.alpha,
            title=title_alpha,
            trail=trail_alpha,
            helix=helix_alpha,
            dots=dot_alpha,
        ),
    )
    __OVERLAY_ARTIST.draw(
        fig,
        ax,
        state,
        OverlayRenderContext.header_only(),
    )


# ── Extracted function-artist compatibility wrappers ─────────────────────────


def draw_piano_keyboard(fig, alpha, active_freq_idx=None, dpoae_active_keys=None, kb_alpha=None):
    """Draw the legacy Greenwood-positioned 88-key keyboard."""
    __KEYBOARD_ARTIST.draw_keyboard(
        fig,
        alpha,
        active_freq_idx=active_freq_idx,
        dpoae_active_keys=dpoae_active_keys,
        kb_alpha=kb_alpha,
    )


def draw_tuning_curves(fig, freq_hz, line_y_fig, tune_alpha, note_col, show_labels=True):
    """Draw one legacy active/passive basilar-membrane tuning-curve pair."""
    __TUNING_CURVE_ARTIST.draw_curve(
        fig,
        freq_hz,
        line_y_fig,
        tune_alpha,
        note_col,
        show_labels=show_labels,
    )


def draw_dpoae_curves(fig, line_y_fig, f1_alpha, f2_alpha, dp_alpha, dpoae_f1=None, dpoae_f2=None):
    """Draw the legacy DPOAE primary curves and distortion-product peak."""
    __DPOAE_ARTIST.draw_curves(
        fig,
        line_y_fig,
        f1_alpha,
        f2_alpha,
        dp_alpha,
        dpoae_f1=dpoae_f1,
        dpoae_f2=dpoae_f2,
    )


# ── Per-frame render ──────────────────────────────────────────────────────────


def render_frame(
    frame_idx,
    x,
    y,
    z,
    t_id,
    elev,
    azim,
    lims,
    phase_str,
    unfold_t=0.0,
    hair_t=0.0,
    micro_frame=0,
    piano_alpha=0.0,
    piano_kb_alpha=None,
    piano_active_idx=None,
    tune_alpha=0.0,
    afterglow_alpha=0.0,
    afterglow_note_idx=None,
    title_alpha=1.0,
    trail_alpha=1.0,
    helix_alpha=1.0,
    dot_alpha=1.0,
    dpoae_f1_alpha=0.0,
    dpoae_f2_alpha=0.0,
    dpoae_dp_alpha=0.0,
    dpoae_active_keys=None,
    dpoae_f1_hz=None,
    dpoae_f2_hz=None,
    pane_alpha=1.0,
    cam_dist=None,
    cam_zoom=1.0,
    fade_to_black=0.0,
    casing_alpha=0.0,
):
    if piano_kb_alpha is None:
        piano_kb_alpha = piano_alpha
    geometry = HelixGeometry(
        x=x,
        y=y,
        z=z,
        arc_length=t_id,
        cochlea_length_mm=HELIX_LEN,
    )
    state = FrameState(
        camera=CameraState(
            elevation=elev,
            azimuth=azim,
            distance=cam_dist,
            zoom=cam_zoom,
            limits=lims,
        ),
        phase_label=__TIMELINE.phase_at(frame_idx).name,
        phase_trail=tuple(phase_str),
        geometry=geometry,
        unfold_progress=unfold_t,
        alpha=AlphaState(
            helix=helix_alpha,
            pane=pane_alpha,
            title=title_alpha,
            trail=trail_alpha,
            dots=dot_alpha,
            casing=casing_alpha,
        ),
        hair_cell=HairCellModulation(
            appearance_progress=hair_t,
            micro_motion_frame=micro_frame,
        ),
        keyboard_alpha=piano_alpha,
        keyboard_background_alpha=piano_kb_alpha,
        active_note_index=piano_active_idx,
        tuning_curve_alpha=tune_alpha,
        afterglow_alpha=afterglow_alpha,
        afterglow_note_index=afterglow_note_idx,
        dpoae_f1_hz=dpoae_f1_hz,
        dpoae_f2_hz=dpoae_f2_hz,
        dpoae_f1_alpha=dpoae_f1_alpha,
        dpoae_f2_alpha=dpoae_f2_alpha,
        dpoae_dp_alpha=dpoae_dp_alpha,
        dpoae_active_keys=dpoae_active_keys,
        dpoae_detail_text="",
        credits_frame=None,
        outro_frame=None,
        fade_to_black=fade_to_black,
        overlay=phase_module.resolve_overlay_state(
            __TIMELINE_SETTINGS,
            __TIMELINE,
            frame_idx,
            unfold_t,
        ),
    )
    out = OUTPUT_DIR / f"frame_{frame_idx:04d}.png"
    __FRAME_RENDERER.render(frame_idx, geometry, state, out)


def render_frame_for(
    namespace,
    frame_idx,
    x,
    y,
    z,
    t_id,
    elev,
    azim,
    lims,
    phase_str,
    unfold_t=0.0,
    hair_t=0.0,
    micro_frame=0,
    piano_alpha=0.0,
    piano_kb_alpha=None,
    piano_active_idx=None,
    tune_alpha=0.0,
    afterglow_alpha=0.0,
    afterglow_note_idx=None,
    title_alpha=1.0,
    trail_alpha=1.0,
    helix_alpha=1.0,
    dot_alpha=1.0,
    dpoae_f1_alpha=0.0,
    dpoae_f2_alpha=0.0,
    dpoae_dp_alpha=0.0,
    dpoae_active_keys=None,
    dpoae_f1_hz=None,
    dpoae_f2_hz=None,
    pane_alpha=1.0,
    cam_dist=None,
    cam_zoom=1.0,
    fade_to_black=0.0,
    casing_alpha=0.0,
):
    """Adapts historical frame arguments using mutable facade dependencies."""

    if piano_kb_alpha is None:
        piano_kb_alpha = piano_alpha
    geometry = HelixGeometry(
        x=x,
        y=y,
        z=z,
        arc_length=t_id,
        cochlea_length_mm=namespace["HELIX_LEN"],
    )
    timeline = namespace["__TIMELINE"]
    state = FrameState(
        camera=CameraState(
            elevation=elev,
            azimuth=azim,
            distance=cam_dist,
            zoom=cam_zoom,
            limits=lims,
        ),
        phase_label=timeline.phase_at(frame_idx).name,
        phase_trail=tuple(phase_str),
        geometry=geometry,
        unfold_progress=unfold_t,
        alpha=AlphaState(
            helix=helix_alpha,
            pane=pane_alpha,
            title=title_alpha,
            trail=trail_alpha,
            dots=dot_alpha,
            casing=casing_alpha,
        ),
        hair_cell=HairCellModulation(
            appearance_progress=hair_t,
            micro_motion_frame=micro_frame,
        ),
        keyboard_alpha=piano_alpha,
        keyboard_background_alpha=piano_kb_alpha,
        active_note_index=piano_active_idx,
        tuning_curve_alpha=tune_alpha,
        afterglow_alpha=afterglow_alpha,
        afterglow_note_index=afterglow_note_idx,
        dpoae_f1_hz=dpoae_f1_hz,
        dpoae_f2_hz=dpoae_f2_hz,
        dpoae_f1_alpha=dpoae_f1_alpha,
        dpoae_f2_alpha=dpoae_f2_alpha,
        dpoae_dp_alpha=dpoae_dp_alpha,
        dpoae_active_keys=dpoae_active_keys,
        dpoae_detail_text="",
        credits_frame=None,
        outro_frame=None,
        fade_to_black=fade_to_black,
        overlay=namespace["phase_module"].resolve_overlay_state(
            namespace["__TIMELINE_SETTINGS"],
            timeline,
            frame_idx,
            unfold_t,
        ),
    )
    output_path = namespace["OUTPUT_DIR"] / f"frame_{frame_idx:04d}.png"
    namespace["__FRAME_RENDERER"].render(frame_idx, geometry, state, output_path)


# ── DPOAE audio note list (shared by SF2 and additive backends) ───────────────
# The canonical pure timeline builder pre-computes these legacy tuples.


# ── Audio synthesis ───────────────────────────────────────────────────────────


def generate_audio(output_path):
    """Render audio via FluidSynth/SF2 if available, otherwise additive synthesis."""
    global _fluidsynth, _SF2_READY

    def _load_fluidsynth():
        global _fluidsynth, _SF2_READY
        _fluidsynth = _try_load_fluidsynth()
        _SF2_READY = (_fluidsynth is not None) and SF2_PATH.exists()
        return _fluidsynth

    _audio_settings = _dataclass_replace(
        __TIMELINE_SETTINGS.audio,
        soundfont_path=str(SF2_PATH),
    )
    _AudioRenderer(
        soundfont=_SoundFontSynthesizer(
            _audio_settings,
            fluidsynth_loader=_load_fluidsynth,
        ),
        additive=_AdditiveSynthesizer(_audio_settings),
        prefer_soundfont=AUDIO_USE_SF2,
    ).render(__TIMELINE, Path(output_path))


def _generate_audio_sf2(output_path):
    """Render the canonical timeline through the extracted SoundFont backend."""
    global _fluidsynth, _SF2_READY
    if _fluidsynth is None:
        _fluidsynth = _try_load_fluidsynth()
    _SF2_READY = (_fluidsynth is not None) and SF2_PATH.exists()
    _audio_settings = _dataclass_replace(
        __TIMELINE_SETTINGS.audio,
        soundfont_path=str(SF2_PATH),
    )
    _SoundFontSynthesizer(
        _audio_settings,
        fluidsynth_loader=lambda: _fluidsynth,
    ).synthesize(__TIMELINE, Path(output_path))


def _generate_audio_additive(output_path):
    """Render the canonical timeline through the extracted additive backend."""
    _AdditiveSynthesizer(__TIMELINE_SETTINGS.audio).synthesize(
        __TIMELINE,
        Path(output_path),
    )


def try_load_fluidsynth_for(namespace):
    """Runs the historical loader through a facade namespace."""

    return namespace["_audio_try_load_fluidsynth"]()


def generate_audio_for(namespace, output_path):
    """Runs backend selection while observing mutable facade dependencies."""

    def load_fluidsynth():
        fluidsynth = namespace["_try_load_fluidsynth"]()
        namespace["_fluidsynth"] = fluidsynth
        namespace["_SF2_READY"] = fluidsynth is not None and namespace["SF2_PATH"].exists()
        return fluidsynth

    audio_settings = _dataclass_replace(
        namespace["__TIMELINE_SETTINGS"].audio,
        soundfont_path=str(namespace["SF2_PATH"]),
    )
    namespace["_AudioRenderer"](
        soundfont=namespace["_SoundFontSynthesizer"](
            audio_settings,
            fluidsynth_loader=load_fluidsynth,
        ),
        additive=namespace["_AdditiveSynthesizer"](audio_settings),
        prefer_soundfont=namespace["AUDIO_USE_SF2"],
    ).render(namespace["__TIMELINE"], Path(output_path))


def generate_audio_sf2_for(namespace, output_path):
    """Runs the SoundFont compatibility adapter through facade dependencies."""

    fluidsynth = namespace["_fluidsynth"]
    if fluidsynth is None:
        fluidsynth = namespace["_try_load_fluidsynth"]()
        namespace["_fluidsynth"] = fluidsynth
    namespace["_SF2_READY"] = fluidsynth is not None and namespace["SF2_PATH"].exists()
    audio_settings = _dataclass_replace(
        namespace["__TIMELINE_SETTINGS"].audio,
        soundfont_path=str(namespace["SF2_PATH"]),
    )
    namespace["_SoundFontSynthesizer"](
        audio_settings,
        fluidsynth_loader=lambda: namespace["_fluidsynth"],
    ).synthesize(namespace["__TIMELINE"], Path(output_path))


def generate_audio_additive_for(namespace, output_path):
    """Runs the additive compatibility adapter through facade dependencies."""

    namespace["_AdditiveSynthesizer"](namespace["__TIMELINE_SETTINGS"].audio).synthesize(
        namespace["__TIMELINE"],
        Path(output_path),
    )


# ── Main render loop ──────────────────────────────────────────────────────────


def __report_output(message, *, end="\n", flush=False):
    _report(message, end=end, flush=flush)


def __build_geometry(_settings):
    x_h, y_h, z_h, t_id = build_helix()
    return HelixGeometry(
        x=x_h,
        y=y_h,
        z=z_h,
        arc_length=t_id,
        cochlea_length_mm=HELIX_LEN,
    )


class __CompatibilityAudioRenderer:
    def render(self, _timeline, output_path):
        generate_audio(output_path)


class __CompatibilityTimeline:
    def __init__(self):
        timeline = globals()["__TIMELINE"]
        self.fps = timeline.fps
        self.quick_demo = timeline.quick_demo
        self.slowdown = timeline.slowdown
        self.total_frames = TOTAL
        self.phases = timeline.phases
        self.note_events = timeline.note_events
        self.dpoae_visual_events = timeline.dpoae_visual_events
        self.audio_events = timeline.audio_events
        self.phase_groups = dict(timeline.phase_groups)
        if PHASE_GROUP_NAME is not None and FRAME_START is not None and FRAME_END is not None:
            self.phase_groups[PHASE_GROUP_NAME] = (
                FRAME_START,
                FRAME_END,
            )

    def to_legacy_dict(self):
        return globals()["__TIMELINE"].to_legacy_dict()


class _NamespaceCompatibilityTimeline:
    """Exposes legacy timeline values from a facade namespace."""

    def __init__(self, namespace):
        timeline = namespace["__TIMELINE"]
        self._timeline = timeline
        self.fps = timeline.fps
        self.quick_demo = timeline.quick_demo
        self.slowdown = timeline.slowdown
        self.total_frames = namespace["TOTAL"]
        self.phases = timeline.phases
        self.note_events = timeline.note_events
        self.dpoae_visual_events = timeline.dpoae_visual_events
        self.audio_events = timeline.audio_events
        self.phase_groups = dict(timeline.phase_groups)
        phase_group_name = namespace["PHASE_GROUP_NAME"]
        frame_start = namespace["FRAME_START"]
        frame_end = namespace["FRAME_END"]
        if phase_group_name is not None and frame_start is not None and frame_end is not None:
            self.phase_groups[phase_group_name] = (frame_start, frame_end)

    def to_legacy_dict(self):
        """Returns the exact legacy timeline dictionary."""

        return self._timeline.to_legacy_dict()


def create_orchestrator(settings, *, reporter):
    """Creates the normal CLI orchestrator from the prepared compatibility runtime."""

    timeline = __CompatibilityTimeline()
    return _RenderOrchestrator(
        settings=settings,
        timeline=timeline,
        path_factory=_OutputPathFactory(settings, time),
        geometry_builder=__build_geometry,
        state_resolver=phase_module.PhaseStateResolver(
            __TIMELINE_SETTINGS,
            __TIMELINE,
        ),
        frame_renderer=__FRAME_RENDERER,
        audio_renderer=__CompatibilityAudioRenderer(),
        video_encoder=_VideoEncoder(
            runner=lambda command: subprocess.run(
                command,
                capture_output=True,
                text=True,
            )
        ),
        clock=time,
        reporter=reporter,
    )


def create_legacy_orchestrator(namespace):
    """Creates an orchestrator that observes mutable root-facade overrides."""

    timeline_settings = namespace["__TIMELINE_SETTINGS"]
    rendering = _dataclass_replace(
        timeline_settings.rendering,
        output_dir=namespace["OUTPUT_DIR"],
        output_av_dir=namespace["OUTPUT_AV_DIR"],
    )
    settings = _dataclass_replace(timeline_settings, rendering=rendering)
    timeline = _NamespaceCompatibilityTimeline(namespace)

    def build_geometry(_settings):
        x_h, y_h, z_h, t_id = namespace["build_helix"]()
        return HelixGeometry(
            x=x_h,
            y=y_h,
            z=z_h,
            arc_length=t_id,
            cochlea_length_mm=namespace["HELIX_LEN"],
        )

    class CompatibilityAudioRenderer:
        def render(self, _timeline, output_path):
            namespace["generate_audio"](output_path)

    return namespace["_RenderOrchestrator"](
        settings=settings,
        timeline=timeline,
        path_factory=namespace["_OutputPathFactory"](settings, namespace["time"]),
        geometry_builder=build_geometry,
        state_resolver=namespace["phase_module"].PhaseStateResolver(
            timeline_settings,
            namespace["__TIMELINE"],
        ),
        frame_renderer=namespace["__FRAME_RENDERER"],
        audio_renderer=CompatibilityAudioRenderer(),
        video_encoder=namespace["_VideoEncoder"](
            runner=lambda command: namespace["subprocess"].run(
                command,
                capture_output=True,
                text=True,
            )
        ),
        clock=namespace["time"],
        reporter=__report_output,
    )


def __build_render_orchestrator():
    rendering = _dataclass_replace(
        __TIMELINE_SETTINGS.rendering,
        output_dir=OUTPUT_DIR,
        output_av_dir=OUTPUT_AV_DIR,
    )
    settings = _dataclass_replace(__TIMELINE_SETTINGS, rendering=rendering)
    timeline = __CompatibilityTimeline()
    return _RenderOrchestrator(
        settings=settings,
        timeline=timeline,
        path_factory=_OutputPathFactory(settings, time),
        geometry_builder=__build_geometry,
        state_resolver=phase_module.PhaseStateResolver(
            __TIMELINE_SETTINGS,
            __TIMELINE,
        ),
        frame_renderer=__FRAME_RENDERER,
        audio_renderer=__CompatibilityAudioRenderer(),
        video_encoder=_VideoEncoder(
            runner=lambda command: subprocess.run(
                command,
                capture_output=True,
                text=True,
            )
        ),
        clock=time,
        reporter=__report_output,
    )


def legacy_main(namespace):
    """Executes the historical ``main()`` contract using facade globals."""

    phase_group_name = namespace["PHASE_GROUP_NAME"]
    frame_start = namespace["FRAME_START"]
    frame_end = namespace["FRAME_END"]
    resume_from_frame = namespace["RESUME_FROM_FRAME"]
    if phase_group_name is not None:
        request = _RenderRequest(
            mode=_RenderMode.PHASE,
            phase_group=phase_group_name,
            resume_from_frame=resume_from_frame,
            melody_name=namespace["cfg"].MELODY_NAME,
            all_phase_titles=True,
        )
    elif frame_start is not None or frame_end is not None:
        request = _RenderRequest(
            mode=_RenderMode.RANGE,
            frame_range=(
                frame_start if frame_start is not None else 0,
                frame_end if frame_end is not None else namespace["TOTAL"] - 1,
            ),
            resume_from_frame=resume_from_frame,
            melody_name=namespace["cfg"].MELODY_NAME,
            all_phase_titles=True,
        )
    else:
        request = _RenderRequest(
            mode=_RenderMode.FULL,
            resume_from_frame=resume_from_frame,
            melody_name=namespace["cfg"].MELODY_NAME,
        )
    try:
        namespace["__build_render_orchestrator"]().execute(request)
    except namespace["_VideoEncodingError"] as exc:
        if exc.returncode is None:
            raise
        __report_compatibility_encoding_error(exc)


def __report_compatibility_encoding_error(error):
    if error.display_command is not None:
        __report_output("  FFmpeg error (silent):")
        __report_output(f"    {error.display_command}")
    else:
        __report_output("  FFmpeg error (audio mux):")
    __report_output(f"\n  FFmpeg stderr:\n{error.stderr_tail}\n")


def main():
    if PHASE_GROUP_NAME is not None:
        request = _RenderRequest(
            mode=_RenderMode.PHASE,
            phase_group=PHASE_GROUP_NAME,
            resume_from_frame=RESUME_FROM_FRAME,
            melody_name=cfg.MELODY_NAME,
            all_phase_titles=True,
        )
    elif FRAME_START is not None or FRAME_END is not None:
        request = _RenderRequest(
            mode=_RenderMode.RANGE,
            frame_range=(
                FRAME_START if FRAME_START is not None else 0,
                FRAME_END if FRAME_END is not None else TOTAL - 1,
            ),
            resume_from_frame=RESUME_FROM_FRAME,
            melody_name=cfg.MELODY_NAME,
            all_phase_titles=True,
        )
    else:
        request = _RenderRequest(
            mode=_RenderMode.FULL,
            resume_from_frame=RESUME_FROM_FRAME,
            melody_name=cfg.MELODY_NAME,
        )
    try:
        __build_render_orchestrator().execute(request)
    except _VideoEncodingError as exc:
        if exc.returncode is None:
            raise
        __report_compatibility_encoding_error(exc)


def _build_phase_timeline():
    """Returns the canonical timeline in the legacy JSON-compatible shape."""
    return __TIMELINE.to_legacy_dict()


def _export_phase_timeline(path: Path) -> Path:
    """Writes the legacy-compatible phase timeline JSON to ``path``."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(_build_phase_timeline(), indent=2), encoding="utf-8")
    except OSError as exc:
        raise timeline_module.TimelineExportError(
            f"Unable to export phase timeline to {path}"
        ) from exc
    return path


# Explicit compatibility surface. Legacy callers and the facades read these module
# attributes, including historical underscore-prefixed names, so they are exported
# deliberately.
# fmt: off
__all__ = [
    "AUDIO_ATTACK_S", "AUDIO_DECAY_S", "AUDIO_HARMONICS", "AUDIO_HARMONIC_DECAY",
    "AUDIO_MASTER_VOL", "AUDIO_RELEASE_DECAY_EXP", "AUDIO_RELEASE_S", "AUDIO_SAMPLE_RATE",
    "AUDIO_SUSTAIN_LEVEL", "AUDIO_USE_SF2", "AX_RECT", "AZIM_SIDE", "AZIM_TOP", "BG",
    "BYLINE_TEXT", "CMAP", "COL_APEX", "COL_BASE", "COL_TEXT_PRIMARY", "COL_TEXT_SECONDARY",
    "CREDITS_BODY_TOP_Y", "CREDITS_FONT_BODY", "CREDITS_FONT_SECTION", "CREDITS_FONT_TITLE",
    "CREDITS_INDENT_X", "CREDITS_LINE_SPACING", "CREDITS_TOP_Y", "DOT_SIZE", "DPI", "ELEV_SIDE",
    "ELEV_TOP", "ENABLE_AXIS_REVEAL", "EXCITATION_COLS", "EXCITATION_FREQS", "EXCITATION_NAMES",
    "FIGSIZE", "FONT_BADGE", "FONT_LEGEND", "FONT_STAMP", "FONT_SUBTITLE", "FONT_TITLE", "FPS",
    "FRAME_END", "FRAME_START", "FREQ_LABEL_USE_K", "FREQ_MIN_GAP_MM", "FREQ_TICKS_HZ",
    "GLOW_ALPHA", "GLOW_LW", "GREENWOOD_LABEL_Y_FIG", "HAIR_CELL_BRISTLES", "HAIR_CELL_COL",
    "HAIR_CELL_H_FIG", "HAIR_CELL_LW", "HAIR_CELL_N", "HAIR_CELL_SPREAD", "HAIR_CELL_STAIRCASE",
    "HAIR_MICRO_AMP_H", "HAIR_MICRO_AMP_X", "HAIR_MICRO_K", "HAIR_MICRO_OMEGA",
    "HC_HEIGHT_MULT", "HC_SWAY_MULT", "HELIX_H", "HELIX_LEN", "HELIX_R0", "HELIX_REXP",
    "HELIX_RMIN", "HELIX_VIEW_DIST", "HELIX_ZOOM", "JIGGLE_AZIM_AMP", "JIGGLE_ELEV_AMP",
    "JIGGLE_SPEED", "LEGEND_Y_APEX", "LEGEND_Y_BASE", "LIM_HELIX", "LIM_LINE",
    "LIM_LINE_STRETCHED", "LINE_STRETCH_FACTOR", "LINE_STRETCH_LEFT_FIG",
    "LINE_STRETCH_RIGHT_FIG", "LINE_VIEW_DIST", "LINE_ZOOM", "MM_LABEL_Y_FIG", "NUM_TURNS",
    "N_HELIX", "N_SEGMENTS", "OUTPUT_AV_DIR", "OUTPUT_DIR", "OUTPUT_VIDEO_PATH",
    "PHASE_GROUP_NAME", "PHASE_PIANO_FADEIN_S", "PIANO_BLACK_COL", "PIANO_BLACK_H_FRAC",
    "PIANO_EDGE_COL", "PIANO_GLOW_ALPHA", "PIANO_KEY_H_FIG", "PIANO_NOTE_PLAY_S",
    "PIANO_SF2_CREDIT", "PIANO_WHITE_COL", "PIANO_Y_FIG", "QUICK_DEMO", "RESUME_FROM_FRAME",
    "RULER_TICK_H_FIG", "SF2_BANK", "SF2_PATH", "SF2_PRESET", "TC_AFTERGLOW_ALPHA",
    "TC_FILL_ALPHA", "TC_GLOW_MULT", "TC_LINE_ALPHA", "TC_ODE_ACTIVE_GAIN",
    "TC_ODE_ACTIVE_SIGMA", "TC_ODE_Q_PASSIVE", "TC_PEAK_LOUD_HF_FIG", "TC_PEAK_LOUD_LF_FIG",
    "TC_PEAK_SOFT_HF_FIG", "TC_PEAK_SOFT_LF_FIG", "TC_SHAPE_EXAG", "TC_SIGMA_LOUD_APICAL_HF",
    "TC_SIGMA_LOUD_APICAL_LF", "TC_SIGMA_LOUD_BASAL_HF", "TC_SIGMA_LOUD_BASAL_LF",
    "TC_SIGMA_SOFT_APICAL_HF", "TC_SIGMA_SOFT_APICAL_LF", "TC_SIGMA_SOFT_BASAL_HF",
    "TC_SIGMA_SOFT_BASAL_LF", "TC_TAIL_THRESH", "TC_USE_ODE", "TEXT_Y_BADGE", "TEXT_Y_BYLINE",
    "TEXT_Y_FORMULA", "TEXT_Y_GREENWOOD", "TEXT_Y_TITLE", "TEXT_Y_TRAIL", "TIME_DATE_STR",
    "TITLE_COLOR", "TITLE_GLOW_COLOR", "TITLE_TEXT", "UNFOLD_PCT_END", "X_RULER_FADE_START",
    "X_RULER_LABEL_Y_FIG", "X_RULER_TICK_STEP", "_BLACK_KEYS", "_CASING_ALPHA", "_CASING_COL",
    "_CASING_LW_APEX", "_CASING_LW_BASE", "_CREDITS_PARAGRAPHS", "_EXCIT_MIDI",
    "_FREQ_TICKS_ACTIVE", "_HELIX_PAD", "_HELIX_R_MAX", "_KEY_FIGX", "_LEGEND_X", "_LINE_PAD",
    "_LINE_STRETCHED_X", "_MIDI_RANGE", "_N_CREDITS_PARAS", "_NamespaceCompatibilityTimeline",
    "_SF2_READY", "_WHITE_FIGX", "_WHITE_KEYS", "_WHITE_MASK", "_active_freq_ticks",
    "_band_arcs", "_band_colors", "_base_cmap", "_build_phase_timeline", "_cl", "_cur_para",
    "_export_phase_timeline", "_fluidsynth", "_format_freq", "_generate_audio_additive",
    "_generate_audio_sf2", "_greenwood_arc", "_midi_to_freq", "_n_bands", "_piano_mm_to_figx",
    "_qf", "_try_load_fluidsynth", "_video_prefix", "add_overlay", "build_helix",
    "create_legacy_orchestrator", "create_orchestrator", "draw_dpoae_curves",
    "draw_glowing_helix", "draw_piano_keyboard", "draw_tuning_curves", "generate_audio",
    "generate_audio_additive_for", "generate_audio_for", "generate_audio_sf2_for",
    "greenwood_to_mm", "legacy_main", "lerp", "lerp_lims", "main", "phase_t", "render_frame",
    "render_frame_for", "smoothstep", "style_3d", "try_load_fluidsynth_for", "unfold_helix",
]
# fmt: on
