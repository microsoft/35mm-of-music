# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Figure-space piano keyboard artist."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from matplotlib import colors as mcolors
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from asa_35mm_of_music.config.visuals import VisualSettings
from asa_35mm_of_music.math_utils import greenwood_to_mm, midi_to_frequency
from asa_35mm_of_music.models import FrameState


class KeyboardArtist:
    """Draws the Greenwood-positioned 88-key keyboard and note highlights."""

    def __init__(
        self,
        settings: VisualSettings,
        excitation_frequencies_hz: Sequence[float],
        excitation_names: Sequence[str],
        excitation_colors: Sequence[str],
        cochlea_length_mm: float,
        line_bounds_figure: tuple[float, float],
    ) -> None:
        """Stores keyboard settings and pre-computes the fixed MIDI layout.

        Args:
            settings: Visual styling values.
            excitation_frequencies_hz: Ordered frequencies addressed by frame state.
            excitation_names: Display names aligned with the excitation frequencies.
            excitation_colors: Matplotlib colors aligned with the excitation frequencies.
            cochlea_length_mm: Length represented by the unfolded cochlear line.
            line_bounds_figure: Left and right figure-x positions of that line.
        """

        self._settings = settings
        self._excitation_frequencies_hz = tuple(excitation_frequencies_hz)
        self._excitation_names = tuple(excitation_names)
        self._excitation_colors = tuple(excitation_colors)
        self._cochlea_length_mm = cochlea_length_mm
        self._line_bounds_figure = line_bounds_figure

        self._midi_range = list(range(21, 109))
        white_mask = {
            midi_note
            for midi_note in self._midi_range
            if (midi_note % 12) in {0, 2, 4, 5, 7, 9, 11}
        }
        self._white_keys = [midi_note for midi_note in self._midi_range if midi_note in white_mask]
        self._black_keys = [
            midi_note for midi_note in self._midi_range if midi_note not in white_mask
        ]
        self._key_figure_x = {
            midi_note: self._millimeters_to_figure_x(
                float(greenwood_to_mm(midi_to_frequency(midi_note), cochlea_length_mm))
            )
            for midi_note in self._midi_range
        }
        self._white_figure_x = {
            midi_note: self._key_figure_x[midi_note] for midi_note in self._white_keys
        }
        self._excitation_midi = [
            min(
                self._midi_range,
                key=lambda midi_note: abs(midi_to_frequency(midi_note) - excitation_frequency_hz),
            )
            for excitation_frequency_hz in self._excitation_frequencies_hz
        ]

    def _millimeters_to_figure_x(self, x_mm: float) -> float:
        frac = (x_mm + self._cochlea_length_mm / 2.0) / self._cochlea_length_mm
        left, right = self._line_bounds_figure
        return left + frac * (right - left)

    def draw(
        self,
        fig: Figure,
        line_y_fig: float,
        state: FrameState,
    ) -> None:
        """Draws keyboard layers selected by immutable frame state.

        Args:
            fig: Matplotlib figure receiving figure-space artists.
            line_y_fig: Tonotopic line y-position; accepted for the shared artist API.
            state: Complete immutable state for the current frame.
        """

        del line_y_fig
        if state.keyboard_alpha <= 0.0 and state.keyboard_background_alpha <= 0.0:
            return
        self.draw_keyboard(
            fig,
            state.keyboard_alpha,
            active_freq_idx=state.active_note_index,
            dpoae_active_keys=state.dpoae_active_keys,
            kb_alpha=state.keyboard_background_alpha,
        )

    def legacy_layout(
        self,
    ) -> tuple[
        list[int],
        set[int],
        list[int],
        list[int],
        dict[int, float],
        dict[int, float],
        list[int],
    ]:
        """Returns compatibility views of the historical pre-computed key layout."""

        return (
            list(self._midi_range),
            set(self._white_keys),
            list(self._white_keys),
            list(self._black_keys),
            dict(self._key_figure_x),
            dict(self._white_figure_x),
            list(self._excitation_midi),
        )

    def draw_keyboard(
        self,
        fig: Figure,
        alpha: float,
        active_freq_idx: int | None = None,
        dpoae_active_keys: Mapping[int, str] | None = None,
        kb_alpha: float | None = None,
    ) -> None:
        """Draws the legacy-compatible full piano keyboard.

        Args:
            fig: Matplotlib figure receiving figure-space artists.
            alpha: Active-key and floating-label opacity.
            active_freq_idx: Index of the active excitation frequency.
            dpoae_active_keys: DPOAE-highlight colors keyed by MIDI note.
            kb_alpha: Inactive-key, octave-label, and credit opacity.
        """

        settings = self._settings
        if kb_alpha is None:
            kb_alpha = alpha
        active_midi = self._excitation_midi[active_freq_idx] if active_freq_idx is not None else -1
        active_col = (
            self._excitation_color(active_freq_idx)
            if active_freq_idx is not None
            else settings.background
        )
        if dpoae_active_keys is None:
            dpoae_active_keys = {}

        for i, midi_note in enumerate(self._white_keys):
            fx = self._white_figure_x[midi_note]
            prev_fx = self._white_figure_x[self._white_keys[i - 1]] if i > 0 else fx - 0.010
            next_fx = (
                self._white_figure_x[self._white_keys[i + 1]]
                if i < len(self._white_keys) - 1
                else fx + 0.010
            )
            half_w = max(min(abs(fx - prev_fx), abs(next_fx - fx)) * 0.44, 0.0022)

            if midi_note == active_midi:
                fig.add_artist(
                    Rectangle(
                        (fx - half_w * 2.2, settings.piano_y_figure - 0.005),
                        4.4 * half_w,
                        settings.piano_key_height_figure + 0.010,
                        transform=fig.transFigure,
                        facecolor=(*mcolors.to_rgb(active_col), alpha * 0.22),
                        edgecolor="none",
                        zorder=4,
                    )
                )
                facecolor = (
                    *mcolors.to_rgb(active_col),
                    alpha * settings.piano_glow_alpha,
                )
                edgecolor = (*mcolors.to_rgb(active_col), alpha)
                line_width = 0.8
            elif midi_note in dpoae_active_keys:
                dpoae_color = dpoae_active_keys[midi_note]
                fig.add_artist(
                    Rectangle(
                        (fx - half_w * 2.2, settings.piano_y_figure - 0.005),
                        4.4 * half_w,
                        settings.piano_key_height_figure + 0.010,
                        transform=fig.transFigure,
                        facecolor=(*mcolors.to_rgb(dpoae_color), alpha * 0.22),
                        edgecolor="none",
                        zorder=4,
                    )
                )
                facecolor = (
                    *mcolors.to_rgb(dpoae_color),
                    alpha * settings.piano_glow_alpha,
                )
                edgecolor = (*mcolors.to_rgb(dpoae_color), alpha)
                line_width = 0.8
            else:
                facecolor = (*mcolors.to_rgb(settings.piano_white_color), kb_alpha * 0.80)
                edgecolor = (*mcolors.to_rgb(settings.piano_edge_color), kb_alpha * 0.55)
                line_width = 0.5

            fig.add_artist(
                Rectangle(
                    (fx - half_w, settings.piano_y_figure),
                    2 * half_w,
                    settings.piano_key_height_figure,
                    transform=fig.transFigure,
                    facecolor=facecolor,
                    edgecolor=edgecolor,
                    lw=line_width,
                    zorder=5,
                )
            )

            if midi_note % 12 == 0:
                octave = midi_note // 12 - 1
                is_middle_c = midi_note == 60
                fig.text(
                    fx,
                    settings.piano_y_figure - 0.008,
                    f"C{octave}",
                    ha="center",
                    va="top",
                    transform=fig.transFigure,
                    color=(*mcolors.to_rgb(settings.text_secondary_color), kb_alpha * 0.70),
                    fontsize=settings.font_stamp - 1,
                    fontweight="normal",
                )
                if is_middle_c:
                    fig.text(
                        fx,
                        settings.piano_y_figure - 0.038,
                        "middle C",
                        ha="center",
                        va="top",
                        transform=fig.transFigure,
                        color=(
                            *mcolors.to_rgb(settings.text_secondary_color),
                            kb_alpha * 0.70,
                        ),
                        fontsize=settings.font_stamp - 1,
                        fontweight="normal",
                    )
            if midi_note == 21:
                fig.text(
                    fx - 0.005,
                    settings.piano_y_figure - 0.008,
                    "A0",
                    ha="right",
                    va="top",
                    transform=fig.transFigure,
                    color=(*mcolors.to_rgb(settings.text_secondary_color), kb_alpha * 0.70),
                    fontsize=settings.font_stamp - 1,
                    fontweight="normal",
                )
                fig.text(
                    fx,
                    settings.piano_y_figure - 0.038,
                    "27.5 Hz",
                    ha="center",
                    va="top",
                    transform=fig.transFigure,
                    color=(*mcolors.to_rgb(settings.text_secondary_color), kb_alpha * 0.70),
                    fontsize=settings.font_stamp - 1,
                    fontweight="normal",
                )
            if midi_note == 108:
                fig.text(
                    fx,
                    settings.piano_y_figure - 0.038,
                    "4186 Hz",
                    ha="center",
                    va="top",
                    transform=fig.transFigure,
                    color=(*mcolors.to_rgb(settings.text_secondary_color), kb_alpha * 0.70),
                    fontsize=settings.font_stamp - 1,
                    fontweight="normal",
                )

        for midi_note in self._black_keys:
            fx = self._key_figure_x[midi_note]
            adjacent_white = sorted(
                (
                    key
                    for key in [midi_note - 1, midi_note + 1, midi_note - 2, midi_note + 2]
                    if key in self._white_figure_x
                ),
                key=lambda key: abs(key - midi_note),
            )
            if len(adjacent_white) >= 2:
                half_w = (
                    abs(
                        self._white_figure_x[adjacent_white[1]]
                        - self._white_figure_x[adjacent_white[0]]
                    )
                    * 0.14
                )
            else:
                half_w = 0.0018
            half_w = max(half_w, 0.0015)

            if midi_note == active_midi:
                fig.add_artist(
                    Rectangle(
                        (
                            fx - half_w * 2.2,
                            settings.piano_y_figure
                            + settings.piano_key_height_figure
                            * (1 - settings.piano_black_key_height_fraction)
                            - 0.004,
                        ),
                        4.4 * half_w,
                        settings.piano_key_height_figure * settings.piano_black_key_height_fraction
                        + 0.006,
                        transform=fig.transFigure,
                        facecolor=(*mcolors.to_rgb(active_col), alpha * 0.22),
                        edgecolor="none",
                        zorder=5,
                    )
                )
                facecolor = (
                    *mcolors.to_rgb(active_col),
                    alpha * settings.piano_glow_alpha,
                )
                edgecolor = (*mcolors.to_rgb(active_col), alpha)
                line_width = 0.8
            elif midi_note in dpoae_active_keys:
                dpoae_color = dpoae_active_keys[midi_note]
                fig.add_artist(
                    Rectangle(
                        (
                            fx - half_w * 2.2,
                            settings.piano_y_figure
                            + settings.piano_key_height_figure
                            * (1 - settings.piano_black_key_height_fraction)
                            - 0.004,
                        ),
                        4.4 * half_w,
                        settings.piano_key_height_figure * settings.piano_black_key_height_fraction
                        + 0.006,
                        transform=fig.transFigure,
                        facecolor=(*mcolors.to_rgb(dpoae_color), alpha * 0.22),
                        edgecolor="none",
                        zorder=5,
                    )
                )
                facecolor = (
                    *mcolors.to_rgb(dpoae_color),
                    alpha * settings.piano_glow_alpha,
                )
                edgecolor = (*mcolors.to_rgb(dpoae_color), alpha)
                line_width = 0.8
            else:
                facecolor = (*mcolors.to_rgb(settings.piano_black_color), kb_alpha * 0.92)
                edgecolor = (*mcolors.to_rgb(settings.piano_edge_color), kb_alpha * 0.40)
                line_width = 0.3

            height = settings.piano_key_height_figure * settings.piano_black_key_height_fraction
            fig.add_artist(
                Rectangle(
                    (
                        fx - half_w,
                        settings.piano_y_figure + (settings.piano_key_height_figure - height),
                    ),
                    2 * half_w,
                    height,
                    transform=fig.transFigure,
                    facecolor=facecolor,
                    edgecolor=edgecolor,
                    lw=line_width,
                    zorder=6,
                )
            )

        if active_freq_idx is not None:
            fx_label = self._key_figure_x[active_midi]
            label = (
                f"{self._excitation_names[active_freq_idx]}  ·  "
                f"{self._excitation_frequencies_hz[active_freq_idx]} Hz"
            )
            fig.text(
                fx_label,
                settings.piano_y_figure + settings.piano_key_height_figure + 0.018,
                label,
                ha="center",
                va="bottom",
                transform=fig.transFigure,
                color=(*mcolors.to_rgb(active_col), alpha),
                fontsize=settings.font_legend,
                fontweight="bold",
            )

        piano_right_x = self._key_figure_x[self._midi_range[-1]] + 0.015
        fig.text(
            piano_right_x,
            settings.piano_y_figure + settings.piano_key_height_figure / 2,
            settings.piano_soundfont_credit,
            ha="left",
            va="center",
            transform=fig.transFigure,
            color=(*mcolors.to_rgb(settings.text_secondary_color), kb_alpha * 0.65),
            fontsize=settings.font_stamp - 1,
        )

    def _excitation_color(self, active_freq_idx: int) -> str:
        return self._excitation_colors[active_freq_idx]
