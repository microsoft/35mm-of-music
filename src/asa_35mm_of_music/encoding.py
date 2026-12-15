# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""FFmpeg command construction and execution."""

from __future__ import annotations

import math
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

STDERR_TAIL_LENGTH = 800
VIDEO_PAD_FILTER = "pad=ceil(iw/2)*2:ceil(ih/2)*2"
# Measured from the ASA 2026 submitted stereo-voiceover master: narration at unity,
# music at half amplitude per channel (-6 dB) relative to the music-only master.
VOICEOVER_MUSIC_GAIN = 0.5
VOICEOVER_NARRATION_GAIN = 1.0
VOICEOVER_SAMPLE_RATE_HZ = 44100


def build_voiceover_mix_command(
    music_path: Path, narration_path: Path, output_path: Path
) -> list[str]:
    """Builds an FFmpeg command mixing narration (aligned at 0:00) over the music WAV.

    Mono music is copied to both channels at full level (FFmpeg's default upmix
    would attenuate it by 3 dB). The output keeps the music duration; a limiter
    only engages near full scale.
    """

    rate = f"aresample={VOICEOVER_SAMPLE_RATE_HZ}"
    graph = (
        f"[0:a]{rate},aformat=sample_fmts=fltp:channel_layouts=mono,"
        f"pan=stereo|c0=c0|c1=c0,volume={VOICEOVER_MUSIC_GAIN}[music];"
        f"[1:a]{rate},aformat=sample_fmts=fltp:channel_layouts=stereo,"
        f"volume={VOICEOVER_NARRATION_GAIN}[voice];"
        "[music][voice]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
        "alimiter=limit=0.98:level=0[mix]"
    )
    return [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(music_path),
        "-i",
        str(narration_path),
        "-filter_complex",
        graph,
        "-map",
        "[mix]",
        "-c:a",
        "pcm_s16le",
        str(output_path),
    ]


def mix_voiceover(
    music_path: Path,
    narration_path: Path,
    output_path: Path,
    runner: CommandRunner | None = None,
) -> None:
    """Writes a WAV containing music plus timeline-aligned narration.

    Raises:
        VideoEncodingError: If FFmpeg cannot be launched or fails.
    """

    command = build_voiceover_mix_command(music_path, narration_path, output_path)
    try:
        result = (runner or _run_command)(command)
    except OSError as exc:
        raise VideoEncodingError(
            f"Unable to launch FFmpeg to mix voiceover into {output_path}",
            output_path=output_path,
            returncode=None,
        ) from exc
    if result.returncode != 0:
        tail = result.stderr[-STDERR_TAIL_LENGTH:]
        raise VideoEncodingError(
            f"FFmpeg failed to mix voiceover {narration_path}: {tail}",
            output_path=output_path,
            returncode=result.returncode,
            stderr_tail=tail,
        )


@dataclass(frozen=True, slots=True)
class EncodingRequest:
    """Describes one FFmpeg image encode or audio-mux operation.

    For image encoding, ``frame_pattern`` is the numbered PNG input. For the
    audio-mux pass, it is the already encoded silent-video input.

    Args:
        fps: Source image frame rate.
        frame_pattern: Input frame pattern or silent-video path.
        output_path: Destination MP4 path.
        start_number: First numbered frame for a bounded image sequence.
        frame_count: Number of frames to encode, or ``None`` for the full sequence.
        audio_path: Optional WAV input for an audio-mux pass.
        audio_offset_seconds: Optional seek offset into the audio input.
    """

    fps: int
    frame_pattern: Path
    output_path: Path
    start_number: int = 0
    frame_count: int | None = None
    audio_path: Path | None = None
    audio_offset_seconds: float = 0.0

    def __post_init__(self) -> None:
        """Validates values needed to construct an unambiguous command."""

        if self.fps <= 0:
            raise ValueError("fps must be greater than 0")
        if self.start_number < 0:
            raise ValueError("start_number must be greater than or equal to 0")
        if self.start_number != 0 and self.frame_count is None:
            raise ValueError("start_number requires frame_count")
        if self.frame_count is not None and self.frame_count <= 0:
            raise ValueError("frame_count must be greater than 0")
        if not math.isfinite(self.audio_offset_seconds) or self.audio_offset_seconds < 0:
            raise ValueError("audio_offset_seconds must be finite and greater than or equal to 0")
        if self.audio_path is None and self.audio_offset_seconds != 0:
            raise ValueError("audio_offset_seconds requires an audio_path")

        _validate_file_path("frame_pattern", self.frame_pattern)
        _validate_file_path("output_path", self.output_path)
        if self.frame_pattern == self.output_path:
            raise ValueError("frame_pattern and output_path must be distinct")
        if self.audio_path is not None:
            _validate_file_path("audio_path", self.audio_path)
            if self.audio_path == self.output_path:
                raise ValueError("audio_path and output_path must be distinct")


