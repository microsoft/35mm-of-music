# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Immutable domain models for render orchestration and timeline state."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from types import MappingProxyType
from typing import Any

import numpy as np
import numpy.typing as npt

TrailEntry = tuple[str, str, bool]
AxisLimits = Mapping[str, tuple[float, float]]

__all__ = [
    "AlphaState",
    "AudioEvent",
    "CameraState",
    "DpoaeVisualEvent",
    "FrameState",
    "HairCellModulation",
    "HelixGeometry",
    "HelixParameters",
    "NoteEvent",
    "OutputPaths",
    "OverlayState",
    "Phase",
    "PhaseTimeline",
    "RenderMode",
    "RenderRequest",
]


def _freeze_path(path: Path | str | None) -> Path | None:
    return Path(path) if path is not None else None


def _freeze_mapping[K, V](mapping: Mapping[K, V]) -> Mapping[K, V]:
    return MappingProxyType(dict(mapping))


def _freeze_range_mapping(mapping: Mapping[str, tuple[int, int]]) -> Mapping[str, tuple[int, int]]:
    return MappingProxyType(
        {name: (frame_range[0], frame_range[1]) for name, frame_range in mapping.items()}
    )


def _freeze_limits(limits: AxisLimits) -> AxisLimits:
    return MappingProxyType({axis: (bounds[0], bounds[1]) for axis, bounds in limits.items()})


def _validate_alpha(name: str, value: float) -> None:
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be between 0.0 and 1.0")


def _validate_frame_span(label: str, start_frame: int, duration_frames: int) -> None:
    if start_frame < 0:
        raise ValueError(f"{label} start_frame must be greater than or equal to 0")
    if duration_frames <= 0:
        raise ValueError(f"{label} duration_frames must be greater than 0")


def _validate_timeline_event_bounds(
    collection_name: str,
    events: tuple[Any, ...],
    total_frames: int,
) -> None:
    for index, event in enumerate(events):
        if event.start_frame >= total_frames:
            raise ValueError(
                f"{collection_name}[{index}] start_frame {event.start_frame} must be less than "
                f"total_frames {total_frames}"
            )
        if event.end_frame >= total_frames:
            raise ValueError(
                f"{collection_name}[{index}] end_frame {event.end_frame} must be less than "
                f"total_frames {total_frames}"
            )


def _freeze_float_array(
    value: npt.ArrayLike,
    *,
    field_name: str,
) -> npt.NDArray[np.float64]:
    array = np.array(value, dtype=float, copy=True)
    if array.ndim != 1:
        raise ValueError(f"{field_name} must be a one-dimensional array")
    if array.size == 0:
        raise ValueError(f"{field_name} must not be empty")
    array.setflags(write=False)
    return array


class RenderMode(StrEnum):
    """Enumerates the supported render execution modes."""

    FULL = "full"
    RANGE = "range"
    PHASE = "phase"
    AUDIO_ONLY = "audio_only"
    TIMELINE_EXPORT = "timeline_export"


