# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Matplotlib artists for cochlear-helix rendering."""

import matplotlib

matplotlib.use("Agg")

from asa_35mm_of_music.visuals.credits import CreditsArtist
from asa_35mm_of_music.visuals.dpoae import DpoaeArtist
from asa_35mm_of_music.visuals.frame_renderer import FrameRenderer, FrameRenderingError
from asa_35mm_of_music.visuals.helix import HelixArtist
from asa_35mm_of_music.visuals.keyboard import KeyboardArtist
from asa_35mm_of_music.visuals.overlay import OverlayArtist, OverlayRenderContext, RenderLayout
from asa_35mm_of_music.visuals.tuning_curves import (
    BasilarMembraneResponse,
    TuningCurveArtist,
)

__all__ = [
    "BasilarMembraneResponse",
    "CreditsArtist",
    "DpoaeArtist",
    "FrameRenderer",
    "FrameRenderingError",
    "HelixArtist",
    "KeyboardArtist",
    "OverlayArtist",
    "OverlayRenderContext",
    "RenderLayout",
    "TuningCurveArtist",
]
