# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
Generate synthetic voiceover audio using Microsoft Edge TTS neural voices.
No API key or Azure subscription required.

Prerequisites:
    pip install edge-tts pydub

Usage:
    # Speak a string and save to file
    python generate_voiceover.py -t "Hello, welcome to the Gallery of Acoustics." -o welcome.mp3

    # Read text from a file and save to file
    python generate_voiceover.py -f script.txt -o narration.mp3

    # List available neural voices for a locale
    python generate_voiceover.py --list-voices --locale en-US

    # Choose a specific voice
    python generate_voiceover.py -t "Hello world" -o out.mp3 --voice en-US-JennyNeural

    # Adjust speaking rate / pitch
    python generate_voiceover.py -t "Slower speech" -o out.mp3 --rate "-10%" --pitch "+5Hz"

    # Generate all sections from a config file
    python generate_voiceover.py --config voiceover_config.py

    # Override voice or rate for all config sections
    python generate_voiceover.py --config voiceover_config.py --rate "+10%"
"""

import argparse
import asyncio
import importlib.util
import os
import sys

# Work around ProactorEventLoop cleanup error on Windows
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import edge_tts
from pydub import AudioSegment


def normalize_audio(mp3_path: str, target_peak_dbfs: float = -0.09):
    """Peak-normalize an MP3 file so the loudest sample reaches target_peak_dbfs.

    Default -0.09 dBFS corresponds to ~0.99 of full scale.
    """
    audio = AudioSegment.from_mp3(mp3_path)
    if audio.max_dBFS == float('-inf'):
        return  # all silence, nothing to normalize
    gain = target_peak_dbfs - audio.max_dBFS
    normalized = audio.apply_gain(gain)
    normalized.export(mp3_path, format="mp3")


def loudness_normalize(mp3_path: str, target_loudness_dbfs: float = -18.0,
                       peak_ceiling_dbfs: float = -0.09,
                       boost_db: float = 0):
    """RMS-based perceptual loudness normalization.

    Adjusts gain so the clip's RMS level matches target_loudness_dbfs + boost_db,
    then caps peaks at peak_ceiling_dbfs to prevent clipping.
    This ensures all clips sound equally loud regardless of voice or rate.
    """
    audio = AudioSegment.from_mp3(mp3_path)
    if audio.dBFS == float('-inf'):
        return  # all silence
    # Match RMS to target loudness (with optional boost)
    effective_target = target_loudness_dbfs + boost_db
    gain = effective_target - audio.dBFS
    audio = audio.apply_gain(gain)
    # Enforce peak ceiling to prevent clipping
    if audio.max_dBFS > peak_ceiling_dbfs:
        audio = audio.apply_gain(peak_ceiling_dbfs - audio.max_dBFS)
    audio.export(mp3_path, format="mp3")


def prepend_silence(mp3_path: str, silence_before: float = 0, silence_after: float = 0):
    """Prepend/append real silence (in seconds) to an MP3 file."""
    if silence_before <= 0 and silence_after <= 0:
        return
    speech = AudioSegment.from_mp3(mp3_path)
    segments = []
    if silence_before > 0:
        segments.append(AudioSegment.silent(duration=int(silence_before * 1000)))
    segments.append(speech)
    if silence_after > 0:
        segments.append(AudioSegment.silent(duration=int(silence_after * 1000)))
    combined = sum(segments)
    combined.export(mp3_path, format="mp3")


def apply_pan(mp3_path: str, pan: float):
    """Apply stereo panning to an MP3 file.

    pan: -1.0 = full left, 0.0 = center, +1.0 = full right.
    """
    if pan == 0:
        return
    audio = AudioSegment.from_mp3(mp3_path)
    audio = audio.pan(pan)
    audio.export(mp3_path, format="mp3")


async def list_voices(locale: str = None):
    """Print available voices, optionally filtered by locale."""
    voices = await edge_tts.list_voices()
    for v in voices:
        if locale and not v["Locale"].lower().startswith(locale.lower()):
            continue
        print(f"  {v['ShortName']:<35} {v['Locale']:<10}")


async def synthesize(
    text: str,
    output_path: str,
    voice: str = "en-GB-RyanNeural",
    rate: str = None,
    pitch: str = None,
):
    """Synthesize speech and write to an MP3 file."""
    kwargs = {}
    if rate is not None:
        kwargs["rate"] = rate
    if pitch is not None:
        kwargs["pitch"] = pitch
    communicate = edge_tts.Communicate(text, voice, **kwargs)
    await communicate.save(output_path)
    print(f"Audio saved to: {output_path}")


async def generate_from_config(config_path: str, voice_override: str = None,
                               rate_override: str = None, pitch_override: str = None):
    """Load a config module and generate per-section clips + a combined narration."""
    spec = importlib.util.spec_from_file_location("voiceover_config", config_path)
    cfg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cfg)

    default_voice = getattr(cfg, "DEFAULT_VOICE", "en-GB-RyanNeural")
    default_rate = getattr(cfg, "DEFAULT_RATE", None)
    default_pitch = getattr(cfg, "DEFAULT_PITCH", None)
    voice_loudness_boost = getattr(cfg, "VOICE_LOUDNESS_BOOST", {})
    voice_pan = getattr(cfg, "VOICE_PAN", {})
    section_pauses_before = getattr(cfg, "SECTION_PAUSES_BEFORE", {})

    root_dir = os.path.dirname(os.path.abspath(config_path))

    # Ensure output subfolder exists
    sections_dir = os.path.join(root_dir, getattr(cfg, "SECTIONS_DIR", "output/voiceover"))
    os.makedirs(sections_dir, exist_ok=True)

    section_info = []  # list of (name, path)

    for section in cfg.SECTIONS:
        name = section["name"]
        text = section["text"]
        output = os.path.join(root_dir, section["output"])
        voice = voice_override or section.get("voice", default_voice)
        rate = rate_override or section.get("rate", default_rate)
        pitch = pitch_override or section.get("pitch", default_pitch)

        silence_before = section.get("silence_before", 0)
        silence_after = section.get("silence_after", 0)

        print(f"\n--- {name} ---")
        await synthesize(text, output, voice, rate, pitch)

        normalize_audio(output)
        boost_db = section.get("loudness_boost_db", voice_loudness_boost.get(voice, 0))
        loudness_normalize(output, boost_db=boost_db)

        # Apply stereo panning
        pan_value = section.get("pan", voice_pan.get(voice, 0))
        if pan_value:
            apply_pan(output, pan_value)

        if silence_before > 0 or silence_after > 0:
            prepend_silence(output, silence_before, silence_after)

        section_info.append((name, output))

    # Concatenate individual MP3s into combined narration with inter-section pauses
    combined_output = os.path.join(
        root_dir, getattr(cfg, "COMBINED_OUTPUT", "full_narration.mp3")
    )
    combined = AudioSegment.empty()
    for name, path in section_info:
        pause_sec = section_pauses_before.get(name, 0)
        if pause_sec > 0:
            combined += AudioSegment.silent(duration=int(pause_sec * 1000))
        combined += AudioSegment.from_mp3(path)
    combined.export(combined_output, format="mp3")
    print(f"\n--- full narration ---")
    print(f"Audio saved to: {combined_output}")


def main():
    parser = argparse.ArgumentParser(
        description="Generate voiceover audio with Microsoft Edge TTS (no API key needed)."
    )
    parser.add_argument("-t", "--text", help="Text to speak.")
    parser.add_argument("-f", "--file", help="Path to a text file to speak.")
    parser.add_argument("-o", "--output", default="voiceover.mp3", help="Output file path.")
    parser.add_argument(
        "--voice",
        default=None,
        help="Voice name (default: en-US-AvaNeural). Use --list-voices to see options.",
    )
    parser.add_argument("--rate", help="Speaking rate adjustment, e.g. '+20%%' or '-10%%'.")
    parser.add_argument("--pitch", help="Pitch adjustment, e.g. '+5Hz' or '-5Hz'.")
    parser.add_argument("--list-voices", action="store_true", help="List available voices.")
    parser.add_argument("--locale", help="Filter voices by locale (used with --list-voices).")
    parser.add_argument(
        "--config",
        help="Path to a voiceover config .py file. Generates all sections defined in SECTIONS.",
    )

    args = parser.parse_args()

    if args.list_voices:
        asyncio.run(list_voices(args.locale))
        return

    if args.config:
        asyncio.run(generate_from_config(
            args.config, args.voice, args.rate, args.pitch,
        ))
        return

    if args.file:
        with open(args.file, encoding="utf-8") as fh:
            text = fh.read()
    elif args.text:
        text = args.text
    else:
        parser.error("Provide --text or --file (or use --list-voices).")
        return

    asyncio.run(synthesize(text, args.output, args.voice or "en-GB-RyanNeural",
                          args.rate, args.pitch))


if __name__ == "__main__":
    main()
