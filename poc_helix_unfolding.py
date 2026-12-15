# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Legacy entry point and explicit import compatibility facade."""

import sys
from pathlib import Path

__SRC_ROOT = Path(__file__).resolve().parent / "src"
sys.path.insert(0, str(__SRC_ROOT))

from asa_35mm_of_music.cli import prepare_legacy_config, run

prepare_legacy_config(sys.argv[1:])

from asa_35mm_of_music import _legacy_compatibility as __compat

# Modules and dependency types remain available for historical monkeypatch callers.
cfg = __compat.cfg
geometry_module = __compat.geometry_module
math_utils_module = __compat.math_utils_module
phase_module = __compat.phase_module
timeline_module = __compat.timeline_module
subprocess = __compat.subprocess
time = __compat.time
_outro = __compat._outro
_AudioRenderer = __compat._AudioRenderer
_AdditiveSynthesizer = __compat._AdditiveSynthesizer
_SoundFontSynthesizer = __compat._SoundFontSynthesizer
_audio_try_load_fluidsynth = __compat._audio_try_load_fluidsynth
_OutputPathFactory = __compat._OutputPathFactory
_RenderOrchestrator = __compat._RenderOrchestrator
_VideoEncoder = __compat._VideoEncoder
_VideoEncodingError = __compat._VideoEncodingError
_PhaseStateResolver = __compat._PhaseStateResolver
_RenderMode = __compat._RenderMode
_RenderRequest = __compat._RenderRequest
__TIMELINE_SETTINGS = __compat.__TIMELINE_SETTINGS
__TIMELINE_SNAPSHOT = __compat.__TIMELINE_SNAPSHOT
__TIMELINE = __compat.__TIMELINE
__HELIX_ARTIST = __compat.__HELIX_ARTIST
__OVERLAY_ARTIST = __compat.__OVERLAY_ARTIST
__KEYBOARD_ARTIST = __compat.__KEYBOARD_ARTIST
__TUNING_CURVE_ARTIST = __compat.__TUNING_CURVE_ARTIST
__DPOAE_ARTIST = __compat.__DPOAE_ARTIST
__CREDITS_ARTIST = __compat.__CREDITS_ARTIST
__FRAME_RENDERER = __compat.__FRAME_RENDERER
__OVERLAY_HEADER_BASE_STATE = __compat.__OVERLAY_HEADER_BASE_STATE

