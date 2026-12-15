# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Rendering configuration defaults and typed settings."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class RenderingSettings:
    """Groups render-mode and output settings."""

    quick_demo: bool
    quick_ratio: float
    resume_from_frame: int
    output_dir: Path
    output_av_dir: Path
    video_name: str
    fps: int
    figsize: tuple[float, float]
    dpi: int


LEGACY_CONSTANTS = {
    "QUICK_DEMO": False,
    "QUICK_RATIO": 1.0,
    "RESUME_FROM_FRAME": 0,
    "OUTPUT_DIR": "output/frames/helix_unfolding",
    "OUTPUT_AV_DIR": "output",
    "VIDEO_NAME": "cochlea_unfolding",
    "FPS": 30,
    "FIGSIZE": (26, 12),
    "DPI": 120,
}


def derive_legacy_compatibility_values(quick_demo: bool) -> dict[str, Any]:
    """Returns the legacy quick/full derived settings for the selected mode."""

    if quick_demo:
        return {
            "QUICK_RATIO": 0.05,
            "OUTPUT_DIR": "output/frames/helix_unfolding_quick",
            "VIDEO_NAME": "quick_test",
            "DPI": 60,
        }
    return {
        name: LEGACY_CONSTANTS[name]
        for name in (
            "QUICK_RATIO",
            "OUTPUT_DIR",
            "VIDEO_NAME",
            "DPI",
        )
    }


__all__ = ["LEGACY_CONSTANTS", "RenderingSettings"]
