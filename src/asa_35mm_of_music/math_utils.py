# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Pure math helpers shared by the modular render pipeline."""

from __future__ import annotations

from typing import overload

import numpy as np
import numpy.typing as npt

FloatArray = npt.NDArray[np.float64]
type FloatingScalar = np.float16 | np.float32 | np.float64 | np.longdouble
type FloatingArray = (
    npt.NDArray[np.float16]
    | npt.NDArray[np.float32]
    | npt.NDArray[np.float64]
    | npt.NDArray[np.longdouble]
)
type GreenwoodScalarInput = float | FloatingScalar

__all__ = [
    "format_frequency",
    "greenwood_arc",
    "greenwood_to_mm",
    "lerp",
    "midi_to_frequency",
    "phase_progress",
    "smoothstep",
]


@overload
def smoothstep(value: float) -> float:
    """Overload for Python float input."""


@overload
def smoothstep(value: FloatArray) -> FloatArray:
    """Overload for array input."""


def smoothstep(value: float | FloatArray) -> float | FloatArray:
    """Returns clamped smoothstep easing for scalar or vector inputs.

    Args:
        value: Progress value or values to clamp into the ``[0.0, 1.0]`` range.

    Returns:
        Smoothstep-eased progress with the same scalar or array shape.
    """

    clamped = np.clip(value, 0.0, 1.0)
    smoothed = clamped * clamped * (3.0 - 2.0 * clamped)
    if isinstance(smoothed, np.ndarray):
        return smoothed
    return float(smoothed)


def phase_progress(frame: int, start: int, length: int) -> float:
    """Returns legacy smoothstepped progress within a frame span.

    Args:
        frame: Current frame index.
        start: First frame in the phase.
        length: Total phase length in frames.

    Returns:
        Clamped smoothstep progress in the ``[0.0, 1.0]`` range.
    """

    return float(smoothstep((frame - start) / max(length - 1, 1)))


@overload
def lerp(start: float, end: float, progress: float) -> float:
    """Overload for Python float input."""


@overload
def lerp(start: FloatArray, end: FloatArray, progress: float) -> FloatArray:
    """Overload for array input."""


def lerp(start: float | FloatArray, end: float | FloatArray, progress: float) -> float | FloatArray:
    """Linearly interpolates between scalar or vector inputs.

    Args:
        start: Start value.
        end: End value.
        progress: Interpolation progress.

    Returns:
        Interpolated scalar or NumPy array matching the input shape.
    """

    result = start + progress * (end - start)
    if isinstance(result, np.ndarray):
        return result
    return float(result)


@overload
def greenwood_arc(frequency_hz: float) -> np.float64:
    """Overload for Python float input."""


@overload
def greenwood_arc(frequency_hz: FloatingScalar) -> FloatingScalar:
    """Overload for NumPy floating-scalar input."""


@overload
def greenwood_arc(frequency_hz: FloatingArray) -> FloatingArray:
    """Overload for array input."""


def greenwood_arc(
    frequency_hz: GreenwoodScalarInput | FloatingArray,
) -> np.float64 | FloatingScalar | FloatingArray:
    """Returns Greenwood arc-fraction for scalar or NumPy vector inputs.

    Args:
        frequency_hz: Frequency in hertz as a scalar or NumPy floating array.

    Returns:
        Arc fraction where ``0.0`` is cochlear base and ``1.0`` is apex, preserving
        legacy NumPy scalar and array behavior.
    """

    result = 1.0 - np.log10(frequency_hz / 165.4 + 0.88) / 2.1
    if isinstance(result, np.ndarray):
        return result
    return result


@overload
def greenwood_to_mm(frequency_hz: float, cochlea_length_mm: float) -> np.float64:
    """Overload for Python float input."""


@overload
def greenwood_to_mm(
    frequency_hz: FloatingScalar,
    cochlea_length_mm: float,
) -> FloatingScalar:
    """Overload for NumPy floating-scalar input."""


@overload
def greenwood_to_mm(
    frequency_hz: FloatingArray,
    cochlea_length_mm: float,
) -> FloatingArray:
    """Overload for array input."""


def greenwood_to_mm(
    frequency_hz: GreenwoodScalarInput | FloatingArray,
    cochlea_length_mm: float,
) -> np.float64 | FloatingScalar | FloatingArray:
    """Maps frequency in hertz to unfolded cochlear millimeters.

    Args:
        frequency_hz: Frequency in hertz as a scalar or NumPy floating array.
        cochlea_length_mm: Total unfolded cochlea length in millimeters.

    Returns:
        Millimeter position where apex is negative and base is positive, preserving
        legacy NumPy scalar and array behavior.
    """

    x_green = np.log10(frequency_hz / 165.4 + 0.88) / 2.1
    arc = 1.0 - x_green
    result = (0.5 - arc) * cochlea_length_mm
    if isinstance(result, np.ndarray):
        return result
    return result


def midi_to_frequency(midi_note: int) -> float:
    """Converts a MIDI note number to frequency in hertz.

    Args:
        midi_note: MIDI note number.

    Returns:
        Frequency in hertz where A4 is MIDI note 69.
    """

    return 440.0 * 2.0 ** ((midi_note - 69) / 12.0)


def format_frequency(frequency_hz: float, use_kilohertz_labels: bool) -> str:
    """Formats a frequency label using the legacy kilohertz rules.

    Args:
        frequency_hz: Frequency in hertz.
        use_kilohertz_labels: Whether labels of 1000 Hz and above use ``k`` suffixes.

    Returns:
        Formatted frequency label string.
    """

    if use_kilohertz_labels and frequency_hz >= 1000:
        return f"{frequency_hz / 1000:g}k"
    return f"{int(frequency_hz):,}"
