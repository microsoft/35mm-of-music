# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Pure timeline construction for the animation's phase and event schedule."""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

from asa_35mm_of_music.config import ApplicationSettings
from asa_35mm_of_music.math_utils import midi_to_frequency
from asa_35mm_of_music.models import AudioEvent, DpoaeVisualEvent, NoteEvent, Phase, PhaseTimeline

__all__ = [
    "LegacyTimelineSnapshot",
    "TimelineBuilder",
    "TimelineConstructionError",
    "TimelineExportError",
    "quantize_frames",
]

type DpoaeKeyColorResolver = Callable[[float], str]


class TimelineConstructionError(ValueError):
    """Raised when a timeline cannot be constructed from otherwise-typed settings."""


class TimelineExportError(OSError):
    """Raised when timeline export fails at an I/O boundary outside pure construction."""


@dataclass(frozen=True, slots=True)
class LegacyTimelineSnapshot:
    """Carries canonical timeline data plus exact legacy-compatible globals."""

    timeline: PhaseTimeline
    globals: Mapping[str, Any]
    legacy_phase_groups: Mapping[str, tuple[int, int]]

    def __post_init__(self) -> None:
        object.__setattr__(self, "globals", MappingProxyType(dict(self.globals)))
        object.__setattr__(
            self,
            "legacy_phase_groups",
            MappingProxyType(
                {
                    name: (frame_range[0], frame_range[1])
                    for name, frame_range in self.legacy_phase_groups.items()
                }
            ),
        )


def quantize_frames(seconds: float, settings: ApplicationSettings) -> int:
    """Converts a duration in seconds to legacy-compatible frame counts."""

    full_frames = int(seconds * settings.rendering.fps * settings.phases.slowdown)
    return max(1, math.ceil(full_frames * settings.rendering.quick_ratio))


@dataclass(frozen=True, slots=True)
class _TimelineComputation:
    timeline: PhaseTimeline
    legacy_globals: dict[str, Any]
    legacy_phase_groups: dict[str, tuple[int, int]]