@dataclass(frozen=True, slots=True)
class RenderRequest:
    """Represents one validated render request without performing I/O.

    Args:
        mode: Requested render execution mode.
        frame_range: Inclusive frame range for range renders.
        include_audio: Whether a frame-range preview includes synchronized audio.
        phase_group: Named phase group for grouped renders.
        resume_from_frame: Frame index to resume from, if any.
        melody_name: Melody selection for music-driven phases.
        timeline_export_path: Destination for timeline export mode.
        png_frames: Use the original PNG-per-frame pipeline instead of streaming.
        quality: ``standard`` (fast encoder) or ``high`` (slow CPU libx264 encode).
        workers: Streaming CPU render workers; ``0`` selects automatically.
        encoder: Streaming encoder backend, or ``auto`` to probe hardware.
        voiceover: Whether timeline-aligned narration may be mixed into the audio.
        narration_path: Narration file to mix; ``None`` lets the CLI resolve the default.
        all_phase_titles: Keep the cumulative phase-title trail in partial renders.
    """

    mode: RenderMode
    frame_range: tuple[int, int] | None = None
    include_audio: bool = False
    phase_group: str | None = None
    resume_from_frame: int | None = None
    melody_name: str | None = None
    timeline_export_path: Path | None = None
    png_frames: bool = False
    quality: str = "standard"
    workers: int = 0
    encoder: str = "auto"
    voiceover: bool = True
    narration_path: Path | None = None
    all_phase_titles: bool = False

    def __post_init__(self) -> None:
        """Normalizes paths and validates frame-oriented request fields."""
        if type(self.include_audio) is not bool:
            raise TypeError("include_audio must be a bool")
        if type(self.all_phase_titles) is not bool:
            raise TypeError("all_phase_titles must be a bool")
        if type(self.png_frames) is not bool or type(self.voiceover) is not bool:
            raise TypeError("png_frames and voiceover must be bools")
        if self.quality not in {"standard", "high"}:
            raise ValueError(f"unknown quality '{self.quality}'")
        if type(self.workers) is not int or self.workers < 0:
            raise ValueError("workers must be a nonnegative integer (0 means automatic)")
        if self.encoder not in {"auto", "cpu", "nvenc", "qsv", "amf", "videotoolbox"}:
            raise ValueError(f"unknown encoder '{self.encoder}'")
        if self.quality == "high" and self.encoder not in {"auto", "cpu"}:
            raise ValueError("quality 'high' always uses the CPU libx264 encoder")
        if self.narration_path is not None:
            object.__setattr__(self, "narration_path", Path(self.narration_path))
        if self.include_audio and self.mode is not RenderMode.RANGE:
            raise ValueError("include_audio is allowed only when mode is 'range'")
        if self.resume_from_frame is not None and self.resume_from_frame < 0:
            raise ValueError("resume_from_frame must be greater than or equal to 0")

        normalized_phase_group = None
        if self.phase_group is not None:
            normalized_phase_group = self.phase_group.strip() or None
        normalized_timeline_export_path = _freeze_path(self.timeline_export_path)

        if self.mode is RenderMode.FULL:
            if self.frame_range is not None:
                raise ValueError("frame_range is not allowed when mode is 'full'")
            if normalized_phase_group is not None:
                raise ValueError("phase_group is not allowed when mode is 'full'")
            if normalized_timeline_export_path is not None:
                raise ValueError("timeline_export_path is not allowed when mode is 'full'")
        elif self.mode is RenderMode.RANGE:
            if normalized_phase_group is not None:
                raise ValueError("phase_group is not allowed when mode is 'range'")
            if normalized_timeline_export_path is not None:
                raise ValueError("timeline_export_path is not allowed when mode is 'range'")
            if self.frame_range is None:
                raise ValueError("frame_range is required when mode is 'range'")
        elif self.mode is RenderMode.PHASE:
            if self.frame_range is not None:
                raise ValueError("frame_range is not allowed when mode is 'phase'")
            if normalized_timeline_export_path is not None:
                raise ValueError("timeline_export_path is not allowed when mode is 'phase'")
            if normalized_phase_group is None:
                raise ValueError("phase_group is required when mode is 'phase'")
        elif self.mode is RenderMode.AUDIO_ONLY:
            if self.frame_range is not None:
                raise ValueError("frame_range is not allowed when mode is 'audio_only'")
            if normalized_phase_group is not None:
                raise ValueError("phase_group is not allowed when mode is 'audio_only'")
            if normalized_timeline_export_path is not None:
                raise ValueError("timeline_export_path is not allowed when mode is 'audio_only'")
        elif self.mode is RenderMode.TIMELINE_EXPORT:
            if self.frame_range is not None:
                raise ValueError("frame_range is not allowed when mode is 'timeline_export'")
            if normalized_phase_group is not None:
                raise ValueError("phase_group is not allowed when mode is 'timeline_export'")
            if normalized_timeline_export_path is None:
                raise ValueError("timeline_export_path is required when mode is 'timeline_export'")

        normalized_frame_range = None
        if self.frame_range is not None:
            start_frame, end_frame = tuple(self.frame_range)
            if start_frame < 0:
                raise ValueError("frame_range start_frame must be greater than or equal to 0")
            if end_frame < start_frame:
                raise ValueError(
                    "frame_range end_frame must be greater than or equal to start_frame"
                )
            normalized_frame_range = (start_frame, end_frame)

        object.__setattr__(self, "frame_range", normalized_frame_range)
        object.__setattr__(self, "phase_group", normalized_phase_group)
        object.__setattr__(self, "timeline_export_path", normalized_timeline_export_path)


