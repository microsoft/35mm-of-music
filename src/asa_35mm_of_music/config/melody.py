# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Melody configuration defaults and typed settings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, NotRequired, TypedDict

SectionNote = tuple[float, str, float]


class MelodyDefinition(TypedDict):
    """Defines the sections and optional display title of a registered melody."""

    intro_sections: list[list[SectionNote]]
    main_sections: list[list[SectionNote]]
    outro_sections: list[list[SectionNote]]
    title: NotRequired[str]
    playback_speed: NotRequired[float]


@dataclass(frozen=True, slots=True)
class MelodySettings:
    """Groups melody selections, flattened note arrays, and DPOAE pairs."""

    name: str
    title: str
    playback_speed: float
    main_note_count: int
    available_melodies: list[str]
    registry: dict[str, MelodyDefinition]
    intro_note_count: int
    excitation_freqs: list[float]
    excitation_names: list[str]
    note_play_seconds: list[float]
    dpoae_pairs: list[dict[str, Any]]


LEGACY_CONSTANTS = {
    "_dpoae_both_steady_s": 0.02,
    "_dpoae_p1": [
        [(0, 1000, "f₁", 0.8, 0)],
        [(0, 1200, "f₂", 0.8, 0)],
        [(0, 1000, "f₁", 2.0, 0), (0, 1200, "f₂", 2.0, 0), (0.01, 800, "DP", 2.8, 0)],
    ],
    "_dpoae_p2": [
        [(0, 500, "f₁", 0.8, 0)],
        [(0, 600, "f₂", 0.8, 0)],
        [(0, 500, "f₁", 2.0, 0), (0, 600, "f₂", 2.0, 0), (0.01, 400, "DP", 2.5, 0)],
    ],
    "_dpoae_p3": [
        [(0, 800, "f₁", 0.8, 0)],
        [(0, 960, "f₂", 0.8, 0)],
        [(0, 800, "f₁", 2.0, 0), (0, 960, "f₂", 2.0, 0), (0.01, 640, "DP", 2.5, 0)],
    ],
    "INTRO_NOTES": [
        [(0, 220.00, "A3", 1.8, 0)],
        [(0, 440.00, "A4", 1.8, 0)],
        [(0, 1760.00, "A6", 1.8, 0)],
        [(0, 130.81, "C3", 1.5, 0)],
        [(0, 261.63, "C4", 1.5, 0)],
        [(0, 1046.50, "C6", 1.5, 0)],
        [(0, 130.81, "C3", 1.2, 0)],
        [(0, 261.63, "C4", 1.2, 0)],
        [(0, 1046.50, "C6", 1.2, 2)],
    ],
    "_BACH_NOTE_S": 0.22,
    "_BACH_NOTE_FAST_S": 0.22,
    "_BACH_FINAL_HOLD_S": 1.5,
    "_b1": [
        (130.81, "C3"),
        (164.81, "E3"),
        (392.00, "G4"),
        (523.25, "C5"),
        (659.25, "E5"),
        (392.00, "G4"),
        (523.25, "C5"),
        (659.25, "E5"),
    ],
    "_b2": [
        (130.81, "C3"),
        (146.83, "D3"),
        (440.00, "A4"),
        (587.33, "D5"),
        (698.46, "F5"),
        (440.00, "A4"),
        (587.33, "D5"),
        (698.46, "F5"),
    ],
    "_b3": [
        (98.00, "G2"),
        (123.47, "B2"),
        (293.66, "D4"),
        (392.00, "G4"),
        (493.88, "B4"),
        (293.66, "D4"),
        (392.00, "G4"),
        (493.88, "B4"),
    ],
    "_b4": [
        (130.81, "C3"),
        (164.81, "E3"),
        (392.00, "G4"),
        (523.25, "C5"),
        (659.25, "E5"),
        (392.00, "G4"),
        (523.25, "C5"),
        (659.25, "E5"),
    ],
    "_S_FINALE": [
        (880.00, "A5", 1.0),
        (880.00, "A5", 0.25),
        (880.00, "A5", 0.25),
        (1046.50, "C6", 0.8),
    ],
    "_S_CODA": [
        (65.41, "C2", 0.2),
        (65.41, "C2", 2.5),
    ],
    "DEFAULT_MELODY": "bach_prelude",
}


__all__ = ["LEGACY_CONSTANTS", "MelodySettings"]
