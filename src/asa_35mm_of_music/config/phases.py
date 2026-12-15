# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Phase and timing configuration defaults and typed settings."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PhaseSettings:
    """Groups timeline, pause, and phase-toggle settings."""

    slowdown: float
    phase_title_seconds: float
    phase_trail_seconds: float
    phase_helix_seconds: float
    phase_dots_seconds: float
    phase_hold_seconds: float
    phase_anatomy_pause_seconds: float
    phase_rotate_seconds: float
    phase_unfold_seconds: float
    phase_hair_seconds: float
    phase_stretch_seconds: float
    phase_micro_seconds: float
    phase_piano_fadein_seconds: float
    piano_keyboard_delay_notes: int
    piano_keyboard_fadein_seconds: float
    section_pause_seconds: float
    dpoae_to_dance_gap_seconds: float
    fade_to_black_seconds: float
    dpoae_onset_delay_seconds: float
    dpoae_subphase_gap_seconds: float
    dpoae_both_fadein_seconds: float
    dpoae_both_steady_seconds: float
    dpoae_dp_delay_seconds: float
    dpoae_dp_gain: float
    dpoae_dp_color: str
    afterglow_seconds: float
    axis_reveal_enabled: bool
    axis_reveal_order: str
    axis_spine_lead_seconds: float
    axis_tick_reveal_seconds: float
    axis_label_reveal_seconds: float
    axis_gap_between_seconds: float
    axis_greenwood_delay_seconds: float
    axis_greenwood_with_hz: int | None
    jiggle_elevation_amplitude: float
    jiggle_azimuth_amplitude: float
    jiggle_speed: float
    enable_phase_2_rotate: bool
    enable_phase_3_unfold: bool
    enable_phase_4_hold: bool
    enable_phase_5_hair: bool
    enable_phase_6_micro: bool
    enable_phase_7_piano: bool
    enable_phase_8_dpoae: bool
    enable_phase_9_credits: bool
    enable_phase_10_outro: bool
    legacy_phase_side_seconds: int


LEGACY_CONSTANTS = {
    "PHASE_TITLE_S": 2.0,
    "PHASE_TRAIL_S": 2.0,
    "PHASE_HELIX_S": 3.0,
    "PHASE_DOTS_S": 3.4,
    "PHASE_HOLD_S": 0.2,
    "PHASE_ANATOMY_PAUSE_S": 3.0,
    "ENABLE_AXIS_REVEAL": True,
    "AXIS_REVEAL_ORDER": "mm_first",
    "AXIS_SPINE_LEAD_S": 0.3,
    "AXIS_TICK_REVEAL_S": 0.32,
    "AXIS_LABEL_REVEAL_S": 0.30,
    "AXIS_GAP_BETWEEN_S": 0.40,
    "AXIS_GREENWOOD_DELAY_S": 0.30,
    "AXIS_GREENWOOD_WITH_HZ": 500,
    "SECTION_PAUSE_S": 0.5,
    "DPOAE_TO_DANCE_GAP_S": 5.9,
    "FADE_TO_BLACK_S": 1.5,
    "DPOAE_ONSET_DELAY_S": 0.29,
    "DPOAE_SUBPHASE_GAP_S": 0.25,
    "DPOAE_DP_DELAY_S": 0.01,
    "TC_AFTERGLOW_S": 0.8,
    "SLOWDOWN": 1.7,
    "JIGGLE_ELEV_AMP": 0.6,
    "JIGGLE_AZIM_AMP": 1.0,
    "JIGGLE_SPEED": 0.08,
    "PHASE_SIDE_S": 0,
    "PHASE_ROTATE_S": 2.5,
    "PHASE_UNFOLD_S": 2.3,
    "PHASE_HAIR_S": 2,
    "PHASE_STRETCH_S": 1.5,
    "ENABLE_PHASE_2_ROTATE": True,
    "ENABLE_PHASE_3_UNFOLD": True,
    "ENABLE_PHASE_4_HOLD": True,
    "ENABLE_PHASE_5_HAIR": True,
    "ENABLE_PHASE_6_MICRO": True,
    "ENABLE_PHASE_7_PIANO": True,
    "ENABLE_PHASE_8_DPOAE": True,
    "ENABLE_PHASE_9_CREDITS": True,
    "ENABLE_PHASE_10_OUTRO": True,
    "PHASE_MICRO_S": 9.0,
    "PHASE_PIANO_FADEIN_S": 0.7,
    "PIANO_KB_DELAY_NOTES": 2,
    "PIANO_KB_FADEIN_S": 1.8,
    "DPOAE_BOTH_FADEIN_S": 0.1,
    "DPOAE_DP_GAIN": 0.45,
    "DPOAE_DP_COLOR": "#00eebb",
}


__all__ = ["LEGACY_CONSTANTS", "PhaseSettings"]
