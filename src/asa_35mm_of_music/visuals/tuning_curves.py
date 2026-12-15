# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Figure-space basilar-membrane tuning-curve artist."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

import numpy as np
import numpy.typing as npt
from matplotlib import colors as mcolors
from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon
from matplotlib.textpath import TextToPath

from asa_35mm_of_music.config.visuals import VisualSettings
from asa_35mm_of_music.math_utils import greenwood_arc, greenwood_to_mm, lerp
from asa_35mm_of_music.models import FrameState, HairCellModulation


class BasilarMembraneResponse(Protocol):
    """Callable contract for the optional ODE response implementation."""

    def __call__(
        self,
        frequency_hz: float,
        *,
        L_mm: float,
        n_places: int,
        active: bool,
        Q_passive: float,
        active_gain: float,
        active_sigma_mm: float,
    ) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]]:
        """Returns basilar-membrane places and response amplitudes for one frequency."""


class TuningCurveArtist:
    """Draws active/passive tuning curves and resolves hair-cell modulation."""

    def __init__(
        self,
        settings: VisualSettings,
        excitation_frequencies_hz: Sequence[float],
        excitation_colors: Sequence[str],
        cochlea_length_mm: float,
        line_bounds_figure: tuple[float, float],
        ode_response: BasilarMembraneResponse | None = None,
    ) -> None:
        """Stores stable curve settings and the optional injected ODE response.

        Args:
            settings: Visual styling and tuning-curve parameters.
            excitation_frequencies_hz: Ordered frequencies addressed by frame state.
            excitation_colors: Matplotlib colors aligned with excitation frequencies.
            cochlea_length_mm: Length represented by the unfolded cochlear line.
            line_bounds_figure: Left and right figure-x positions of that line.
            ode_response: Optional ODE response callable, required only when enabled.
        """

        self._settings = settings
        self._excitation_frequencies_hz = tuple(excitation_frequencies_hz)
        self._excitation_colors = tuple(excitation_colors)
        self._cochlea_length_mm = cochlea_length_mm
        self._line_bounds_figure = line_bounds_figure
        self._ode_response = ode_response
        if settings.tuning_curve_use_ode and ode_response is None:
            raise ValueError("ode_response is required when tuning_curve_use_ode is enabled")

    def draw(
        self,
        fig: Figure,
        line_y_fig: float,
        state: FrameState,
    ) -> HairCellModulation:
        """Draws afterglow and active curves, then resolves bundle modulation.

        Args:
            fig: Matplotlib figure receiving figure-space artists.
            line_y_fig: Figure-y position of the unfolded basilar membrane.
            state: Complete immutable state for the current frame.

        Returns:
            Immutable modulation values consumed by hair-cell drawing.
        """

        if state.afterglow_note_index is not None and state.afterglow_alpha > 0.0:
            self.draw_curve(
                fig,
                self._excitation_frequencies_hz[state.afterglow_note_index],
                line_y_fig,
                state.afterglow_alpha,
                self._excitation_colors[state.afterglow_note_index],
                show_labels=False,
            )
        if state.active_note_index is not None and state.tuning_curve_alpha > 0.0:
            self.draw_curve(
                fig,
                self._excitation_frequencies_hz[state.active_note_index],
                line_y_fig,
                state.tuning_curve_alpha,
                self._excitation_colors[state.active_note_index],
            )

        hair_cell_xs = np.linspace(
            -(self._cochlea_length_mm / 2) * 0.96,
            (self._cochlea_length_mm / 2) * 0.96,
            self._settings.hair_cell_count,
        )
        if state.active_note_index is not None and state.tuning_curve_alpha > 0.0:
            tuning_frequency = self._excitation_frequencies_hz[state.active_note_index]
            tuning_x_cf = float(greenwood_to_mm(tuning_frequency, self._cochlea_length_mm))
            tuning_arc = float(greenwood_arc(tuning_frequency))
            tuning_sigma_apical = lerp(
                self._settings.tuning_curve_sigma_soft_apical_hf,
                self._settings.tuning_curve_sigma_soft_apical_lf,
                tuning_arc,
            )
            tuning_sigma_basal = lerp(
                self._settings.tuning_curve_sigma_soft_basal_hf,
                self._settings.tuning_curve_sigma_soft_basal_lf,
                tuning_arc,
            )
            hair_cell_envelope = np.array(
                [
                    np.exp(
                        -0.5
                        * (
                            (x_mm - tuning_x_cf)
                            / (tuning_sigma_apical if x_mm <= tuning_x_cf else tuning_sigma_basal)
                        )
                        ** 2
                    )
                    for x_mm in hair_cell_xs
                ]
            )
        else:
            hair_cell_envelope = np.ones(self._settings.hair_cell_count)

        return HairCellModulation(
            appearance_progress=state.hair_cell.appearance_progress,
            micro_motion_frame=state.hair_cell.micro_motion_frame,
            tuning_envelope=tuple(float(value) for value in hair_cell_envelope),
            tuning_alpha=state.tuning_curve_alpha,
        )

    def draw_curve(
        self,
        fig: Figure,
        frequency_hz: float,
        line_y_fig: float,
        tuning_alpha: float,
        note_color: str,
        show_labels: bool = True,
    ) -> None:
        """Draws one legacy-compatible active/passive tuning-curve pair.

        Args:
            fig: Matplotlib figure receiving figure-space artists.
            frequency_hz: Tone frequency in hertz.
            line_y_fig: Figure-y position of the unfolded basilar membrane.
            tuning_alpha: Curve opacity.
            note_color: Active response color.
            show_labels: Whether to draw active/passive peak labels.
        """

        settings = self._settings
        x_cf = float(greenwood_to_mm(frequency_hz, self._cochlea_length_mm))
        cf_fx = self._millimeters_to_figure_x(x_cf)

        x_mm = np.linspace(
            -self._cochlea_length_mm / 2,
            self._cochlea_length_mm / 2,
            600,
        )
        fx = np.array([self._millimeters_to_figure_x(float(value)) for value in x_mm])

        arc = float(greenwood_arc(frequency_hz))
        arc_e = float(np.clip(arc * settings.tuning_curve_shape_exaggeration, 0.0, 1.0))
        sigma_soft_apical = lerp(
            settings.tuning_curve_sigma_soft_apical_hf,
            settings.tuning_curve_sigma_soft_apical_lf,
            arc_e,
        )
        sigma_soft_basal = lerp(
            settings.tuning_curve_sigma_soft_basal_hf,
            settings.tuning_curve_sigma_soft_basal_lf,
            arc_e,
        )
        sigma_loud_apical = lerp(
            settings.tuning_curve_sigma_loud_apical_hf,
            settings.tuning_curve_sigma_loud_apical_lf,
            arc_e,
        )
        sigma_loud_basal = lerp(
            settings.tuning_curve_sigma_loud_basal_hf,
            settings.tuning_curve_sigma_loud_basal_lf,
            arc_e,
        )
        peak_soft = lerp(
            settings.tuning_curve_peak_soft_hf_figure,
            settings.tuning_curve_peak_soft_lf_figure,
            arc_e,
        )
        peak_loud = lerp(
            settings.tuning_curve_peak_loud_hf_figure,
            settings.tuning_curve_peak_loud_lf_figure,
            arc_e,
        )

        figure_per_mm = (
            self._line_bounds_figure[1] - self._line_bounds_figure[0]
        ) / self._cochlea_length_mm
        loud_label_offset = sigma_loud_apical * figure_per_mm * 1.6

        def envelope(
            sigma_basal: float,
            sigma_apical: float,
            peak: float,
        ) -> npt.NDArray[np.float64]:
            distance = x_mm - x_cf
            # Greenwood positions increase from apex (left) to base (right).
            sigma = np.where(distance <= 0, sigma_apical, sigma_basal)
            return peak * np.exp(-0.5 * (distance / sigma) ** 2)

        if settings.tuning_curve_use_ode:
            assert self._ode_response is not None
            _, amplitude_loud_normalized = self._ode_response(
                frequency_hz,
                L_mm=self._cochlea_length_mm,
                n_places=600,
                active=False,
                Q_passive=settings.tuning_curve_ode_q_passive,
                active_gain=settings.tuning_curve_ode_active_gain,
                active_sigma_mm=settings.tuning_curve_ode_active_sigma,
            )
            _, amplitude_soft_normalized = self._ode_response(
                frequency_hz,
                L_mm=self._cochlea_length_mm,
                n_places=600,
                active=True,
                Q_passive=settings.tuning_curve_ode_q_passive,
                active_gain=settings.tuning_curve_ode_active_gain,
                active_sigma_mm=settings.tuning_curve_ode_active_sigma,
            )
            amplitude_loud = amplitude_loud_normalized * peak_loud
            amplitude_soft = amplitude_soft_normalized * peak_soft
        else:
            amplitude_loud = envelope(sigma_loud_basal, sigma_loud_apical, peak_loud)
            amplitude_soft = envelope(sigma_soft_basal, sigma_soft_apical, peak_soft)

        note_rgb = mcolors.to_rgb(note_color)
        loud_rgb = mcolors.to_rgb(settings.text_secondary_color)
        curves = [
            (
                amplitude_loud,
                loud_rgb,
                settings.tuning_curve_line_alpha * 0.55,
                settings.tuning_curve_fill_alpha * 0.70,
                1.1,
                "Loud tone",
                loud_label_offset,
            ),
            (
                amplitude_soft,
                note_rgb,
                settings.tuning_curve_line_alpha,
                settings.tuning_curve_fill_alpha,
                1.5,
                "Soft tone",
                0.0,
            ),
        ]

        for amplitude, color, line_alpha, fill_alpha, line_width, label, label_offset in curves:
            fy = line_y_fig + amplitude

            if settings.tuning_curve_tail_threshold > 0 and amplitude.max() > 0:
                mask = amplitude > amplitude.max() * settings.tuning_curve_tail_threshold
                indexes = np.where(mask)[0]
                start_index = max(indexes[0] - 1, 0)
                end_index = min(indexes[-1] + 2, len(fx))
                fx_trimmed, fy_trimmed = (
                    fx[start_index:end_index],
                    fy[start_index:end_index],
                )
            else:
                fx_trimmed, fy_trimmed = fx, fy

            polygon_x = np.concatenate([fx_trimmed, fx_trimmed[::-1]])
            polygon_y = np.concatenate([fy_trimmed, np.full_like(fx_trimmed, line_y_fig)])
            fig.add_artist(
                Polygon(
                    np.column_stack([polygon_x, polygon_y]),
                    transform=fig.transFigure,
                    closed=True,
                    facecolor=(*color, fill_alpha * tuning_alpha),
                    edgecolor="none",
                    zorder=2,
                )
            )

            for glow_width, glow_alpha in [
                (line_width * 7, 0.05 * settings.tuning_curve_glow_multiplier),
                (line_width * 2.5, 0.13 * settings.tuning_curve_glow_multiplier),
                (line_width, line_alpha),
            ]:
                fig.add_artist(
                    Line2D(
                        fx_trimmed,
                        fy_trimmed,
                        transform=fig.transFigure,
                        color=(*color, glow_alpha * tuning_alpha),
                        lw=glow_width,
                        solid_capstyle="round",
                        zorder=3,
                    )
                )

            if show_labels:
                peak_fy = line_y_fig + float(amplitude.max())
                label_x = cf_fx - label_offset
                label_y = peak_fy + 0.013
                if label_offset:
                    left = self._line_bounds_figure[0]
                    shoulder_x = max(left, label_x)
                    text_width, _, _ = TextToPath().get_text_width_height_descent(
                        label, FontProperties(size=settings.font_stamp, style="italic"), False
                    )
                    half_width = text_width / (144 * fig.get_figwidth())
                    label_x = max(shoulder_x, left + half_width + 0.006)
                    if label_x > shoulder_x:
                        # Stack the labels when the left margin forces them together.
                        label_y = (
                            line_y_fig
                            + float(amplitude_soft.max())
                            + 0.013
                            + 1.25 * settings.font_stamp / (72 * fig.get_figheight())
                        )
                        fig.add_artist(
                            Line2D(
                                [shoulder_x, shoulder_x, label_x - half_width],
                                [float(np.interp(shoulder_x, fx, fy)), label_y, label_y],
                                transform=fig.transFigure,
                                color=(*color, tuning_alpha * 0.65),
                                lw=0.65,
                                zorder=4,
                            )
                        )
                fig.text(
                    label_x,
                    label_y,
                    label,
                    ha="center",
                    va="bottom",
                    transform=fig.transFigure,
                    color=(*color, tuning_alpha * 0.90),
                    fontsize=settings.font_stamp,
                    fontstyle="italic",
                )

    def _millimeters_to_figure_x(self, x_mm: float) -> float:
        frac = (x_mm + self._cochlea_length_mm / 2.0) / self._cochlea_length_mm
        left, right = self._line_bounds_figure
        return left + frac * (right - left)
