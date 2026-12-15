# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Figure-space title, narrative, ruler, line, and endpoint artists."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from matplotlib import patheffects
from matplotlib.collections import LineCollection
from matplotlib.colors import Colormap, to_rgb
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch
from mpl_toolkits.mplot3d import proj3d  # type: ignore[import-untyped]
from mpl_toolkits.mplot3d.axes3d import Axes3D  # type: ignore[import-untyped]

from asa_35mm_of_music.config.visuals import VisualSettings
from asa_35mm_of_music.math_utils import format_frequency
from asa_35mm_of_music.models import FrameState, HelixGeometry, OverlayState, TrailEntry


@dataclass(frozen=True, slots=True)
class RenderLayout:
    """Contains projected endpoint coordinates shared by figure-space artists.

    Args:
        base_x: Projected base x coordinate in figure space.
        base_y: Projected base y coordinate in figure space.
        apex_x: Projected apex x coordinate in figure space.
        apex_y: Projected apex y coordinate in figure space.
        line_y: Shared y coordinate for the unfolded line.
        left_x: Left boundary used for millimeter mapping.
        right_x: Right boundary used for millimeter mapping.
    """

    base_x: float
    base_y: float
    apex_x: float
    apex_y: float
    line_y: float
    left_x: float
    right_x: float

    def millimeters_to_figure_x(
        self,
        millimeters: float,
        cochlea_length_mm: float,
    ) -> float:
        """Maps a cochlear position in millimeters to a figure x coordinate."""
        fraction = (millimeters + cochlea_length_mm / 2.0) / cochlea_length_mm
        return self.left_x + fraction * (self.right_x - self.left_x)


@dataclass(frozen=True, slots=True)
class OverlayRenderContext:
    """Defines the figure-space lifecycle around non-overlay foreground drawing.

    Args:
        axes_position: Axes rectangle applied after header creation and before projection.
            ``None`` explicitly selects the legacy header-only lifecycle.
        draw_foreground: Callback that draws root-owned figure-space content between the
            ruler and endpoint dots. It must be present exactly when ``axes_position`` is.
    """

    axes_position: tuple[float, float, float, float] | None
    draw_foreground: Callable[[RenderLayout], None] | None
    batch_lines: bool = False

    def __post_init__(self) -> None:
        """Validates that complete and header-only lifecycles cannot be mixed."""
        if (self.axes_position is None) != (self.draw_foreground is None):
            raise ValueError(
                "axes_position and draw_foreground must either both be provided or both be None"
            )

    @classmethod
    def header_only(cls) -> OverlayRenderContext:
        """Builds the explicit lifecycle used by the compatibility header wrapper."""
        return cls(axes_position=None, draw_foreground=None)


