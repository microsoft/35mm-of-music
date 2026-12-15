# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Pure helix geometry helpers."""

from __future__ import annotations

import numpy as np

from asa_35mm_of_music.math_utils import lerp
from asa_35mm_of_music.models import HelixGeometry, HelixParameters

__all__ = ["build_helix", "unfold_helix"]


def build_helix(parameters: HelixParameters) -> HelixGeometry:
    """Builds the canonical cochlea helix geometry.

    Args:
        parameters: Helix construction parameters.

    Returns:
        Helix geometry with cumulative arc-length fractions.
    """

    t = np.linspace(0, 1, parameters.point_count)
    angle = 2.0 * np.pi * parameters.num_turns * t
    radius = (
        parameters.radius_scale * np.exp(-parameters.radius_exponent * t)
        + parameters.radius_minimum
    )
    height = t * parameters.height
    xc = radius * np.cos(angle)
    yc = radius * np.sin(angle)
    zc = height
    dx = np.diff(xc, prepend=xc[0])
    dy = np.diff(yc, prepend=yc[0])
    dz = np.diff(zc, prepend=zc[0])
    arc = np.cumsum(np.sqrt(dx**2 + dy**2 + dz**2))
    arc /= arc[-1]
    return HelixGeometry(
        x=xc,
        y=yc,
        z=zc,
        arc_length=arc,
        cochlea_length_mm=parameters.cochlea_length_mm,
    )


def unfold_helix(geometry: HelixGeometry, progress: float) -> HelixGeometry:
    """Morphs helix geometry toward the unfolded straight-line layout.

    Args:
        geometry: Source helix geometry to unfold.
        progress: Unfold progress in the ``[0.0, 1.0]`` range.

    Returns:
        New geometry containing the unfolded coordinates and the source arc fractions.
    """

    dx = np.diff(geometry.x, prepend=geometry.x[0])
    dy = np.diff(geometry.y, prepend=geometry.y[0])
    dz = np.diff(geometry.z, prepend=geometry.z[0])
    arc = np.cumsum(np.sqrt(dx**2 + dy**2 + dz**2))
    arc /= arc[-1]

    x_l = (0.5 - arc) * geometry.cochlea_length_mm
    if progress == 0.0:
        x = geometry.x
        y = geometry.y
        z = geometry.z
    elif progress == 1.0:
        x = x_l
        y = np.zeros_like(geometry.x)
        z = np.zeros_like(geometry.z)
    else:
        x = lerp(geometry.x, x_l, progress)
        y = lerp(geometry.y, np.zeros_like(geometry.x), progress)
        z = lerp(geometry.z, np.zeros_like(geometry.z), progress)

    return HelixGeometry(
        x=x,
        y=y,
        z=z,
        arc_length=geometry.arc_length,
        cochlea_length_mm=geometry.cochlea_length_mm,
    )
