# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Pure resolution of timeline positions into immutable render-frame state."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace
from typing import Final

import numpy as np

from asa_35mm_of_music.config import ApplicationSettings
from asa_35mm_of_music.geometry import unfold_helix
from asa_35mm_of_music.math_utils import greenwood_to_mm, lerp, phase_progress, smoothstep
from asa_35mm_of_music.models import (
    AlphaState,
    CameraState,
    FrameState,
    HairCellModulation,
    HelixGeometry,
    OverlayState,
    Phase,
    PhaseTimeline,
    TrailEntry,
)
from asa_35mm_of_music.timeline import quantize_frames

__all__ = ["PhaseStateResolver", "resolve_overlay_state"]

_TRAIL_GROUPS: Final = (
    (
        "anatomy",
        "Anatomy",
        1,
        4,
        (
            (1, "the human cochlea  ·  2.75 turns  ·  ~35 mm"),
            (2, "rotating to side view"),
            (3, "cochlea unrolling"),
            (4, "tonotopic map"),
        ),
    ),
    (
        "physiology",
        "Physiology",
        5,
        6,
        ((5, "stereocilia  ·  OHC bundles appear"),),
    ),
    (
        "tuning",
        "Function: Frequency Tuning",
        7,
        7,
        (
            (
                7,
                (
                    "BM sensitivity: motion per unit of sound pressure  ·  shown at $f_0$ only"
                ),
            ),
        ),
    ),
    (
        "dpoae",
        "Function: DPOAE",
        8,
        8,
        (
            (
                8,
                (
                    "Distortion-Product Otoacoustic Emissions  ·  cochlea generates "
                    "phantom tone at 2f₁−f₂ when f₂/f₁ ≈ 1.2 "
                ),
            ),
        ),
    ),
    (
        "dance",
        "Let's Dance!",
        9,
        9,
        ((9, "curves dancing with {melody_title}"),),
    ),
)


def phase_titles_for_range(
    phases: Iterable[Phase], start_frame: int, end_frame: int
) -> frozenset[str]:
    """Returns the trail titles for narrative groups overlapping the selected frames."""

    groups = {
        phase.group
        for phase in phases
        if max(start_frame, phase.start_frame) <= min(end_frame, phase.end_frame)
    }
    return frozenset(title for group, title, *_ in _TRAIL_GROUPS if group in groups)


def _active_frequency_ticks(settings: ApplicationSettings) -> tuple[int, ...]:
    items = sorted(
        (
            greenwood_to_mm(frequency, settings.geometry.cochlea_length_mm),
            frequency,
        )
        for frequency in settings.visuals.frequency_ticks_hz
    )
    kept: list[int] = []
    last_x = -np.inf
    for x_mm, frequency in items:
        if x_mm - last_x >= settings.visuals.frequency_min_gap_mm:
            kept.append(frequency)
            last_x = x_mm
    return tuple(kept)


