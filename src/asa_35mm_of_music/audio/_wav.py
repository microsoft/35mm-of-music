# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Shared deterministic WAV output operations."""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np
import numpy.typing as npt


def normalize_in_place(
    audio: npt.NDArray[np.float32] | npt.NDArray[np.float64],
    target_peak: float,
) -> None:
    """Normalizes a non-silent audio buffer to the requested peak."""

    peak = np.max(np.abs(audio))
    if peak > 0:
        audio *= target_peak / peak


def write_mono_pcm16(
    output_path: Path,
    sample_rate_hz: int,
    audio: npt.NDArray[np.float32] | npt.NDArray[np.float64],
) -> None:
    """Writes a mono 16-bit PCM WAV using the legacy conversion order."""

    audio_i16 = (audio * 32767.0).astype(np.int16)
    with wave.open(str(output_path), "w") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate_hz)
        wav_file.writeframes(audio_i16.tobytes())