@dataclass(frozen=True, slots=True)
class OutputPaths:
    """Contains resolved output paths for one render execution.

    Args:
        frames_dir: Directory for rendered frame images.
        audio_path: Output WAV path.
        video_path: Output MP4 path.
        timeline_path: Output JSON path for timeline export, if requested.
    """

    frames_dir: Path
    audio_path: Path
    video_path: Path
    timeline_path: Path | None = None

    def __post_init__(self) -> None:
        """Normalizes each path value to a ``Path`` instance."""
        object.__setattr__(self, "frames_dir", Path(self.frames_dir))
        object.__setattr__(self, "audio_path", Path(self.audio_path))
        object.__setattr__(self, "video_path", Path(self.video_path))
        object.__setattr__(self, "timeline_path", _freeze_path(self.timeline_path))


@dataclass(frozen=True, slots=True)
class NoteEvent:
    """Represents one scheduled note used by visual and audio systems.

    Args:
        start_frame: Inclusive first frame for the note.
        duration_frames: Total note duration in frames.
        frequency_hz: Note frequency in Hz.
        midi_note: MIDI note number for keyboard highlighting or synthesis.
        velocity: MIDI-style velocity value.
        label: Display label for the note.
        alpha_target: Peak tuning-curve alpha associated with the note.
    """

    start_frame: int
    duration_frames: int
    frequency_hz: float
    midi_note: int
    velocity: int
    label: str
    alpha_target: float = 1.0

    def __post_init__(self) -> None:
        """Validates frame span and alpha bounds."""
        _validate_frame_span("note event", self.start_frame, self.duration_frames)
        _validate_alpha("note event alpha_target", self.alpha_target)

    @property
    def end_frame(self) -> int:
        """Returns the inclusive end frame for the note."""
        return self.start_frame + self.duration_frames - 1


@dataclass(frozen=True, slots=True)
class DpoaeVisualEvent:
    """Represents one scheduled DPOAE visual event.

    Args:
        start_frame: Inclusive first frame for the event.
        duration_frames: Total event duration in frames.
        f1_hz: First primary frequency in Hz.
        f2_hz: Second primary frequency in Hz.
        dp_frequency_hz: Distortion-product frequency in Hz.
        f1_alpha_target: Peak alpha for the ``f1`` curve.
        f1_alpha_ramp: Whether ``f1`` ramps toward its target alpha.
        f2_alpha_target: Peak alpha for the ``f2`` curve.
        f2_alpha_ramp: Whether ``f2`` ramps toward its target alpha.
        dp_alpha_target: Peak alpha for the distortion-product curve.
        dp_alpha_ramp: Whether the distortion-product curve ramps toward its target alpha.
        active_keys: Active piano keys keyed by MIDI note.
        detail_text: Descriptive detail line shown with the event.
    """

    start_frame: int
    duration_frames: int
    f1_hz: float
    f2_hz: float
    dp_frequency_hz: float
    f1_alpha_target: float
    f1_alpha_ramp: bool
    f2_alpha_target: float
    f2_alpha_ramp: bool
    dp_alpha_target: float
    dp_alpha_ramp: bool
    active_keys: Mapping[int, str]
    detail_text: str

    def __post_init__(self) -> None:
        """Validates frame spans and freezes nested mappings."""
        _validate_frame_span("dpoae visual event", self.start_frame, self.duration_frames)
        _validate_alpha("dpoae visual event f1_alpha_target", self.f1_alpha_target)
        _validate_alpha("dpoae visual event f2_alpha_target", self.f2_alpha_target)
        _validate_alpha("dpoae visual event dp_alpha_target", self.dp_alpha_target)
        object.__setattr__(self, "active_keys", _freeze_mapping(self.active_keys))

    @property
    def end_frame(self) -> int:
        """Returns the inclusive end frame for the event."""
        return self.start_frame + self.duration_frames - 1


@dataclass(frozen=True, slots=True)
class AudioEvent:
    """Represents one scheduled synthesized audio event.

    Args:
        start_frame: Inclusive first frame for the event.
        duration_frames: Total event duration in frames.
        frequency_hz: Tone frequency in Hz.
        velocity: MIDI-style velocity value.
        midi_note: Optional MIDI note number corresponding to the tone.
    """

    start_frame: int
    duration_frames: int
    frequency_hz: float
    velocity: int
    midi_note: int | None = None

    def __post_init__(self) -> None:
        """Validates the audio event frame span."""
        _validate_frame_span("audio event", self.start_frame, self.duration_frames)

    @property
    def end_frame(self) -> int:
        """Returns the inclusive end frame for the event."""
        return self.start_frame + self.duration_frames - 1


