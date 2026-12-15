# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Audio backend selection and error translation."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from asa_35mm_of_music.models import PhaseTimeline
from asa_35mm_of_music.reporting import report


class AudioSynthesizer(Protocol):
    """Defines one timeline-to-WAV synthesis operation."""

    def synthesize(self, timeline: PhaseTimeline, output_path: Path) -> None:
        """Synthesizes the timeline into a WAV file."""


class AudioBackendUnavailable(RuntimeError):
    """Signals an expected missing optional backend prerequisite."""

    def __init__(self, warning: str | None = None) -> None:
        """Stores an optional compatibility warning for the caller to print."""

        super().__init__(warning or "audio backend unavailable")
        self.warning = warning


class AudioSynthesisError(RuntimeError):
    """Reports a selected backend failure while preserving its cause."""

    def __init__(self, backend: str, output_path: Path) -> None:
        """Builds an error containing the backend and requested output path."""

        self.backend = backend
        self.output_path = Path(output_path)
        super().__init__(f"{backend} audio synthesis failed for {self.output_path}")


class AudioRenderer:
    """Selects SoundFont audio when requested and otherwise renders additively."""

    def __init__(
        self,
        *,
        soundfont: AudioSynthesizer,
        additive: AudioSynthesizer,
        prefer_soundfont: bool = True,
    ) -> None:
        """Stores injected audio backends and the preferred selection."""

        self._soundfont = soundfont
        self._additive = additive
        self._prefer_soundfont = prefer_soundfont

    def render(self, timeline: PhaseTimeline, output_path: Path) -> None:
        """Renders audio, falling back only for an unavailable SoundFont backend."""

        path = Path(output_path)
        if self._prefer_soundfont:
            try:
                self._soundfont.synthesize(timeline, path)
                return
            except AudioBackendUnavailable as exc:
                if exc.warning is not None:
                    report(exc.warning)
            except AudioSynthesisError:
                raise
            except Exception as exc:
                raise AudioSynthesisError("SoundFont", path) from exc

        try:
            self._additive.synthesize(timeline, path)
        except AudioSynthesisError:
            raise
        except Exception as exc:
            raise AudioSynthesisError("Additive", path) from exc
