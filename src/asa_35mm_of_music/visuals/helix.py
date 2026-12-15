# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Three-dimensional helix drawing and axis styling."""

from __future__ import annotations

from collections.abc import Mapping
from itertools import pairwise

import numpy as np
import numpy.typing as npt
from matplotlib.colors import Colormap, to_rgb
from mpl_toolkits.mplot3d.art3d import Line3DCollection  # type: ignore[import-untyped]
from mpl_toolkits.mplot3d.axes3d import Axes3D  # type: ignore[import-untyped]

from asa_35mm_of_music.config.visuals import VisualSettings
from asa_35mm_of_music.math_utils import lerp
from asa_35mm_of_music.models import FrameState, HelixGeometry


class HelixArtist:
    """Draws the glowing cochlear helix and configures its three-dimensional axes."""

    def __init__(self, settings: VisualSettings, colormap: Colormap) -> None:
        """Stores immutable visual settings and the configured color map.

        Args:
            settings: Visual styling values.
            colormap: Greenwood-banded matplotlib color map.
        """

        self._settings = settings
        self._colormap = colormap

    def draw(
        self,
        ax: Axes3D,
        geometry: HelixGeometry,
        state: FrameState,
    ) -> None:
        """Draws one state-driven helix and applies its camera styling.

        Args:
            ax: Three-dimensional matplotlib axes.
            geometry: Coordinates and normalized arc lengths to draw.
            state: Complete immutable state for the current frame.
        """

        self._draw(ax, geometry, state, batch_lines=False)

    def draw_batched(self, ax: Axes3D, geometry: HelixGeometry, state: FrameState) -> None:
        """Draws equivalent helix segments with one batched collection."""

        self._draw(ax, geometry, state, batch_lines=True)

    def _draw(
        self, ax: Axes3D, geometry: HelixGeometry, state: FrameState, batch_lines: bool
    ) -> None:
        glow_alpha = state.alpha.helix * (1.0 - state.overlay.line_crossfade)
        self.draw_glow(
            ax,
            geometry.x,
            geometry.y,
            geometry.z,
            geometry.arc_length,
            glow_alpha_scale=glow_alpha,
            casing_alpha=state.alpha.casing,
            batch_lines=batch_lines,
        )
        self.style_axes(
            ax,
            state.camera.limits,
            state.camera.elevation,
            state.camera.azimuth,
            pane_alpha=state.alpha.pane,
            zoom=state.camera.zoom,
        )

    def draw_glow(
        self,
        ax: Axes3D,
        x: npt.NDArray[np.float64],
        y: npt.NDArray[np.float64],
        z: npt.NDArray[np.float64],
        arc_length: npt.NDArray[np.float64],
        glow_alpha_scale: float = 1.0,
        casing_alpha: float = 0.0,
        batch_lines: bool = False,
    ) -> None:
        """Draws legacy-compatible casing and colored glow layers.

        Args:
            ax: Three-dimensional matplotlib axes.
            x: Helix x coordinates.
            y: Helix y coordinates.
            z: Helix z coordinates.
            arc_length: Normalized arc-length fractions.
            glow_alpha_scale: Opacity multiplier for colored glow layers.
            casing_alpha: Opacity multiplier for the cochlear casing.
        """

        n = len(x)
        idx = np.round(np.linspace(0, n - 1, self._settings.segment_count + 1)).astype(int)
        if batch_lines:
            self._draw_batched(ax, x, y, z, arc_length, idx, glow_alpha_scale, casing_alpha)
            return

        if casing_alpha > 0.0:
            casing_rgb = to_rgb(self._settings.casing_color)
            for i in range(self._settings.segment_count):
                a, b = idx[i], idx[i + 1] + 1
                sx, sy, sz = x[a:b], y[a:b], z[a:b]
                fraction = float(arc_length[a])
                line_width = lerp(
                    self._settings.casing_line_width_base,
                    self._settings.casing_line_width_apex,
                    fraction,
                )
                ax.plot(
                    sx,
                    sy,
                    sz,
                    color=(
                        *casing_rgb,
                        self._settings.casing_alpha * casing_alpha,
                    ),
                    lw=line_width,
                    solid_capstyle="butt",
                    clip_on=False,
                )

        if glow_alpha_scale > 0.0:
            for i in range(self._settings.segment_count):
                a, b = idx[i], idx[i + 1] + 1
                sx, sy, sz = x[a:b], y[a:b], z[a:b]
                red, green, blue, _ = self._colormap(float(arc_length[a]))

                for line_width, alpha in zip(
                    self._settings.glow_widths,
                    self._settings.glow_alpha,
                    strict=True,
                ):
                    ax.plot(
                        sx,
                        sy,
                        sz,
                        color=(
                            red,
                            green,
                            blue,
                            alpha * glow_alpha_scale,
                        ),
                        lw=line_width,
                        solid_capstyle="butt",
                        clip_on=False,
                    )

    def _draw_batched(
        self,
        ax: Axes3D,
        x: npt.NDArray[np.float64],
        y: npt.NDArray[np.float64],
        z: npt.NDArray[np.float64],
        arc_length: npt.NDArray[np.float64],
        indexes: npt.NDArray[np.int64],
        glow_alpha: float,
        casing_alpha: float,
    ) -> None:
        segments = []
        line_colors = []
        widths = []
        coordinates = np.column_stack((x, y, z))
        if casing_alpha > 0:
            rgb = to_rgb(self._settings.casing_color)
            for first, last in pairwise(indexes):
                segments.append(coordinates[first : last + 1])
                line_colors.append((*rgb, self._settings.casing_alpha * casing_alpha))
                widths.append(
                    lerp(
                        self._settings.casing_line_width_base,
                        self._settings.casing_line_width_apex,
                        float(arc_length[first]),
                    )
                )
        if glow_alpha > 0:
            for first, last in pairwise(indexes):
                rgb = self._colormap(float(arc_length[first]))[:3]
                for width, alpha in zip(
                    self._settings.glow_widths, self._settings.glow_alpha, strict=True
                ):
                    segments.append(coordinates[first : last + 1])
                    line_colors.append((*rgb, alpha * glow_alpha))
                    widths.append(width)
        if segments:
            ax.add_collection3d(
                Line3DCollection(
                    segments,
                    colors=line_colors,
                    linewidths=widths,
                    capstyle="butt",
                    clip_on=False,
                ),
                autolim=False,
            )

    def style_axes(
        self,
        ax: Axes3D,
        limits: Mapping[str, tuple[float, float]],
        elevation: float,
        azimuth: float,
        pane_alpha: float = 1.0,
        zoom: float = 1.0,
    ) -> None:
        """Applies camera state and removes visible three-dimensional axes clutter.

        Args:
            ax: Three-dimensional matplotlib axes.
            limits: Axis limits keyed by ``x``, ``y``, and ``z``.
            elevation: Camera elevation in degrees.
            azimuth: Camera azimuth in degrees.
            pane_alpha: Retained compatibility argument.
            zoom: Three-dimensional box zoom.
        """

        del pane_alpha
        ax.view_init(elev=elevation, azim=azimuth)

        ax.set_xlim(*limits["x"])
        ax.set_ylim(*limits["y"])
        ax.set_zlim(*limits["z"])

        ax.set_facecolor((0, 0, 0, 0))

        for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
            pane.fill = False
            pane.set_edgecolor((0, 0, 0, 0))
            pane.set_alpha(0)

        for spine in ax.xaxis.line, ax.yaxis.line, ax.zaxis.line:
            spine.set_color((0, 0, 0, 0))

        ax.patch.set_visible(False)

        for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
            axis.set_pane_color((0, 0, 0, 0))

        ax.grid(False)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_zticks([])
        ax.set_xlabel("")
        ax.set_ylabel("")
        ax.set_zlabel("")

        x_range = limits["x"][1] - limits["x"][0]
        y_range = limits["y"][1] - limits["y"][0]
        z_range = limits["z"][1] - limits["z"][0]
        ax.set_box_aspect([x_range, y_range, z_range], zoom=zoom)