@dataclass(frozen=True, slots=True)
class Phase:
    """Describes one contiguous narrative phase.

    Args:
        name: Short stable phase identifier.
        description: Human-readable phase description.
        group: Phase-group name used by CLI and reporting.
        start_frame: Inclusive phase start frame.
        end_frame: Inclusive phase end frame.
    """

    name: str
    description: str
    group: str
    start_frame: int
    end_frame: int

    def __post_init__(self) -> None:
        """Validates the phase frame range."""
        if self.start_frame < 0:
            raise ValueError(f"phase '{self.name}' start_frame must be greater than or equal to 0")
        if self.end_frame < (self.start_frame - 1):
            raise ValueError(f"phase '{self.name}' end_frame must not be less than start_frame - 1")

    @property
    def frame_count(self) -> int:
        """Returns the inclusive frame count for the phase."""
        return max(0, self.end_frame - self.start_frame + 1)


@dataclass(frozen=True, slots=True)
class PhaseTimeline:
    """Owns the canonical animation timeline and event schedule.

    Args:
        fps: Render frames per second.
        quick_demo: Whether quick-demo timings are active.
        slowdown: Global slowdown multiplier for phase timing.
        total_frames: Total frames in the timeline.
        phases: Ordered narrative phases.
        note_events: Scheduled note events.
        dpoae_visual_events: Scheduled DPOAE visual events.
        audio_events: Scheduled synthesized audio events.
        phase_groups: Inclusive named phase-group frame ranges.
    """

    fps: int
    quick_demo: bool
    slowdown: float
    total_frames: int
    phases: tuple[Phase, ...]
    note_events: tuple[NoteEvent, ...]
    dpoae_visual_events: tuple[DpoaeVisualEvent, ...]
    audio_events: tuple[AudioEvent, ...]
    phase_groups: Mapping[str, tuple[int, int]]

    def __post_init__(self) -> None:
        """Freezes nested collections and validates frame boundaries."""
        if self.fps <= 0:
            raise ValueError("fps must be greater than 0")
        if self.total_frames <= 0:
            raise ValueError("total_frames must be greater than 0")

        object.__setattr__(self, "phases", tuple(self.phases))
        object.__setattr__(self, "note_events", tuple(self.note_events))
        object.__setattr__(self, "dpoae_visual_events", tuple(self.dpoae_visual_events))
        object.__setattr__(self, "audio_events", tuple(self.audio_events))
        object.__setattr__(self, "phase_groups", _freeze_range_mapping(self.phase_groups))

        for phase in self.phases:
            if phase.end_frame >= self.total_frames:
                raise ValueError(
                    f"phase '{phase.name}' end_frame {phase.end_frame} must be less than "
                    f"total_frames {self.total_frames}"
                )

        for group_name, (start_frame, end_frame) in self.phase_groups.items():
            if start_frame < 0:
                raise ValueError(
                    f"phase group '{group_name}' start_frame must be greater than or equal to 0"
                )
            if end_frame < (start_frame - 1):
                raise ValueError(
                    f"phase group '{group_name}' end_frame must not be less than " "start_frame - 1"
                )
            if end_frame >= self.total_frames:
                raise ValueError(
                    f"phase group '{group_name}' end_frame {end_frame} must be less than "
                    f"total_frames {self.total_frames}"
                )

        _validate_timeline_event_bounds("note_events", self.note_events, self.total_frames)
        _validate_timeline_event_bounds(
            "dpoae_visual_events",
            self.dpoae_visual_events,
            self.total_frames,
        )
        _validate_timeline_event_bounds("audio_events", self.audio_events, self.total_frames)

    def total_duration_seconds(self) -> float:
        """Returns the rounded total runtime in seconds."""
        return round(self.total_frames / self.fps, 3)

    def phase(self, name: str) -> Phase:
        """Returns the phase with the requested name.

        Args:
            name: Phase identifier to resolve.

        Returns:
            The matching phase.

        Raises:
            KeyError: If the phase name is unknown.
        """
        for phase in self.phases:
            if phase.name == name:
                return phase
        raise KeyError(f"unknown phase '{name}'")

    def phase_at(self, frame_index: int) -> Phase:
        """Returns the phase that owns ``frame_index``.

        Args:
            frame_index: Frame index to resolve.

        Returns:
            The containing phase.

        Raises:
            IndexError: If the frame lies outside the timeline or between phases.
        """
        if frame_index < 0 or frame_index >= self.total_frames:
            raise IndexError(f"frame index {frame_index} is outside the timeline")
        for phase in self.phases:
            if phase.start_frame <= frame_index <= phase.end_frame:
                return phase
        raise IndexError(f"frame index {frame_index} does not belong to a phase")

    def to_legacy_dict(self) -> dict[str, Any]:
        """Converts the canonical timeline into the legacy JSON-compatible shape.

        Returns:
            Dictionary matching the historical ``_build_phase_timeline()`` output.
        """
        return {
            "fps": self.fps,
            "quick_demo": self.quick_demo,
            "slowdown": self.slowdown,
            "total_frames": self.total_frames,
            "total_duration_s": self.total_duration_seconds(),
            "phases": [
                {
                    "name": phase.name,
                    "description": phase.description,
                    "group": phase.group,
                    "start_frame": phase.start_frame,
                    "end_frame": phase.end_frame,
                    "frame_count": phase.frame_count,
                    "start_s": round(phase.start_frame / self.fps, 3),
                    "end_s": round((phase.end_frame + 1) / self.fps, 3),
                    "duration_s": round(phase.frame_count / self.fps, 3),
                }
                for phase in self.phases
            ],
        }