AUDIO_ATTACK_S = __compat.AUDIO_ATTACK_S
AUDIO_DECAY_S = __compat.AUDIO_DECAY_S
AUDIO_HARMONICS = __compat.AUDIO_HARMONICS
AUDIO_HARMONIC_DECAY = __compat.AUDIO_HARMONIC_DECAY
AUDIO_MASTER_VOL = __compat.AUDIO_MASTER_VOL
AUDIO_RELEASE_DECAY_EXP = __compat.AUDIO_RELEASE_DECAY_EXP
AUDIO_RELEASE_S = __compat.AUDIO_RELEASE_S
AUDIO_SAMPLE_RATE = __compat.AUDIO_SAMPLE_RATE
AUDIO_SUSTAIN_LEVEL = __compat.AUDIO_SUSTAIN_LEVEL
AUDIO_USE_SF2 = __compat.AUDIO_USE_SF2
AX_RECT = __compat.AX_RECT
AZIM_SIDE = __compat.AZIM_SIDE
AZIM_TOP = __compat.AZIM_TOP
BG = __compat.BG
BYLINE_TEXT = __compat.BYLINE_TEXT
CMAP = __compat.CMAP
COL_APEX = __compat.COL_APEX
COL_BASE = __compat.COL_BASE
COL_TEXT_PRIMARY = __compat.COL_TEXT_PRIMARY
COL_TEXT_SECONDARY = __compat.COL_TEXT_SECONDARY
CREDITS_BODY_TOP_Y = __compat.CREDITS_BODY_TOP_Y
CREDITS_FONT_BODY = __compat.CREDITS_FONT_BODY
CREDITS_FONT_SECTION = __compat.CREDITS_FONT_SECTION
CREDITS_FONT_TITLE = __compat.CREDITS_FONT_TITLE
CREDITS_INDENT_X = __compat.CREDITS_INDENT_X
CREDITS_LINE_SPACING = __compat.CREDITS_LINE_SPACING
CREDITS_TOP_Y = __compat.CREDITS_TOP_Y
DOT_SIZE = __compat.DOT_SIZE
DPI = __compat.DPI
DPOAE_DP_COLOR = __compat.DPOAE_DP_COLOR
DPOAE_DP_FREQ = __compat.DPOAE_DP_FREQ
DPOAE_DP_GAIN = __compat.DPOAE_DP_GAIN
DPOAE_F1 = __compat.DPOAE_F1
DPOAE_F2 = __compat.DPOAE_F2
DPOAE_PAIR_DATA = __compat.DPOAE_PAIR_DATA
ELEV_SIDE = __compat.ELEV_SIDE
ELEV_TOP = __compat.ELEV_TOP
ENABLE_AXIS_REVEAL = __compat.ENABLE_AXIS_REVEAL
EXCITATION_COLS = __compat.EXCITATION_COLS
EXCITATION_FREQS = __compat.EXCITATION_FREQS
EXCITATION_NAMES = __compat.EXCITATION_NAMES
FIGSIZE = __compat.FIGSIZE
FONT_BADGE = __compat.FONT_BADGE
FONT_LEGEND = __compat.FONT_LEGEND
FONT_STAMP = __compat.FONT_STAMP
FONT_SUBTITLE = __compat.FONT_SUBTITLE
FONT_TITLE = __compat.FONT_TITLE
FPS = __compat.FPS
FRAME_END = __compat.FRAME_END
FRAME_START = __compat.FRAME_START
FREQ_LABEL_USE_K = __compat.FREQ_LABEL_USE_K
FREQ_MIN_GAP_MM = __compat.FREQ_MIN_GAP_MM
FREQ_TICKS_HZ = __compat.FREQ_TICKS_HZ
F_AFTERGLOW = __compat.F_AFTERGLOW
F_ANATOMY_PAUSE = __compat.F_ANATOMY_PAUSE
F_AXIS_GAP = __compat.F_AXIS_GAP
F_AXIS_GW_DELAY = __compat.F_AXIS_GW_DELAY
F_AXIS_LABEL = __compat.F_AXIS_LABEL
F_AXIS_REVEAL = __compat.F_AXIS_REVEAL
F_AXIS_SPINE_LEAD = __compat.F_AXIS_SPINE_LEAD
F_AXIS_TICK = __compat.F_AXIS_TICK
F_CREDITS = __compat.F_CREDITS
F_CREDITS_FINAL = __compat.F_CREDITS_FINAL
F_CREDITS_SCROLL = __compat.F_CREDITS_SCROLL
F_DOTS = __compat.F_DOTS
F_DPOAE = __compat.F_DPOAE
F_DPOAE_BOTH_FADEIN = __compat.F_DPOAE_BOTH_FADEIN
F_DPOAE_BOTH_STEADY = __compat.F_DPOAE_BOTH_STEADY
F_DPOAE_SUBGAP = __compat.F_DPOAE_SUBGAP
F_FADE_TO_BLACK = __compat.F_FADE_TO_BLACK
F_HAIR = __compat.F_HAIR
F_HELIX = __compat.F_HELIX
F_HOLD = __compat.F_HOLD
F_MICRO = __compat.F_MICRO
F_PIANO = __compat.F_PIANO
F_PIANO_A = __compat.F_PIANO_A
F_PIANO_B = __compat.F_PIANO_B
F_PIANO_FADEIN = __compat.F_PIANO_FADEIN
F_PIANO_KB_FADEIN = __compat.F_PIANO_KB_FADEIN
F_ROTATE = __compat.F_ROTATE
F_SIDE = __compat.F_SIDE
F_STRETCH = __compat.F_STRETCH
F_TITLE = __compat.F_TITLE
F_TRAIL = __compat.F_TRAIL
F_UNFOLD = __compat.F_UNFOLD
GLOW_ALPHA = __compat.GLOW_ALPHA
GLOW_LW = __compat.GLOW_LW
GREENWOOD_LABEL_Y_FIG = __compat.GREENWOOD_LABEL_Y_FIG
HAIR_CELL_BRISTLES = __compat.HAIR_CELL_BRISTLES
HAIR_CELL_COL = __compat.HAIR_CELL_COL
HAIR_CELL_H_FIG = __compat.HAIR_CELL_H_FIG
HAIR_CELL_LW = __compat.HAIR_CELL_LW
HAIR_CELL_N = __compat.HAIR_CELL_N
HAIR_CELL_SPREAD = __compat.HAIR_CELL_SPREAD
HAIR_CELL_STAIRCASE = __compat.HAIR_CELL_STAIRCASE
HAIR_MICRO_AMP_H = __compat.HAIR_MICRO_AMP_H
HAIR_MICRO_AMP_X = __compat.HAIR_MICRO_AMP_X
HAIR_MICRO_K = __compat.HAIR_MICRO_K
HAIR_MICRO_OMEGA = __compat.HAIR_MICRO_OMEGA
HC_HEIGHT_MULT = __compat.HC_HEIGHT_MULT
HC_SWAY_MULT = __compat.HC_SWAY_MULT
HELIX_H = __compat.HELIX_H
HELIX_LEN = __compat.HELIX_LEN
HELIX_R0 = __compat.HELIX_R0
HELIX_REXP = __compat.HELIX_REXP
HELIX_RMIN = __compat.HELIX_RMIN
HELIX_VIEW_DIST = __compat.HELIX_VIEW_DIST
HELIX_ZOOM = __compat.HELIX_ZOOM
JIGGLE_AZIM_AMP = __compat.JIGGLE_AZIM_AMP
JIGGLE_ELEV_AMP = __compat.JIGGLE_ELEV_AMP
JIGGLE_SPEED = __compat.JIGGLE_SPEED
LEGEND_Y_APEX = __compat.LEGEND_Y_APEX
LEGEND_Y_BASE = __compat.LEGEND_Y_BASE
LIM_HELIX = __compat.LIM_HELIX
LIM_LINE = __compat.LIM_LINE
LIM_LINE_STRETCHED = __compat.LIM_LINE_STRETCHED
LINE_STRETCH_FACTOR = __compat.LINE_STRETCH_FACTOR
LINE_STRETCH_LEFT_FIG = __compat.LINE_STRETCH_LEFT_FIG
LINE_STRETCH_RIGHT_FIG = __compat.LINE_STRETCH_RIGHT_FIG
LINE_VIEW_DIST = __compat.LINE_VIEW_DIST
LINE_ZOOM = __compat.LINE_ZOOM
MM_LABEL_Y_FIG = __compat.MM_LABEL_Y_FIG
NUM_TURNS = __compat.NUM_TURNS
N_HELIX = __compat.N_HELIX
N_INTRO = __compat.N_INTRO
N_SEGMENTS = __compat.N_SEGMENTS
OUTPUT_AV_DIR = __compat.OUTPUT_AV_DIR
OUTPUT_DIR = __compat.OUTPUT_DIR
OUTPUT_VIDEO_PATH = __compat.OUTPUT_VIDEO_PATH
P10_START = __compat.P10_START
P1B_START = __compat.P1B_START
P1C_START = __compat.P1C_START
P1D_START = __compat.P1D_START
P2_START = __compat.P2_START
P3_START = __compat.P3_START
P4_START = __compat.P4_START
P5_PAUSE = __compat.P5_PAUSE
P5_START = __compat.P5_START
P6_START = __compat.P6_START
P7B_START = __compat.P7B_START
P7_START = __compat.P7_START
P8_START = __compat.P8_START
P9_START = __compat.P9_START
PHASE_GROUP_NAME = __compat.PHASE_GROUP_NAME
PHASE_PIANO_FADEIN_S = __compat.PHASE_PIANO_FADEIN_S
PIANO_BLACK_COL = __compat.PIANO_BLACK_COL
PIANO_BLACK_H_FRAC = __compat.PIANO_BLACK_H_FRAC
PIANO_EDGE_COL = __compat.PIANO_EDGE_COL
PIANO_GLOW_ALPHA = __compat.PIANO_GLOW_ALPHA
PIANO_KB_DELAY_NOTES = __compat.PIANO_KB_DELAY_NOTES
PIANO_KEY_H_FIG = __compat.PIANO_KEY_H_FIG
PIANO_NOTE_PLAY = __compat.PIANO_NOTE_PLAY
PIANO_NOTE_PLAY_S = __compat.PIANO_NOTE_PLAY_S
PIANO_SF2_CREDIT = __compat.PIANO_SF2_CREDIT
PIANO_WHITE_COL = __compat.PIANO_WHITE_COL
PIANO_Y_FIG = __compat.PIANO_Y_FIG
QUICK_DEMO = __compat.QUICK_DEMO
RESUME_FROM_FRAME = __compat.RESUME_FROM_FRAME
RULER_TICK_H_FIG = __compat.RULER_TICK_H_FIG
SF2_BANK = __compat.SF2_BANK
SF2_PATH = __compat.SF2_PATH
SF2_PRESET = __compat.SF2_PRESET
TC_AFTERGLOW_ALPHA = __compat.TC_AFTERGLOW_ALPHA
TC_FILL_ALPHA = __compat.TC_FILL_ALPHA
TC_GLOW_MULT = __compat.TC_GLOW_MULT
TC_LINE_ALPHA = __compat.TC_LINE_ALPHA
TC_ODE_ACTIVE_GAIN = __compat.TC_ODE_ACTIVE_GAIN
TC_ODE_ACTIVE_SIGMA = __compat.TC_ODE_ACTIVE_SIGMA
TC_ODE_Q_PASSIVE = __compat.TC_ODE_Q_PASSIVE
TC_PEAK_LOUD_HF_FIG = __compat.TC_PEAK_LOUD_HF_FIG
TC_PEAK_LOUD_LF_FIG = __compat.TC_PEAK_LOUD_LF_FIG
TC_PEAK_SOFT_HF_FIG = __compat.TC_PEAK_SOFT_HF_FIG
TC_PEAK_SOFT_LF_FIG = __compat.TC_PEAK_SOFT_LF_FIG
TC_SHAPE_EXAG = __compat.TC_SHAPE_EXAG
TC_SIGMA_LOUD_APICAL_HF = __compat.TC_SIGMA_LOUD_APICAL_HF
TC_SIGMA_LOUD_APICAL_LF = __compat.TC_SIGMA_LOUD_APICAL_LF
TC_SIGMA_LOUD_BASAL_HF = __compat.TC_SIGMA_LOUD_BASAL_HF
TC_SIGMA_LOUD_BASAL_LF = __compat.TC_SIGMA_LOUD_BASAL_LF
TC_SIGMA_SOFT_APICAL_HF = __compat.TC_SIGMA_SOFT_APICAL_HF
TC_SIGMA_SOFT_APICAL_LF = __compat.TC_SIGMA_SOFT_APICAL_LF
TC_SIGMA_SOFT_BASAL_HF = __compat.TC_SIGMA_SOFT_BASAL_HF
TC_SIGMA_SOFT_BASAL_LF = __compat.TC_SIGMA_SOFT_BASAL_LF
TC_TAIL_THRESH = __compat.TC_TAIL_THRESH
TC_USE_ODE = __compat.TC_USE_ODE
TEXT_Y_BADGE = __compat.TEXT_Y_BADGE
TEXT_Y_BYLINE = __compat.TEXT_Y_BYLINE
TEXT_Y_FORMULA = __compat.TEXT_Y_FORMULA
TEXT_Y_GREENWOOD = __compat.TEXT_Y_GREENWOOD
TEXT_Y_TITLE = __compat.TEXT_Y_TITLE
TEXT_Y_TRAIL = __compat.TEXT_Y_TRAIL
TIME_DATE_STR = __compat.TIME_DATE_STR
TITLE_COLOR = __compat.TITLE_COLOR
TITLE_GLOW_COLOR = __compat.TITLE_GLOW_COLOR
TITLE_TEXT = __compat.TITLE_TEXT
TOTAL = __compat.TOTAL
UNFOLD_PCT_END = __compat.UNFOLD_PCT_END
X_RULER_FADE_START = __compat.X_RULER_FADE_START
X_RULER_LABEL_Y_FIG = __compat.X_RULER_LABEL_Y_FIG
X_RULER_TICK_STEP = __compat.X_RULER_TICK_STEP
_BLACK_KEYS = __compat._BLACK_KEYS
_CASING_ALPHA = __compat._CASING_ALPHA
_CASING_COL = __compat._CASING_COL
_CASING_LW_APEX = __compat._CASING_LW_APEX
_CASING_LW_BASE = __compat._CASING_LW_BASE
_CREDITS_PARAGRAPHS = __compat._CREDITS_PARAGRAPHS
_DPOAE_AUDIO_NOTES = __compat._DPOAE_AUDIO_NOTES
_DPOAE_EVENTS = __compat._DPOAE_EVENTS
_EXCIT_MIDI = __compat._EXCIT_MIDI
_FREQ_TICKS_ACTIVE = __compat._FREQ_TICKS_ACTIVE
_HELIX_PAD = __compat._HELIX_PAD
_HELIX_R_MAX = __compat._HELIX_R_MAX
_KEY_FIGX = __compat._KEY_FIGX
_LEGEND_X = __compat._LEGEND_X
_LINE_PAD = __compat._LINE_PAD
_LINE_STRETCHED_X = __compat._LINE_STRETCHED_X
_MIDI_RANGE = __compat._MIDI_RANGE
_N_CREDITS_PARAS = __compat._N_CREDITS_PARAS
_N_HZ_REVEAL = __compat._N_HZ_REVEAL
_N_MM_REVEAL = __compat._N_MM_REVEAL
_PHASE_DURATIONS = __compat._PHASE_DURATIONS
_PIANO_NOTE_STARTS = __compat._PIANO_NOTE_STARTS
_SF2_READY = __compat._SF2_READY
_WHITE_FIGX = __compat._WHITE_FIGX
_WHITE_KEYS = __compat._WHITE_KEYS
_WHITE_MASK = __compat._WHITE_MASK
_band_arcs = __compat._band_arcs
_band_colors = __compat._band_colors
_base = __compat._base
_base_cmap = __compat._base_cmap
_cl = __compat._cl
_col_f1 = __compat._col_f1
_col_f2 = __compat._col_f2
_combined_frm = __compat._combined_frm
_cur_para = __compat._cur_para
_dp_delay_frm = __compat._dp_delay_frm
_dp_freq = __compat._dp_freq
_dp_frm = __compat._dp_frm
_dp_vel = __compat._dp_vel
_dpr = __compat._dpr
_dpt = __compat._dpt
_dtmpl = __compat._dtmpl
_dur = __compat._dur
_f1_midi = __compat._f1_midi
_f1_solo = __compat._f1_solo
_f1end = __compat._f1end
_f1r = __compat._f1r
_f1t = __compat._f1t
_f2_midi = __compat._f2_midi
_f2_solo = __compat._f2_solo
_f2r = __compat._f2r
_f2t = __compat._f2t
_fluidsynth = __compat._fluidsynth
_fmt = __compat._fmt
_gap1end = __compat._gap1end
_gap2end = __compat._gap2end
_half_mm_r = __compat._half_mm_r
_keys_map = __compat._keys_map
_kid = __compat._kid
_n_bands = __compat._n_bands
_name = __compat._name
_nf = __compat._nf
_ns = __compat._ns
_off = __compat._off
_offset = __compat._offset
_onset_frm = __compat._onset_frm
_pair_gap = __compat._pair_gap
_pair_off = __compat._pair_off
_pd = __compat._pd
_per_pair = __compat._per_pair
_pf0 = __compat._pf0
_rep = __compat._rep
_rf = __compat._rf
_single = __compat._single
_starts = __compat._starts
_sub_template = __compat._sub_template
_video_prefix = __compat._video_prefix


