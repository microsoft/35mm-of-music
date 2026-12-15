# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
Two-voice dialogue voiceover for 35 Millimeters of Music.

Voice A (Sonia) — the guide: leads the visuals, asks questions, reacts.
Voice B (Ryan)  — the scientist: explains the mechanics and science.

For current phase times, run these commands from the repository root:
    python poc_helix_unfolding.py --export-timeline
    python voiceover/print_phase_timeline.py

Audio processing pipeline per section:
  1. TTS synthesis (edge-tts)
  2. Peak normalization (±0.99 full scale)
  3. RMS loudness normalization (perceptual, with per-voice boost)
  4. Stereo panning (per-voice)
  5. Silence prepend/append (if configured)
"""

# Voice assignments
VOICE_GUIDE = "en-GB-SoniaNeural"      # Voice A — the guide (female)
VOICE_SCIENTIST = "en-GB-RyanNeural"   # Voice B — the scientist (male)

# Default TTS settings
DEFAULT_VOICE = VOICE_GUIDE
DEFAULT_RATE = "+0%"
DEFAULT_PITCH = None

# Per-voice loudness boost (dB). ~+3.0 dB ≈ 40% perceived louder.
VOICE_LOUDNESS_BOOST = {
    VOICE_GUIDE: 3.0,   # boost female voice ~40%
}

# Per-voice stereo panning: -1.0 = full left, 0.0 = center, +1.0 = full right.
VOICE_PAN = {
    VOICE_GUIDE: -0.6,      # female guide slightly left
    VOICE_SCIENTIST: 0.6,   # male scientist slightly right
}

# Output paths
SECTIONS_DIR = "output/voiceover_dialogue"
COMBINED_OUTPUT = "output/voiceover_dialogue/full_narration_dialogue.mp3"

SECTIONS = [
    # --- 1a. Guide: Cochlea intro ---

      {
        "name": "1a_guide_intro",
        "output": "output/voiceover_dialogue/1a_guide_intro.mp3",
        "voice": VOICE_GUIDE,
        "silence_before": 0.4,
        "text": (
           " What's this inside my ear? It looks like a snail. "
        ),
        "rate": "+15%",
        "pitch": "-10Hz",
    },

    # --- 1b. Scientist: Cochlea detail + unroll ---
    {
        "name": "1b_scientist_unroll",
        "output": "output/voiceover_dialogue/1b_scientist_unroll.mp3",
        "voice": VOICE_SCIENTIST,
        "text": (
            "Deep inside your ear lies the cochlea — "
            "a tiny, snail-shaped structure barely the size of a pea. It's coiled two and three-quarter turns. "
            ". . . . . . "
            "Let's uncoil it, and gently stretch it out. "
        ),
        "rate": "+4%",
    },

    # --- 2. Scientist: Basilar membrane + tonotopy ---
    {
        "name": "2_scientist_membrane",
        "output": "output/voiceover_dialogue/2_scientist_membrane.mp3",
        "voice": VOICE_SCIENTIST,
        "silence_before": 0.5,
        "text": (
            "Stretched out, it's just thirty-five millimeters long. "
            "The thin flexible strip is the basilar membrane. It vibrates in response to sound. "
            "Low frequencies on the left, high frequencies on the right."
        ),
        "rate": "+4%",
    },

    # --- 3. Guide: Reacts to hair cells appearing ---
    {
        "name": "3_guide_haircells_question",
        "output": "output/voiceover_dialogue/3_guide_haircells_question.mp3",
        "voice": VOICE_GUIDE,
        "text": (
            "And those tiny things appearing on the membrane?"
        ),
        "rate": "+15%",
        "pitch": "-10Hz",
    },

    # --- 4. Scientist: Hair cells explanation ---
    {
        "name": "4_scientist_haircells",
        "output": "output/voiceover_dialogue/4_scientist_haircells.mp3",
        "voice": VOICE_SCIENTIST,
        "text": (
            "Those are HAIRCELLS! Thousands of them, converting sound vibrations into electrical signals "
            "your brain can understand."
        ),
        "rate": "+2%",
    },

    # --- 5. Guide: Transition to sound ---
    {
        "name": "5_guide_transition",
        "output": "output/voiceover_dialogue/5_guide_transition.mp3",
        "voice": VOICE_GUIDE,
        "text": (
            "Can we see it in action "
        ),
        "rate": "+17%",
        "pitch": "-1Hz",
    },

    # --- 6. Scientist: Piano + tuning curves ---
    {
        "name": "6_scientist_piano",
        "output": "output/voiceover_dialogue/6_scientist_piano.mp3",
        "voice": VOICE_SCIENTIST,
        "text": (
            "Watch how the membrane responds.  "
            "A tall peak for each note, right at its matching position. "
            "And the shape changes with both frequency and loudness. "
        ),
        "rate": "+2%",
    },

    # --- 7a Guide: Reacting to tuning curves ---
    {
        "name": "7a_guide_reacting_tuning_curves",
        "output": "output/voiceover_dialogue/7a_guide_reacting_tuning_curves.mp3",
        "voice": VOICE_GUIDE,
        "text": (
            "WOW..! So the cochlea is performing a complex acoustic analysis in REAL TIME!  "
        ),
        "rate": "+18%",
        "pitch": "-12Hz",
    },

    # --- 7b. Guide: Reacts to ghost peak ---
    {
        "name": "7b_guide_ghost_peak",
        "output": "output/voiceover_dialogue/7b_guide_ghost_peak.mp3",
        "voice": VOICE_GUIDE,
        "text": (
            "Wait — what's THAT THIRD peak?  The teal-colored one! "
        ),
        "rate": "+19%",
        "pitch": "-10Hz",
    },

    # --- 7c. Scientist: DPOAE explanation ---
    {
        "name": "7c_scientist_dpoae_explain_alternate",
        "output": "output/voiceover_dialogue/7c_scientist_dpoae_explain_alternate.mp3",
        "voice": VOICE_SCIENTIST,
        "text": (
            "SURPRISE! When two tones at nearby frequencies are played together, "
            "something unexpected happens. "
            "The cochlea generates a distortion-product; a new tone, at two f-one minus f-two.  "
            "Remarkably, this faint tone, travels back out of the ear, "
            " and doctors can use it to screen newborn hearing."
        ),
        "rate": "+8%",
    },
    # --- 8. Guide: Let's dance! ---
    {
        "name": "8_guide_lets_dance",
        "output": "output/voiceover_dialogue/8_guide_lets_dance.mp3",
        "voice": VOICE_GUIDE,
        "silence_before": 0.3,
        "text": (
            "!!Well! ENOUGH THEORY! Let's turn up the music and watch the cochlea DANCE!"
        ),
        "rate": "+27%",
        "pitch": "-5Hz",
    },
]

SECTION_PAUSES_BEFORE={
    "1a_guide_intro": 3.2,
    "1b_scientist_unroll": 0.8,
    "2_scientist_membrane": 2.0,
    "3_guide_haircells_question": 3.5,
    "4_scientist_haircells": 0.0,
    "5_guide_transition": 1.2,
    "6_scientist_piano": 11.0,
    "7a_guide_reacting_tuning_curves": 0.5,
    "7b_guide_ghost_peak": 8.05,
    "7c_scientist_dpoae_explain_alternate": 0.0,
    "8_guide_lets_dance": 1.1,
}