# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Geometry configuration defaults and typed settings."""

from __future__ import annotations

from dataclasses import dataclass

from asa_35mm_of_music.models import HelixParameters


@dataclass(frozen=True, slots=True)
class GeometrySettings:
    """Groups helix geometry, camera, and limit parameters."""

    point_count: int
    num_turns: float
    cochlea_length_mm: float
    radius_scale: float
    radius_minimum: float
    radius_exponent: float
    height: float
    elevation_side: float
    azimuth_side: float
    elevation_top: float
    azimuth_top: float
    helix_view_distance: float
    line_view_distance: float
    helix_zoom: float
    line_zoom: float
    helix_limit_padding_fraction: float
    line_limit_padding_fraction: float
    line_y_half_range: float
    line_z_half_range: float
    line_stretch_factor: float
    unfold_percent_end: int
    line_stretch_left_figure: float
    line_stretch_right_figure: float

    def to_parameters(self) -> HelixParameters:
        """Converts the settings into the shared helix-parameter model."""

        return HelixParameters(
            point_count=self.point_count,
            num_turns=self.num_turns,
            cochlea_length_mm=self.cochlea_length_mm,
            radius_scale=self.radius_scale,
            radius_minimum=self.radius_minimum,
            radius_exponent=self.radius_exponent,
            height=self.height,
        )


LEGACY_CONSTANTS = {
    "NUM_TURNS": 2.75,
    "HELIX_LEN": 35.0,
    "HELIX_R0": 3.2,
    "HELIX_RMIN": 0.45,
    "HELIX_REXP": 2.8,
    "HELIX_H": 5.0,
    "N_HELIX": 320,
    "ELEV_SIDE": 18.0,
    "AZIM_SIDE": -50.0,
    "ELEV_TOP": 86.0,
    "AZIM_TOP": -90.0,
    "HELIX_VIEW_DIST": 10.0,
    "LINE_VIEW_DIST": 4.5,
    "HELIX_ZOOM": 1.6,
    "LINE_ZOOM": 1.6,
    "LINE_STRETCH_FACTOR": 1.0,
    "UNFOLD_PCT_END": 80,
    "LINE_STRETCH_LEFT_FIG": 0.2,
    "LINE_STRETCH_RIGHT_FIG": 0.8,
    "HELIX_LIM_PAD_FRAC": 0.12,
    "LINE_LIM_PAD_FRAC": 0.03,
    "LINE_Y_HALF": 0.8,
    "LINE_Z_HALF": 0.8,
}


__all__ = ["LEGACY_CONSTANTS", "GeometrySettings"]