def _greenwood_arc(f):
    """Returns the legacy Greenwood arc fraction for a frequency."""

    return math_utils_module.greenwood_arc(f)


def _try_load_fluidsynth():
    """Loads FluidSynth through the compatibility dependency hook."""

    return __compat.try_load_fluidsynth_for(globals())


def _qf(seconds):
    """Converts seconds into legacy timeline frames."""

    return timeline_module.quantize_frames(seconds, __TIMELINE_SETTINGS)


def smoothstep(t):
    """Applies the legacy scalar or vector smoothstep easing."""

    return math_utils_module.smoothstep(t)


def phase_t(frame, start, length):
    """Returns smooth phase progress clamped to the unit interval."""

    return math_utils_module.phase_progress(frame, start, length)


def lerp(a, b, t):
    """Linearly interpolates legacy values."""

    return math_utils_module.lerp(a, b, t)


def lerp_lims(la, lb, t):
    """Interpolates two legacy axis-limit mappings."""

    return __compat.lerp_lims(la, lb, t)


def greenwood_to_mm(freq):
    """Maps frequency in hertz to the unfolded cochlear position."""

    return math_utils_module.greenwood_to_mm(freq, HELIX_LEN)


def _piano_mm_to_figx(x_mm):
    """Maps cochlear millimetres to the legacy figure-x coordinate."""

    return __compat._piano_mm_to_figx(x_mm)


