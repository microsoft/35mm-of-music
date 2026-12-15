# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Figure-space distortion-product otoacoustic-emission artist."""

from __future__ import annotations

import numpy as np
from matplotlib import colors as mcolors
from matplotlib.colors import Colormap
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon

from asa_35mm_of_music.config.visuals import VisualSettings
from asa_35mm_of_music.math_utils import greenwood_arc, greenwood_to_mm, lerp
from asa_35mm_of_music.models import FrameState
from asa_35mm_of_music.visuals.tuning_curves import TuningCurveArtist


class DpoaeArtist:
    """Draws primary tuning curves and their distortion-product ghost peak."""

    def __init__(
        self,
        settings: VisualSettings,
        tuning_curve_artist: TuningCurveArtist,
        colormap: Colormap,
        cochlea_length_mm: float,
        line_bounds_figure: tuple[float, float],
        default_f1_hz: float,
        default_f2_hz: float,
        distortion_product_gain: float,
        distortion_product_color: str,
    ) -> None:
        """Stores fixed DPOAE dependencies and presentation settings.

        Args:
            settings: Visual styling and tuning-curve parameters.
            tuning_curve_artist: Artist used for the two primary responses.
            colormap: Greenwood-banded matplotlib color map.
            cochlea_length_mm: Length represented by the unfolded cochlear line.
            line_bounds_figure: Left and right figure-x positions of that line.
            default_f1_hz: Compatibility default for the first primary frequency.
            default_f2_hz: Compatibility default for the second primary frequency.
            distortion_product_gain: Relative ghost-peak gain.
            distortion_product_color: Matplotlib color for the ghost peak.
        """

        self._settings = settings
        self._tuning_curve_artist = tuning_curve_artist
        self._colormap = colormap
        self._cochlea_length_mm = cochlea_length_mm
        self._line_bounds_figure = line_bounds_figure
        self._default_f1_hz = default_f1_hz
        self._default_f2_hz = default_f2_hz
        self._distortion_product_gain = distortion_product_gain
        self._distortion_product_color = distortion_product_color

    def draw(
        self,
        fig: Figure,
        line_y_fig: float,
        state: FrameState,
    ) -> None:
        """Draws the DPOAE response selected by immutable frame state.

        Args:
            fig: Matplotlib figure receiving figure-space artists.
            line_y_fig: Figure-y position of the unfolded basilar membrane.
            state: Complete immutable state for the current frame.
        """

        if (
            state.dpoae_f1_alpha <= 0.0
            and state.dpoae_f2_alpha <= 0.0
            and state.dpoae_dp_alpha <= 0.0
        ):
            return
        self.draw_curves(
            fig,
            line_y_fig,
            state.dpoae_f1_alpha,
            state.dpoae_f2_alpha,
            state.dpoae_dp_alpha,
            dpoae_f1=state.dpoae_f1_hz,
            dpoae_f2=state.dpoae_f2_hz,
        )

    def draw_curves(
        self,
        fig: Figure,
        line_y_fig: float,
        f1_alpha: float,
        f2_alpha: float,
        dp_alpha: float,
        dpoae_f1: float | None = None,
        dpoae_f2: float | None = None,
    ) -> None:
        """Draws one legacy-compatible DPOAE primary pair and ghost peak.

        Args:
            fig: Matplotlib figure receiving figure-space artists.
            line_y_fig: Figure-y position of the unfolded basilar membrane.
            f1_alpha: First-primary response opacity.
            f2_alpha: Second-primary response opacity.
            dp_alpha: Distortion-product response opacity.
            dpoae_f1: First primary frequency or the configured default.
            dpoae_f2: Second primary frequency or the configured default.
        """

        settings = self._settings
        f1_hz = dpoae_f1 if dpoae_f1 is not None else self._default_f1_hz
        f2_hz = dpoae_f2 if dpoae_f2 is not None else self._default_f2_hz
        distortion_product_frequency = 2.0 * f1_hz - f2_hz

        color_f1 = mcolors.to_hex(self._colormap(float(greenwood_arc(f1_hz))))
        color_f2 = mcolors.to_hex(self._colormap(float(greenwood_arc(f2_hz))))
        if f1_alpha > 0:
            self._tuning_curve_artist.draw_curve(
                fig,
                f1_hz,
                line_y_fig,
                f1_alpha,
                color_f1,
                show_labels=False,
            )
        if f2_alpha > 0:
            self._tuning_curve_artist.draw_curve(
                fig,
                f2_hz,
                line_y_fig,
                f2_alpha,
                color_f2,
                show_labels=False,
            )

        label_data = [
            (f1_hz, rf"$f_1$ = {int(f1_hz)} Hz", f1_alpha),
            (f2_hz, rf"$f_2$ = {int(f2_hz)} Hz", f2_alpha),
        ]
        for index, (frequency_hz, name, alpha) in enumerate(label_data):
            if alpha > 0.0:
                label_alpha = max(alpha, 0.75) * 0.85
                figure_x = self._millimeters_to_figure_x(
                    float(greenwood_to_mm(frequency_hz, self._cochlea_length_mm))
                )
                color = mcolors.to_rgb(
                    mcolors.to_hex(self._colormap(float(greenwood_arc(frequency_hz))))
                )
                y_base = line_y_fig + lerp(
                    settings.tuning_curve_peak_soft_hf_figure,
                    settings.tuning_curve_peak_soft_lf_figure,
                    float(
                        np.clip(
                            greenwood_arc(frequency_hz) * settings.tuning_curve_shape_exaggeration,
                            0.0,
                            1.0,
                        )
                    ),
                )
                y_offset = 0.050 if index == 1 else 0.020
                fig.text(
                    figure_x,
                    y_base + y_offset,
                    name,
                    ha="center",
                    va="bottom",
                    transform=fig.transFigure,
                    color=(*color, label_alpha),
                    fontsize=settings.font_stamp - 1,
                    fontweight="bold",
                )

        if dp_alpha <= 0:
            return

        x_cf = float(greenwood_to_mm(distortion_product_frequency, self._cochlea_length_mm))
        cf_fx = self._millimeters_to_figure_x(x_cf)
        x_mm = np.linspace(
            -self._cochlea_length_mm / 2,
            self._cochlea_length_mm / 2,
            600,
        )
        fx = np.array([self._millimeters_to_figure_x(float(value)) for value in x_mm])

        arc = float(greenwood_arc(distortion_product_frequency))
        arc_e = float(np.clip(arc * settings.tuning_curve_shape_exaggeration, 0.0, 1.0))
        sigma_basal = lerp(
            settings.tuning_curve_sigma_soft_basal_hf,
            settings.tuning_curve_sigma_soft_basal_lf,
            arc_e,
        )
        sigma_apical = lerp(
            settings.tuning_curve_sigma_soft_apical_hf,
            settings.tuning_curve_sigma_soft_apical_lf,
            arc_e,
        )
        peak_height = (
            lerp(
                settings.tuning_curve_peak_soft_hf_figure,
                settings.tuning_curve_peak_soft_lf_figure,
                arc_e,
            )
            * self._distortion_product_gain
        )

        distance = x_mm - x_cf
        sigma = np.where(distance <= 0, sigma_apical, sigma_basal)
        amplitude = peak_height * np.exp(-0.5 * (distance / sigma) ** 2)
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

        distortion_product_rgb = mcolors.to_rgb(self._distortion_product_color)

        polygon_x = np.concatenate([fx_trimmed, fx_trimmed[::-1]])
        polygon_y = np.concatenate([fy_trimmed, np.full_like(fx_trimmed, line_y_fig)])
        fig.add_artist(
            Polygon(
                np.column_stack([polygon_x, polygon_y]),
                transform=fig.transFigure,
                closed=True,
                facecolor=(
                    *distortion_product_rgb,
                    settings.tuning_curve_fill_alpha * dp_alpha * 0.8,
                ),
                edgecolor="none",
                zorder=3.1,
            )
        )

        for glow_width, glow_alpha in [
            (1.5 * 7, 0.05 * settings.tuning_curve_glow_multiplier),
            (1.5 * 2.5, 0.13 * settings.tuning_curve_glow_multiplier),
            (1.5, settings.tuning_curve_line_alpha),
        ]:
            fig.add_artist(
                Line2D(
                    fx_trimmed,
                    fy_trimmed,
                    transform=fig.transFigure,
                    color=(*distortion_product_rgb, glow_alpha * dp_alpha),
                    lw=glow_width,
                    solid_capstyle="round",
                    zorder=3.2,
                )
            )

        peak_fy = line_y_fig + float(amplitude.max())
        label = rf"$2f_1 - f_2$ = {int(distortion_product_frequency)} Hz  " "(DP ghost peak)"
        fig.text(
            cf_fx,
            peak_fy + 0.013,
            label,
            ha="center",
            va="bottom",
            transform=fig.transFigure,
            color=(*distortion_product_rgb, dp_alpha * 0.90),
            fontsize=settings.font_stamp - 1,
            fontstyle="italic",
        )

    def _millimeters_to_figure_x(self, x_mm: float) -> float:
        frac = (x_mm + self._cochlea_length_mm / 2.0) / self._cochlea_length_mm
        left, right = self._line_bounds_figure
        return left + frac * (right - left)