class TimelineBuilder:
    """Builds the canonical visual and audio schedule without I/O side effects."""

    def __init__(
        self,
        *,
        credits_outro_frame_count: int,
        dpoae_key_color_resolver: DpoaeKeyColorResolver,
    ) -> None:
        """Stores required collaborators for complete timeline construction.

        Args:
            credits_outro_frame_count: Number of frames rendered by the credits outro.
            dpoae_key_color_resolver: Resolves display colors for DPOAE keyboard keys.

        Raises:
            ValueError: If the credits outro frame count is negative.
        """

        if credits_outro_frame_count < 0:
            raise ValueError("credits_outro_frame_count must be greater than or equal to 0")
        if not callable(dpoae_key_color_resolver):
            raise TypeError("dpoae_key_color_resolver must be callable")
        self._credits_outro_frame_count = credits_outro_frame_count
        self._dpoae_key_color_resolver = dpoae_key_color_resolver

    def build(self, settings: ApplicationSettings) -> PhaseTimeline:
        """Builds the canonical timeline for the provided settings."""

        return self._compute(settings).timeline

    def build_legacy_snapshot(self, settings: ApplicationSettings) -> LegacyTimelineSnapshot:
        """Builds legacy-compatible timing globals from the canonical timeline."""

        computation = self._compute(settings)
        return LegacyTimelineSnapshot(
            timeline=computation.timeline,
            globals=computation.legacy_globals,
            legacy_phase_groups=computation.legacy_phase_groups,
        )

    def _compute(self, settings: ApplicationSettings) -> _TimelineComputation:
        try:
            return self._compute_unchecked(settings)
        except TimelineConstructionError:
            raise
        except Exception as exc:  # pragma: no cover - exercised by concrete failure cases
            raise TimelineConstructionError(str(exc)) from exc

    def _compute_unchecked(self, settings: ApplicationSettings) -> _TimelineComputation:
        phases = settings.phases
        rendering = settings.rendering
        visuals = settings.visuals
        melody = settings.melody

        F_TITLE = quantize_frames(phases.phase_title_seconds, settings)
        F_TRAIL = quantize_frames(phases.phase_trail_seconds, settings)
        F_HELIX = quantize_frames(phases.phase_helix_seconds, settings)
        F_DOTS = quantize_frames(phases.phase_dots_seconds, settings)
        F_SIDE = F_TITLE + F_TRAIL + F_HELIX + F_DOTS

        F_ROTATE = quantize_frames(phases.phase_rotate_seconds, settings)
        F_UNFOLD = quantize_frames(phases.phase_unfold_seconds, settings)
        F_STRETCH = quantize_frames(phases.phase_stretch_seconds, settings)
        F_HOLD = quantize_frames(phases.phase_hold_seconds, settings)

        _half_mm_r = 0
        _N_MM_REVEAL = 0
        _N_HZ_REVEAL = len(visuals.frequency_ticks_hz)
        if phases.axis_reveal_enabled:
            F_AXIS_SPINE_LEAD = quantize_frames(phases.axis_spine_lead_seconds, settings)
            F_AXIS_TICK = quantize_frames(phases.axis_tick_reveal_seconds, settings)
            F_AXIS_LABEL = quantize_frames(phases.axis_label_reveal_seconds, settings)
            F_AXIS_GAP = quantize_frames(phases.axis_gap_between_seconds, settings)
            F_AXIS_GW_DELAY = quantize_frames(phases.axis_greenwood_delay_seconds, settings)
            _half_mm_r = (
                int((settings.geometry.cochlea_length_mm / 2) / visuals.ruler_tick_step_mm)
                * visuals.ruler_tick_step_mm
            )
            _N_MM_REVEAL = len(range(-_half_mm_r, _half_mm_r + 1, visuals.ruler_tick_step_mm))
            F_AXIS_REVEAL = (
                F_AXIS_SPINE_LEAD + _N_HZ_REVEAL * F_AXIS_TICK + F_AXIS_LABEL + F_AXIS_GW_DELAY
            )
            F_HOLD += F_AXIS_REVEAL
        else:
            F_AXIS_REVEAL = 0
            F_AXIS_SPINE_LEAD = 0
            F_AXIS_TICK = 1
            F_AXIS_LABEL = 1
            F_AXIS_GAP = 0
            F_AXIS_GW_DELAY = 0

        F_ANATOMY_PAUSE = quantize_frames(phases.phase_anatomy_pause_seconds, settings)
        F_HAIR = quantize_frames(phases.phase_hair_seconds, settings)
        F_MICRO = quantize_frames(phases.phase_micro_seconds, settings)

        F_PIANO_FADEIN = quantize_frames(phases.phase_piano_fadein_seconds, settings)
        PIANO_NOTE_PLAY = [
            quantize_frames(seconds, settings) for seconds in melody.note_play_seconds
        ]
        main_start = melody.intro_note_count + 1  # The transition rest precedes the main tune.
        elapsed = 0.0
        previous_boundary = 0
        for index in range(main_start, main_start + melody.main_note_count):
            elapsed += melody.note_play_seconds[index]
            boundary = round(
                elapsed / melody.playback_speed * rendering.fps * rendering.quick_ratio
            )
            boundary = max(previous_boundary + 1, boundary)
            PIANO_NOTE_PLAY[index] = boundary - previous_boundary
            previous_boundary = boundary
        F_AFTERGLOW = max(1, quantize_frames(phases.afterglow_seconds, settings))
        F_PIANO_KB_FADEIN = quantize_frames(phases.piano_keyboard_fadein_seconds, settings)
        PIANO_KB_DELAY_NOTES = phases.piano_keyboard_delay_notes

        P1B_START = F_TITLE
        P1C_START = F_TITLE + F_HELIX
        P1D_START = F_TITLE + F_HELIX + F_TRAIL

        F_PIANO = F_PIANO_FADEIN + sum(PIANO_NOTE_PLAY)

        N_INTRO = melody.intro_note_count
        F_PIANO_A = F_PIANO_FADEIN + sum(PIANO_NOTE_PLAY[:N_INTRO])
        F_PIANO_B = F_PIANO_FADEIN + sum(PIANO_NOTE_PLAY[N_INTRO:])

        F_DPOAE_SUBGAP = quantize_frames(phases.dpoae_subphase_gap_seconds, settings)
        F_DPOAE_BOTH_FADEIN = quantize_frames(phases.dpoae_both_fadein_seconds, settings)
        F_DPOAE_BOTH_STEADY = quantize_frames(phases.dpoae_both_steady_seconds, settings)

        DPOAE_PAIR_DATA: list[dict[str, Any]] = []
        _pair_off = 0
        _pd: dict[str, Any] | None = None
        _f1_solo = 0
        _f2_solo = 0
        _dp_frm = 0
        _single = 0
        _per_pair = 0
        _pair_gap = 0
        _dp_freq = 0.0
        _f1_midi = 0
        _f2_midi = 0
        for _pd in melody.dpoae_pairs:
            _f1_solo = quantize_frames(
                _pd["f1_solo_s"] + phases.dpoae_onset_delay_seconds, settings
            )
            _f2_solo = quantize_frames(_pd["f2_solo_s"], settings)
            _dp_frm = quantize_frames(_pd["dp_s"], settings)
            _single = (
                _f1_solo
                + F_DPOAE_SUBGAP
                + _f2_solo
                + F_DPOAE_SUBGAP
                + F_DPOAE_BOTH_FADEIN
                + F_DPOAE_BOTH_STEADY
                + _dp_frm
            )
            _per_pair = _single * _pd["repeats"]
            _pair_gap = quantize_frames(_pd["pair_gap_s"], settings)
            _dp_freq = 2.0 * _pd["f1"] - _pd["f2"]
            _f1_midi = max(21, min(108, round(69 + 12 * math.log2(_pd["f1"] / 440.0))))
            _f2_midi = max(21, min(108, round(69 + 12 * math.log2(_pd["f2"] / 440.0))))
            DPOAE_PAIR_DATA.append(
                {
                    "f1": _pd["f1"],
                    "f2": _pd["f2"],
                    "dp": _dp_freq,
                    "f1_midi": _f1_midi,
                    "f2_midi": _f2_midi,
                    "frame_offset": _pair_off,
                    "f1_solo_frames": _f1_solo,
                    "f2_solo_frames": _f2_solo,
                    "dp_frames": _dp_frm,
                    "single_frames": _single,
                    "per_pair_frames": _per_pair,
                    "pair_gap_frames": _pair_gap,
                    "repeats": _pd["repeats"],
                }
            )
            _pair_off += _per_pair + _pair_gap

        F_DPOAE = _pair_off

        DPOAE_F1 = melody.dpoae_pairs[0]["f1"]
        DPOAE_F2 = melody.dpoae_pairs[0]["f2"]
        DPOAE_DP_FREQ = 2.0 * DPOAE_F1 - DPOAE_F2
        DPOAE_DP_GAIN = phases.dpoae_dp_gain
        DPOAE_DP_COLOR = phases.dpoae_dp_color

        if not phases.enable_phase_2_rotate:
            F_ROTATE = 0
        if not phases.enable_phase_3_unfold:
            F_UNFOLD = 0
        if not phases.enable_phase_4_hold:
            F_HOLD = 0
        if not phases.enable_phase_5_hair:
            F_HAIR = 0
        if not phases.enable_phase_6_micro:
            F_MICRO = 0
        if not phases.enable_phase_7_piano:
            F_PIANO_FADEIN = 0
            PIANO_NOTE_PLAY = []
            F_PIANO = 0
        if not phases.enable_phase_8_dpoae:
            F_DPOAE = 0

        F_CREDITS_SCROLL = quantize_frames(settings.credits.scroll_seconds, settings)
        F_CREDITS_FINAL = quantize_frames(settings.credits.final_hold_seconds, settings)
        F_FADE_TO_BLACK = quantize_frames(phases.fade_to_black_seconds, settings)
        F_CREDITS = F_CREDITS_SCROLL + F_CREDITS_FINAL
        if not phases.enable_phase_9_credits:
            F_CREDITS = 0

        _PHASE_DURATIONS = [
            ("P2", F_SIDE),
            ("P3", F_ROTATE),
            ("P4", F_UNFOLD),
            ("P5", F_HOLD),
            ("P5P", F_ANATOMY_PAUSE),
            ("P6", F_HAIR),
            ("P7", F_MICRO),
            ("P7B", F_PIANO_A),
            ("P8", F_DPOAE),
            ("P9", F_PIANO_B),
            ("END", F_CREDITS),
            ("P10_END", self._credits_outro_frame_count),
        ]
        _offset = 0
        _starts: dict[str, int] = {}
        _name = ""
        _dur = 0
        for _name, _dur in _PHASE_DURATIONS:
            _offset += _dur
            _starts[_name] = _offset

        P2_START = _starts["P2"]
        P3_START = _starts["P3"]
        P4_START = _starts["P4"]
        P5_PAUSE = _starts["P5"]
        P5_START = _starts["P5P"]
        P6_START = _starts["P6"]
        P7_START = _starts["P7"]
        P7B_START = _starts["P7B"]
        P8_START = _starts["P8"]
        P9_START = _starts["P9"]
        P10_START = _starts["END"]
        TOTAL = _starts["P10_END"]

        _PIANO_NOTE_STARTS: list[int] = []
        _ns = P7_START + F_PIANO_FADEIN
        _nf = 0
        for _nf in PIANO_NOTE_PLAY[:N_INTRO]:
            _PIANO_NOTE_STARTS.append(_ns)
            _ns += _nf
        _ns = P8_START + F_PIANO_FADEIN
        for _nf in PIANO_NOTE_PLAY[N_INTRO:]:
            _PIANO_NOTE_STARTS.append(_ns)
            _ns += _nf

        _DPOAE_EVENTS: list[dict[str, Any]] = []
        dpoae_visual_events: list[DpoaeVisualEvent] = []
        _col_f1 = ""
        _col_f2 = ""
        _keys_map: dict[str, dict[int, str]] = {}
        _fmt: dict[str, int] = {}
        _sub_template: list[tuple[int, int, bool, int, bool, int, bool, str, str]] = []
        _rep = 0
        _base = 0
        _off = 0
        _f1t = 0
        _f1r = False
        _f2t = 0
        _f2r = False
        _dpt = 0
        _dpr = False
        _kid = ""
        _dtmpl = ""
        for _pd in DPOAE_PAIR_DATA:
            _col_f1 = self._resolve_dpoae_color(_pd["f1"], "f1")
            _col_f2 = self._resolve_dpoae_color(_pd["f2"], "f2")
            _keys_map = {
                "none": {},
                "f1": {_pd["f1_midi"]: _col_f1},
                "f2": {_pd["f2_midi"]: _col_f2},
                "both": {_pd["f1_midi"]: _col_f1, _pd["f2_midi"]: _col_f2},
            }
            _fmt = {"f1": int(_pd["f1"]), "f2": int(_pd["f2"]), "dp": int(_pd["dp"])}
            _sub_template = [
                (_pd["f1_solo_frames"], 1, True, 0, False, 0, False, "f1", "f₁ = {f1} Hz"),
                (F_DPOAE_SUBGAP, 0, False, 0, False, 0, False, "none", "f₁ = {f1} Hz"),
                (
                    _pd["f2_solo_frames"],
                    0,
                    False,
                    1,
                    True,
                    0,
                    False,
                    "f2",
                    "f₁ = {f1} Hz  ·  f₂ = {f2} Hz",
                ),
                (
                    F_DPOAE_SUBGAP,
                    0,
                    False,
                    0,
                    False,
                    0,
                    False,
                    "none",
                    "f₁ = {f1} Hz  ·  f₂ = {f2} Hz",
                ),
                (
                    F_DPOAE_BOTH_FADEIN,
                    1,
                    False,
                    1,
                    True,
                    1,
                    True,
                    "both",
                    "f₁ = {f1} Hz  ·  f₂ = {f2} Hz  ·  f₁ + f₂  ·  DP at 2f₁−f₂ = {dp} Hz",
                ),
                (
                    F_DPOAE_BOTH_STEADY,
                    1,
                    False,
                    1,
                    False,
                    1,
                    False,
                    "both",
                    "f₁ = {f1} Hz  ·  f₂ = {f2} Hz  ·  f₁ + f₂  ·  DP at 2f₁−f₂ = {dp} Hz",
                ),
                (
                    _pd["dp_frames"],
                    1,
                    False,
                    1,
                    False,
                    1,
                    False,
                    "both",
                    "f₁ = {f1} Hz  ·  f₂ = {f2} Hz  ·  f₁ + f₂  ·  DP at 2f₁−f₂ = {dp} Hz",
                ),
            ]
            for _rep in range(_pd["repeats"]):
                _base = P7B_START + _pd["frame_offset"] + _rep * _pd["single_frames"]
                _off = 0
                for _dur, _f1t, _f1r, _f2t, _f2r, _dpt, _dpr, _kid, _dtmpl in _sub_template:
                    event_start = _base + _off
                    detail_text = _dtmpl.format(**_fmt)
                    active_keys = dict(_keys_map[_kid])
                    _DPOAE_EVENTS.append(
                        {
                            "start": event_start,
                            "dur": _dur,
                            "f1": _pd["f1"],
                            "f2": _pd["f2"],
                            "f1_target": _f1t,
                            "f1_ramp": _f1r,
                            "f2_target": _f2t,
                            "f2_ramp": _f2r,
                            "dp_target": _dpt,
                            "dp_ramp": _dpr,
                            "keys": active_keys,
                            "detail": detail_text,
                        }
                    )
                    if F_DPOAE > 0:
                        dpoae_visual_events.append(
                            DpoaeVisualEvent(
                                start_frame=event_start,
                                duration_frames=_dur,
                                f1_hz=_pd["f1"],
                                f2_hz=_pd["f2"],
                                dp_frequency_hz=_pd["dp"],
                                f1_alpha_target=float(_f1t),
                                f1_alpha_ramp=_f1r,
                                f2_alpha_target=float(_f2t),
                                f2_alpha_ramp=_f2r,
                                dp_alpha_target=float(_dpt),
                                dp_alpha_ramp=_dpr,
                                active_keys=active_keys,
                                detail_text=detail_text,
                            )
                        )
                    _off += _dur

        _DPOAE_AUDIO_NOTES: list[tuple[int, int, float, int]] = []
        audio_events: list[AudioEvent] = []
        _dp_delay_frm = 0
        _onset_frm = 0
        _dp_vel = 0
        _f1end = 0
        _gap1end = 0
        _gap2end = 0
        _combined_frm = 0
        _pf0 = 0
        _rf = 0
        if F_DPOAE > 0:
            _dp_delay_frm = max(
                1,
                int(phases.dpoae_dp_delay_seconds * rendering.fps * phases.slowdown),
            )
            _onset_frm = int(phases.dpoae_onset_delay_seconds * rendering.fps * phases.slowdown)
            _dp_vel = max(1, int(100 * phases.dpoae_dp_gain))
            for _pd in DPOAE_PAIR_DATA:
                _f1_solo = _pd["f1_solo_frames"]
                _f2_solo = _pd["f2_solo_frames"]
                _dp_frm = _pd["dp_frames"]
                _f1end = _f1_solo
                _gap1end = _f1end + F_DPOAE_SUBGAP
                _gap2end = _gap1end + _f2_solo + F_DPOAE_SUBGAP
                _combined_frm = F_DPOAE_BOTH_FADEIN + F_DPOAE_BOTH_STEADY + _dp_frm
                _pf0 = P7B_START + _pd["frame_offset"]
                for _rep in range(_pd["repeats"]):
                    _rf = _pf0 + _rep * _pd["single_frames"]
                    _DPOAE_AUDIO_NOTES.append(
                        (_rf + _onset_frm, _f1end - _onset_frm, _pd["f1"], 100)
                    )
                    _DPOAE_AUDIO_NOTES.append((_rf + _gap1end, _f2_solo, _pd["f2"], 100))
                    _DPOAE_AUDIO_NOTES.append((_rf + _gap2end, _combined_frm, _pd["f1"], 100))
                    _DPOAE_AUDIO_NOTES.append((_rf + _gap2end, _combined_frm, _pd["f2"], 100))
                    _DPOAE_AUDIO_NOTES.append(
                        (
                            _rf + _gap2end + _dp_delay_frm,
                            _combined_frm - _dp_delay_frm,
                            _pd["dp"],
                            _dp_vel,
                        )
                    )
            for start_frame, duration_frames, frequency_hz, velocity in _DPOAE_AUDIO_NOTES:
                if duration_frames > 0:
                    audio_events.append(
                        AudioEvent(
                            start_frame=start_frame,
                            duration_frames=duration_frames,
                            frequency_hz=frequency_hz,
                            velocity=velocity,
                            midi_note=None,
                        )
                    )

        note_events: list[NoteEvent] = []
        for note_index, start_frame in enumerate(_PIANO_NOTE_STARTS):
            frequency_hz = melody.excitation_freqs[note_index]
            note_events.append(
                NoteEvent(
                    start_frame=start_frame,
                    duration_frames=PIANO_NOTE_PLAY[note_index],
                    frequency_hz=frequency_hz,
                    midi_note=self._nearest_midi_note(frequency_hz),
                    velocity=100,
                    label=melody.excitation_names[note_index],
                )
            )

        legacy_phase_groups = {
            "anatomy": (0, P5_START - 1),
            "physiology": (P5_START, P7_START - 1),
            "function": (P7_START, P8_START - 1),
            "tuning": (P7_START, P7B_START - 1),
            "dpoae": (P7B_START, P8_START - 1),
            "dance": (P8_START, P9_START - 1),
            "credits": (P9_START, P10_START - 1),
            "outro": (P10_START, TOTAL - 1),
        }

        timeline = PhaseTimeline(
            fps=rendering.fps,
            quick_demo=rendering.quick_demo,
            slowdown=phases.slowdown,
            total_frames=TOTAL,
            phases=tuple(
                phase
                for phase in (
                    Phase("1a", "Title fade-in", "anatomy", 0, P1B_START - 1),
                    Phase("1b", "Helix + jiggle", "anatomy", P1B_START, P1C_START - 1),
                    Phase("1c", "Trail text", "anatomy", P1C_START, P1D_START - 1),
                    Phase("1d", "Dots + legend", "anatomy", P1D_START, P2_START - 1),
                    Phase("2", "Camera rotation side -> top", "anatomy", P2_START, P3_START - 1),
                    Phase("3", "Helix unfolding", "anatomy", P3_START, P4_START - 1),
                    Phase("4", "Hold on unfolded line", "anatomy", P4_START, P5_PAUSE - 1),
                    (
                        Phase(
                            "4p",
                            "Anatomy pause (freeze-frame)",
                            "anatomy",
                            P5_PAUSE,
                            P5_START - 1,
                        )
                        if F_ANATOMY_PAUSE > 0
                        else None
                    ),
                    Phase("5", "Hair cell bundles appear", "physiology", P5_START, P6_START - 1),
                    Phase("6", "Hair cell micro-movements", "physiology", P6_START, P7_START - 1),
                    Phase("7a", "Frequency tuning showcase", "tuning", P7_START, P7B_START - 1),
                    (
                        Phase(
                            "7b",
                            "DPOAE distortion-product demo",
                            "dpoae",
                            P7B_START,
                            P8_START - 1,
                        )
                        if F_DPOAE > 0
                        else None
                    ),
                    Phase(
                        "8",
                        f"Let's Dance! ({settings.melody.title} + outro)",
                        "dance",
                        P8_START,
                        P9_START - 1,
                    ),
                    (
                        Phase("9", "Credits scroll", "credits", P9_START, P10_START - 1)
                        if F_CREDITS > 0
                        else None
                    ),
                    (
                        Phase(
                            "10",
                            "Credits outro / helix recoil",
                            "outro",
                            P10_START,
                            TOTAL - 1,
                        )
                        if self._credits_outro_frame_count > 0
                        else None
                    ),
                )
                if phase is not None
            ),
            note_events=tuple(note_events),
            dpoae_visual_events=tuple(dpoae_visual_events),
            audio_events=tuple(audio_events),
            phase_groups=legacy_phase_groups,
        )

        legacy_globals = {
            "DPOAE_DP_COLOR": DPOAE_DP_COLOR,
            "DPOAE_DP_FREQ": DPOAE_DP_FREQ,
            "DPOAE_DP_GAIN": DPOAE_DP_GAIN,
            "DPOAE_F1": DPOAE_F1,
            "DPOAE_F2": DPOAE_F2,
            "DPOAE_PAIR_DATA": DPOAE_PAIR_DATA,
            "F_AFTERGLOW": F_AFTERGLOW,
            "F_ANATOMY_PAUSE": F_ANATOMY_PAUSE,
            "F_AXIS_GAP": F_AXIS_GAP,
            "F_AXIS_GW_DELAY": F_AXIS_GW_DELAY,
            "F_AXIS_LABEL": F_AXIS_LABEL,
            "F_AXIS_REVEAL": F_AXIS_REVEAL,
            "F_AXIS_SPINE_LEAD": F_AXIS_SPINE_LEAD,
            "F_AXIS_TICK": F_AXIS_TICK,
            "F_CREDITS": F_CREDITS,
            "F_CREDITS_FINAL": F_CREDITS_FINAL,
            "F_CREDITS_SCROLL": F_CREDITS_SCROLL,
            "F_DOTS": F_DOTS,
            "F_DPOAE": F_DPOAE,
            "F_DPOAE_BOTH_FADEIN": F_DPOAE_BOTH_FADEIN,
            "F_DPOAE_BOTH_STEADY": F_DPOAE_BOTH_STEADY,
            "F_DPOAE_SUBGAP": F_DPOAE_SUBGAP,
            "F_FADE_TO_BLACK": F_FADE_TO_BLACK,
            "F_HAIR": F_HAIR,
            "F_HELIX": F_HELIX,
            "F_HOLD": F_HOLD,
            "F_MICRO": F_MICRO,
            "F_PIANO": F_PIANO,
            "F_PIANO_A": F_PIANO_A,
            "F_PIANO_B": F_PIANO_B,
            "F_PIANO_FADEIN": F_PIANO_FADEIN,
            "F_PIANO_KB_FADEIN": F_PIANO_KB_FADEIN,
            "F_ROTATE": F_ROTATE,
            "F_SIDE": F_SIDE,
            "F_STRETCH": F_STRETCH,
            "F_TITLE": F_TITLE,
            "F_TRAIL": F_TRAIL,
            "F_UNFOLD": F_UNFOLD,
            "N_INTRO": N_INTRO,
            "P10_START": P10_START,
            "P1B_START": P1B_START,
            "P1C_START": P1C_START,
            "P1D_START": P1D_START,
            "P2_START": P2_START,
            "P3_START": P3_START,
            "P4_START": P4_START,
            "P5_PAUSE": P5_PAUSE,
            "P5_START": P5_START,
            "P6_START": P6_START,
            "P7B_START": P7B_START,
            "P7_START": P7_START,
            "P8_START": P8_START,
            "P9_START": P9_START,
            "PIANO_KB_DELAY_NOTES": PIANO_KB_DELAY_NOTES,
            "PIANO_NOTE_PLAY": PIANO_NOTE_PLAY,
            "TOTAL": TOTAL,
            "_DPOAE_AUDIO_NOTES": _DPOAE_AUDIO_NOTES,
            "_DPOAE_EVENTS": _DPOAE_EVENTS,
            "_PHASE_DURATIONS": _PHASE_DURATIONS,
            "_PIANO_NOTE_STARTS": _PIANO_NOTE_STARTS,
            "_N_HZ_REVEAL": _N_HZ_REVEAL,
            "_N_MM_REVEAL": _N_MM_REVEAL,
            "_col_f1": _col_f1,
            "_col_f2": _col_f2,
            "_combined_frm": _combined_frm,
            "_base": _base,
            "_dp_delay_frm": _dp_delay_frm,
            "_dp_freq": _dp_freq,
            "_dp_frm": _dp_frm,
            "_dp_vel": _dp_vel,
            "_dpr": _dpr,
            "_dpt": _dpt,
            "_dtmpl": _dtmpl,
            "_dur": _dur,
            "_f1_midi": _f1_midi,
            "_f1_solo": _f1_solo,
            "_f1end": _f1end,
            "_f1r": _f1r,
            "_f1t": _f1t,
            "_f2_midi": _f2_midi,
            "_f2_solo": _f2_solo,
            "_f2r": _f2r,
            "_f2t": _f2t,
            "_fmt": _fmt,
            "_gap1end": _gap1end,
            "_gap2end": _gap2end,
            "_half_mm_r": _half_mm_r,
            "_keys_map": _keys_map,
            "_kid": _kid,
            "_name": _name,
            "_nf": _nf,
            "_ns": _ns,
            "_off": _off,
            "_offset": _offset,
            "_onset_frm": _onset_frm,
            "_pair_gap": _pair_gap,
            "_pair_off": _pair_off,
            "_pd": _pd,
            "_per_pair": _per_pair,
            "_pf0": _pf0,
            "_rep": _rep,
            "_rf": _rf,
            "_single": _single,
            "_starts": _starts,
            "_sub_template": _sub_template,
        }

        return _TimelineComputation(
            timeline=timeline,
            legacy_globals=legacy_globals,
            legacy_phase_groups=legacy_phase_groups,
        )

    def _nearest_midi_note(self, frequency_hz: float) -> int:
        return min(
            range(21, 109), key=lambda midi_note: abs(midi_to_frequency(midi_note) - frequency_hz)
        )

    def _resolve_dpoae_color(self, frequency_hz: float, _role: str) -> str:
        return self._dpoae_key_color_resolver(float(frequency_hz))