def _midi_to_freq(midi_note):
    """Maps a MIDI note number to frequency in hertz."""

    return math_utils_module.midi_to_frequency(midi_note)


def _format_freq(f):
    """Formats a frequency using the configured legacy style."""

    return math_utils_module.format_frequency(f, FREQ_LABEL_USE_K)


def _active_freq_ticks():
    """Returns the compatibility-filtered frequency tick sequence."""

    return __compat._active_freq_ticks()


def build_helix(n=N_HELIX):
    """Builds legacy tuple-form helix geometry."""

    return __compat.build_helix(n)


def unfold_helix(x_h, y_h, z_h, progress):
    """Unfolds tuple-form legacy helix coordinates."""

    return __compat.unfold_helix(x_h, y_h, z_h, progress)


def draw_glowing_helix(ax, x, y, z, t_id, glow_alpha_scale=1.0,
                       casing_alpha=0.0):
    """Delegates legacy helix glow drawing to the extracted artist."""

    return __HELIX_ARTIST.draw_glow(
        ax,
        x,
        y,
        z,
        t_id,
        glow_alpha_scale=glow_alpha_scale,
        casing_alpha=casing_alpha,
    )


def style_3d(ax, lims, elev, azim, pane_alpha=1.0, zoom=1.0):
    """Delegates legacy 3-D axes styling to the extracted artist."""

    return __HELIX_ARTIST.style_axes(
        ax,
        lims,
        elev,
        azim,
        pane_alpha=pane_alpha,
        zoom=zoom,
    )


