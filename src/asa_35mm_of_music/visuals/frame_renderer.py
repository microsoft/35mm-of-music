# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""State-driven matplotlib frame composition and PNG output."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import colors
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrow, Rectangle
from mpl_toolkits.mplot3d import proj3d  # type: ignore[import-untyped]
from mpl_toolkits.mplot3d.axes3d import Axes3D  # type: ignore[import-untyped]

from asa_35mm_of_music.config import ApplicationSettings
from asa_35mm_of_music.math_utils import lerp
from asa_35mm_of_music.models import FrameState, HairCellModulation, HelixGeometry
from asa_35mm_of_music.visuals.credits import CreditsArtist
from asa_35mm_of_music.visuals.dpoae import DpoaeArtist
from asa_35mm_of_music.visuals.helix import HelixArtist
from asa_35mm_of_music.visuals.keyboard import KeyboardArtist
from asa_35mm_of_music.visuals.overlay import (
    OverlayArtist,
    OverlayRenderContext,
    RenderLayout,
)
from asa_35mm_of_music.visuals.raster import CachedTextCanvas
from asa_35mm_of_music.visuals.tuning_curves import TuningCurveArtist


class FrameRenderingError(RuntimeError):
    """Reports a failed frame render with its frame number and destination."""

    def __init__(self, frame_index: int, output_path: Path) -> None:
        """Builds a contextual rendering failure.

        Args:
            frame_index: Global index of the frame that failed.
            output_path: Intended PNG destination.
        """

        self.frame_index = frame_index
        self.output_path = Path(output_path)
        super().__init__(f"failed to render frame {frame_index} to {self.output_path}")

    def __reduce__(self) -> tuple[type[FrameRenderingError], tuple[int, Path]]:
        """Preserves frame context when failures cross process boundaries."""

        return type(self), (self.frame_index, self.output_path)


