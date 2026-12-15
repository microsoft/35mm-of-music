# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

# ruff: noqa
# mypy: ignore-errors

"""
cfg_helix_unfolding.py — Configuration for poc_helix_unfolding.py
══════════════════════════════════════════════════════════════════
All tunable parameters live here.
Edit this file to change the animation geometry, colours, quality, or timing.
poc_helix_unfolding.py imports this module and derives everything else from it.

── CLI arguments (override cfg values at runtime) ───────────────────────────
The following parameters can be passed on the command line to poc_helix_unfolding.py
and will take precedence over the values set in this file:

  --resume FRAME      Overrides RESUME_FROM_FRAME.
                      Skip re-rendering frames 0..FRAME-1 (must already exist on disk).
                      Example: python poc_helix_unfolding.py --resume 3582

  --audio-only        Does not correspond to a cfg variable.
                      Synthesises the WAV file and exits immediately — no frames rendered,
                      no ffmpeg encoding.  Useful for auditioning the melody quickly.
                      Example: python poc_helix_unfolding.py --audio-only

  --frames START END  Does not correspond to a cfg variable.
                      Renders only frames START..END (inclusive) and encodes a
                      preview MP4 without audio.  Much faster than a full render.
                      Phase frame boundaries are printed at the start of any normal run.
                      Example: python poc_helix_unfolding.py --frames 2400 3870

  --with-audio        Valid only with --frames. Synthesizes and retains the complete
                      timeline WAV, then muxes the selected interval into the preview.
                      Uses the normal cfg.RESUME_FROM_FRAME fallback, but fails fast
                      if that resolved resume point is after the selected start frame.
                      Example: python poc_helix_unfolding.py --frames 2400 2500 --with-audio

  --phase GROUP       Does not correspond to a cfg variable.
                      Renders only the named narrative group at FULL QUALITY with audio.
                      Groups: anatomy (phases 1–4),
                              physiology (phases 5–6),
                              tuning (phase 7a Frequency Tuning),
                              dpoae (phase 7b DPOAE),
                                or function (tuning + dpoae combined),
                              dance (phase 8 Let's Dance!),
                              credits (phase 9 Credits scroll),
                              outro (phase 10 Credits → helix recoil).
                      Mutually exclusive with --frames.
                      Example: python poc_helix_unfolding.py --phase tuning

  --melody NAME       Overrides MELODY_NAME below. Selects which registered
                      melody (see MELODY_REGISTRY) supplies the Phase 7a/8 notes.
                      Must be resolved here at cfg import time, since the note
                      arrays (EXCITATION_FREQS/NAMES/PIANO_NOTE_PLAY_S) are also
                      built at cfg import time — by the time poc_helix_unfolding.py's
                      own argparse runs it would already be too late to change them.
                      Example: python poc_helix_unfolding.py --melody bach_prelude
─────────────────────────────────────────────────────────────────────────────
"""

import copy as _copy
from asa_35mm_of_music.config.audio import LEGACY_CONSTANTS as _AUDIO_DEFAULTS
from asa_35mm_of_music.config.credits import LEGACY_CONSTANTS as _CREDITS_DEFAULTS
from asa_35mm_of_music.config.credits import load_default_credits_text
from asa_35mm_of_music.config.geometry import LEGACY_CONSTANTS as _GEOMETRY_DEFAULTS
from asa_35mm_of_music.config.melody import LEGACY_CONSTANTS as _MELODY_DEFAULTS
from asa_35mm_of_music.config.phases import LEGACY_CONSTANTS as _PHASE_DEFAULTS
from asa_35mm_of_music.config.rendering import (
    LEGACY_CONSTANTS as _RENDERING_DEFAULTS,
    derive_legacy_compatibility_values as _derive_rendering_compatibility_values,
)
from asa_35mm_of_music.config.visuals import (
    LEGACY_CONSTANTS as _VISUAL_DEFAULTS,
    derive_legacy_compatibility_values as _derive_visual_compatibility_values,
)

for _defaults in (
    _RENDERING_DEFAULTS,
    _GEOMETRY_DEFAULTS,
    _VISUAL_DEFAULTS,
    _AUDIO_DEFAULTS,
    _PHASE_DEFAULTS,
    _CREDITS_DEFAULTS,
    _MELODY_DEFAULTS,
):
    for _name, _value in _defaults.items():
        globals()[_name] = _copy.deepcopy(_value)