def add_overlay(fig, ax, frame_idx, phase_str,
                title_alpha=1.0, trail_alpha=1.0, helix_alpha=1.0, dot_alpha=1.0):
    """Delegates legacy overlay adaptation to the compatibility snapshot."""

    return __compat.add_overlay(
        fig,
        ax,
        frame_idx,
        phase_str,
        title_alpha=title_alpha,
        trail_alpha=trail_alpha,
        helix_alpha=helix_alpha,
        dot_alpha=dot_alpha,
    )


def draw_piano_keyboard(fig, alpha, active_freq_idx=None, dpoae_active_keys=None,
                        kb_alpha=None):
    """Delegates the legacy keyboard adapter to the extracted artist."""

    return __KEYBOARD_ARTIST.draw_keyboard(
        fig,
        alpha,
        active_freq_idx=active_freq_idx,
        dpoae_active_keys=dpoae_active_keys,
        kb_alpha=kb_alpha,
    )


def draw_tuning_curves(fig, freq_hz, line_y_fig, tune_alpha, note_col,
                       show_labels=True):
    """Delegates the legacy tuning-curve adapter to the extracted artist."""

    return __TUNING_CURVE_ARTIST.draw_curve(
        fig,
        freq_hz,
        line_y_fig,
        tune_alpha,
        note_col,
        show_labels=show_labels,
    )