class CommandResult(Protocol):
    """Defines the subprocess result fields consumed by the encoder."""

    returncode: int
    stderr: str


class CommandRunner(Protocol):
    """Runs one argument-vector command without a shell."""

    def __call__(self, command: list[str]) -> CommandResult:
        """Runs ``command`` and returns its captured result."""


class VideoEncodingError(RuntimeError):
    """Reports an FFmpeg launch or nonzero-exit failure."""

    def __init__(
        self,
        message: str,
        *,
        output_path: Path,
        returncode: int | None,
        stderr_tail: str = "",
        display_command: str | None = None,
    ) -> None:
        """Stores structured process diagnostics for CLI-compatible reporting."""

        super().__init__(message)
        self.output_path = output_path
        self.returncode = returncode
        self.stderr_tail = stderr_tail
        self.display_command = display_command

    @classmethod
    def from_result(
        cls,
        request: EncodingRequest,
        result: CommandResult,
    ) -> VideoEncodingError:
        """Builds an error from a completed process with a nonzero return code."""

        stderr_tail = result.stderr[-STDERR_TAIL_LENGTH:]
        message = (
            f"FFmpeg failed for {request.output_path} with exit code "
            f"{result.returncode}: {stderr_tail}"
        )
        return cls(
            message,
            output_path=request.output_path,
            returncode=result.returncode,
            stderr_tail=stderr_tail,
            display_command=_legacy_display_command(request),
        )


def _validate_file_path(field_name: str, value: object) -> None:
    if not isinstance(value, Path):
        raise TypeError(f"{field_name} must be a Path")
    if str(value) in {"", "."}:
        raise ValueError(f"{field_name} must identify a file")


def _run_command(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, capture_output=True, text=True, check=False)


def _legacy_display_command(request: EncodingRequest) -> str | None:
    if request.audio_path is not None:
        return None
    return (
        f'ffmpeg -y -framerate {request.fps} -i "{request.frame_pattern}"'
        f' -vf "{VIDEO_PAD_FILTER}"'
        f" -c:v libx264 -crf 18 -pix_fmt yuv420p {request.output_path}"
    )


class VideoEncoder:
    """Builds and executes the application's supported FFmpeg commands."""

    def __init__(self, runner: CommandRunner = _run_command) -> None:
        """Stores the injected process runner."""

        self._runner = runner

    @staticmethod
    def build_command(request: EncodingRequest) -> list[str]:
        """Builds the exact FFmpeg argument vector for ``request``."""

        if request.audio_path is not None:
            return VideoEncoder._build_audio_mux_command(request)
        return VideoEncoder._build_frame_command(request)

    @staticmethod
    def _build_frame_command(request: EncodingRequest) -> list[str]:
        command = ["ffmpeg", "-y", "-framerate", str(request.fps)]
        if request.frame_count is not None:
            command.extend(["-start_number", str(request.start_number)])
        command.extend(["-i", str(request.frame_pattern)])
        if request.frame_count is not None:
            command.extend(["-frames:v", str(request.frame_count)])
        command.extend(
            [
                "-vf",
                VIDEO_PAD_FILTER,
                "-c:v",
                "libx264",
                "-crf",
                "18",
                "-pix_fmt",
                "yuv420p",
                str(request.output_path),
            ]
        )
        return command

    @staticmethod
    def _build_audio_mux_command(request: EncodingRequest) -> list[str]:
        assert request.audio_path is not None
        command = ["ffmpeg", "-y", "-i", str(request.frame_pattern)]
        if request.audio_offset_seconds > 0:
            command.extend(["-ss", f"{request.audio_offset_seconds:.6f}"])
        command.extend(
            [
                "-i",
                str(request.audio_path),
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-shortest",
                str(request.output_path),
            ]
        )
        return command

    def encode(self, request: EncodingRequest) -> None:
        """Runs FFmpeg and raises a contextual error when it cannot encode."""

        try:
            result = self._runner(self.build_command(request))
        except OSError as exc:
            raise VideoEncodingError(
                f"Unable to launch FFmpeg for {request.output_path}",
                output_path=request.output_path,
                returncode=None,
            ) from exc
        if result.returncode != 0:
            raise VideoEncodingError.from_result(request, result)
