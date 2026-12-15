# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Audio configuration defaults and typed settings."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AudioSettings:
    """Groups audio synthesis and SoundFont settings."""

    use_soundfont: bool
    soundfont_path: str
    soundfont_bank: int
    soundfont_preset: int
    sample_rate_hz: int
    harmonics: list[float]
    attack_seconds: float
    decay_seconds: float
    sustain_level: float
    release_seconds: float
    master_volume: float
    normalization_peak: float
    release_decay_exponent: float
    harmonic_decay: float


LEGACY_CONSTANTS = {
    "AUDIO_USE_SF2": True,
    "SF2_PATH": "utils/SALC5-Light-SF-v2_7/SalC5Light2.sf2",
    "SF2_BANK": 0,
    "SF2_PRESET": 0,
    "AUDIO_SAMPLE_RATE": 44100,
    "AUDIO_HARMONICS": [1.0, 0.55, 0.30, 0.15, 0.07],
    "AUDIO_ATTACK_S": 0.012,
    "AUDIO_DECAY_S": 0.10,
    "AUDIO_SUSTAIN_LEVEL": 0.65,
    "AUDIO_RELEASE_S": 0.40,
    "AUDIO_MASTER_VOL": 0.72,
    "AUDIO_NORM_PEAK": 0.99,
    "AUDIO_RELEASE_DECAY_EXP": 0.5,
    "AUDIO_HARMONIC_DECAY": 2.0,
}


__all__ = ["LEGACY_CONSTANTS", "AudioSettings"]