QUICK_DEMO = _copy.deepcopy(_RENDERING_DEFAULTS["QUICK_DEMO"])
for _name, _value in _derive_rendering_compatibility_values(QUICK_DEMO).items():
    globals()[_name] = _copy.deepcopy(_value)
for _name, _value in _derive_visual_compatibility_values(QUICK_DEMO).items():
    globals()[_name] = _copy.deepcopy(_value)

del _AUDIO_DEFAULTS
del _CREDITS_DEFAULTS
del _GEOMETRY_DEFAULTS
del _MELODY_DEFAULTS
del _PHASE_DEFAULTS
del _RENDERING_DEFAULTS
del _VISUAL_DEFAULTS
del _derive_rendering_compatibility_values
del _derive_visual_compatibility_values
del _copy
del _defaults
del _name
del _value

CREDITS_TEXT = load_default_credits_text()


def _dpoae_to_pairs(notes):
    """Convert DPOAE_NOTES (INTRO_NOTES-format triplets) into per-pair dicts.

    Walks the list in groups of 3 (f₁ solo, f₂ solo, combined).
    Consecutive triplets with the same (f₁, f₂) frequencies = repeats.
    pair_gap_s is taken from the max pause_s in the last combined entry.
    dp_s is taken from the last note in the combined entry (the DP tone).
    """

    assert len(notes) % 3 == 0, f"DPOAE_NOTES must have 3N entries (triplets), got {len(notes)}"

    triplets = []
    for i in range(0, len(notes), 3):
        solo1, solo2, combined = notes[i], notes[i + 1], notes[i + 2]
        triplets.append(
            dict(
                f1=solo1[0][1],
                f2=solo2[0][1],
                f1_solo_s=solo1[0][3],
                f2_solo_s=solo2[0][3],
                dp_s=combined[-1][3],
                gap=max(t[4] for t in combined),
            )
        )

    pairs, j = [], 0
    while j < len(triplets):
        triplet = triplets[j]
        repeats = 1
        while (
            j + repeats < len(triplets)
            and triplets[j + repeats]["f1"] == triplet["f1"]
            and triplets[j + repeats]["f2"] == triplet["f2"]
        ):
            repeats += 1
        pairs.append(
            dict(
                f1=triplet["f1"],
                f2=triplet["f2"],
                f1_solo_s=triplet["f1_solo_s"],
                f2_solo_s=triplet["f2_solo_s"],
                dp_s=triplet["dp_s"],
                repeats=repeats,
                pair_gap_s=triplets[j + repeats - 1]["gap"],
            )
        )
        j += repeats
    return pairs


def _intro_to_sections(notes):
    """Convert INTRO_NOTES into a flat (freq, name, dur) list."""

    out = []
    for group in notes:
        for delay, freq, name, dur, pause in group:
            if delay > 0:
                out.append((0.0, "", delay))
            out.append((freq, name, dur))
            if pause > 0:
                out.append((0.0, "", pause))
    return out


def _bach_sec(bars):
    """Flatten bar list into section tuples; last note gets the longer hold."""

    notes = []
    for bar_notes, duration_seconds in bars:
        for frequency_hz, note_name in bar_notes:
            notes.append((frequency_hz, note_name, duration_seconds))
    notes[-1] = (notes[-1][0], notes[-1][1], _BACH_FINAL_HOLD_S)
    return notes


def _flatten(sections):
    freqs, names, durations_seconds = [], [], []
    for sec in sections:
        for frequency_hz, note_name, duration_seconds in sec:
            freqs.append(frequency_hz)
            names.append(note_name)
            durations_seconds.append(duration_seconds)
    return freqs, names, durations_seconds


DPOAE_NOTES = _dpoae_p1 * 1 + _dpoae_p2 * 1 + _dpoae_p3 * 1
_DPOAE_PAIRS = _dpoae_to_pairs(DPOAE_NOTES)
DPOAE_BOTH_STEADY_S = _dpoae_both_steady_s