def draw_dpoae_curves(fig, line_y_fig, f1_alpha, f2_alpha, dp_alpha,
                      dpoae_f1=None, dpoae_f2=None):
    """Delegates the legacy DPOAE adapter to the extracted artist."""

    return __DPOAE_ARTIST.draw_curves(
        fig,
        line_y_fig,
        f1_alpha,
        f2_alpha,
        dp_alpha,
        dpoae_f1=dpoae_f1,
        dpoae_f2=dpoae_f2,
    )


def render_frame(frame_idx, x, y, z, t_id,
                 elev, azim, lims, phase_str, unfold_t=0.0, hair_t=0.0,
                 micro_frame=0,
                 piano_alpha=0.0, piano_kb_alpha=None, piano_active_idx=None,
                 tune_alpha=0.0,
                 afterglow_alpha=0.0, afterglow_note_idx=None,
                 title_alpha=1.0, trail_alpha=1.0, helix_alpha=1.0, dot_alpha=1.0,
                 dpoae_f1_alpha=0.0, dpoae_f2_alpha=0.0, dpoae_dp_alpha=0.0,
                 dpoae_active_keys=None,
                 dpoae_f1_hz=None, dpoae_f2_hz=None,
                 pane_alpha=1.0, cam_dist=None, cam_zoom=1.0,
                 fade_to_black=0.0,
                 casing_alpha=0.0):
    """Adapts historical frame arguments to the state-driven renderer."""

    return __compat.render_frame_for(
        globals(), frame_idx, x, y, z, t_id, elev, azim, lims, phase_str,
        unfold_t=unfold_t,
        hair_t=hair_t,
        micro_frame=micro_frame,
        piano_alpha=piano_alpha,
        piano_kb_alpha=piano_kb_alpha,
        piano_active_idx=piano_active_idx,
        tune_alpha=tune_alpha,
        afterglow_alpha=afterglow_alpha,
        afterglow_note_idx=afterglow_note_idx,
        title_alpha=title_alpha,
        trail_alpha=trail_alpha,
        helix_alpha=helix_alpha,
        dot_alpha=dot_alpha,
        dpoae_f1_alpha=dpoae_f1_alpha,
        dpoae_f2_alpha=dpoae_f2_alpha,
        dpoae_dp_alpha=dpoae_dp_alpha,
        dpoae_active_keys=dpoae_active_keys,
        dpoae_f1_hz=dpoae_f1_hz,
        dpoae_f2_hz=dpoae_f2_hz,
        pane_alpha=pane_alpha,
        cam_dist=cam_dist,
        cam_zoom=cam_zoom,
        fade_to_black=fade_to_black,
        casing_alpha=casing_alpha,
    )


def generate_audio(output_path):
    """Renders audio through mutable legacy backend dependencies."""

    return __compat.generate_audio_for(globals(), output_path)


def _generate_audio_sf2(output_path):
    """Renders SoundFont audio through mutable legacy dependencies."""

    return __compat.generate_audio_sf2_for(globals(), output_path)


def _generate_audio_additive(output_path):
    """Renders additive audio through mutable legacy dependencies."""

    return __compat.generate_audio_additive_for(globals(), output_path)


def __build_render_orchestrator():
    """Creates a compatibility orchestrator from current facade globals."""

    return __compat.create_legacy_orchestrator(globals())


def main():
    """Executes the historical import-callable render entry point."""

    return __compat.legacy_main(globals())


