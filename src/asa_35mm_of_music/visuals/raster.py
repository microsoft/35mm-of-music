# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Bounded, pixel-exact raster caching for repeated labels in raw video."""

from __future__ import annotations

from collections import OrderedDict
from math import ceil, floor

import numpy as np
import numpy.typing as npt
from matplotlib.backend_bases import GraphicsContextBase
from matplotlib.backends.backend_agg import FigureCanvasAgg, RendererAgg
from matplotlib.font_manager import FontProperties
from matplotlib.text import Text


class CachedTextRenderer(RendererAgg):
    """Reuses label pixels only when their underlying background is unchanged."""

    def __init__(self, width: float, height: float, dpi: float) -> None:
        super().__init__(width, height, dpi)
        self._text_cache: OrderedDict[
            tuple[object, ...],
            tuple[int, int, npt.NDArray[np.uint8], npt.NDArray[np.uint8]],
        ] = OrderedDict()
        self._seen: OrderedDict[tuple[object, ...], None] = OrderedDict()

    def draw_text(
        self,
        gc: GraphicsContextBase,
        x: float,
        y: float,
        s: str,
        prop: FontProperties,
        angle: float,
        ismath: bool | str = False,
        mtext: Text | None = None,
    ) -> None:
        """Caches repeated opaque-background labels, including translucent glyphs."""

        clip_path, _ = gc.get_clip_path()
        if mtext is None or clip_path is not None or gc.get_clip_rectangle() is not None:
            super().draw_text(gc, x, y, s, prop, angle, ismath, mtext)
            return
        key = (
            x,
            y,
            s,
            prop.get_fontconfig_pattern(),
            angle,
            ismath,
            gc.get_rgb(),
            gc.get_alpha(),
            gc.get_forced_alpha(),
            gc.get_antialiased(),
            repr(getattr(mtext, "get_fontfeatures", lambda: None)()),
            repr(getattr(mtext, "get_language", lambda: None)()),
        )
        pixels = np.asarray(self.buffer_rgba())
        cached = self._text_cache.get(key)
        if cached is not None:
            left, bottom, before, image = cached
            top = int(self.height) - bottom - before.shape[0]
            current = pixels[top : top + before.shape[0], left : left + before.shape[1]]
            if np.array_equal(current, before):
                self._text_cache.move_to_end(key)
                self.draw_image(self.new_gc(), left, bottom, image)
                return
        if key not in self._seen:
            super().draw_text(gc, x, y, s, prop, angle, ismath, mtext)
            self._seen[key] = None
            if len(self._seen) > 256:
                self._seen.popitem(last=False)
            return
        bounds = mtext.get_window_extent(self)
        margin = 4 + ceil(gc.get_linewidth() * self.dpi / 72)
        left = max(0, floor(bounds.x0) - margin)
        right = min(int(self.width), ceil(bounds.x1) + margin)
        top = max(0, floor(self.height - bounds.y1) - margin)
        bottom = min(int(self.height), ceil(self.height - bounds.y0) + margin)
        before = pixels[top:bottom, left:right].copy()
        super().draw_text(gc, x, y, s, prop, angle, ismath, mtext)
        if before.size == 0 or not np.all(before[:, :, 3] == 255):
            return
        # Cache the actual opaque result, not transparent glyphs: compositing
        # translucent overlapping glyphs twice can change integer rounding.
        image = np.flipud(pixels[top:bottom, left:right]).copy()
        self._text_cache[key] = (left, int(self.height) - bottom, before, image)
        if len(self._text_cache) > 256:
            self._text_cache.popitem(last=False)


class CachedTextCanvas(FigureCanvasAgg):
    """Uses the bounded text renderer only for direct-to-video rendering."""

    def get_renderer(self) -> CachedTextRenderer:
        """Keeps the renderer and cache while the pixel dimensions match."""

        width, height = self.figure.bbox.size
        if not isinstance(getattr(self, "renderer", None), CachedTextRenderer) or (
            self.renderer.width,
            self.renderer.height,
            self.renderer.dpi,
        ) != (width, height, self.figure.dpi):
            self.renderer = CachedTextRenderer(width, height, self.figure.dpi)
        return self.renderer