_S_INTRO = _intro_to_sections(INTRO_NOTES)
from asa_35mm_of_music.midi_melody import DEFAULT_MELODY_PATH as _DEFAULT_MELODY_MIDI
from asa_35mm_of_music.midi_melody import load_melody_title as _load_melody_title
from asa_35mm_of_music.midi_melody import load_melody_metadata as _load_melody_metadata
from asa_35mm_of_music.midi_melody import load_melody_file as _load_melody_file

_S_BACH_FULL = _load_melody_file(
    _DEFAULT_MELODY_MIDI,
    frequency_map=_load_melody_metadata(_DEFAULT_MELODY_MIDI).frequency_map,
)
_S_PAUSE = [(0.0, "", SECTION_PAUSE_S)]
_S_DANCE_DELAY = [(0.0, "", DPOAE_TO_DANCE_GAP_S)]
_SECTIONS_INTRO = [_S_INTRO]

MELODY_REGISTRY = {
    "bach_prelude": {
        "title": _load_melody_title(_DEFAULT_MELODY_MIDI),
        "playback_speed": _load_melody_metadata(_DEFAULT_MELODY_MIDI).playback_speed,
        "intro_sections": _SECTIONS_INTRO,
        "main_sections": [_S_BACH_FULL],
        "outro_sections": [_S_FINALE, _S_CODA],
    },
}
AVAILABLE_MELODIES = sorted(MELODY_REGISTRY)

MELODY_NAME = DEFAULT_MELODY

_active_melody = MELODY_REGISTRY[MELODY_NAME]
_SECTIONS = (
    _active_melody["intro_sections"]
    + [_S_DANCE_DELAY]
    + _active_melody["main_sections"]
    + _active_melody["outro_sections"]
)
N_INTRO_NOTES = sum(len(sec) for sec in _active_melody["intro_sections"])

EXCITATION_FREQS, EXCITATION_NAMES, PIANO_NOTE_PLAY_S = _flatten(_SECTIONS)


def register_midi_melody(path, name=None):
    """Registers a MIDI or notes file as the main section and returns its name."""

    from pathlib import Path

    melody_path = Path(path)
    melody_name = name or melody_path.stem
    metadata = _load_melody_metadata(melody_path)
    MELODY_REGISTRY[melody_name] = {
        "title": metadata.title,
        "playback_speed": metadata.playback_speed,
        "intro_sections": _SECTIONS_INTRO,
        "main_sections": [_load_melody_file(melody_path, frequency_map=metadata.frequency_map)],
        "outro_sections": [_S_FINALE, _S_CODA],
    }
    AVAILABLE_MELODIES[:] = sorted(MELODY_REGISTRY)
    return melody_name


def melody_compatibility_values(melody_name):
    """Builds mutable legacy melody values for one registered selection."""

    active_melody = MELODY_REGISTRY[melody_name]
    sections = (
        active_melody["intro_sections"]
        + [_S_DANCE_DELAY]
        + active_melody["main_sections"]
        + active_melody["outro_sections"]
    )
    excitation_freqs, excitation_names, piano_note_play_seconds = _flatten(sections)
    return {
        "MELODY_NAME": melody_name,
        "_active_melody": active_melody,
        "_SECTIONS": sections,
        "N_INTRO_NOTES": sum(len(section) for section in active_melody["intro_sections"]),
        "EXCITATION_FREQS": excitation_freqs,
        "EXCITATION_NAMES": excitation_names,
        "PIANO_NOTE_PLAY_S": piano_note_play_seconds,
    }


# Explicit compatibility surface. Legacy callers and the facades read these module
# attributes, including historical underscore-prefixed names, so they are exported
# deliberately.
# fmt: off
__all__ = [
    "AVAILABLE_MELODIES", "CREDITS_TEXT", "DPOAE_BOTH_STEADY_S", "DPOAE_NOTES",
    "EXCITATION_FREQS", "EXCITATION_NAMES", "MELODY_NAME", "MELODY_REGISTRY", "N_INTRO_NOTES",
    "PIANO_NOTE_PLAY_S", "QUICK_DEMO", "_DPOAE_PAIRS", "_SECTIONS", "_SECTIONS_INTRO",
    "_S_BACH_FULL", "_S_DANCE_DELAY", "_S_INTRO", "_S_PAUSE", "_active_melody", "_bach_sec",
    "_dpoae_to_pairs", "_flatten", "_intro_to_sections", "melody_compatibility_values",
    "register_midi_melody",
]
# fmt: on