def _build_phase_timeline():
    """Returns the canonical timeline in the legacy dictionary shape."""

    return __TIMELINE.to_legacy_dict()


def _export_phase_timeline(path: Path) -> Path:
    """Writes the canonical legacy timeline to a JSON file."""

    return __compat._export_phase_timeline(path)


if __name__ == "__main__":
    raise SystemExit(run())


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
    "CREDITS_INDENT_X", "CREDITS_LINE_SPACING", "CREDITS_TOP_Y", "DOT_SIZE", "DPI",
    "DPOAE_DP_COLOR", "DPOAE_DP_FREQ", "DPOAE_DP_GAIN", "DPOAE_F1", "DPOAE_F2",
    "DPOAE_PAIR_DATA", "ELEV_SIDE", "ELEV_TOP", "ENABLE_AXIS_REVEAL", "EXCITATION_COLS",
    "EXCITATION_FREQS", "EXCITATION_NAMES", "FIGSIZE", "FONT_BADGE", "FONT_LEGEND",
    "FONT_STAMP", "FONT_SUBTITLE", "FONT_TITLE", "FPS", "FRAME_END", "FRAME_START",
    "FREQ_LABEL_USE_K", "FREQ_MIN_GAP_MM", "FREQ_TICKS_HZ", "F_AFTERGLOW", "F_ANATOMY_PAUSE",
    "F_AXIS_GAP", "F_AXIS_GW_DELAY", "F_AXIS_LABEL", "F_AXIS_REVEAL", "F_AXIS_SPINE_LEAD",
    "F_AXIS_TICK", "F_CREDITS", "F_CREDITS_FINAL", "F_CREDITS_SCROLL", "F_DOTS", "F_DPOAE",
    "F_DPOAE_BOTH_FADEIN", "F_DPOAE_BOTH_STEADY", "F_DPOAE_SUBGAP", "F_FADE_TO_BLACK", "F_HAIR",
    "F_HELIX", "F_HOLD", "F_MICRO", "F_PIANO", "F_PIANO_A", "F_PIANO_B", "F_PIANO_FADEIN",
    "F_PIANO_KB_FADEIN", "F_ROTATE", "F_SIDE", "F_STRETCH", "F_TITLE", "F_TRAIL", "F_UNFOLD",
    "GLOW_ALPHA", "GLOW_LW", "GREENWOOD_LABEL_Y_FIG", "HAIR_CELL_BRISTLES", "HAIR_CELL_COL",
    "HAIR_CELL_H_FIG", "HAIR_CELL_LW", "HAIR_CELL_N", "HAIR_CELL_SPREAD", "HAIR_CELL_STAIRCASE",
    "HAIR_MICRO_AMP_H", "HAIR_MICRO_AMP_X", "HAIR_MICRO_K", "HAIR_MICRO_OMEGA",
    "HC_HEIGHT_MULT", "HC_SWAY_MULT", "HELIX_H", "HELIX_LEN", "HELIX_R0", "HELIX_REXP",
    "HELIX_RMIN", "HELIX_VIEW_DIST", "HELIX_ZOOM", "JIGGLE_AZIM_AMP", "JIGGLE_ELEV_AMP",
    "JIGGLE_SPEED", "LEGEND_Y_APEX", "LEGEND_Y_BASE", "LIM_HELIX", "LIM_LINE",
    "LIM_LINE_STRETCHED", "LINE_STRETCH_FACTOR", "LINE_STRETCH_LEFT_FIG",
    "LINE_STRETCH_RIGHT_FIG", "LINE_VIEW_DIST", "LINE_ZOOM", "MM_LABEL_Y_FIG", "NUM_TURNS",
    "N_HELIX", "N_INTRO", "N_SEGMENTS", "OUTPUT_AV_DIR", "OUTPUT_DIR", "OUTPUT_VIDEO_PATH",
    "P10_START", "P1B_START", "P1C_START", "P1D_START", "P2_START", "P3_START", "P4_START",
    "P5_PAUSE", "P5_START", "P6_START", "P7B_START", "P7_START", "P8_START", "P9_START",
    "PHASE_GROUP_NAME", "PHASE_PIANO_FADEIN_S", "PIANO_BLACK_COL", "PIANO_BLACK_H_FRAC",
    "PIANO_EDGE_COL", "PIANO_GLOW_ALPHA", "PIANO_KB_DELAY_NOTES", "PIANO_KEY_H_FIG",
    "PIANO_NOTE_PLAY", "PIANO_NOTE_PLAY_S", "PIANO_SF2_CREDIT", "PIANO_WHITE_COL",
    "PIANO_Y_FIG", "QUICK_DEMO", "RESUME_FROM_FRAME", "RULER_TICK_H_FIG", "SF2_BANK",
    "SF2_PATH", "SF2_PRESET", "TC_AFTERGLOW_ALPHA", "TC_FILL_ALPHA", "TC_GLOW_MULT",
    "TC_LINE_ALPHA", "TC_ODE_ACTIVE_GAIN", "TC_ODE_ACTIVE_SIGMA", "TC_ODE_Q_PASSIVE",
    "TC_PEAK_LOUD_HF_FIG", "TC_PEAK_LOUD_LF_FIG", "TC_PEAK_SOFT_HF_FIG", "TC_PEAK_SOFT_LF_FIG",
    "TC_SHAPE_EXAG", "TC_SIGMA_LOUD_APICAL_HF", "TC_SIGMA_LOUD_APICAL_LF",
    "TC_SIGMA_LOUD_BASAL_HF", "TC_SIGMA_LOUD_BASAL_LF", "TC_SIGMA_SOFT_APICAL_HF",
    "TC_SIGMA_SOFT_APICAL_LF", "TC_SIGMA_SOFT_BASAL_HF", "TC_SIGMA_SOFT_BASAL_LF",
    "TC_TAIL_THRESH", "TC_USE_ODE", "TEXT_Y_BADGE", "TEXT_Y_BYLINE", "TEXT_Y_FORMULA",
    "TEXT_Y_GREENWOOD", "TEXT_Y_TITLE", "TEXT_Y_TRAIL", "TIME_DATE_STR", "TITLE_COLOR",
    "TITLE_GLOW_COLOR", "TITLE_TEXT", "TOTAL", "UNFOLD_PCT_END", "X_RULER_FADE_START",
    "X_RULER_LABEL_Y_FIG", "X_RULER_TICK_STEP", "_AdditiveSynthesizer", "_AudioRenderer",
    "_BLACK_KEYS", "_CASING_ALPHA", "_CASING_COL", "_CASING_LW_APEX", "_CASING_LW_BASE",
    "_CREDITS_PARAGRAPHS", "_DPOAE_AUDIO_NOTES", "_DPOAE_EVENTS", "_EXCIT_MIDI",
    "_FREQ_TICKS_ACTIVE", "_HELIX_PAD", "_HELIX_R_MAX", "_KEY_FIGX", "_LEGEND_X", "_LINE_PAD",
    "_LINE_STRETCHED_X", "_MIDI_RANGE", "_N_CREDITS_PARAS", "_N_HZ_REVEAL", "_N_MM_REVEAL",
    "_OutputPathFactory", "_PHASE_DURATIONS", "_PIANO_NOTE_STARTS", "_PhaseStateResolver",
    "_RenderMode", "_RenderOrchestrator", "_RenderRequest", "_SF2_READY",
    "_SoundFontSynthesizer", "_VideoEncoder", "_VideoEncodingError", "_WHITE_FIGX",
    "_WHITE_KEYS", "_WHITE_MASK", "_active_freq_ticks", "_audio_try_load_fluidsynth",
    "_band_arcs", "_band_colors", "_base", "_base_cmap", "_build_phase_timeline", "_cl",
    "_col_f1", "_col_f2", "_combined_frm", "_cur_para", "_dp_delay_frm", "_dp_freq", "_dp_frm",
    "_dp_vel", "_dpr", "_dpt", "_dtmpl", "_dur", "_export_phase_timeline", "_f1_midi",
    "_f1_solo", "_f1end", "_f1r", "_f1t", "_f2_midi", "_f2_solo", "_f2r", "_f2t", "_fluidsynth",
    "_fmt", "_format_freq", "_gap1end", "_gap2end", "_generate_audio_additive",
    "_generate_audio_sf2", "_greenwood_arc", "_half_mm_r", "_keys_map", "_kid", "_midi_to_freq",
    "_n_bands", "_name", "_nf", "_ns", "_off", "_offset", "_onset_frm", "_outro", "_pair_gap",
    "_pair_off", "_pd", "_per_pair", "_pf0", "_piano_mm_to_figx", "_qf", "_rep", "_rf",
    "_single", "_starts", "_sub_template", "_try_load_fluidsynth", "_video_prefix",
    "add_overlay", "build_helix", "cfg", "draw_dpoae_curves", "draw_glowing_helix",
    "draw_piano_keyboard", "draw_tuning_curves", "generate_audio", "geometry_module",
    "greenwood_to_mm", "lerp", "lerp_lims", "main", "math_utils_module", "phase_module",
    "phase_t", "render_frame", "smoothstep", "style_3d", "subprocess", "time",
    "timeline_module", "unfold_helix",
]
# fmt: on
