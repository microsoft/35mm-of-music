# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Static closing card and closing cochlear-helix animation."""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import numpy.typing as npt
from matplotlib import patheffects
from matplotlib.axes import Axes
from matplotlib.colors import Colormap, to_rgb
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch
from mpl_toolkits.mplot3d.art3d import Line3DCollection  # type: ignore[import-untyped]
from mpl_toolkits.mplot3d.axes3d import Axes3D  # type: ignore[import-untyped]

from asa_35mm_of_music.config import ApplicationSettings
from asa_35mm_of_music.geometry import unfold_helix
from asa_35mm_of_music.math_utils import lerp, smoothstep
from asa_35mm_of_music.models import FrameState, HelixGeometry
from asa_35mm_of_music.timeline import quantize_frames
from asa_35mm_of_music.visuals.helix import HelixArtist
from asa_35mm_of_music.visuals.overlay import OverlayArtist


@dataclass(frozen=True, slots=True)
class _CreditLine:
    text: str
    x: float
    y: float
    is_section: bool
    paragraph_index: int
    line_index: int


@dataclass(frozen=True, slots=True)
class _OutroValues:
    title_color_t: float
    body_alpha: float
    collapse_t: float
    text_alpha: float
    helix_alpha: float
    casing_alpha: float
    unfold_progress: float
    elevation: float
    azimuth: float
    camera_zoom: float
    limits: dict[str, tuple[float, float]]
    fade_to_black: float
    show_3d: bool
    title_alpha: float
    shatter_t: float