@dataclass(frozen=True, slots=True)
class HelixGeometry:
    """Contains helix coordinate arrays and normalized arc-length values.

    Args:
        x: X coordinates.
        y: Y coordinates.
        z: Z coordinates.
        arc_length: Normalized arc-length fractions along the helix.
        cochlea_length_mm: Unfolded cochlea length in millimeters.
    """

    x: npt.NDArray[np.float64]
    y: npt.NDArray[np.float64]
    z: npt.NDArray[np.float64]
    arc_length: npt.NDArray[np.float64]
    cochlea_length_mm: float

    def __post_init__(self) -> None:
        """Copies arrays and makes them read-only."""
        x = _freeze_float_array(self.x, field_name="x")
        y = _freeze_float_array(self.y, field_name="y")
        z = _freeze_float_array(self.z, field_name="z")
        arc_length = _freeze_float_array(self.arc_length, field_name="arc_length")
        cochlea_length_mm = float(self.cochlea_length_mm)
        if not np.isfinite(cochlea_length_mm):
            raise ValueError("cochlea_length_mm must be finite")
        if cochlea_length_mm <= 0:
            raise ValueError("cochlea_length_mm must be greater than 0")

        sizes = {x.size, y.size, z.size, arc_length.size}
        if len(sizes) != 1:
            raise ValueError("helix geometry arrays must have the same length")

        object.__setattr__(self, "x", x)
        object.__setattr__(self, "y", y)
        object.__setattr__(self, "z", z)
        object.__setattr__(self, "arc_length", arc_length)
        object.__setattr__(self, "cochlea_length_mm", cochlea_length_mm)

    @property
    def point_count(self) -> int:
        """Returns the number of geometry sample points."""
        return int(self.x.size)


@dataclass(frozen=True, slots=True)
class HelixParameters:
    """Defines the canonical helix-construction parameters.

    Args:
        point_count: Number of points used to sample the helix.
        num_turns: Spiral turn count.
        cochlea_length_mm: Unfolded cochlea length in millimeters.
        radius_scale: Outer radius scale.
        radius_minimum: Inner radius floor near the apex.
        radius_exponent: Exponential radius taper.
        height: Total helix height.
    """

    point_count: int
    num_turns: float
    cochlea_length_mm: float
    radius_scale: float
    radius_minimum: float
    radius_exponent: float
    height: float

    def __post_init__(self) -> None:
        """Validates positive helix-construction parameters."""
        if self.point_count < 2:
            raise ValueError("point_count must be greater than or equal to 2")
        for name, value in (
            ("num_turns", self.num_turns),
            ("cochlea_length_mm", self.cochlea_length_mm),
            ("radius_scale", self.radius_scale),
            ("radius_minimum", self.radius_minimum),
            ("radius_exponent", self.radius_exponent),
            ("height", self.height),
        ):
            if value <= 0:
                raise ValueError(f"{name} must be greater than 0")