def resolve_overlay_state(
    settings: ApplicationSettings,
    timeline: PhaseTimeline,
    frame_index: int,
    unfold_progress: float,
) -> OverlayState:
    """Resolves timing-dependent overlay presentation outside visual artists.

    Args:
        settings: Typed application settings.
        timeline: Canonical phase and event schedule.
        frame_index: Zero-based frame index.
        unfold_progress: Legacy linear unfold progress for the current frame.

    Returns:
        Immutable overlay presentation state for the requested frame.
    """

    visuals = settings.visuals
    phases = settings.phases
    phase_four_start = timeline.phase("4").start_frame
    line_crossfade = 1.0 if frame_index >= phase_four_start else 0.0

    badge_starts = {
        "Physiology": timeline.phase_groups["physiology"][0],
        "Function: Frequency Tuning": timeline.phase_groups["tuning"][0],
        "Function: DPOAE": timeline.phase_groups["dpoae"][0],
        "Let's Dance!": timeline.phase_groups["dance"][0] + quantize_frames(5, settings),
    }
    badge_progress = {
        name: (
            None
            if frame_index < start_frame
            else float(smoothstep(min(1.0, (frame_index - start_frame) / max(timeline.fps, 1))))
        )
        for name, start_frame in badge_starts.items()
    }

    half_mm = (
        int(settings.geometry.cochlea_length_mm / 2 / visuals.ruler_tick_step_mm)
        * visuals.ruler_tick_step_mm
    )
    millimeter_ticks = tuple(range(-half_mm, half_mm + 1, visuals.ruler_tick_step_mm))
    frequency_ticks = _active_frequency_ticks(settings)
    if not phases.axis_reveal_enabled:
        return OverlayState(
            line_crossfade=line_crossfade,
            badge_progress=badge_progress,
            ruler_spine_alpha=1.0,
            millimeter_tick_alphas={value: 1.0 for value in millimeter_ticks},
            millimeter_label_alpha=1.0,
            frequency_tick_alphas={value: 1.0 for value in frequency_ticks},
            frequency_label_alpha=1.0,
            greenwood_alpha=1.0,
        )

    ruler_start = visuals.millimeter_ruler_fade_start
    ruler_end = visuals.millimeter_ruler_fade_end
    if unfold_progress >= ruler_start:
        millimeter_progress = min(
            1.0,
            (unfold_progress - ruler_start) / (ruler_end - ruler_start),
        )
        tick_count = len(millimeter_ticks)
        millimeter_tick_alphas = {}
        for index, value in enumerate(millimeter_ticks):
            slot = index / max(tick_count - 1, 1)
            progress = min(
                1.0,
                max(0.0, (millimeter_progress - slot * 0.7) / 0.3),
            )
            millimeter_tick_alphas[value] = float(smoothstep(progress))
        ruler_spine_alpha = float(smoothstep(min(1.0, millimeter_progress / 0.3)))
        millimeter_label_alpha = float(
            smoothstep(min(1.0, max(0.0, (millimeter_progress - 0.85) / 0.15)))
        )
    else:
        ruler_spine_alpha = 0.0
        millimeter_tick_alphas = {value: 0.0 for value in millimeter_ticks}
        millimeter_label_alpha = 0.0

    if frame_index < phase_four_start:
        frequency_tick_alphas = {value: 0.0 for value in frequency_ticks}
        frequency_label_alpha = 0.0
        greenwood_alpha = 0.0
    else:
        relative_frame = frame_index - phase_four_start
        spine_lead = quantize_frames(phases.axis_spine_lead_seconds, settings)
        tick_duration = quantize_frames(phases.axis_tick_reveal_seconds, settings)
        label_duration = quantize_frames(
            phases.axis_label_reveal_seconds,
            settings,
        )
        greenwood_delay = quantize_frames(
            phases.axis_greenwood_delay_seconds,
            settings,
        )

        def element_alpha(start: int, duration: int) -> float:
            if relative_frame < start:
                return 0.0
            return float(smoothstep(min(1.0, (relative_frame - start) / max(duration - 1, 1))))

        frequency_start = spine_lead + quantize_frames(3, settings)
        frequency_label_start = frequency_start + len(frequency_ticks) * tick_duration
        greenwood_with_hz = phases.axis_greenwood_with_hz
        if greenwood_with_hz is not None and greenwood_with_hz in frequency_ticks:
            greenwood_start = frequency_start + (
                frequency_ticks.index(greenwood_with_hz) * tick_duration
            )
        else:
            greenwood_start = frequency_label_start + label_duration + greenwood_delay
        frequency_tick_alphas = {
            value: element_alpha(
                frequency_start + index * tick_duration,
                tick_duration,
            )
            for index, value in enumerate(frequency_ticks)
        }
        frequency_label_alpha = element_alpha(
            frequency_label_start,
            label_duration,
        )
        greenwood_alpha = element_alpha(
            greenwood_start,
            max(greenwood_delay, 1),
        )

    return OverlayState(
        line_crossfade=line_crossfade,
        badge_progress=badge_progress,
        ruler_spine_alpha=ruler_spine_alpha,
        millimeter_tick_alphas=millimeter_tick_alphas,
        millimeter_label_alpha=millimeter_label_alpha,
        frequency_tick_alphas=frequency_tick_alphas,
        frequency_label_alpha=frequency_label_alpha,
        greenwood_alpha=greenwood_alpha,
    )