class CreditsArtist:
    """Draws the closing card and its transition to the helix outro."""

    def __init__(
        self,
        settings: ApplicationSettings,
        colormap: Colormap,
        overlay_artist: OverlayArtist,
        *,
        batch_lines: bool = False,
    ) -> None:
        """Stores settings and precomputes legacy credits layout and timing.

        Args:
            settings: Complete typed application settings.
            colormap: Colormap shared with the main helix renderer.
            overlay_artist: Header artist retained for constructor compatibility.
        """

        self._settings = settings
        self._rendering = settings.rendering
        self._geometry = settings.geometry
        self._visuals = settings.visuals
        self._credits = settings.credits
        self._colormap = colormap
        self._overlay_artist = overlay_artist
        self._batch_lines = batch_lines
        self._helix_artist = HelixArtist(
            replace(
                settings.visuals,
                casing_alpha=settings.credits.outro_casing_alpha,
            ),
            colormap,
        )

        self.color_frames = (
            self._quantize(settings.credits.outro_color_seconds)
            if settings.credits.outro_color_seconds > 0.0
            else 0
        )
        self._credits_color_frames = quantize_frames(settings.credits.final_hold_seconds, settings)
        self._credits_fade_frames = quantize_frames(settings.phases.fade_to_black_seconds, settings)
        self.fade_body_frames = (
            self._quantize(settings.credits.outro_fade_body_seconds)
            if settings.credits.outro_fade_body_seconds > 0.0
            else 0
        )
        self.collapse_frames = self._quantize(settings.credits.outro_collapse_seconds)
        self.crossfade_frames = self._quantize(settings.credits.outro_crossfade_seconds)
        self.overlap_frames = min(
            self._quantize(settings.credits.outro_crossfade_overlap_seconds),
            self.crossfade_frames,
        )
        self.refold_frames = self._quantize(settings.credits.outro_refold_seconds)
        self.camera_frames = (
            self._quantize(settings.credits.outro_camera_seconds)
            if settings.credits.outro_enable_side_view
            else 0
        )
        self.hold_frames = self._quantize(settings.credits.outro_hold_seconds)
        self.shatter_frames = (
            self._quantize(settings.credits.outro_shatter_seconds)
            if settings.credits.outro_enable_shatter
            else 0
        )
        self.fade_frames = (
            self._quantize(settings.credits.outro_fade_seconds)
            if not settings.credits.outro_enable_shatter
            else 0
        )

        self._boundary_1 = self.color_frames
        self._boundary_2 = self._boundary_1 + self.fade_body_frames
        self._boundary_3 = self._boundary_2 + self.collapse_frames - self.overlap_frames
        self._boundary_4 = self._boundary_3 + self.crossfade_frames
        self._boundary_5 = self._boundary_4 + self.refold_frames
        self._boundary_6 = self._boundary_5 + self.camera_frames
        self._boundary_7 = self._boundary_6 + self.hold_frames
        self._boundary_8 = self._boundary_7 + self.shatter_frames
        self.total_outro_frames = self._boundary_8 + self.fade_frames

        paragraphs = self._parse_paragraphs(settings.credits.text)
        self.paragraph_count = len(paragraphs)
        self._byline = "\n".join(paragraphs[0][1:]) if paragraphs else ""
        self._body_paragraphs = paragraphs[1:]
        self._lines, self._section_indices = self._build_settled_lines(self._body_paragraphs)
        section_count = len(self._section_indices)
        self._section_colors = tuple(
            colormap(1.0 - index / max(section_count - 1, 1)) for index in range(section_count)
        )
        self._collapse_x = tuple(
            lerp(
                self._credits.outro_collapse_x_left,
                self._credits.outro_collapse_x_right,
                index / max(section_count - 1, 1),
            )
            for index in range(section_count)
        )

        radius_max = self._geometry.radius_scale + self._geometry.radius_minimum
        helix_padding = radius_max * self._geometry.helix_limit_padding_fraction
        self._helix_limits = {
            "x": (-(radius_max + helix_padding), radius_max + helix_padding),
            "y": (-(radius_max + helix_padding), radius_max + helix_padding),
            "z": (-0.2, self._geometry.height + 0.5),
        }
        line_padding = self._geometry.cochlea_length_mm * self._geometry.line_limit_padding_fraction
        self._line_limits = {
            "x": (
                -(self._geometry.cochlea_length_mm / 2 + line_padding),
                self._geometry.cochlea_length_mm / 2 + line_padding,
            ),
            "y": (
                -self._geometry.line_y_half_range,
                self._geometry.line_y_half_range,
            ),
            "z": (
                -self._geometry.line_z_half_range,
                self._geometry.line_z_half_range,
            ),
        }

    def _quantize(self, seconds: float) -> int:
        slowdown = 1.0 if self._rendering.quick_demo else self._settings.phases.slowdown
        return max(
            1,
            round(seconds * self._rendering.quick_ratio * self._rendering.fps * slowdown),
        )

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

    @staticmethod
    def _parse_paragraphs(text: str) -> tuple[tuple[str, ...], ...]:
        paragraphs: list[tuple[str, ...]] = []
        current: list[str] = []
        for line in text.splitlines():
            if line.strip():
                current.append(line)
            elif current:
                paragraphs.append(tuple(current))
                current = []
        if current:
            paragraphs.append(tuple(current))
        return tuple(paragraphs)

    def _build_settled_lines(
        self,
        paragraphs: tuple[tuple[str, ...], ...],
    ) -> tuple[tuple[_CreditLine, ...], tuple[int, ...]]:
        lines: list[_CreditLine] = []
        section_indices: list[int] = []
        paragraph_gap = self._credits.line_spacing * self._credits.paragraph_gap_multiplier
        # Reserve each heading's vertical space in line units before the titles collapse.
        section_heights = (3, 3, 4, 7, 3, 4, 4, 4)
        current_y = self._credits.body_top_y
        for paragraph_index, paragraph in enumerate(paragraphs):
            for line_index, line in enumerate(paragraph):
                is_section = line.strip().startswith("───")
                line_y = current_y - line_index * self._credits.line_spacing
                is_subitem = line.startswith(" ")
                display = f"• {line.strip()}" if is_subitem else line
                if is_section:
                    section_indices.append(len(lines))
                lines.append(
                    _CreditLine(
                        text=line if is_section else display,
                        x=0.50,
                        y=line_y,
                        is_section=is_section,
                        paragraph_index=paragraph_index,
                        line_index=line_index,
                    )
                )
            rows = len(paragraph)
            if paragraph_index < len(section_heights):
                rows = max(rows, section_heights[paragraph_index])
            current_y -= rows * self._credits.line_spacing + paragraph_gap
        return tuple(lines), tuple(section_indices)

    def get_frame_count(self) -> int:
        """Returns the number of enabled outro frames."""

        if not self._settings.phases.enable_phase_10_outro:
            return 0
        return self.total_outro_frames

    def draw(
        self,
        fig: Figure,
        ax: Axes,
        geometry: HelixGeometry,
        state: FrameState,
    ) -> None:
        """Draws the credits or outro selected by ``state``.

        Args:
            fig: Destination matplotlib figure.
            ax: Renderer-owned axes. It is removed for text-only frames.
            geometry: Original coiled helix geometry.
            state: Complete state containing a credits or outro local frame.

        Raises:
            ValueError: If the state does not identify a credits or outro frame.
        """

        if state.credits_frame is not None:
            ax.remove()
            self._draw_closing_card(fig, state)
            return
        if state.outro_frame is not None:
            self._draw_outro(fig, ax, geometry, state.outro_frame)
            return
        raise ValueError("credits artist requires credits_frame or outro_frame")

    def _draw_closing_card(self, fig: Figure, state: FrameState) -> None:
        credits_frame = state.credits_frame
        if credits_frame is None:
            raise ValueError("credits_frame is required")

        self._draw_title(fig, 1.0)
        fade_frames = self._credits_fade_frames
        blue_hold_frames = fade_frames + self._credits_color_frames
        color_progress = min(
            1.0,
            max(
                0.0,
                (credits_frame - blue_hold_frames + 1) / self._credits_color_frames,
            ),
        )
        self._draw_settled_credits(
            fig,
            title_color_t=float(smoothstep(color_progress)),
            body_alpha=0.80,
            collapse_t=0.0,
            text_alpha=1.0,
        )

        if credits_frame < fade_frames:
            fade_in = float(smoothstep(1.0 - credits_frame / max(fade_frames - 1, 1)))
            fig.patches.append(
                FancyBboxPatch(
                    (0, 0),
                    1,
                    1,
                    boxstyle="square,pad=0",
                    facecolor=(0, 0, 0, fade_in),
                    edgecolor="none",
                    transform=fig.transFigure,
                    zorder=9999,
                )
            )

    def _draw_outro(
        self,
        fig: Figure,
        ax: Axes,
        geometry: HelixGeometry,
        outro_frame: int,
    ) -> None:
        values = self._resolve_outro_values(outro_frame)
        show_3d = values.show_3d
        helix_alpha = values.helix_alpha
        if show_3d and helix_alpha > 0.0:
            axes = ax
            unfolded = unfold_helix(geometry, values.unfold_progress)
            shatter_t = values.shatter_t
            if shatter_t > 0.0:
                self._draw_shattered_helix(
                    axes,  # type: ignore[arg-type]
                    unfolded,
                    shatter_t,
                    glow_alpha=helix_alpha,
                    casing_alpha=values.casing_alpha,
                )
            else:
                self._helix_artist.draw_glow(
                    axes,  # type: ignore[arg-type]
                    unfolded.x,
                    unfolded.y,
                    unfolded.z,
                    unfolded.arc_length,
                    glow_alpha_scale=helix_alpha,
                    casing_alpha=values.casing_alpha,
                    batch_lines=self._batch_lines,
                )
            self._helix_artist.style_axes(
                axes,  # type: ignore[arg-type]
                values.limits,
                values.elevation,
                values.azimuth,
                zoom=values.camera_zoom,
            )
            axes.set_position(self._visuals.axes_rect)
        else:
            ax.remove()

        self._draw_title(fig, values.title_alpha)
        self._draw_settled_credits(
            fig,
            title_color_t=values.title_color_t,
            body_alpha=values.body_alpha,
            collapse_t=values.collapse_t,
            text_alpha=values.text_alpha,
        )
        fade_to_black = values.fade_to_black
        if fade_to_black > 0.01:
            fig.patches.append(
                FancyBboxPatch(
                    (0, 0),
                    1,
                    1,
                    boxstyle="square,pad=0",
                    facecolor=(0, 0, 0, fade_to_black),
                    edgecolor="none",
                    transform=fig.transFigure,
                    zorder=9999,
                )
            )

    def _resolve_outro_values(self, frame: int) -> _OutroValues:
        title_color_t = 1.0
        body_alpha = 0.80
        collapse_t = 0.0
        text_alpha = 1.0
        helix_alpha = 0.0
        casing_alpha = 0.0
        unfold_progress = 1.0
        elevation = self._geometry.elevation_top
        azimuth = self._geometry.azimuth_top
        camera_zoom = self._geometry.line_zoom
        limits = self._line_limits
        fade_to_black = 0.0
        show_3d = False
        title_alpha = 1.0
        shatter_t = 0.0

        if frame < self._boundary_2:
            if frame >= self._boundary_1:
                progress = (frame - self._boundary_1) / max(self.fade_body_frames - 1, 1)
                body_alpha = lerp(0.80, 0.0, float(smoothstep(progress)))
        elif frame < self._boundary_3:
            title_color_t = 1.0
            body_alpha = 0.0
            progress = (frame - self._boundary_2) / max(self.collapse_frames - 1, 1)
            collapse_t = float(smoothstep(progress))
        elif frame < self._boundary_4:
            title_color_t = 1.0
            body_alpha = 0.0
            show_3d = True
            raw_collapse = (frame - self._boundary_2) / max(self.collapse_frames - 1, 1)
            collapse_t = min(1.0, float(smoothstep(raw_collapse)))
            progress = (frame - self._boundary_3) / max(self.crossfade_frames - 1, 1)
            eased = float(smoothstep(progress))
            text_alpha = 1.0 - eased
            helix_alpha = eased
            casing_alpha = float(smoothstep(max(0.0, (progress - 0.6) / 0.4)))
        elif frame < self._boundary_5:
            show_3d = True
            body_alpha = 0.0
            text_alpha = 0.0
            helix_alpha = 1.0
            casing_alpha = 1.0
            progress = (frame - self._boundary_4) / max(self.refold_frames - 1, 1)
            eased = float(smoothstep(progress))
            unfold_progress = 1.0 - eased
            limits = self._lerp_limits(self._line_limits, self._helix_limits, eased)
            camera_zoom = lerp(
                self._geometry.line_zoom,
                self._geometry.helix_zoom,
                eased,
            )
        elif frame < self._boundary_6:
            show_3d = True
            body_alpha = 0.0
            text_alpha = 0.0
            helix_alpha = 1.0
            casing_alpha = 1.0
            unfold_progress = 0.0
            limits = self._helix_limits
            camera_zoom = self._geometry.helix_zoom
            progress = (frame - self._boundary_5) / max(self.camera_frames - 1, 1)
            eased = float(smoothstep(progress))
            elevation = lerp(
                self._geometry.elevation_top,
                self._geometry.elevation_side,
                eased,
            )
            azimuth = lerp(
                self._geometry.azimuth_top,
                self._geometry.azimuth_side,
                eased,
            )
        else:
            show_3d = True
            body_alpha = 0.0
            text_alpha = 0.0
            helix_alpha = 1.0
            casing_alpha = 1.0
            unfold_progress = 0.0
            limits = self._helix_limits
            camera_zoom = self._geometry.helix_zoom
            if self._credits.outro_enable_side_view:
                elevation = self._geometry.elevation_side
                azimuth = self._geometry.azimuth_side
            if self._credits.outro_enable_shatter and frame >= self._boundary_7:
                progress = (frame - self._boundary_7) / max(self.shatter_frames - 1, 1)
                shatter_t = float(smoothstep(progress))
                title_alpha = 1.0 - shatter_t
            elif not self._credits.outro_enable_shatter and frame >= self._boundary_8:
                progress = (frame - self._boundary_8) / max(self.fade_frames - 1, 1)
                fade_to_black = float(smoothstep(progress))
                title_alpha = 1.0 - fade_to_black

        return _OutroValues(
            title_color_t=title_color_t,
            body_alpha=body_alpha,
            collapse_t=collapse_t,
            text_alpha=text_alpha,
            helix_alpha=helix_alpha,
            casing_alpha=casing_alpha,
            unfold_progress=unfold_progress,
            elevation=elevation,
            azimuth=azimuth,
            camera_zoom=camera_zoom,
            limits=limits,
            fade_to_black=fade_to_black,
            show_3d=show_3d,
            title_alpha=title_alpha,
            shatter_t=shatter_t,
        )

    def _draw_title(self, fig: Figure, alpha: float) -> None:
        if alpha <= 0.0:
            return
        glow_rgb = to_rgb(self._visuals.title_glow_color)
        title_rgb = to_rgb(self._visuals.title_color)
        fig.text(
            0.50,
            self._visuals.text_y_title,
            self._visuals.title_text,
            ha="center",
            fontsize=self._visuals.font_title + 4,
            fontweight="bold",
            color=(*glow_rgb, alpha * 0.25),
            path_effects=[
                patheffects.withStroke(
                    linewidth=4,
                    foreground=(*glow_rgb, alpha * 0.10),
                )
            ],
        )
        fig.text(
            0.50,
            self._visuals.text_y_title,
            self._visuals.title_text,
            ha="center",
            fontsize=self._visuals.font_title + 4,
            fontweight="bold",
            color=(*title_rgb, alpha),
        )
        fig.text(
            0.50,
            self._visuals.text_y_title - self._visuals.text_row_step,
            self._byline,
            ha="center",
            fontsize=self._visuals.font_stamp,
            fontweight="normal",
            linespacing=1.7,
            color=(*to_rgb(self._visuals.text_secondary_color), alpha * 0.70),
        )

    def _draw_settled_credits(
        self,
        fig: Figure,
        *,
        title_color_t: float,
        body_alpha: float,
        collapse_t: float,
        text_alpha: float,
    ) -> None:
        section_rgb = to_rgb(self._visuals.text_primary_color)
        body_rgb = to_rgb(self._visuals.text_secondary_color)
        for line_index, line in enumerate(self._lines):
            if not line.is_section:
                if body_alpha > 0.01 and text_alpha > 0.01:
                    fig.text(
                        line.x,
                        line.y,
                        line.text,
                        ha="center",
                        va="top",
                        fontsize=self._credits.font_body,
                        color=(*body_rgb, body_alpha * text_alpha),
                    )
                continue

            section_index = self._section_indices.index(line_index)
            plasma_rgba = self._section_colors[section_index]
            color = tuple(
                lerp(section_rgb[channel], plasma_rgba[channel], title_color_t)
                for channel in range(3)
            )
            x = lerp(line.x, self._collapse_x[section_index], collapse_t)
            y = lerp(line.y, self._credits.outro_collapse_y, collapse_t)
            font_size = lerp(
                self._credits.font_section,
                self._credits.font_section * self._credits.outro_font_shrink,
                collapse_t,
            )
            if text_alpha > 0.01:
                fig.text(
                    x,
                    y,
                    line.text,
                    ha="center",
                    va="top",
                    fontsize=font_size,
                    fontweight="bold",
                    color=(*color, 0.95 * text_alpha),
                )

    def _draw_shattered_helix(
        self,
        ax: Axes3D,
        geometry: HelixGeometry,
        shatter_t: float,
        *,
        glow_alpha: float,
        casing_alpha: float,
    ) -> None:
        x, y, z, arc_length = (
            geometry.x,
            geometry.y,
            geometry.z,
            geometry.arc_length,
        )
        point_count = len(x)
        piece_count = self._credits.outro_shatter_pieces
        cuts = np.round(np.linspace(0, point_count - 1, piece_count + 1)).astype(int)
        center_x, center_y, center_z = float(np.mean(x)), float(np.mean(y)), float(np.mean(z))
        segments = np.round(
            np.linspace(0, point_count - 1, self._visuals.segment_count + 1)
        ).astype(int)
        line_segments = []
        line_colors = []
        line_widths = []

        def draw_line(
            x: npt.NDArray[np.float64],
            y: npt.NDArray[np.float64],
            z: npt.NDArray[np.float64],
            *,
            color: tuple[float, ...],
            lw: float,
            solid_capstyle: str,
            clip_on: bool,
        ) -> None:
            if self._batch_lines:
                line_segments.append(np.column_stack((x, y, z)))
                line_colors.append(color)
                line_widths.append(lw)
            else:
                ax.plot(x, y, z, color=color, lw=lw, solid_capstyle=solid_capstyle, clip_on=clip_on)

        for piece_index in range(piece_count):
            start, end = int(cuts[piece_index]), int(cuts[piece_index + 1]) + 1
            end = min(end, point_count)
            piece_x = x[start:end].copy()
            piece_y = y[start:end].copy()
            piece_z = z[start:end].copy()
            piece_arc = arc_length[start:end]
            direction_x = float(np.mean(piece_x)) - center_x
            direction_y = float(np.mean(piece_y)) - center_y
            direction_z = float(np.mean(piece_z)) - center_z
            magnitude = max(
                np.sqrt(direction_x**2 + direction_y**2 + direction_z**2),
                0.01,
            )
            direction_x /= magnitude
            direction_y /= magnitude
            direction_z /= magnitude
            stagger = piece_index / max(piece_count - 1, 1) * 0.3
            local_t = max(0.0, min(1.0, (shatter_t - stagger) / (1.0 - stagger)))
            eased = float(smoothstep(local_t))
            offset = eased * self._credits.outro_shatter_spread
            piece_alpha = 1.0 - eased
            if piece_alpha < 0.01:
                continue

            offset_x = piece_x + direction_x * offset
            offset_y = piece_y + direction_y * offset
            offset_z = piece_z + direction_z * offset

            if casing_alpha > 0.0:
                casing_rgb = to_rgb(self._visuals.casing_color)
                for segment_index in range(self._visuals.segment_count):
                    segment_start = int(segments[segment_index])
                    segment_end = int(segments[segment_index + 1]) + 1
                    clipped_start = max(segment_start - start, 0)
                    clipped_end = min(segment_end - start, len(offset_x))
                    if clipped_end - clipped_start < 2:
                        continue
                    fraction = (
                        float(piece_arc[clipped_start]) if clipped_start < len(piece_arc) else 0.5
                    )
                    line_width = lerp(
                        self._visuals.casing_line_width_base,
                        self._visuals.casing_line_width_apex,
                        fraction,
                    )
                    draw_line(
                        offset_x[clipped_start:clipped_end],
                        offset_y[clipped_start:clipped_end],
                        offset_z[clipped_start:clipped_end],
                        color=(
                            *casing_rgb,
                            self._credits.outro_casing_alpha * casing_alpha * piece_alpha,
                        ),
                        lw=line_width,
                        solid_capstyle="butt",
                        clip_on=False,
                    )

            if glow_alpha > 0.0:
                for segment_index in range(self._visuals.segment_count):
                    segment_start = int(segments[segment_index])
                    segment_end = int(segments[segment_index + 1]) + 1
                    clipped_start = max(segment_start - start, 0)
                    clipped_end = min(segment_end - start, len(offset_x))
                    if clipped_end - clipped_start < 2:
                        continue
                    red, green, blue, _ = self._colormap(
                        float(piece_arc[clipped_start]) if clipped_start < len(piece_arc) else 0.5
                    )
                    for line_width, alpha in zip(
                        self._visuals.glow_widths,
                        self._visuals.glow_alpha,
                        strict=True,
                    ):
                        draw_line(
                            offset_x[clipped_start:clipped_end],
                            offset_y[clipped_start:clipped_end],
                            offset_z[clipped_start:clipped_end],
                            color=(
                                red,
                                green,
                                blue,
                                alpha * glow_alpha * piece_alpha,
                            ),
                            lw=line_width,
                            solid_capstyle="butt",
                            clip_on=False,
                        )
        if line_segments:
            ax.add_collection3d(
                Line3DCollection(
                    line_segments,
                    colors=line_colors,
                    linewidths=line_widths,
                    capstyle="butt",
                    clip_on=False,
                ),
                autolim=False,
            )