@dataclass(frozen=True, slots=True)
class CameraState:
    """Captures the camera state for one rendered frame.

    Args:
        elevation: Camera elevation angle in degrees.
        azimuth: Camera azimuth angle in degrees.
        distance: Optional camera distance override.
        zoom: Camera zoom factor.
        limits: Axis limits keyed by axis name.
    """

    elevation: float
    azimuth: float
    distance: float | None
    zoom: float
    limits: AxisLimits

    def __post_init__(self) -> None:
        """Freezes axis limits and validates each bound pair."""
        frozen_limits = _freeze_limits(self.limits)
        for axis, bounds in frozen_limits.items():
            lower, upper = bounds
            if upper < lower:
                raise ValueError(
                    f"camera limit '{axis}' upper bound must be greater than or equal to lower bound"
                )
        object.__setattr__(self, "limits", frozen_limits)


@dataclass(frozen=True, slots=True)
class AlphaState:
    """Groups the per-frame alpha values for legacy render components.

    Args:
        helix: Helix glow alpha.
        pane: Axis-pane alpha.
        title: Title alpha.
        trail: Narrative-trail alpha.
        dots: Endpoint-dot alpha.
        casing: Cochlear-casing alpha.
    """

    helix: float
    pane: float
    title: float
    trail: float
    dots: float
    casing: float

    def __post_init__(self) -> None:
        """Validates that all alpha values are normalized."""
        for name, value in (
            ("helix", self.helix),
            ("pane", self.pane),
            ("title", self.title),
            ("trail", self.trail),
            ("dots", self.dots),
            ("casing", self.casing),
        ):
            _validate_alpha(f"alpha.{name}", value)


@dataclass(frozen=True, slots=True)
class HairCellModulation:
    """Represents hair-cell appearance and micro-motion state.

    Args:
        appearance_progress: Normalized appearance progress.
        micro_motion_frame: Phase-local frame used for micro-motion oscillation.
        tuning_envelope: Per-bundle active tuning response, if already resolved.
        tuning_alpha: Alpha used to blend tuned bundle height and sway.
    """

    appearance_progress: float
    micro_motion_frame: int
    tuning_envelope: tuple[float, ...] = ()
    tuning_alpha: float = 0.0

    def __post_init__(self) -> None:
        """Freezes and validates hair-cell animation and tuning values."""
        object.__setattr__(self, "tuning_envelope", tuple(self.tuning_envelope))
        _validate_alpha("hair_cell.appearance_progress", self.appearance_progress)
        _validate_alpha("hair_cell.tuning_alpha", self.tuning_alpha)
        if self.micro_motion_frame < 0:
            raise ValueError("hair_cell.micro_motion_frame must be greater than or equal to 0")


@dataclass(frozen=True, slots=True)
class OverlayState:
    """Contains timing decisions consumed by overlay drawing code.

    Args:
        line_crossfade: Blend from the projected helix to the figure-space line.
        badge_progress: Transition progress keyed by narrative group name.
        ruler_spine_alpha: Reveal alpha for the shared ruler spine.
        millimeter_tick_alphas: Reveal alphas keyed by millimeter tick.
        millimeter_label_alpha: Reveal alpha for the millimeter unit label.
        frequency_tick_alphas: Reveal alphas keyed by frequency in Hz.
        frequency_label_alpha: Reveal alpha for the frequency unit label.
        greenwood_alpha: Reveal alpha for the Greenwood formula.
    """

    line_crossfade: float
    badge_progress: Mapping[str, float | None]
    ruler_spine_alpha: float
    millimeter_tick_alphas: Mapping[int, float]
    millimeter_label_alpha: float
    frequency_tick_alphas: Mapping[int, float]
    frequency_label_alpha: float
    greenwood_alpha: float

    def __post_init__(self) -> None:
        """Freezes mappings and validates normalized presentation values."""
        object.__setattr__(self, "badge_progress", _freeze_mapping(self.badge_progress))
        object.__setattr__(
            self,
            "millimeter_tick_alphas",
            _freeze_mapping(self.millimeter_tick_alphas),
        )
        object.__setattr__(
            self,
            "frequency_tick_alphas",
            _freeze_mapping(self.frequency_tick_alphas),
        )
        _validate_alpha("overlay.line_crossfade", self.line_crossfade)
        _validate_alpha("overlay.ruler_spine_alpha", self.ruler_spine_alpha)
        _validate_alpha("overlay.millimeter_label_alpha", self.millimeter_label_alpha)
        _validate_alpha("overlay.frequency_label_alpha", self.frequency_label_alpha)
        _validate_alpha("overlay.greenwood_alpha", self.greenwood_alpha)
        for name, values in (
            ("overlay.badge_progress", self.badge_progress),
            ("overlay.millimeter_tick_alphas", self.millimeter_tick_alphas),
            ("overlay.frequency_tick_alphas", self.frequency_tick_alphas),
        ):
            for key, value in values.items():
                if value is not None:
                    _validate_alpha(f"{name}[{key!r}]", value)