class OverlayArtist:
    """Draws title, narrative, ruler, gradient line, and endpoint overlays."""

    def __init__(
        self,
        settings: VisualSettings,
        colormap: Colormap,
        greenwood_to_millimeters: Callable[[float], float],
        greenwood_arc: Callable[[float], float],
        frequency_ticks: tuple[int, ...],
        line_stretch_bounds: tuple[float, float],
    ) -> None:
        """Stores narrowly scoped rendering dependencies.

        Args:
            settings: Visual styling values.
            colormap: Greenwood-banded matplotlib color map.
            greenwood_to_millimeters: Frequency-to-place conversion.
            greenwood_arc: Frequency-to-normalized-arc conversion.
            frequency_ticks: Filtered frequency-axis tick values.
            line_stretch_bounds: Legacy nominal left and right figure positions.
        """

        self._settings = settings
        self._colormap = colormap
        self._greenwood_to_millimeters = greenwood_to_millimeters
        self._greenwood_arc = greenwood_arc
        self._frequency_ticks = frequency_ticks
        self._line_stretch_bounds = line_stretch_bounds
        self._text_y_byline = settings.text_y_title - settings.text_row_step
        self._text_y_trail = tuple(
            settings.text_y_title - (index + 2) * settings.text_row_step - 0.01
            for index in range(6)
        )

    def draw(
        self,
        fig: Figure,
        ax: Axes3D,
        state: FrameState,
        context: OverlayRenderContext | None = None,
    ) -> None:
        """Draws all extracted overlays in their legacy rendering order.

        Args:
            fig: Destination matplotlib figure.
            ax: Three-dimensional axes used for endpoint projection.
            state: Complete immutable state for the current frame.
            context: Optional figure-space lifecycle and intervening foreground
                renderer. Omitting it draws the header-only compatibility surface.
        """

        context = context or OverlayRenderContext.header_only()
        self._draw_header(
            fig,
            state.phase_trail,
            state.overlay,
            visible_phase_titles=state.visible_phase_titles,
            title_alpha=state.alpha.title,
            trail_alpha=state.alpha.trail,
            dot_alpha=state.alpha.dots,
            cochlea_length_mm=state.geometry.cochlea_length_mm,
        )
        if context.axes_position is None or context.draw_foreground is None:
            return
        ax.set_position(context.axes_position)
        layout = self._project_layout(fig, ax, state.geometry, state.overlay)
        self._draw_ruler(fig, state, layout, context.batch_lines)
        context.draw_foreground(layout)
        self._draw_endpoints(fig, state, layout)

    def _draw_header(
        self,
        fig: Figure,
        phase_trail: tuple[TrailEntry, ...],
        overlay: OverlayState,
        *,
        visible_phase_titles: frozenset[str] | None = None,
        title_alpha: float = 1.0,
        trail_alpha: float = 1.0,
        dot_alpha: float = 1.0,
        cochlea_length_mm: float,
    ) -> None:
        """Draws legacy-compatible title, trail, badges, and endpoint legend.

        Args:
            fig: Destination matplotlib figure.
            phase_trail: Ordered narrative group rows.
            overlay: Pre-resolved overlay timing state.
            visible_phase_titles: Named rows to draw without changing their positions.
            title_alpha: Main title and byline opacity.
            trail_alpha: Narrative trail opacity.
            dot_alpha: Endpoint legend opacity.
            cochlea_length_mm: Unfolded cochlea length in millimeters.
        """

        settings = self._settings
        if title_alpha > 0.0:
            fig.text(
                0.50,
                settings.text_y_title,
                settings.title_text,
                ha="center",
                fontsize=settings.font_title + 4,
                fontweight="bold",
                color=(*to_rgb(settings.title_glow_color), title_alpha * 0.25),
                path_effects=[
                    patheffects.withStroke(
                        linewidth=4,
                        foreground=(
                            *to_rgb(settings.title_glow_color),
                            title_alpha * 0.10,
                        ),
                    )
                ],
            )
            fig.text(
                0.50,
                settings.text_y_title,
                settings.title_text,
                ha="center",
                fontsize=settings.font_title + 4,
                fontweight="bold",
                color=(*to_rgb(settings.title_color), title_alpha),
            )
            fig.text(
                0.50,
                self._text_y_byline,
                settings.byline_text,
                ha="center",
                fontsize=settings.font_stamp,
                fontweight="normal",
                linespacing=1.7,
                color=(*to_rgb(settings.text_secondary_color), title_alpha * 0.70),
            )
        if trail_alpha > 0.0:
            name_rgb = to_rgb(settings.text_primary_color)
            active_rgb = to_rgb("#99aaee")
            offset_x = 0.12
            arrow_x = 0.02 + offset_x
            group_x = 0.04 + offset_x
            description_x = 0.20 + offset_x
            bar_height = settings.text_row_step * 0.95
            bar_x = arrow_x - 0.018
            bar_width = 0.76
            for group_index, (group_name, description, is_active) in enumerate(phase_trail):
                if (
                    group_name
                    and visible_phase_titles is not None
                    and group_name not in visible_phase_titles
                ):
                    continue
                y = self._text_y_trail[group_index]
                name_alpha = trail_alpha
                badge_y = y
                if trail_alpha < 1.0:
                    badge_alpha = max(0.0, (trail_alpha - 0.3) / 0.7) ** 0.6
                elif is_active:
                    progress = overlay.badge_progress.get(group_name, 1.0)
                    if progress is None:
                        badge_alpha = 0.0
                        name_alpha = 0.0
                    else:
                        badge_alpha = 1.0
                        name_alpha = progress
                        previous_index = max(group_index - 1, 0)
                        previous_y = self._text_y_trail[previous_index]
                        badge_y = previous_y + (y - previous_y) * progress
                else:
                    badge_alpha = 1.0
                if is_active and badge_alpha > 0.0:
                    # The highlight must precede text so its z-order remains unchanged.
                    bar = FancyBboxPatch(
                        (bar_x, badge_y - bar_height * 0.33),
                        bar_width,
                        bar_height,
                        boxstyle="round,pad=0.003",
                        facecolor=active_rgb,
                        alpha=badge_alpha * 0.18,
                        edgecolor="none",
                        transform=fig.transFigure,
                        zorder=0,
                    )
                    fig.patches.append(bar)
                if is_active and badge_alpha > 0.0:
                    fig.text(
                        arrow_x,
                        badge_y + 0.008,
                        "▶",
                        ha="center",
                        va="center",
                        fontsize=settings.font_badge + 6,
                        color=(*active_rgb, badge_alpha),
                    )
                fig.text(
                    group_x,
                    y,
                    group_name,
                    ha="left",
                    fontsize=settings.font_badge,
                    fontweight="bold",
                    color=(*name_rgb, name_alpha),
                )
                fig.text(
                    description_x,
                    y,
                    description,
                    ha="left",
                    fontsize=settings.font_badge,
                    color=(*to_rgb(settings.text_primary_color), name_alpha),
                )

        if dot_alpha > 0.0:
            legend_x = self._legend_x(cochlea_length_mm) - 0.04
            fig.text(
                legend_x,
                settings.legend_y_apex,
                "●",
                color=(*to_rgb(settings.apex_color), dot_alpha),
                fontsize=settings.font_legend + 6,
                ha="left",
                va="center",
            )
            fig.text(
                legend_x + 0.022,
                settings.legend_y_apex,
                "Apex  (low freq)",
                color=(*to_rgb(settings.apex_color), dot_alpha),
                fontsize=settings.font_legend,
                ha="left",
                va="center",
            )
            fig.text(
                legend_x,
                settings.legend_y_base,
                "●",
                color=(*to_rgb(settings.base_color), dot_alpha),
                fontsize=settings.font_legend + 6,
                ha="left",
                va="center",
            )
            fig.text(
                legend_x + 0.022,
                settings.legend_y_base,
                "Base  (high freq)",
                color=(*to_rgb(settings.base_color), dot_alpha),
                fontsize=settings.font_legend,
                ha="left",
                va="center",
            )

    def _project_layout(
        self,
        fig: Figure,
        ax: Axes3D,
        geometry: HelixGeometry,
        overlay: OverlayState,
    ) -> RenderLayout:
        """Projects helix endpoints into immutable figure-space layout values.

        Args:
            fig: Destination matplotlib figure.
            ax: Three-dimensional axes used for projection.
            geometry: Coordinates whose endpoints are projected.
            overlay: Pre-resolved overlay timing state.

        Returns:
            Immutable projected layout shared by subsequent artists.
        """

        # Projection needs the final axes aspect, not a rasterized intermediate frame.
        ax.apply_aspect()

        def figure_coordinates(
            x_coordinate: float,
            y_coordinate: float,
            z_coordinate: float,
        ) -> tuple[float, float]:
            x_projected, y_projected, _ = proj3d.proj_transform(
                x_coordinate,
                y_coordinate,
                z_coordinate,
                ax.get_proj(),
            )
            display = ax.transData.transform((x_projected, y_projected))
            result = fig.transFigure.inverted().transform(display)
            return float(result[0]), float(result[1])

        base_x, base_y = figure_coordinates(
            geometry.x[0],
            geometry.y[0],
            geometry.z[0],
        )
        apex_x, apex_y = figure_coordinates(
            geometry.x[-1],
            geometry.y[-1],
            geometry.z[-1],
        )
        line_y = (base_y + apex_y) / 2.0
        if overlay.line_crossfade > 0.0:
            base_y = line_y
            apex_y = line_y
        return RenderLayout(
            base_x=base_x,
            base_y=base_y,
            apex_x=apex_x,
            apex_y=apex_y,
            line_y=line_y,
            left_x=apex_x,
            right_x=base_x,
        )

    def _draw_ruler(
        self,
        fig: Figure,
        state: FrameState,
        layout: RenderLayout,
        batch_lines: bool = False,
    ) -> None:
        """Draws the gradient line and dual-scale ruler in legacy call order.

        Args:
            fig: Destination matplotlib figure.
            state: Complete immutable state for the current frame.
            layout: Projected figure-space endpoint layout.
        """

        settings = self._settings
        if state.unfold_progress < settings.millimeter_ruler_fade_start:
            return
        fade = min(
            1.0,
            (state.unfold_progress - settings.millimeter_ruler_fade_start)
            / (settings.millimeter_ruler_fade_end - settings.millimeter_ruler_fade_start),
        )

        if state.overlay.line_crossfade > 0.0:
            point_count = len(state.geometry.arc_length)
            segment_indexes = np.round(
                np.linspace(
                    0,
                    point_count - 1,
                    settings.segment_count + 1,
                )
            ).astype(int)
            segment_arcs = state.geometry.arc_length[segment_indexes]
            segments = []
            line_colors = []
            widths = []
            for index in range(settings.segment_count):
                x_start = layout.base_x + segment_arcs[index] * (layout.apex_x - layout.base_x)
                x_end = layout.base_x + segment_arcs[index + 1] * (layout.apex_x - layout.base_x)
                red, green, blue, _ = self._colormap(segment_arcs[index])
                for line_width, alpha in zip(
                    settings.glow_widths,
                    settings.glow_alpha,
                    strict=True,
                ):
                    if batch_lines:
                        segments.append(((x_start, layout.line_y), (x_end, layout.line_y)))
                        line_colors.append((red, green, blue, alpha * state.overlay.line_crossfade))
                        widths.append(line_width)
                        continue
                    fig.add_artist(
                        Line2D(
                            [x_start, x_end],
                            [layout.line_y, layout.line_y],
                            transform=fig.transFigure,
                            color=(
                                red,
                                green,
                                blue,
                                alpha * state.overlay.line_crossfade,
                            ),
                            lw=line_width,
                            solid_capstyle="butt",
                            zorder=5,
                        )
                    )
            if batch_lines:
                fig.add_artist(
                    LineCollection(
                        segments,
                        transform=fig.transFigure,
                        colors=line_colors,
                        linewidths=widths,
                        capstyle="butt",
                        zorder=5,
                    )
                )

        point_count = len(state.geometry.arc_length)
        segment_indexes = np.round(
            np.linspace(0, point_count - 1, settings.segment_count + 1)
        ).astype(int)
        segment_arcs = state.geometry.arc_length[segment_indexes]

        def frequency_color(frequency: int) -> tuple[float, float, float, float]:
            arc = self._frequency_arc(frequency)
            segment = int(
                np.clip(
                    np.searchsorted(segment_arcs, arc, side="right") - 1,
                    0,
                    settings.segment_count - 1,
                )
            )
            return (*self._colormap(segment_arcs[segment])[:3], fade)

        half_mm = (
            int(state.geometry.cochlea_length_mm / 2 / settings.ruler_tick_step_mm)
            * settings.ruler_tick_step_mm
        )
        tick_values = list(range(-half_mm, half_mm + 1, settings.ruler_tick_step_mm))
        spine_y = (settings.x_ruler_label_y_figure + settings.millimeter_label_y_figure) / 2
        x_hz_label = self._legend_x(state.geometry.cochlea_length_mm)

        if state.overlay.ruler_spine_alpha > 0:
            x_spine_left = (
                min(
                    layout.millimeters_to_figure_x(
                        -half_mm,
                        state.geometry.cochlea_length_mm,
                    ),
                    layout.millimeters_to_figure_x(
                        self._greenwood_to_millimeters(self._frequency_ticks[0]),
                        state.geometry.cochlea_length_mm,
                    ),
                )
                - 0.006
            )
            x_spine_right = (
                max(
                    layout.millimeters_to_figure_x(
                        half_mm,
                        state.geometry.cochlea_length_mm,
                    ),
                    layout.millimeters_to_figure_x(
                        self._greenwood_to_millimeters(self._frequency_ticks[-1]),
                        state.geometry.cochlea_length_mm,
                    ),
                )
                + 0.006
            )
            fig.add_artist(
                Line2D(
                    [x_spine_left, x_spine_right],
                    [spine_y, spine_y],
                    transform=fig.transFigure,
                    color=(
                        1.0,
                        1.0,
                        1.0,
                        fade * 0.40 * state.overlay.ruler_spine_alpha,
                    ),
                    lw=0.9,
                    solid_capstyle="butt",
                )
            )

        for value in tick_values:
            alpha = state.overlay.millimeter_tick_alphas.get(value, 0.0)
            if alpha > 0:
                x_position = layout.millimeters_to_figure_x(
                    value,
                    state.geometry.cochlea_length_mm,
                )
                fig.add_artist(
                    Line2D(
                        [x_position, x_position],
                        [
                            spine_y,
                            spine_y + settings.ruler_tick_height_figure,
                        ],
                        transform=fig.transFigure,
                        color=(1.0, 1.0, 1.0, fade * 0.60 * alpha),
                        lw=0.9,
                    )
                )

        for frequency in self._frequency_ticks:
            alpha = state.overlay.frequency_tick_alphas.get(frequency, 0.0)
            if alpha > 0:
                x_position = layout.millimeters_to_figure_x(
                    self._greenwood_to_millimeters(frequency),
                    state.geometry.cochlea_length_mm,
                )
                fig.add_artist(
                    Line2D(
                        [x_position, x_position],
                        [spine_y - settings.ruler_tick_height_figure, spine_y],
                        transform=fig.transFigure,
                        color=(*frequency_color(frequency)[:3], fade * alpha),
                        lw=1.2,
                    )
                )

        for value in tick_values:
            alpha = state.overlay.millimeter_tick_alphas.get(value, 0.0)
            if alpha > 0:
                fig.text(
                    layout.millimeters_to_figure_x(
                        value,
                        state.geometry.cochlea_length_mm,
                    ),
                    settings.x_ruler_label_y_figure,
                    str(value),
                    ha="center",
                    va="bottom",
                    color=(
                        *to_rgb(settings.text_secondary_color),
                        fade * 0.65 * alpha,
                    ),
                    fontsize=settings.font_legend,
                )
        if state.overlay.millimeter_label_alpha > 0:
            fig.text(
                x_hz_label - 0.02,
                settings.x_ruler_label_y_figure,
                "(mm)",
                ha="left",
                va="bottom",
                color=(
                    *to_rgb(settings.text_secondary_color),
                    fade * 0.65 * state.overlay.millimeter_label_alpha,
                ),
                fontsize=settings.font_legend,
            )

        for frequency in self._frequency_ticks:
            alpha = state.overlay.frequency_tick_alphas.get(frequency, 0.0)
            if alpha > 0:
                fig.text(
                    layout.millimeters_to_figure_x(
                        self._greenwood_to_millimeters(frequency),
                        state.geometry.cochlea_length_mm,
                    ),
                    settings.millimeter_label_y_figure,
                    format_frequency(frequency, settings.frequency_label_use_k),
                    ha="center",
                    va="top",
                    color=(*frequency_color(frequency)[:3], fade * alpha),
                    fontsize=settings.font_legend,
                    fontweight="bold",
                )
        if state.overlay.frequency_label_alpha > 0:
            fig.text(
                x_hz_label - 0.02,
                settings.millimeter_label_y_figure,
                " (Hz)",
                ha="left",
                va="top",
                color=(
                    *to_rgb(settings.base_color),
                    fade * state.overlay.frequency_label_alpha,
                ),
                fontsize=settings.font_legend,
            )

        if state.overlay.greenwood_alpha > 0:
            greenwood_rgb = self._colormap(0.45)[:3]
            fig.text(
                0.50,
                settings.greenwood_label_y_figure,
                r"$f = 165.4 \cdot (10^{2.1\,x} - 0.88)$ Hz,  $x = d \,/\, 35\,$mm"
                r"  (Greenwood 1961,1990)",
                ha="center",
                va="top",
                color=(
                    *greenwood_rgb,
                    fade * 0.75 * state.overlay.greenwood_alpha,
                ),
                fontsize=settings.font_stamp,
            )

    def _draw_endpoints(
        self,
        fig: Figure,
        state: FrameState,
        layout: RenderLayout,
    ) -> None:
        """Draws endpoint dots after ruler-dependent foreground artists.

        Args:
            fig: Destination matplotlib figure.
            state: Complete immutable state for the current frame.
            layout: Projected figure-space endpoint layout.
        """

        if state.alpha.dots > 0:
            dot_size = self._settings.font_legend * 1.4
            fig.text(
                layout.base_x,
                layout.base_y,
                "\u25cf",
                ha="center",
                va="center",
                fontsize=dot_size,
                color=(*to_rgb(self._settings.base_color), state.alpha.dots),
            )
            fig.text(
                layout.apex_x,
                layout.apex_y,
                "\u25cf",
                ha="center",
                va="center",
                fontsize=dot_size,
                color=(*to_rgb(self._settings.apex_color), state.alpha.dots),
            )

    def _frequency_arc(self, frequency: float) -> float:
        return self._greenwood_arc(frequency)

    def _legend_x(self, cochlea_length_mm: float) -> float:
        frequency_x = self._greenwood_to_millimeters(self._frequency_ticks[-1])
        fraction = (frequency_x + cochlea_length_mm / 2.0) / cochlea_length_mm
        left, right = self._line_stretch_bounds
        return left + fraction * (right - left) + 0.04
