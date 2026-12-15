# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Regenerates the bundled default melody (Bach Prelude in C, BWV 846) as a MIDI file."""

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from asa_35mm_of_music.config.melody import LEGACY_CONSTANTS as C
from asa_35mm_of_music.midi_melody import DEFAULT_MELODY_PATH, write_midi_melody


def _midi(freq_hz: float) -> int:
    return round(69 + 12 * math.log2(freq_hz / 440.0))


bars = [C["_b1"]] * 2 + [C["_b2"]] * 2 + [C["_b3"]] * 2 + [C["_b4"]] * 2
notes = [(_midi(f), C["_BACH_NOTE_S"]) for bar in bars for f, _n in bar]
notes[-1] = (notes[-1][0], C["_BACH_FINAL_HOLD_S"])
write_midi_melody(DEFAULT_MELODY_PATH, notes)
print(f"Wrote {DEFAULT_MELODY_PATH} ({len(notes)} notes)")