@dataclass(frozen=True, slots=True)
class FrameState:
    """Collects every value required to draw one animation frame.

    Args:
        camera: Camera settings for the frame.
        phase_label: Current phase identifier.
        phase_trail: Narrative trail lines for the overlay.
        geometry: Geometry to draw for the frame.
        unfold_progress: Normalized unfold progress.
        alpha: Alpha values for render layers.
        hair_cell: Hair-cell appearance and motion state.
        keyboard_alpha: Active keyboard/tone-highlight alpha.
        keyboard_background_alpha: Passive keyboard alpha.
        active_note_index: Active melody-note index, if any.
        tuning_curve_alpha: Tuning-curve alpha.
        afterglow_alpha: Afterglow alpha for the previous note.
        afterglow_note_index: Note index used for afterglow, if any.
        dpoae_f1_hz: Active DPOAE ``f1`` frequency.
        dpoae_f2_hz: Active DPOAE ``f2`` frequency.
        dpoae_f1_alpha: Active ``f1`` curve alpha.
        dpoae_f2_alpha: Active ``f2`` curve alpha.
        dpoae_dp_alpha: Active distortion-product alpha.
        dpoae_active_keys: Active DPOAE piano keys keyed by MIDI note, or ``None``
            outside the DPOAE phase.
        dpoae_detail_text: DPOAE detail text shown in the overlay.
        credits_frame: Credits-local frame index, if credits are active.
        outro_frame: Outro-local frame index, if outro is active.
        fade_to_black: Normalized fade-to-black alpha.
        overlay: Pre-resolved overlay timing and reveal state.
        visible_phase_titles: Trail titles to draw, or ``None`` to draw all rows.
    """

    camera: CameraState
    phase_label: str
    phase_trail: tuple[TrailEntry, ...]
    geometry: HelixGeometry
    unfold_progress: float
    alpha: AlphaState
    hair_cell: HairCellModulation
    keyboard_alpha: float
    keyboard_background_alpha: float
    active_note_index: int | None
    tuning_curve_alpha: float
    afterglow_alpha: float
    afterglow_note_index: int | None
    dpoae_f1_hz: float | None
    dpoae_f2_hz: float | None
    dpoae_f1_alpha: float
    dpoae_f2_alpha: float
    dpoae_dp_alpha: float
    dpoae_active_keys: Mapping[int, str] | None
    dpoae_detail_text: str
    credits_frame: int | None
    outro_frame: int | None
    fade_to_black: float
    overlay: OverlayState
    visible_phase_titles: frozenset[str] | None = None

    def __post_init__(self) -> None:
        """Normalizes nested collections and validates frame-level values."""
        object.__setattr__(self, "phase_trail", tuple(tuple(entry) for entry in self.phase_trail))
        if self.dpoae_active_keys is not None:
            object.__setattr__(
                self,
                "dpoae_active_keys",
                _freeze_mapping(self.dpoae_active_keys),
            )
        _validate_alpha("frame_state.unfold_progress", self.unfold_progress)
        _validate_alpha("frame_state.keyboard_alpha", self.keyboard_alpha)
        _validate_alpha(
            "frame_state.keyboard_background_alpha",
            self.keyboard_background_alpha,
        )
        _validate_alpha("frame_state.tuning_curve_alpha", self.tuning_curve_alpha)
        _validate_alpha("frame_state.afterglow_alpha", self.afterglow_alpha)
        _validate_alpha("frame_state.dpoae_f1_alpha", self.dpoae_f1_alpha)
        _validate_alpha("frame_state.dpoae_f2_alpha", self.dpoae_f2_alpha)
        _validate_alpha("frame_state.dpoae_dp_alpha", self.dpoae_dp_alpha)
        _validate_alpha("frame_state.fade_to_black", self.fade_to_black)
        for name, value in (
            ("credits_frame", self.credits_frame),
            ("outro_frame", self.outro_frame),
        ):
            if value is not None and value < 0:
                raise ValueError(f"{name} must be greater than or equal to 0")
