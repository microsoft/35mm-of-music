# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Generates a shortened monophonic chorus of the public-domain Jingle Bells."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from asa_35mm_of_music.midi_melody import write_midi_melody

# Eight bars at 125 bpm, using the closing cadence to finish the excerpt.
bars = [
    [(64, 1), (64, 1), (64, 2)],
    [(64, 1), (64, 1), (64, 2)],
    [(64, 1), (67, 1), (60, 1), (62, 1)],
    [(64, 4)],
    [(65, 1), (65, 1), (65, 1), (65, 1)],
    [(65, 1), (64, 1), (64, 1), (64, 0.5), (64, 0.5)],
    [(67, 1), (67, 1), (65, 1), (62, 1)],
    [(60, 4)],
]
notes = [(pitch, beats * 0.48) for bar in bars for pitch, beats in bar]
path = ROOT / "src" / "asa_35mm_of_music" / "melodies" / "jingle_bells.mid"
write_midi_melody(path, notes)
print(f"Wrote {path} ({len(notes)} notes)")