class FrameRenderer:
    """Owns figure lifecycle and deterministic composition of all visual artists."""

    def __init__(
        self,
        settings: ApplicationSettings,
        helix_artist: HelixArtist,
        overlay_artist: OverlayArtist,
        keyboard_artist: KeyboardArtist,
        tuning_curve_artist: TuningCurveArtist,
        dpoae_artist: DpoaeArtist,
        credits_artist: CreditsArtist,
    ) -> None:
        """Stores rendering settings and injected visual collaborators.

        Args:
            settings: Complete typed application settings.
            helix_artist: Three-dimensional helix artist.
            overlay_artist: Header, ruler, line, and endpoint artist.
            keyboard_artist: Piano keyboard artist.
            tuning_curve_artist: Cochlear tuning-curve artist.
            dpoae_artist: Distortion-product artist.
            credits_artist: Credits and outro artist.
        """

        self._settings = settings
        self._rendering = settings.rendering
        self._visuals = settings.visuals
        self._helix_artist = helix_artist
        self._overlay_artist = overlay_artist
        self._keyboard_artist = keyboard_artist
        self._tuning_curve_artist = tuning_curve_artist
        self._dpoae_artist = dpoae_artist
        self._credits_artist = credits_artist
        self._raw_figure: Figure | None = None
        self._raw_axes: Axes3D | None = None
        self._raw_credits_artist: CreditsArtist | None = None

    def render(
        self,
        frame_index: int,
        geometry: HelixGeometry,
        state: FrameState,
        output_path: Path,
    ) -> None:
        """Renders and writes one frame, closing its figure on every exit path.

        Args:
            frame_index: Global frame index used for error context.
            geometry: Geometry to render.
            state: Complete resolved state for the frame.
            output_path: Explicit destination PNG path.

        Raises:
            FrameRenderingError: If figure creation, artist drawing, or saving fails.
        """

        figure: Figure | None = None
        try:
            figure = plt.figure(
                figsize=self._rendering.figsize,
                facecolor=self._visuals.background,
            )
            axes = figure.add_subplot(111, projection="3d")
            if state.credits_frame is not None or state.outro_frame is not None:
                self._credits_artist.draw(figure, axes, geometry, state)
                facecolor: object = figure.get_facecolor()
            else:
                self._draw_standard_frame(figure, axes, geometry, state)
                facecolor = self._visuals.background
            figure.savefig(
                output_path,
                dpi=self._rendering.dpi,
                facecolor=facecolor,
            )
        except Exception as error:
            raise FrameRenderingError(frame_index, output_path) from error
        finally:
            if figure is not None:
                plt.close(figure)

    def render_rgba(
        self,
        frame_index: int,
        geometry: HelixGeometry,
        state: FrameState,
    ) -> bytes:
        """Renders full-resolution raw pixels without PNG compression or disk I/O."""

        if self._raw_figure is None:
            self._raw_figure = Figure(
                figsize=self._rendering.figsize,
                dpi=self._rendering.dpi,
                facecolor=self._visuals.background,
            )
            CachedTextCanvas(self._raw_figure)
        figure = self._raw_figure
        figure.set_facecolor(self._visuals.background)
        canvas = figure.canvas
        try:
            if self._raw_axes is None:
                self._raw_axes = figure.add_subplot(111, projection="3d")
            axes = self._raw_axes
            if state.credits_frame is not None or state.outro_frame is not None:
                if self._raw_credits_artist is None:
                    self._raw_credits_artist = CreditsArtist(
                        self._credits_artist._settings,
                        self._credits_artist._colormap,
                        self._credits_artist._overlay_artist,
                        batch_lines=True,
                    )
                self._raw_credits_artist.draw(figure, axes, geometry, state)
            else:
                self._draw_standard_frame(figure, axes, geometry, state, batch_lines=True)
            canvas.draw()
            if not isinstance(canvas, FigureCanvasAgg):
                raise TypeError("Raw rendering requires an Agg canvas")
            return bytes(canvas.buffer_rgba())
        except Exception as error:
            raise FrameRenderingError(frame_index, Path("<raw-video-stream>")) from error
        finally:
            if state.credits_frame is not None or state.outro_frame is not None:
                figure.clear()
                self._raw_axes = None
            else:
                figure.artists.clear()
                figure.texts.clear()
                figure.patches.clear()
                if self._raw_axes is not None:
                    for artist in (*self._raw_axes.lines, *self._raw_axes.collections):
                        artist.remove()

    def _draw_standard_frame(
        self,
        figure: Figure,
        axes: Axes3D,
        geometry: HelixGeometry,
        state: FrameState,
        batch_lines: bool = False,
    ) -> None:
        if batch_lines:
            self._helix_artist.draw_batched(axes, geometry, state)
        else:
            self._helix_artist.draw(axes, geometry, state)
        line_y_figure = 0.0

        def draw_foreground(layout: RenderLayout) -> None:
            nonlocal line_y_figure
            line_y_figure = layout.line_y
            if state.unfold_progress < self._visuals.millimeter_ruler_fade_start:
                return

            modulation = self._tuning_curve_artist.draw(
                figure,
                line_y_figure,
                state,
            )
            self._dpoae_artist.draw(
                figure,
                line_y_figure,
                state,
            )
            if state.keyboard_background_alpha > 0.0:
                self._draw_response_axis(figure, layout, state)
            self._draw_hair_cells(
                figure,
                axes,
                layout,
                geometry,
                state,
                modulation,
                batch_lines,
            )

        self._overlay_artist.draw(
            figure,
            axes,
            state,
            OverlayRenderContext(
                axes_position=self._visuals.axes_rect,
                draw_foreground=draw_foreground,
                batch_lines=batch_lines,
            ),
        )
        self._keyboard_artist.draw(
            figure,
            line_y_figure,
            state,
        )
        if state.fade_to_black > 0.0:
            figure.patches.append(
                Rectangle(
                    (0, 0),
                    1,
                    1,
                    transform=figure.transFigure,
                    facecolor=(0, 0, 0, state.fade_to_black),
                    edgecolor="none",
                    zorder=9999,
                )
            )

    def _draw_response_axis(
        self,
        figure: Figure,
        layout: RenderLayout,
        state: FrameState,
    ) -> None:
        axis_x = layout.left_x - 0.018
        axis_color = (
            *colors.to_rgb(self._visuals.text_primary_color),
            state.keyboard_background_alpha * 0.65,
        )
        axis_bottom = layout.line_y
        axis_top = layout.line_y + self._visuals.tuning_curve_peak_soft_hf_figure * 1.35
        shaft_height = axis_top - axis_bottom
        arrow_head = shaft_height * 0.12
        figure.add_artist(
            Line2D(
                [axis_x, axis_x],
                [axis_bottom, axis_top - arrow_head],
                transform=figure.transFigure,
                color=axis_color,
                lw=1.1,
                solid_capstyle="butt",
            )
        )
        figure.add_artist(
            FancyArrow(
                axis_x,
                axis_top - arrow_head,
                0.0,
                arrow_head,
                width=0.0,
                head_width=0.006,
                head_length=arrow_head,
                length_includes_head=True,
                transform=figure.transFigure,
                color=axis_color,
                lw=0,
            )
        )
        figure.text(
            axis_x - 0.007,
            (axis_bottom + axis_top) / 2,
            "BM amplitude" if state.phase_label == "7b" else "Relative BM sensitivity",
            ha="center",
            va="center",
            rotation=90,
            transform=figure.transFigure,
            color=axis_color,
            fontsize=self._visuals.font_stamp - 1,
        )

    def _draw_hair_cells(
        self,
        figure: Figure,
        axes: Axes3D,
        layout: RenderLayout,
        geometry: HelixGeometry,
        state: FrameState,
        modulation: HairCellModulation,
        batch_lines: bool = False,
    ) -> None:
        x_projected, y_projected, _ = proj3d.proj_transform(
            0.0,
            0.0,
            0.0,
            axes.get_proj(),
        )
        display = axes.transData.transform((x_projected, y_projected))
        _, line_y_figure = figure.transFigure.inverted().transform(display)
        hair_color = colors.to_rgb(self._visuals.hair_cell_color)
        positions = np.linspace(
            -(geometry.cochlea_length_mm / 2) * 0.96,
            (geometry.cochlea_length_mm / 2) * 0.96,
            self._visuals.hair_cell_count,
        )
        peaks = np.random.default_rng(42).integers(
            0,
            self._visuals.hair_cell_bristles,
            size=self._visuals.hair_cell_count,
        )

        segments = []
        for index, millimeters in enumerate(positions):
            figure_x = layout.millimeters_to_figure_x(
                millimeters,
                geometry.cochlea_length_mm,
            )
            envelope = modulation.tuning_envelope[index]
            height_scale = lerp(
                1.0,
                1.0 + (self._visuals.hair_cell_height_multiplier - 1.0) * envelope,
                modulation.tuning_alpha,
            )
            sway_scale = lerp(
                1.0,
                1.0 + (self._visuals.hair_cell_sway_multiplier - 1.0) * envelope,
                modulation.tuning_alpha,
            )
            height = (
                self._visuals.hair_cell_height_figure
                * (1.3 if index % 3 == 0 else 1.0)
                * height_scale
            )
            peak_bristle = int(peaks[index])
            x_sway, height_modulation = self._hair_cell_motion(
                index,
                state.hair_cell.micro_motion_frame,
                sway_scale,
            )
            for bristle in range(self._visuals.hair_cell_bristles):
                offset = (
                    bristle - self._visuals.hair_cell_bristles // 2
                ) * self._visuals.hair_cell_spread
                step_distance = abs(bristle - peak_bristle)
                bristle_height = (
                    height
                    * height_modulation
                    * (1.0 - self._visuals.hair_cell_staircase_fraction * step_distance)
                )
                segments.append(
                    (
                        (figure_x + offset + x_sway, line_y_figure),
                        (
                            figure_x + offset + offset * 0.15 + x_sway,
                            line_y_figure + bristle_height,
                        ),
                    )
                )
                if not batch_lines:
                    start, end = segments[-1]
                    figure.add_artist(
                        Line2D(
                            [start[0], end[0]],
                            [start[1], end[1]],
                            transform=figure.transFigure,
                            color=(*hair_color, state.hair_cell.appearance_progress * 0.85),
                            lw=self._visuals.hair_cell_line_width,
                            solid_capstyle="round",
                        )
                    )
        if not batch_lines:
            return
        figure.add_artist(
            LineCollection(
                segments,
                transform=figure.transFigure,
                colors=[(*hair_color, state.hair_cell.appearance_progress * 0.85)],
                linewidths=self._visuals.hair_cell_line_width,
                capstyle="round",
                zorder=2,
            )
        )

    def _hair_cell_motion(
        self,
        index: int,
        micro_motion_frame: int,
        sway_scale: float,
    ) -> tuple[float, float]:
        if micro_motion_frame <= 0:
            return 0.0, 1.0

        ramp = float(min(1.0, micro_motion_frame / 30.0))
        ramp = ramp * ramp * (3.0 - 2.0 * ramp)
        fraction = index / max(self._visuals.hair_cell_count - 1, 1)
        phase_1 = fraction * 2.0 * np.pi * self._visuals.hair_micro_k
        phase_2 = fraction * 2.0 * np.pi * self._visuals.hair_micro_k * 1.7
        oscillation = self._visuals.hair_micro_omega * micro_motion_frame
        x_sway = (
            self._visuals.hair_micro_amplitude_x
            * ramp
            * (0.7 * np.sin(phase_1 + oscillation) + 0.3 * np.sin(phase_2 - oscillation * 1.3))
            * sway_scale
        )
        height_modulation = 1.0 + self._visuals.hair_micro_amplitude_height * ramp * (
            0.6 * np.sin(phase_1 * 0.9 + oscillation * 1.1)
            + 0.4 * np.sin(phase_2 * 0.5 - oscillation * 0.8 + np.pi / 4)
        )
        return float(x_sway), float(height_modulation)
