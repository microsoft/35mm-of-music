# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Legacy-compatible FluidSynth probing and SoundFont synthesis."""

from __future__ import annotations

import importlib
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from asa_35mm_of_music.audio._wav import normalize_in_place, write_mono_pcm16
from asa_35mm_of_music.audio.renderer import AudioBackendUnavailable
from asa_35mm_of_music.config import AudioSettings
from asa_35mm_of_music.midi_melody import midi_note_frequency
from asa_35mm_of_music.models import AudioEvent, NoteEvent, PhaseTimeline
from asa_35mm_of_music.reporting import report

FluidSynthLoader = Callable[[], Any | None]


def try_load_fluidsynth() -> Any | None:
    """Loads FluidSynth with the legacy patched Windows DLL search behavior."""

    extra_paths = [
        os.path.join(os.path.expanduser("~"), "fluidsynth", "bin"),
        r"C:\tools\fluidsynth\bin",
        r"C:\Program Files\FluidSynth\bin",
        r"C:\Program Files (x86)\FluidSynth\bin",
    ]
    for path in extra_paths:
        if os.path.isdir(path):
            if path not in os.environ.get("PATH", ""):
                os.environ["PATH"] = path + ";" + os.environ.get("PATH", "")
            if hasattr(os, "add_dll_directory"):
                try:
                    os.add_dll_directory(path)  # type: ignore[attr-defined]
                except (FileNotFoundError, OSError):
                    # Best effort: a missing or inaccessible DLL directory is not fatal;
                    # the PATH entry above and the loader below still apply.
                    pass

    original_add_directory = getattr(os, "add_dll_directory", None)
    if original_add_directory:

        def safe_add_directory(path: str) -> Any | None:
            try:
                return original_add_directory(path)
            except (FileNotFoundError, OSError):
                return None

        os.add_dll_directory = safe_add_directory  # type: ignore[attr-defined]

    try:
        fluidsynth = importlib.import_module("fluidsynth")
        probe = fluidsynth.Synth()
        probe.delete()
        return fluidsynth
    except Exception as exc:  # noqa: BLE001 - optional backend can fail while loading or probing
        report(f"  [SF2] FluidSynth unavailable ({exc}); using additive synthesis.")
        return None
    finally:
        if original_add_directory:
            os.add_dll_directory = original_add_directory  # type: ignore[attr-defined]


class SoundFontSynthesizer:
    """Synthesizes canonical events through FluidSynth and a SoundFont."""

    def __init__(
        self,
        settings: AudioSettings,
        *,
        fluidsynth_loader: FluidSynthLoader = try_load_fluidsynth,
    ) -> None:
        """Stores audio settings and a lazily executed FluidSynth loader."""

        self._settings = settings
        self._fluidsynth_loader = fluidsynth_loader

    def synthesize(self, timeline: PhaseTimeline, output_path: Path) -> None:
        """Synthesizes timeline events into a mono PCM WAV through FluidSynth."""

        if any(
            event.frequency_hz > 0 and event.frequency_hz != midi_note_frequency(event.midi_note)
            for event in timeline.note_events
        ):
            raise AudioBackendUnavailable(
                "  [SF2] Exact custom frequencies require additive synthesis; "
                "using additive synthesis."
            )
        soundfont_path = Path(self._settings.soundfont_path)
        if not soundfont_path.is_file():
            raise AudioBackendUnavailable(
                f"  [SF2] SoundFont unavailable ({soundfont_path} not found); "
                "using additive synthesis."
            )

        fluidsynth_module = self._fluidsynth_loader()
        if fluidsynth_module is None:
            raise AudioBackendUnavailable

        sample_rate = self._settings.sample_rate_hz
        total_samples = int(timeline.total_frames / timeline.fps * sample_rate) + sample_rate
        chunk_size = 256
        synth = fluidsynth_module.Synth(samplerate=float(sample_rate))
        try:
            soundfont_id = synth.sfload(str(soundfont_path))
            synth.program_select(
                0,
                soundfont_id,
                self._settings.soundfont_bank,
                self._settings.soundfont_preset,
            )
            events = self._midi_events(timeline, sample_rate)
            audio = np.zeros(total_samples, dtype=np.float32)
            position = 0
            event_index = 0
            while position < total_samples:
                chunk_end = position + chunk_size
                while event_index < len(events) and events[event_index][0] < chunk_end:
                    _, event_type, midi_note, velocity = events[event_index]
                    if event_type == "on":
                        synth.noteon(0, midi_note, velocity)
                    else:
                        synth.noteoff(0, midi_note)
                    event_index += 1

                sample_count = min(chunk_size, total_samples - position)
                raw = synth.get_samples(sample_count)
                interleaved = np.frombuffer(raw, dtype=np.int16).reshape(-1, 2)
                mono = interleaved.mean(axis=1).astype(np.float32) / 32768.0
                audio[position : position + len(mono)] += mono
                position += sample_count
        finally:
            synth.delete()

        audio *= self._settings.master_volume
        normalize_in_place(audio, self._settings.normalization_peak)
        path = Path(output_path)
        write_mono_pcm16(path, sample_rate, audio)
        report(
            f"  Audio written (SF2):  {path.resolve()}" f"  ({path.stat().st_size / 1024:.0f} KB)"
        )

    @staticmethod
    def _midi_events(
        timeline: PhaseTimeline,
        sample_rate: int,
    ) -> list[tuple[int, str, int, int]]:
        events: list[tuple[int, str, int, int]] = []
        scheduled_events: tuple[NoteEvent | AudioEvent, ...] = (
            *timeline.note_events,
            *timeline.audio_events,
        )
        for event in scheduled_events:
            if event.frequency_hz <= 0:
                continue
            midi_note = max(
                0,
                min(
                    127,
                    int(  # noqa: RUF046 - preserve the legacy conversion expression
                        round(69 + 12 * np.log2(event.frequency_hz / 440.0))
                    ),
                ),
            )
            on_sample = int(event.start_frame / timeline.fps * sample_rate)
            off_sample = int(
                (event.start_frame + event.duration_frames) / timeline.fps * sample_rate
            )
            events.append((on_sample, "on", midi_note, event.velocity))
            events.append((off_sample, "off", midi_note, 0))
        events.sort()
        return events
