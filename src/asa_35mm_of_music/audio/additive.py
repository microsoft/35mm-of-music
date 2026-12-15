# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Legacy-compatible deterministic additive synthesis."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from asa_35mm_of_music.audio._wav import normalize_in_place, write_mono_pcm16
from asa_35mm_of_music.config import AudioSettings
from asa_35mm_of_music.models import PhaseTimeline
from asa_35mm_of_music.reporting import report


class AdditiveSynthesizer:
    """Synthesizes canonical timeline events with additive harmonics."""

    def __init__(self, settings: AudioSettings) -> None:
        """Stores the audio settings used for synthesis."""

        self._settings = settings

    def synthesize(self, timeline: PhaseTimeline, output_path: Path) -> None:
        """Synthesizes timeline note and audio events into a mono PCM WAV."""

        settings = self._settings
        sample_rate = settings.sample_rate_hz
        total_samples = int(timeline.total_frames / timeline.fps * sample_rate) + sample_rate
        audio = np.zeros(total_samples, dtype=np.float64)
        normalization_harmonics = sum(settings.harmonics)
        positive_frequencies = [
            event.frequency_hz for event in timeline.note_events if event.frequency_hz > 0
        ]
        if not positive_frequencies:
            raise ValueError(
                "Additive synthesis requires a positive melody note frequency "
                "for release scaling."
            )

        reference_frequency = min(positive_frequencies)
        for note_event in timeline.note_events:
            if note_event.frequency_hz <= 0:
                continue
            self._add_note(
                audio,
                note_event.frequency_hz,
                note_event.start_frame,
                note_event.duration_frames,
                timeline.fps,
                reference_frequency,
                normalization_harmonics,
                1.0,
            )
        for audio_event in timeline.audio_events:
            if audio_event.frequency_hz <= 0:
                continue
            self._add_note(
                audio,
                audio_event.frequency_hz,
                audio_event.start_frame,
                audio_event.duration_frames,
                timeline.fps,
                reference_frequency,
                normalization_harmonics,
                audio_event.velocity / 100.0,
            )

        normalize_in_place(audio, settings.normalization_peak)
        path = Path(output_path)
        write_mono_pcm16(path, sample_rate, audio)
        report(f"  Audio written:  {path.resolve()}" f"  ({path.stat().st_size / 1024:.0f} KB)")

    def _add_note(
        self,
        audio: np.ndarray,
        frequency_hz: float,
        frame_start: int,
        frame_duration: int,
        fps: int,
        reference_frequency: float,
        normalization_harmonics: float,
        volume: float,
    ) -> None:
        settings = self._settings
        start_seconds = frame_start / fps
        note_duration_seconds = frame_duration / fps
        release_seconds = (
            settings.release_seconds
            * (reference_frequency / frequency_hz) ** settings.release_decay_exponent
        )
        total_note_seconds = note_duration_seconds + release_seconds
        note_sample_count = int(total_note_seconds * settings.sample_rate_hz) + 1
        time_points = np.arange(note_sample_count) / settings.sample_rate_hz

        signal = np.zeros(note_sample_count)
        for harmonic, amplitude in enumerate(settings.harmonics, 1):
            if settings.harmonic_decay > 0.0 and harmonic > 1:
                fade_envelope: np.ndarray | float = np.exp(
                    -(harmonic - 1) * settings.harmonic_decay * time_points
                )
            else:
                fade_envelope = 1.0
            signal += (
                amplitude
                * fade_envelope
                * np.sin(2.0 * np.pi * frequency_hz * harmonic * time_points)
            )
        signal /= normalization_harmonics

        envelope = np.ones(note_sample_count)
        attack_samples = max(1, int(settings.attack_seconds * settings.sample_rate_hz))
        decay_samples = max(1, int(settings.decay_seconds * settings.sample_rate_hz))
        sustain_samples = max(0, int(note_duration_seconds * settings.sample_rate_hz))
        release_samples = max(1, int(release_seconds * settings.sample_rate_hz))
        envelope[:attack_samples] = np.linspace(0.0, 1.0, attack_samples)
        decay_end = min(attack_samples + decay_samples, sustain_samples)
        if decay_end > attack_samples:
            envelope[attack_samples:decay_end] = np.linspace(
                1.0,
                settings.sustain_level,
                decay_end - attack_samples,
            )
        envelope[decay_end:sustain_samples] = settings.sustain_level
        release_end = min(sustain_samples + release_samples, note_sample_count)
        envelope[sustain_samples:release_end] = np.linspace(
            settings.sustain_level,
            0.0,
            release_end - sustain_samples,
        )
        envelope[release_end:] = 0.0

        signal *= envelope * settings.master_volume * volume
        start_sample = int(start_seconds * settings.sample_rate_hz)
        end_sample = min(start_sample + note_sample_count, len(audio))
        audio[start_sample:end_sample] += signal[: end_sample - start_sample]
