# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Typed loading and validation for configuration settings."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

from asa_35mm_of_music.config.audio import AudioSettings
from asa_35mm_of_music.config.credits import CreditsSettings, load_default_credits_text
from asa_35mm_of_music.config.geometry import GeometrySettings
from asa_35mm_of_music.config.melody import MelodySettings
from asa_35mm_of_music.config.phases import PhaseSettings
from asa_35mm_of_music.config.rendering import RenderingSettings
from asa_35mm_of_music.config.rendering import (
    derive_legacy_compatibility_values as derive_rendering_compatibility_values,
)
from asa_35mm_of_music.config.visuals import VisualSettings
from asa_35mm_of_music.config.visuals import (
    derive_legacy_compatibility_values as derive_visual_compatibility_values,
)


class ConfigurationError(ValueError):
    """Raised when configuration values are missing or internally inconsistent."""


@dataclass(frozen=True, slots=True)
class ApplicationSettings:
    """Aggregates the typed configuration groups used by the application."""

    rendering: RenderingSettings
    geometry: GeometrySettings
    visuals: VisualSettings
    audio: AudioSettings
    melody: MelodySettings
    phases: PhaseSettings
    credits: CreditsSettings


class SettingsLoader:
    """Loads typed settings from a legacy-compatible module namespace."""

    @classmethod
    def load(cls, source: ModuleType) -> ApplicationSettings:
        """Builds the typed settings aggregate from the current source values."""

        rendering = cls._load_rendering(source)
        geometry = cls._load_geometry(source)
        visuals = cls._load_visuals(source)
        audio = cls._load_audio(source)
        melody = cls._load_melody(source)
        phases = cls._load_phases(source)
        credits = cls._load_credits(source)

        cls._validate_length_match(
            "EXCITATION_NAMES",
            melody.excitation_names,
            "EXCITATION_FREQS",
            melody.excitation_freqs,
        )
        cls._validate_length_match(
            "PIANO_NOTE_PLAY_S",
            melody.note_play_seconds,
            "EXCITATION_FREQS",
            melody.excitation_freqs,
        )
        cls._validate_length_match("GLOW_ALPHA", visuals.glow_alpha, "GLOW_LW", visuals.glow_widths)
        cls._validate_dpoae_pairs(melody.dpoae_pairs)

        return ApplicationSettings(
            rendering=rendering,
            geometry=geometry,
            visuals=visuals,
            audio=audio,
            melody=melody,
            phases=phases,
            credits=credits,
        )

    @staticmethod
    def _read(source: ModuleType, name: str, *, default: Any = ...):
        if hasattr(source, name):
            return getattr(source, name)
        legacy_constants = getattr(source, "LEGACY_CONSTANTS", None)
        if isinstance(legacy_constants, Mapping) and name in legacy_constants:
            return legacy_constants[name]
        if default is not ...:
            return default
        raise ConfigurationError(f"missing configuration value {name}")

    @staticmethod
    def _read_compatibility_value(
        source: ModuleType,
        name: str,
        *,
        current_mode_defaults: Mapping[str, Any],
        opposite_mode_defaults: Mapping[str, Any],
    ) -> Any:
        if not hasattr(source, name):
            return current_mode_defaults[name]

        value = getattr(source, name)
        if value == opposite_mode_defaults[name]:
            return current_mode_defaults[name]
        return value

    @classmethod
    def _positive_number(cls, name: str, value: float, *, minimum: float = 0.0) -> None:
        if value <= minimum:
            cause = ValueError(f"{name} must be greater than {minimum}")
            raise ConfigurationError(f"invalid configuration for {name}: {value!r}") from cause

    @classmethod
    def _validate_length_match(
        cls,
        left_name: str,
        left: tuple[Any, ...] | list[Any],
        right_name: str,
        right: tuple[Any, ...] | list[Any],
    ) -> None:
        if len(left) != len(right):
            cause = ValueError(
                f"{left_name} length {len(left)} must match {right_name} length {len(right)}"
            )
            raise ConfigurationError(
                f"invalid configuration for {left_name}: "
                f"length {len(left)} must match {right_name} length {len(right)}"
            ) from cause

    @classmethod
    def _load_rendering(cls, source: ModuleType) -> RenderingSettings:
        quick_demo = bool(cls._read(source, "QUICK_DEMO"))
        current_mode_defaults = derive_rendering_compatibility_values(quick_demo)
        opposite_mode_defaults = derive_rendering_compatibility_values(not quick_demo)
        quick_ratio = float(
            cls._read_compatibility_value(
                source,
                "QUICK_RATIO",
                current_mode_defaults=current_mode_defaults,
                opposite_mode_defaults=opposite_mode_defaults,
            )
        )
        fps = int(cls._read(source, "FPS"))
        dpi = int(
            cls._read_compatibility_value(
                source,
                "DPI",
                current_mode_defaults=current_mode_defaults,
                opposite_mode_defaults=opposite_mode_defaults,
            )
        )
        cls._positive_number("QUICK_RATIO", quick_ratio)
        cls._positive_number("FPS", fps)
        cls._positive_number("DPI", dpi)

        figsize_value = tuple(cls._read(source, "FIGSIZE"))
        if len(figsize_value) != 2:
            cause = ValueError("FIGSIZE must contain exactly two values")
            raise ConfigurationError(
                f"invalid configuration for FIGSIZE: {figsize_value!r}"
            ) from cause

        return RenderingSettings(
            quick_demo=quick_demo,
            quick_ratio=quick_ratio,
            resume_from_frame=int(cls._read(source, "RESUME_FROM_FRAME")),
            output_dir=Path(
                cls._read_compatibility_value(
                    source,
                    "OUTPUT_DIR",
                    current_mode_defaults=current_mode_defaults,
                    opposite_mode_defaults=opposite_mode_defaults,
                )
            ),
            output_av_dir=Path(cls._read(source, "OUTPUT_AV_DIR")),
            video_name=str(
                cls._read_compatibility_value(
                    source,
                    "VIDEO_NAME",
                    current_mode_defaults=current_mode_defaults,
                    opposite_mode_defaults=opposite_mode_defaults,
                )
            ),
            fps=fps,
            figsize=(float(figsize_value[0]), float(figsize_value[1])),
            dpi=dpi,
        )

    @classmethod
    def _load_geometry(cls, source: ModuleType) -> GeometrySettings:
        point_count = int(cls._read(source, "N_HELIX"))
        cls._positive_number("N_HELIX", point_count, minimum=1.0)
        geometry = GeometrySettings(
            point_count=point_count,
            num_turns=float(cls._read(source, "NUM_TURNS")),
            cochlea_length_mm=float(cls._read(source, "HELIX_LEN")),
            radius_scale=float(cls._read(source, "HELIX_R0")),
            radius_minimum=float(cls._read(source, "HELIX_RMIN")),
            radius_exponent=float(cls._read(source, "HELIX_REXP")),
            height=float(cls._read(source, "HELIX_H")),
            elevation_side=float(cls._read(source, "ELEV_SIDE")),
            azimuth_side=float(cls._read(source, "AZIM_SIDE")),
            elevation_top=float(cls._read(source, "ELEV_TOP")),
            azimuth_top=float(cls._read(source, "AZIM_TOP")),
            helix_view_distance=float(cls._read(source, "HELIX_VIEW_DIST")),
            line_view_distance=float(cls._read(source, "LINE_VIEW_DIST")),
            helix_zoom=float(cls._read(source, "HELIX_ZOOM")),
            line_zoom=float(cls._read(source, "LINE_ZOOM")),
            helix_limit_padding_fraction=float(cls._read(source, "HELIX_LIM_PAD_FRAC")),
            line_limit_padding_fraction=float(cls._read(source, "LINE_LIM_PAD_FRAC")),
            line_y_half_range=float(cls._read(source, "LINE_Y_HALF")),
            line_z_half_range=float(cls._read(source, "LINE_Z_HALF")),
            line_stretch_factor=float(cls._read(source, "LINE_STRETCH_FACTOR")),
            unfold_percent_end=int(cls._read(source, "UNFOLD_PCT_END")),
            line_stretch_left_figure=float(cls._read(source, "LINE_STRETCH_LEFT_FIG")),
            line_stretch_right_figure=float(cls._read(source, "LINE_STRETCH_RIGHT_FIG")),
        )
        for name, value in (
            ("NUM_TURNS", geometry.num_turns),
            ("HELIX_LEN", geometry.cochlea_length_mm),
            ("HELIX_R0", geometry.radius_scale),
            ("HELIX_RMIN", geometry.radius_minimum),
            ("HELIX_REXP", geometry.radius_exponent),
            ("HELIX_H", geometry.height),
        ):
            cls._positive_number(name, value)
        return geometry

    @classmethod
    def _load_visuals(cls, source: ModuleType) -> VisualSettings:
        quick_demo = bool(cls._read(source, "QUICK_DEMO"))
        current_mode_defaults = derive_visual_compatibility_values(quick_demo)
        opposite_mode_defaults = derive_visual_compatibility_values(not quick_demo)
        segment_count = int(
            cls._read_compatibility_value(
                source,
                "N_SEGMENTS",
                current_mode_defaults=current_mode_defaults,
                opposite_mode_defaults=opposite_mode_defaults,
            )
        )
        cls._positive_number("N_SEGMENTS", segment_count)
        axes_rect_values = tuple(float(value) for value in cls._read(source, "AX_RECT"))
        if len(axes_rect_values) != 4:
            cause = ValueError("AX_RECT must contain exactly four values")
            raise ConfigurationError(
                f"invalid configuration for AX_RECT: {axes_rect_values!r}"
            ) from cause

        return VisualSettings(
            segment_count=segment_count,
            background=str(cls._read(source, "BG")),
            colormap_name=str(cls._read(source, "CMAP")),
            apex_color=str(cls._read(source, "COL_APEX")),
            base_color=str(cls._read(source, "COL_BASE")),
            glow_widths=tuple(float(value) for value in cls._read(source, "GLOW_LW")),
            glow_alpha=tuple(float(value) for value in cls._read(source, "GLOW_ALPHA")),
            dot_size=int(cls._read(source, "DOT_SIZE")),
            casing_color=str(cls._read(source, "CASING_COL")),
            casing_line_width_base=int(cls._read(source, "CASING_LW_BASE")),
            casing_line_width_apex=int(cls._read(source, "CASING_LW_APEX")),
            casing_alpha=float(cls._read(source, "CASING_ALPHA")),
            font_base=int(cls._read(source, "FONT_BASE")),
            font_title=int(cls._read(source, "FONT_TITLE")),
            font_subtitle=int(cls._read(source, "FONT_SUBTITLE")),
            font_badge=int(cls._read(source, "FONT_BADGE")),
            font_legend=int(cls._read(source, "FONT_LEGEND")),
            font_stamp=int(cls._read(source, "FONT_STAMP")),
            text_y_title=float(cls._read(source, "TEXT_Y_TITLE")),
            text_row_step=float(cls._read(source, "TEXT_ROW_STEP")),
            legend_y_apex=float(cls._read(source, "LEGEND_Y_APEX")),
            legend_y_base=float(cls._read(source, "LEGEND_Y_BASE")),
            axes_rect=(
                axes_rect_values[0],
                axes_rect_values[1],
                axes_rect_values[2],
                axes_rect_values[3],
            ),
            title_text=str(cls._read(source, "TITLE_TEXT")),
            title_color=str(cls._read(source, "TITLE_COLOR")),
            title_glow_color=str(cls._read(source, "TITLE_GLOW_COLOR")),
            byline_text=str(cls._read(source, "BYLINE_TEXT")),
            text_primary_color=str(cls._read(source, "COL_TEXT_PRIMARY")),
            text_secondary_color=str(cls._read(source, "COL_TEXT_SECONDARY")),
            ruler_tick_step_mm=int(cls._read(source, "X_RULER_TICK_STEP")),
            ruler_fade_start=float(cls._read(source, "X_RULER_FADE_START")),
            millimeter_ruler_fade_start=float(cls._read(source, "MM_RULER_FADE_START")),
            millimeter_ruler_fade_end=float(cls._read(source, "MM_RULER_FADE_END")),
            x_ruler_label_y_figure=float(cls._read(source, "X_RULER_LABEL_Y_FIG")),
            millimeter_label_y_figure=float(cls._read(source, "MM_LABEL_Y_FIG")),
            ruler_tick_height_figure=float(cls._read(source, "RULER_TICK_H_FIG")),
            greenwood_label_y_figure=float(cls._read(source, "GREENWOOD_LABEL_Y_FIG")),
            frequency_bands_hz=list(deepcopy(cls._read(source, "FREQ_BANDS"))),
            frequency_ticks_hz=list(deepcopy(cls._read(source, "FREQ_TICKS_HZ"))),
            frequency_min_gap_mm=float(cls._read(source, "FREQ_MIN_GAP_MM")),
            frequency_label_use_k=bool(cls._read(source, "FREQ_LABEL_USE_K")),
            hair_cell_count=int(cls._read(source, "HAIR_CELL_N")),
            hair_cell_height_figure=float(cls._read(source, "HAIR_CELL_H_FIG")),
            hair_cell_bristles=int(cls._read(source, "HAIR_CELL_BRISTLES")),
            hair_cell_spread=float(cls._read(source, "HAIR_CELL_SPREAD")),
            hair_cell_color=str(cls._read(source, "HAIR_CELL_COL")),
            hair_cell_line_width=float(cls._read(source, "HAIR_CELL_LW")),
            hair_cell_staircase_fraction=float(cls._read(source, "HAIR_CELL_STAIRCASE")),
            hair_micro_amplitude_x=float(cls._read(source, "HAIR_MICRO_AMP_X")),
            hair_micro_amplitude_height=float(cls._read(source, "HAIR_MICRO_AMP_H")),
            hair_micro_omega=float(cls._read(source, "HAIR_MICRO_OMEGA")),
            hair_micro_k=float(cls._read(source, "HAIR_MICRO_K")),
            piano_y_figure=float(cls._read(source, "PIANO_Y_FIG")),
            piano_key_height_figure=float(cls._read(source, "PIANO_KEY_H_FIG")),
            piano_black_key_height_fraction=float(cls._read(source, "PIANO_BLACK_H_FRAC")),
            piano_white_color=str(cls._read(source, "PIANO_WHITE_COL")),
            piano_black_color=str(cls._read(source, "PIANO_BLACK_COL")),
            piano_edge_color=str(cls._read(source, "PIANO_EDGE_COL")),
            piano_glow_alpha=float(cls._read(source, "PIANO_GLOW_ALPHA")),
            piano_soundfont_credit=str(cls._read(source, "PIANO_SF2_CREDIT")),
            tuning_curve_sigma_soft_apical_hf=float(cls._read(source, "TC_SIGMA_SOFT_APICAL_HF")),
            tuning_curve_sigma_soft_apical_lf=float(cls._read(source, "TC_SIGMA_SOFT_APICAL_LF")),
            tuning_curve_sigma_soft_basal_hf=float(cls._read(source, "TC_SIGMA_SOFT_BASAL_HF")),
            tuning_curve_sigma_soft_basal_lf=float(cls._read(source, "TC_SIGMA_SOFT_BASAL_LF")),
            tuning_curve_sigma_loud_apical_hf=float(cls._read(source, "TC_SIGMA_LOUD_APICAL_HF")),
            tuning_curve_sigma_loud_apical_lf=float(cls._read(source, "TC_SIGMA_LOUD_APICAL_LF")),
            tuning_curve_sigma_loud_basal_hf=float(cls._read(source, "TC_SIGMA_LOUD_BASAL_HF")),
            tuning_curve_sigma_loud_basal_lf=float(cls._read(source, "TC_SIGMA_LOUD_BASAL_LF")),
            tuning_curve_peak_soft_hf_figure=float(cls._read(source, "TC_PEAK_SOFT_HF_FIG")),
            tuning_curve_peak_soft_lf_figure=float(cls._read(source, "TC_PEAK_SOFT_LF_FIG")),
            tuning_curve_peak_loud_hf_figure=float(cls._read(source, "TC_PEAK_LOUD_HF_FIG")),
            tuning_curve_peak_loud_lf_figure=float(cls._read(source, "TC_PEAK_LOUD_LF_FIG")),
            tuning_curve_fill_alpha=float(cls._read(source, "TC_FILL_ALPHA")),
            tuning_curve_line_alpha=float(cls._read(source, "TC_LINE_ALPHA")),
            tuning_curve_glow_multiplier=float(cls._read(source, "TC_GLOW_MULT")),
            tuning_curve_tail_threshold=float(cls._read(source, "TC_TAIL_THRESH")),
            tuning_curve_shape_exaggeration=float(cls._read(source, "TC_SHAPE_EXAG")),
            hair_cell_height_multiplier=float(cls._read(source, "HC_HEIGHT_MULT")),
            hair_cell_sway_multiplier=float(cls._read(source, "HC_SWAY_MULT")),
            afterglow_alpha=float(cls._read(source, "TC_AFTERGLOW_ALPHA")),
            tuning_curve_use_ode=bool(cls._read(source, "TC_USE_ODE")),
            tuning_curve_ode_q_passive=float(cls._read(source, "TC_ODE_Q_PASSIVE")),
            tuning_curve_ode_active_gain=float(cls._read(source, "TC_ODE_ACTIVE_GAIN")),
            tuning_curve_ode_active_sigma=float(cls._read(source, "TC_ODE_ACTIVE_SIGMA")),
        )

    @classmethod
    def _load_audio(cls, source: ModuleType) -> AudioSettings:
        sample_rate_hz = int(cls._read(source, "AUDIO_SAMPLE_RATE"))
        cls._positive_number("AUDIO_SAMPLE_RATE", sample_rate_hz)
        return AudioSettings(
            use_soundfont=bool(cls._read(source, "AUDIO_USE_SF2")),
            soundfont_path=str(cls._read(source, "SF2_PATH")),
            soundfont_bank=int(cls._read(source, "SF2_BANK")),
            soundfont_preset=int(cls._read(source, "SF2_PRESET")),
            sample_rate_hz=sample_rate_hz,
            harmonics=[float(value) for value in cls._read(source, "AUDIO_HARMONICS")],
            attack_seconds=float(cls._read(source, "AUDIO_ATTACK_S")),
            decay_seconds=float(cls._read(source, "AUDIO_DECAY_S")),
            sustain_level=float(cls._read(source, "AUDIO_SUSTAIN_LEVEL")),
            release_seconds=float(cls._read(source, "AUDIO_RELEASE_S")),
            master_volume=float(cls._read(source, "AUDIO_MASTER_VOL")),
            normalization_peak=float(cls._read(source, "AUDIO_NORM_PEAK")),
            release_decay_exponent=float(cls._read(source, "AUDIO_RELEASE_DECAY_EXP")),
            harmonic_decay=float(cls._read(source, "AUDIO_HARMONIC_DECAY")),
        )

    @classmethod
    def _load_melody(cls, source: ModuleType) -> MelodySettings:
        name = str(cls._read(source, "MELODY_NAME"))
        registry = deepcopy(cls._read(source, "MELODY_REGISTRY"))
        playback_speed = registry[name].get("playback_speed", 1.0)
        if (
            isinstance(playback_speed, bool)
            or not isinstance(playback_speed, (int, float))
            or not math.isfinite(playback_speed)
            or playback_speed <= 0
        ):
            raise ConfigurationError("melody PlaybackSpeed must be a positive finite number")
        return MelodySettings(
            name=name,
            title=registry[name].get(
                "title", " ".join(name.replace("_", " ").replace("-", " ").split()).title()
            ),
            playback_speed=float(playback_speed),
            main_note_count=sum(len(section) for section in registry[name]["main_sections"]),
            available_melodies=list(deepcopy(cls._read(source, "AVAILABLE_MELODIES"))),
            registry=registry,
            intro_note_count=int(cls._read(source, "N_INTRO_NOTES")),
            excitation_freqs=list(deepcopy(cls._read(source, "EXCITATION_FREQS"))),
            excitation_names=list(deepcopy(cls._read(source, "EXCITATION_NAMES"))),
            note_play_seconds=list(deepcopy(cls._read(source, "PIANO_NOTE_PLAY_S"))),
            dpoae_pairs=list(deepcopy(cls._read(source, "_DPOAE_PAIRS"))),
        )

    @classmethod
    def _load_phases(cls, source: ModuleType) -> PhaseSettings:
        axis_greenwood_with_hz = cls._read(source, "AXIS_GREENWOOD_WITH_HZ")
        return PhaseSettings(
            slowdown=float(cls._read(source, "SLOWDOWN")),
            phase_title_seconds=float(cls._read(source, "PHASE_TITLE_S")),
            phase_trail_seconds=float(cls._read(source, "PHASE_TRAIL_S")),
            phase_helix_seconds=float(cls._read(source, "PHASE_HELIX_S")),
            phase_dots_seconds=float(cls._read(source, "PHASE_DOTS_S")),
            phase_hold_seconds=float(cls._read(source, "PHASE_HOLD_S")),
            phase_anatomy_pause_seconds=float(cls._read(source, "PHASE_ANATOMY_PAUSE_S")),
            phase_rotate_seconds=float(cls._read(source, "PHASE_ROTATE_S")),
            phase_unfold_seconds=float(cls._read(source, "PHASE_UNFOLD_S")),
            phase_hair_seconds=float(cls._read(source, "PHASE_HAIR_S")),
            phase_stretch_seconds=float(cls._read(source, "PHASE_STRETCH_S")),
            phase_micro_seconds=float(cls._read(source, "PHASE_MICRO_S")),
            phase_piano_fadein_seconds=float(cls._read(source, "PHASE_PIANO_FADEIN_S")),
            piano_keyboard_delay_notes=int(cls._read(source, "PIANO_KB_DELAY_NOTES")),
            piano_keyboard_fadein_seconds=float(cls._read(source, "PIANO_KB_FADEIN_S")),
            section_pause_seconds=float(cls._read(source, "SECTION_PAUSE_S")),
            dpoae_to_dance_gap_seconds=float(cls._read(source, "DPOAE_TO_DANCE_GAP_S")),
            fade_to_black_seconds=float(cls._read(source, "FADE_TO_BLACK_S")),
            dpoae_onset_delay_seconds=float(cls._read(source, "DPOAE_ONSET_DELAY_S")),
            dpoae_subphase_gap_seconds=float(cls._read(source, "DPOAE_SUBPHASE_GAP_S")),
            dpoae_both_fadein_seconds=float(cls._read(source, "DPOAE_BOTH_FADEIN_S")),
            dpoae_both_steady_seconds=float(cls._read(source, "DPOAE_BOTH_STEADY_S")),
            dpoae_dp_delay_seconds=float(cls._read(source, "DPOAE_DP_DELAY_S")),
            dpoae_dp_gain=float(cls._read(source, "DPOAE_DP_GAIN")),
            dpoae_dp_color=str(cls._read(source, "DPOAE_DP_COLOR")),
            afterglow_seconds=float(cls._read(source, "TC_AFTERGLOW_S")),
            axis_reveal_enabled=bool(cls._read(source, "ENABLE_AXIS_REVEAL")),
            axis_reveal_order=str(cls._read(source, "AXIS_REVEAL_ORDER")),
            axis_spine_lead_seconds=float(cls._read(source, "AXIS_SPINE_LEAD_S")),
            axis_tick_reveal_seconds=float(cls._read(source, "AXIS_TICK_REVEAL_S")),
            axis_label_reveal_seconds=float(cls._read(source, "AXIS_LABEL_REVEAL_S")),
            axis_gap_between_seconds=float(cls._read(source, "AXIS_GAP_BETWEEN_S")),
            axis_greenwood_delay_seconds=float(cls._read(source, "AXIS_GREENWOOD_DELAY_S")),
            axis_greenwood_with_hz=(
                None if axis_greenwood_with_hz is None else int(axis_greenwood_with_hz)
            ),
            jiggle_elevation_amplitude=float(cls._read(source, "JIGGLE_ELEV_AMP")),
            jiggle_azimuth_amplitude=float(cls._read(source, "JIGGLE_AZIM_AMP")),
            jiggle_speed=float(cls._read(source, "JIGGLE_SPEED")),
            enable_phase_2_rotate=bool(cls._read(source, "ENABLE_PHASE_2_ROTATE")),
            enable_phase_3_unfold=bool(cls._read(source, "ENABLE_PHASE_3_UNFOLD")),
            enable_phase_4_hold=bool(cls._read(source, "ENABLE_PHASE_4_HOLD")),
            enable_phase_5_hair=bool(cls._read(source, "ENABLE_PHASE_5_HAIR")),
            enable_phase_6_micro=bool(cls._read(source, "ENABLE_PHASE_6_MICRO")),
            enable_phase_7_piano=bool(cls._read(source, "ENABLE_PHASE_7_PIANO")),
            enable_phase_8_dpoae=bool(cls._read(source, "ENABLE_PHASE_8_DPOAE")),
            enable_phase_9_credits=bool(cls._read(source, "ENABLE_PHASE_9_CREDITS")),
            enable_phase_10_outro=bool(cls._read(source, "ENABLE_PHASE_10_OUTRO")),
            legacy_phase_side_seconds=int(cls._read(source, "PHASE_SIDE_S")),
        )

    @classmethod
    def _load_credits(cls, source: ModuleType) -> CreditsSettings:
        legacy_constants = getattr(source, "LEGACY_CONSTANTS", None)
        if hasattr(source, "CREDITS_TEXT"):
            credits_text = source.CREDITS_TEXT
        elif isinstance(legacy_constants, Mapping) and "CREDITS_TEXT" in legacy_constants:
            credits_text = legacy_constants["CREDITS_TEXT"]
        else:
            credits_text = load_default_credits_text()

        return CreditsSettings(
            text=str(credits_text),
            scroll_seconds=float(cls._read(source, "CREDITS_SCROLL_S")),
            final_hold_seconds=float(cls._read(source, "CREDITS_FINAL_HOLD_S")),
            line_spacing=float(cls._read(source, "CREDITS_LINE_SPACING")),
            paragraph_gap_multiplier=float(cls._read(source, "CREDITS_PARA_GAP_MULT")),
            top_y=float(cls._read(source, "CREDITS_TOP_Y")),
            body_top_y=float(cls._read(source, "CREDITS_BODY_TOP_Y")),
            font_title=int(cls._read(source, "CREDITS_FONT_TITLE")),
            font_section=int(cls._read(source, "CREDITS_FONT_SECTION")),
            font_body=int(cls._read(source, "CREDITS_FONT_BODY")),
            indent_x=float(cls._read(source, "CREDITS_INDENT_X")),
            outro_color_seconds=float(cls._read(source, "OUTRO_COLOR_S")),
            outro_fade_body_seconds=float(cls._read(source, "OUTRO_FADE_BODY_S")),
            outro_collapse_seconds=float(cls._read(source, "OUTRO_COLLAPSE_S")),
            outro_crossfade_seconds=float(cls._read(source, "OUTRO_CROSSFADE_S")),
            outro_crossfade_overlap_seconds=float(cls._read(source, "OUTRO_CROSSFADE_OVERLAP_S")),
            outro_refold_seconds=float(cls._read(source, "OUTRO_REFOLD_S")),
            outro_camera_seconds=float(cls._read(source, "OUTRO_CAMERA_S")),
            outro_hold_seconds=float(cls._read(source, "OUTRO_HOLD_S")),
            outro_fade_seconds=float(cls._read(source, "OUTRO_FADE_S")),
            outro_collapse_y=float(cls._read(source, "OUTRO_COLLAPSE_Y")),
            outro_collapse_x_left=float(cls._read(source, "OUTRO_COLLAPSE_X_LEFT")),
            outro_collapse_x_right=float(cls._read(source, "OUTRO_COLLAPSE_X_RIGHT")),
            outro_font_shrink=float(cls._read(source, "OUTRO_FONT_SHRINK")),
            outro_casing_alpha=float(cls._read(source, "OUTRO_CASING_ALPHA")),
            outro_enable_side_view=bool(cls._read(source, "OUTRO_ENABLE_SIDE_VIEW")),
            outro_enable_shatter=bool(cls._read(source, "OUTRO_ENABLE_SHATTER")),
            outro_shatter_seconds=float(cls._read(source, "OUTRO_SHATTER_S")),
            outro_shatter_pieces=int(cls._read(source, "OUTRO_SHATTER_PIECES")),
            outro_shatter_spread=float(cls._read(source, "OUTRO_SHATTER_SPREAD")),
        )

    @classmethod
    def _validate_dpoae_pairs(cls, pairs: Sequence[Mapping[str, Any]]) -> None:
        for index, pair in enumerate(pairs):
            for field_name in ("f1", "f2", "f1_solo_s", "f2_solo_s", "dp_s"):
                value = float(pair[field_name])
                if value <= 0:
                    cause = ValueError(f"{field_name} must be greater than 0")
                    raise ConfigurationError(
                        f"invalid configuration for _DPOAE_PAIRS[{index}].{field_name}: {value!r}"
                    ) from cause
            repeats = int(pair["repeats"])
            if repeats <= 0:
                cause = ValueError("repeats must be greater than 0")
                raise ConfigurationError(
                    f"invalid configuration for _DPOAE_PAIRS[{index}].repeats: {repeats!r}"
                ) from cause
            pair_gap_seconds = float(pair["pair_gap_s"])
            if pair_gap_seconds < 0:
                cause = ValueError("pair_gap_s must be greater than or equal to 0")
                raise ConfigurationError(
                    f"invalid configuration for _DPOAE_PAIRS[{index}].pair_gap_s: "
                    f"{pair_gap_seconds!r}"
                ) from cause


__all__ = ["ApplicationSettings", "ConfigurationError", "SettingsLoader"]
