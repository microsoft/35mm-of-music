# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
Per-phase voiceover configuration for 35 Millimeters of Music.

Each entry maps a phase name to its narration text, output filename,
and optional TTS parameters (voice, rate, pitch).

For current phase times, run these commands from the repository root:
    python poc_helix_unfolding.py --export-timeline
    python voiceover/print_phase_timeline.py
"""

# Default TTS settings (can be overridden per section)
DEFAULT_VOICE = "en-GB-RyanNeural"
DEFAULT_RATE = "+0%"       # e.g. "+15%", "-10%"
DEFAULT_PITCH = None       # e.g. "+2Hz", "-3Hz"

# Subfolder for per-section clips (relative to this config file)
SECTIONS_DIR = "output/voiceover"

# Combined full-narration output (at root, next to this config file)
COMBINED_OUTPUT = "output/voiceover/full_narration.mp3"

HOST_A = "en-GB-RyanNeural"
HOST_B = "en-US-AvaNeural"
SECTIONS = [
    {
        "name": "phase1_cochlea_intro",
        "output": "output/voiceover/phase1_cochlea_intro.mp3",
        "text": (
            "Deep inside your ear lies THE COCHLEA — "
            "a tiny, snail-shaped structure barely the size of a pea. "
            "It's coiled two and three-quarter turns. "
            "... "
            "... "
            "... "
        ),
        "rate": "-1%",
    },
    {
        "name": "phase2_camera_rotation",
        "output": "output/voiceover/phase2_camera_rotation.mp3",
        "text": (
            "Let's look down from above, and gently unroll it. "
            "..."
            "..."
            "..."
            "Stretched out, it's just thirty-five millimeters long. "

        ),
    },
    {
        "name": "phase3_unfolding",
        "output": "output/voiceover/phase3_unfolding.mp3",
        "text": (
            "Running along the cochlea is the basilar membrane — a thin, "
            "flexible strip that vibrates in response to sound. "
            "Low frequencies on the left, high frequencies on the right."
        ),
    },
    {
        "name": "phase4_5_ruler_haircells",
        "output": "output/voiceover/phase4_5_ruler_haircells.mp3",
        "text": (
            "Lining this membrane are thousands of tiny HAIRCELLS — "
            "the sensory receptors that convert sound vibrations into "
            "electrical signals your brain can understand."
        ),
    },
    {
        "name": "phase6_oscillation",
        "output": "output/voiceover/phase6_oscillation.mp3",
        "text": (
            "Let's hear what that looks like."
        ),
        "rate": "+15%",
    },
    {
        "name": "phase7a_showcase_intro",
        "output": "output/voiceover/phase7a_showcase_intro.mp3",
        "text": (
            "Each piano key has its own characteristic frequency. "
            "Watch how the cochlea RESPONDS. A sharp, tall peak for each note, "
            "right at its matching position along the membrane. "
            "The SHAPE changes with frequency and loudness. "
            "... ..."
            "The cochlea is performing a complex acoustic analysis in real time."
        ),
    },
    {
        "name": "phase7b_dpoae_intro",
        "output": "output/voiceover/phase7b_dpoae_intro.mp3",
        "text": (
            "Now for a surprise. "
            "When two tones at nearby frequencies are played together, the cochlea does something unexpected."
            " "
            "It generates a third tone, a ghost peak, at 2f1 minus f2, that wasn't in the original sound; and it appears at its own place on the membrane."
            "... ...  "
            "Remarkably, this faint tone will travel back out of the ear, "
            "... ...  "
            "and doctors can use it to screen newborn hearing."
        ),
    },

    {
        "name": "phase8_lets_dance",
        "output": "output/voiceover/phase8_lets_dance.mp3",
        "text": (
            "Enough theory! ...  Let's turn up the music and watch the cochlea dance!!"
        ),
        "rate": "+15%",
    },
]