class PhaseStateResolver:
    """Resolves the complete immutable render state for a timeline frame."""

    def __init__(self, settings: ApplicationSettings, timeline: PhaseTimeline) -> None:
        """Stores immutable configuration and canonical timeline dependencies.

        Args:
            settings: Typed application settings.
            timeline: Canonical phase and event schedule.
        """

        self._settings = settings
        self._timeline = timeline
        self._helix_limits = self._build_helix_limits()
        self._line_limits = self._build_line_limits()

    def resolve(self, frame_index: int, geometry: HelixGeometry) -> FrameState:
        """Resolves one valid frame without mutating geometry or configuration.

        Args:
            frame_index: Zero-based frame index.
            geometry: Immutable base helix geometry.

        Returns:
            Complete state for the standard, credits, or outro render route.

        Raises:
            IndexError: If ``frame_index`` lies outside the timeline.
        """

        if frame_index < 0 or frame_index >= self._timeline.total_frames:
            raise IndexError(f"frame index {frame_index} is outside the timeline")
        phase = self._timeline.phase_at(frame_index)
        state = self._base_state(phase, geometry)
        if phase.group == "anatomy":
            state = self._resolve_anatomy(frame_index, phase, state)
        elif phase.group == "physiology":
            state = self._resolve_hair_cells(frame_index, phase, state)
        elif phase.group == "tuning":
            state = self._resolve_tuning(frame_index, state)
        elif phase.group == "dpoae":
            state = self._resolve_dpoae(frame_index, state)
        elif phase.group == "dance":
            state = self._resolve_dance(frame_index, state)
        elif phase.group == "credits":
            state = self._resolve_credits(frame_index, phase, state)
        elif phase.group == "outro":
            state = self._resolve_outro(frame_index, phase, state)
        else:
            raise ValueError(f"unsupported phase group '{phase.group}'")
        return replace(
            state,
            overlay=resolve_overlay_state(
                self._settings,
                self._timeline,
                frame_index,
                state.unfold_progress,
            ),
        )

    def _base_state(self, phase: Phase, geometry: HelixGeometry) -> FrameState:
        settings = self._settings
        first_pair = settings.melody.dpoae_pairs[0]
        return FrameState(
            camera=CameraState(
                elevation=settings.geometry.elevation_top,
                azimuth=settings.geometry.azimuth_top,
                distance=None,
                zoom=settings.geometry.helix_zoom,
                limits=self._helix_limits,
            ),
            phase_label=phase.name,
            phase_trail=(),
            geometry=geometry,
            unfold_progress=0.0,
            alpha=AlphaState(
                helix=1.0,
                pane=1.0,
                title=1.0,
                trail=1.0,
                dots=1.0,
                casing=0.0,
            ),
            hair_cell=HairCellModulation(appearance_progress=0.0, micro_motion_frame=0),
            keyboard_alpha=0.0,
            keyboard_background_alpha=0.0,
            active_note_index=None,
            tuning_curve_alpha=0.0,
            afterglow_alpha=0.0,
            afterglow_note_index=None,
            dpoae_f1_hz=float(first_pair["f1"]),
            dpoae_f2_hz=float(first_pair["f2"]),
            dpoae_f1_alpha=0.0,
            dpoae_f2_alpha=0.0,
            dpoae_dp_alpha=0.0,
            dpoae_active_keys=None,
            dpoae_detail_text="",
            credits_frame=None,
            outro_frame=None,
            fade_to_black=0.0,
            overlay=resolve_overlay_state(self._settings, self._timeline, 0, 0.0),
        )

    def _resolve_anatomy(
        self,
        frame_index: int,
        phase: Phase,
        state: FrameState,
    ) -> FrameState:
        if phase.name == "1a":
            progress = float(smoothstep(frame_index / max(phase.frame_count - 1, 1)))
            return replace(
                state,
                phase_trail=self._phase_trail(1),
                alpha=replace(
                    state.alpha,
                    title=progress,
                    trail=0.0,
                    helix=progress,
                    dots=0.0,
                    casing=progress,
                ),
            )
        if phase.name in {"1b", "1c", "1d"}:
            return self._resolve_intro_detail(frame_index, phase, state)
        if phase.name == "2":
            return self._resolve_rotation(frame_index, phase, state)
        if phase.name == "3":
            return self._resolve_unfold(frame_index, phase, state)
        return self._straight_state(state, self._phase_trail(4), hair_progress=0.0)

    def _resolve_intro_detail(
        self,
        frame_index: int,
        phase: Phase,
        state: FrameState,
    ) -> FrameState:
        settings = self._settings
        intro_start = self._timeline.phase("1b").start_frame
        jiggle_time = (frame_index - intro_start) * settings.phases.jiggle_speed
        jiggle_ramp = min(1.0, (frame_index - intro_start) / max(self._timeline.fps, 1))
        elevation = settings.geometry.elevation_top + (
            jiggle_ramp * settings.phases.jiggle_elevation_amplitude * np.sin(jiggle_time)
        )
        azimuth = settings.geometry.azimuth_top + (
            jiggle_ramp * settings.phases.jiggle_azimuth_amplitude * np.sin(jiggle_time * 0.7 + 1.0)
        )
        trail_alpha = 0.0
        dot_alpha = 0.0
        if phase.name == "1c":
            trail_alpha = float(
                smoothstep((frame_index - phase.start_frame) / max(phase.frame_count - 1, 1))
            )
        elif phase.name == "1d":
            trail_alpha = 1.0
            elapsed = frame_index - phase.start_frame
            fade_frames = min(phase.frame_count, self._timeline.fps)
            dot_alpha = (
                float(smoothstep(elapsed / max(fade_frames - 1, 1)))
                if elapsed < self._timeline.fps
                else 1.0
            )
        return replace(
            state,
            camera=replace(state.camera, elevation=float(elevation), azimuth=float(azimuth)),
            phase_trail=self._phase_trail(1),
            alpha=replace(
                state.alpha,
                trail=trail_alpha,
                dots=dot_alpha,
                casing=1.0,
            ),
        )

    def _resolve_rotation(
        self,
        frame_index: int,
        phase: Phase,
        state: FrameState,
    ) -> FrameState:
        settings = self._settings
        progress = phase_progress(frame_index, phase.start_frame, phase.frame_count)
        intro_start = self._timeline.phase("1b").start_frame
        boundary_time = (phase.start_frame - intro_start) * settings.phases.jiggle_speed
        jiggle_fade = max(0.0, 1.0 - progress * 5.0)
        elevation = lerp(
            settings.geometry.elevation_top,
            settings.geometry.elevation_side,
            progress,
        )
        elevation += (
            settings.phases.jiggle_elevation_amplitude * np.sin(boundary_time) * jiggle_fade
        )
        azimuth = lerp(
            settings.geometry.azimuth_top,
            settings.geometry.azimuth_side,
            progress,
        )
        azimuth += (
            settings.phases.jiggle_azimuth_amplitude
            * np.sin(boundary_time * 0.7 + 1.0)
            * jiggle_fade
        )
        return replace(
            state,
            camera=replace(state.camera, elevation=float(elevation), azimuth=float(azimuth)),
            phase_trail=self._phase_trail(2, f"  {int(progress * 100):>3}%"),
            alpha=replace(state.alpha, casing=1.0),
        )

    def _resolve_unfold(
        self,
        frame_index: int,
        phase: Phase,
        state: FrameState,
    ) -> FrameState:
        settings = self._settings
        progress = (frame_index - phase.start_frame) / max(phase.frame_count - 1, 1)
        geometry = unfold_helix(state.geometry, progress)
        interpolated = self._lerp_limits(self._helix_limits, self._line_limits, progress)
        data_padding = 0.5 * min(1.0, progress * 5.0)
        limits = {
            "x": (
                min(interpolated["x"][0], float(geometry.x.min()) - data_padding),
                max(interpolated["x"][1], float(geometry.x.max()) + data_padding),
            ),
            "y": (
                min(interpolated["y"][0], float(geometry.y.min()) - data_padding),
                max(interpolated["y"][1], float(geometry.y.max()) + data_padding),
            ),
            "z": (
                min(interpolated["z"][0], float(geometry.z.min()) - data_padding),
                max(interpolated["z"][1], float(geometry.z.max()) + data_padding),
            ),
        }
        wall_fade = max(0.0, 1.0 - progress)
        casing_alpha = float(smoothstep(wall_fade)) if wall_fade > 0.0 else 0.0
        return replace(
            state,
            camera=CameraState(
                elevation=lerp(
                    settings.geometry.elevation_side,
                    settings.geometry.elevation_top,
                    progress,
                ),
                azimuth=lerp(
                    settings.geometry.azimuth_side,
                    settings.geometry.azimuth_top,
                    progress,
                ),
                distance=lerp(
                    settings.geometry.helix_view_distance,
                    settings.geometry.line_view_distance,
                    progress,
                ),
                zoom=lerp(
                    settings.geometry.helix_zoom,
                    settings.geometry.line_zoom,
                    progress,
                ),
                limits=limits,
            ),
            phase_trail=self._phase_trail(3, f"  {int(progress * 100):>3}%"),
            geometry=geometry,
            unfold_progress=progress,
            alpha=replace(
                state.alpha,
                pane=max(0.0, 1.0 - progress * 2.0),
                casing=casing_alpha,
            ),
        )

    def _resolve_hair_cells(
        self,
        frame_index: int,
        phase: Phase,
        state: FrameState,
    ) -> FrameState:
        if phase.name == "5":
            progress = float(
                smoothstep((frame_index - phase.start_frame) / max(phase.frame_count - 1, 1))
            )
            return self._straight_state(
                state,
                self._phase_trail(5),
                hair_progress=progress,
            )
        micro_start = self._timeline.phase("6").start_frame
        return self._straight_state(
            state,
            self._phase_trail(6),
            hair_progress=1.0,
            micro_frame=frame_index - micro_start,
        )

    def _resolve_tuning(self, frame_index: int, state: FrameState) -> FrameState:
        phase = self._timeline.phase("7a")
        keyboard_start = (
            self._timeline.note_events[self._settings.phases.piano_keyboard_delay_notes].start_frame
            if self._settings.phases.piano_keyboard_delay_notes < len(self._timeline.note_events)
            else phase.start_frame
        )
        fade_frames = quantize_frames(
            self._settings.phases.piano_keyboard_fadein_seconds,
            self._settings,
        )
        keyboard_background_alpha = float(
            smoothstep((frame_index - keyboard_start) / max(fade_frames - 1, 1))
        )
        state = self._straight_state(
            state,
            self._phase_trail(7),
            hair_progress=1.0,
            micro_frame=frame_index - self._timeline.phase("6").start_frame,
        )
        state = replace(
            state,
            keyboard_alpha=1.0,
            keyboard_background_alpha=max(0.0, min(1.0, keyboard_background_alpha)),
        )
        return self._resolve_note(frame_index, state)

    def _resolve_dpoae(self, frame_index: int, state: FrameState) -> FrameState:
        state = self._straight_state(
            state,
            (),
            hair_progress=1.0,
            micro_frame=frame_index - self._timeline.phase("6").start_frame,
        )
        event = next(
            (
                candidate
                for candidate in self._timeline.dpoae_visual_events
                if candidate.start_frame
                <= frame_index
                < candidate.start_frame + candidate.duration_frames
            ),
            None,
        )
        if event is None:
            detail = ""
            active_keys: dict[int, str] = {}
            f1_hz = state.dpoae_f1_hz
            f2_hz = state.dpoae_f2_hz
            f1_alpha = f2_alpha = dp_alpha = 0.0
        else:
            progress = (frame_index - event.start_frame) / max(event.duration_frames - 1, 1)
            eased = float(smoothstep(progress))
            f1_alpha = event.f1_alpha_target * (eased if event.f1_alpha_ramp else 1.0)
            f2_alpha = event.f2_alpha_target * (eased if event.f2_alpha_ramp else 1.0)
            dp_alpha = event.dp_alpha_target * (eased if event.dp_alpha_ramp else 1.0)
            active_keys = dict(event.active_keys)
            detail = event.detail_text
            f1_hz = event.f1_hz
            f2_hz = event.f2_hz
        return replace(
            state,
            phase_trail=self._phase_trail(8, detail=detail),
            keyboard_alpha=1.0,
            keyboard_background_alpha=1.0,
            dpoae_f1_hz=f1_hz,
            dpoae_f2_hz=f2_hz,
            dpoae_f1_alpha=f1_alpha,
            dpoae_f2_alpha=f2_alpha,
            dpoae_dp_alpha=dp_alpha,
            dpoae_active_keys=active_keys,
            dpoae_detail_text=detail,
        )

    def _resolve_dance(self, frame_index: int, state: FrameState) -> FrameState:
        state = self._straight_state(
            state,
            self._phase_trail(9),
            hair_progress=1.0,
            micro_frame=frame_index - self._timeline.phase("6").start_frame,
        )
        state = replace(
            state,
            keyboard_alpha=1.0,
            keyboard_background_alpha=1.0,
        )
        state = self._resolve_note(frame_index, state)
        next_start = self._timeline.phase("8").end_frame + 1
        fade_frames = quantize_frames(
            self._settings.phases.fade_to_black_seconds,
            self._settings,
        )
        frames_left = next_start - 1 - frame_index
        fade = 0.0
        if frames_left < fade_frames:
            fade = float(smoothstep(1.0 - frames_left / max(fade_frames - 1, 1)))
        return replace(state, fade_to_black=fade)

    def _resolve_note(self, frame_index: int, state: FrameState) -> FrameState:
        active_index = next(
            (
                index
                for index, event in enumerate(self._timeline.note_events)
                if event.start_frame <= frame_index < event.start_frame + event.duration_frames
                and event.frequency_hz > 0
            ),
            None,
        )
        if active_index is not None:
            event = self._timeline.note_events[active_index]
            note_frame = frame_index - event.start_frame
            note_fraction = note_frame / max(event.duration_frames, 1)
            fade = min(
                min(1.0, note_fraction / 0.30),
                min(1.0, (1.0 - note_fraction) / 0.30),
            )
            return replace(
                state,
                active_note_index=active_index,
                tuning_curve_alpha=float(smoothstep(fade)),
            )
        afterglow_alpha, afterglow_index = self._afterglow(frame_index)
        return replace(
            state,
            active_note_index=None,
            tuning_curve_alpha=0.0,
            afterglow_alpha=afterglow_alpha,
            afterglow_note_index=afterglow_index,
        )

    def _afterglow(self, frame_index: int) -> tuple[float, int | None]:
        afterglow_frames = max(
            1,
            quantize_frames(self._settings.phases.afterglow_seconds, self._settings),
        )
        best_end = -1
        alpha = 0.0
        note_index = None
        for index, event in enumerate(self._timeline.note_events):
            note_end = event.start_frame + event.duration_frames
            if (
                note_end <= frame_index < note_end + afterglow_frames
                and event.frequency_hz > 0
                and note_end > best_end
            ):
                best_end = note_end
                decay = (frame_index - note_end) / max(afterglow_frames - 1, 1)
                end_fraction = (event.duration_frames - 1) / max(event.duration_frames, 1)
                end_alpha = float(smoothstep(min(1.0, (1.0 - end_fraction) / 0.30)))
                peak = min(self._settings.visuals.afterglow_alpha, end_alpha)
                alpha = peak * float(smoothstep(1.0 - decay))
                note_index = index
        return alpha, note_index

    def _resolve_credits(
        self,
        frame_index: int,
        phase: Phase,
        state: FrameState,
    ) -> FrameState:
        return replace(state, credits_frame=frame_index - phase.start_frame)

    def _resolve_outro(
        self,
        frame_index: int,
        phase: Phase,
        state: FrameState,
    ) -> FrameState:
        return replace(state, outro_frame=frame_index - phase.start_frame)

    def _straight_state(
        self,
        state: FrameState,
        trail: tuple[TrailEntry, ...],
        *,
        hair_progress: float,
        micro_frame: int = 0,
    ) -> FrameState:
        settings = self._settings.geometry
        return replace(
            state,
            camera=CameraState(
                elevation=settings.elevation_top,
                azimuth=settings.azimuth_top,
                distance=settings.line_view_distance,
                zoom=settings.line_zoom,
                limits=self._line_limits,
            ),
            phase_trail=trail,
            geometry=unfold_helix(state.geometry, 1.0),
            unfold_progress=1.0,
            alpha=replace(state.alpha, pane=0.0),
            hair_cell=HairCellModulation(hair_progress, micro_frame),
        )

    def _phase_trail(
        self,
        current_phase: int,
        suffix: str = "",
        detail: str = "",
    ) -> tuple[TrailEntry, ...]:
        lines: list[TrailEntry] = []
        for _, group_name, first_phase, last_phase, subphases in _TRAIL_GROUPS:
            if current_phase < first_phase:
                break
            parts = []
            for subphase, label in subphases:
                if subphase > current_phase:
                    break
                label = label.format(melody_title=self._settings.melody.title)
                parts.append(label + suffix if subphase == current_phase and suffix else label)
            lines.append(
                (
                    group_name,
                    "   →   ".join(parts),
                    current_phase <= last_phase,
                )
            )
        if detail:
            lines.append(("", detail, False))
        return tuple(lines)

    def _build_helix_limits(self) -> dict[str, tuple[float, float]]:
        geometry = self._settings.geometry
        radius_maximum = geometry.radius_scale + geometry.radius_minimum
        padding = radius_maximum * geometry.helix_limit_padding_fraction
        bound = radius_maximum + padding
        return {
            "x": (-bound, bound),
            "y": (-bound, bound),
            "z": (-0.2, geometry.height + 0.5),
        }

    def _build_line_limits(self) -> dict[str, tuple[float, float]]:
        geometry = self._settings.geometry
        padding = geometry.cochlea_length_mm * geometry.line_limit_padding_fraction
        x_bound = geometry.cochlea_length_mm / 2 + padding
        return {
            "x": (-x_bound, x_bound),
            "y": (-geometry.line_y_half_range, geometry.line_y_half_range),
            "z": (-geometry.line_z_half_range, geometry.line_z_half_range),
        }

    @staticmethod
    def _lerp_limits(
        start: dict[str, tuple[float, float]],
        end: dict[str, tuple[float, float]],
        progress: float,
    ) -> dict[str, tuple[float, float]]:
        return {
            axis: (
                lerp(start[axis][0], end[axis][0], progress),
                lerp(start[axis][1], end[axis][1], progress),
            )
            for axis in ("x", "y", "z")
        }
