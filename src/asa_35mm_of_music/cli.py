# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Command-line parsing and process-level execution for the renderer."""

from __future__ import annotations

import argparse
import copy
import sys
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from types import ModuleType
from typing import cast

from asa_35mm_of_music.audio import AudioBackendUnavailable, AudioSynthesisError
from asa_35mm_of_music.config import ApplicationSettings, ConfigurationError, SettingsLoader
from asa_35mm_of_music.encoding import VideoEncodingError
from asa_35mm_of_music.models import RenderMode, RenderRequest
from asa_35mm_of_music.orchestrator import (
    OutputPreparationError,
    RenderOrchestrator,
    RenderRangeError,
)
from asa_35mm_of_music.reporting import (
    configure_compatibility_logging,
    get_compatibility_logger,
    report,
)
from asa_35mm_of_music.timeline import (
    TimelineConstructionError,
    TimelineExportError,
)
from asa_35mm_of_music.visuals import FrameRenderingError

# Written by voiceover/generate_voiceover.py with dialogue_voiceover_config.py; its
# section pauses align the narration to the animation timeline starting at 0:00.
DEFAULT_NARRATION_PATH = Path("voiceover/output/voiceover_dialogue/full_narration_dialogue.mp3")

_PHASE_CHOICES = [
    "anatomy",
    "physiology",
    "function",
    "tuning",
    "dpoae",
    "dance",
    "credits",
    "outro",
]
_DOMAIN_ERRORS = (
    AudioBackendUnavailable,
    AudioSynthesisError,
    ConfigurationError,
    FrameRenderingError,
    OutputPreparationError,
    RenderRangeError,
    TimelineConstructionError,
    TimelineExportError,
    VideoEncodingError,
    ValueError,
)


def _report(message: str, *, end: str = "\n", flush: bool = False) -> None:
    """Reports one successful compatibility message through logging."""

    report(message, end=end, flush=flush)


def _selected_melody(argv: Sequence[str]) -> str | None:
    """Returns the explicitly supplied legacy melody token, if complete."""

    for index, argument in enumerate(argv):
        if argument == "--melody" and index + 1 < len(argv):
            return argv[index + 1]
        if argument.startswith("--melody="):
            return argument.partition("=")[2]
    return None


def _selected_melody_file(argv: Sequence[str]) -> str | None:
    """Returns the explicitly supplied ``--melody-file`` path, if complete."""

    for index, argument in enumerate(argv):
        if argument == "--melody-file" and index + 1 < len(argv):
            return argv[index + 1]
        if argument.startswith("--melody-file="):
            return argument.partition("=")[2]
    return None


def prepare_legacy_config(
    argv: Sequence[str],
    *,
    source: ModuleType | None = None,
) -> ModuleType:
    """Applies only CLI values required before loading compatibility settings.

    Args:
        argv: Command-line arguments excluding the executable name.
        source: Optional mutable compatibility module, primarily for isolation tests.

    Returns:
        The prepared compatibility configuration module.
    """

    if source is None:
        import utils.poc_helix_unfolding_cfg as legacy_source

        prepared_source = cast(ModuleType, legacy_source)
    else:
        prepared_source = source

    if "--audio-only" in argv:
        prepared_source.__dict__["QUICK_DEMO"] = False

    melody_file = _selected_melody_file(argv)
    melody_name = _selected_melody(argv)
    if melody_file is not None:
        from asa_35mm_of_music import _config_compatibility as compat
        from asa_35mm_of_music.midi_melody import MidiMelodyError

        try:
            melody_name = compat.register_midi_melody(melody_file)
        except MidiMelodyError as exc:
            raise SystemExit(f"error: --melody-file: {exc}") from exc
        prepared_source.__dict__["AVAILABLE_MELODIES"] = list(compat.AVAILABLE_MELODIES)
        prepared_source.__dict__["MELODY_REGISTRY"] = copy.deepcopy(compat.MELODY_REGISTRY)
    if melody_name in getattr(prepared_source, "AVAILABLE_MELODIES", ()):
        from asa_35mm_of_music._config_compatibility import (
            melody_compatibility_values,
        )

        values = melody_compatibility_values(melody_name)
        prepared_source.__dict__["MELODY_NAME"] = values["MELODY_NAME"]
        prepared_source.__dict__["_active_melody"] = copy.deepcopy(values["_active_melody"])
        prepared_source.__dict__["_SECTIONS"] = copy.deepcopy(values["_SECTIONS"])
        prepared_source.__dict__["N_INTRO_NOTES"] = values["N_INTRO_NOTES"]
        prepared_source.__dict__["EXCITATION_FREQS"] = copy.deepcopy(values["EXCITATION_FREQS"])
        prepared_source.__dict__["EXCITATION_NAMES"] = copy.deepcopy(values["EXCITATION_NAMES"])
        prepared_source.__dict__["PIANO_NOTE_PLAY_S"] = copy.deepcopy(values["PIANO_NOTE_PLAY_S"])
    return prepared_source


def build_parser(settings: ApplicationSettings) -> argparse.ArgumentParser:
    """Builds the compatibility argument parser from current settings.

    Args:
        settings: Current immutable application settings.

    Returns:
        Parser preserving the legacy options, defaults, choices, and help text.
    """

    parser = argparse.ArgumentParser(description="Cochlea helix unfolding animation")
    parser.add_argument(
        "--quality",
        choices=["standard", "high"],
        default="standard",
        help="standard (default): fast hardware/CPU H.264 encode. high: slower CPU "
        "libx264 encode (preset slow, CRF 14) for archival/projection masters. Both "
        "use identical rendered pixels at the configured resolution and frame rate.",
    )
    parser.add_argument(
        "--png-frames",
        action="store_true",
        help="Use the original, much slower PNG-per-frame pipeline (keeps frames on "
        "disk). Implied by --resume.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=0,
        metavar="N",
        help="CPU render workers (0 = automatic: half the logical CPUs, 1-4). "
        "Use 1 on small machines.",
    )
    parser.add_argument(
        "--encoder",
        choices=["auto", "cpu", "nvenc", "qsv", "amf", "videotoolbox"],
        default="auto",
        help="Video encoder; auto test-encodes available GPUs, then falls back to CPU.",
    )
    voiceover = parser.add_mutually_exclusive_group()
    voiceover.add_argument(
        "--voiceover",
        type=Path,
        default=None,
        metavar="PATH",
        help="Timeline-aligned narration (starting at 0:00) to mix into the soundtrack. "
        f"Defaults to {DEFAULT_NARRATION_PATH.as_posix()} when that file exists.",
    )
    voiceover.add_argument(
        "--no-voiceover",
        action="store_true",
        help="Render music only, even if a narration file is available.",
    )
    parser.add_argument(
        "--resume",
        type=int,
        default=None,
        metavar="FRAME",
        help="Skip re-rendering frames 0..FRAME-1 (they must already exist on disk). "
        "Audio and video encoding run unconditionally after frames are done. "
        "Defaults to cfg.RESUME_FROM_FRAME if not supplied.",
    )
    parser.add_argument(
        "--audio-only",
        action="store_true",
        help="Synthesise the audio WAV file and exit — no frames are rendered.",
    )
    parser.add_argument(
        "--export-timeline",
        nargs="?",
        const="output/phase_timeline.json",
        default=None,
        metavar="PATH",
        help="Write the narrative phase boundaries (frames + seconds) as JSON and exit — "
        "no frames rendered, no audio synthesised. Defaults to output/phase_timeline.json. "
        "Intended for other tools (e.g. voiceover scripts) to read instead of "
        "hand-transcribing timestamps from the console output.",
    )
    parser.add_argument(
        "--frames",
        type=int,
        nargs=2,
        metavar=("START", "END"),
        help="Render only frames START..END (inclusive) and encode a preview clip "
        "without audio.  Useful for checking a specific phase quickly.  "
        "Phase boundaries are printed at the start of a normal render.",
    )
    parser.add_argument(
        "--with-audio",
        action="store_true",
        help="Include synchronized audio with a --frames preview. This synthesizes "
        "and retains the complete timeline WAV, so it can take substantially longer "
        "than a silent frame-range preview.",
    )
    parser.add_argument(
        "--all-phase-titles",
        action="store_true",
        help="Keep the full film's cumulative phase titles in partial renders.",
    )
    parser.add_argument(
        "--phase",
        type=str,
        default=None,
        choices=_PHASE_CHOICES,
        help="Render only the named narrative group at FULL QUALITY with audio. "
        "anatomy = phases 1-4, physiology = phases 5-6, "
        "tuning = phase 7a (Frequency Tuning), dpoae = phase 7b (DPOAE), "
        "function = tuning + dpoae combined, "
        "dance = phase 8 (Let's Dance!), credits = phase 9.",
    )
    parser.add_argument(
        "--melody",
        type=str,
        default=settings.melody.name,
        choices=list(settings.melody.available_melodies),
        help="Select which registered melody (see MELODY_REGISTRY in "
        "utils/poc_helix_unfolding_cfg.py) supplies the Phase 7a/8 notes. "
        "This flag is resolved by cfg at import time (before argparse runs) "
        "because the note arrays are built at cfg import time; it is repeated "
        "here for --help visibility and to reject unknown names cleanly.",
    )
    parser.add_argument(
        "--melody-file",
        type=str,
        default=None,
        metavar="PATH",
        help="Use a monophonic MIDI (.mid/.midi) or CSV notes (.notes) file as the main melody. "
        "Selects it in place of --melody; video length follows the melody length.",
    )
    return parser


def parse_request(
    argv: Sequence[str],
    settings: ApplicationSettings,
) -> RenderRequest:
    """Parses and validates one CLI request without performing I/O.

    Args:
        argv: Command-line arguments excluding the executable name.
        settings: Current immutable application settings.

    Returns:
        Validated domain request with legacy mode precedence applied.

    Raises:
        SystemExit: If argparse rejects syntax, choices, or an option combination.
        ValueError: If parsed frame values violate the domain model.
    """

    parser = build_parser(settings)
    arguments = parser.parse_args(list(argv))
    if arguments.png_frames and (
        arguments.workers != 0 or arguments.encoder != "auto" or arguments.quality != "standard"
    ):
        parser.error("--workers, --encoder and --quality apply only without --png-frames")
    if arguments.quality == "high" and arguments.encoder not in {"auto", "cpu"}:
        parser.error("--quality high always uses the CPU libx264 encoder")
    if arguments.workers < 0:
        parser.error("--workers must be 0 (automatic) or a positive integer")
    if arguments.frames is not None and arguments.phase is not None:
        parser.error("--frames and --phase are mutually exclusive")
    if arguments.with_audio and (
        arguments.frames is None
        or arguments.audio_only
        or arguments.export_timeline is not None
        or arguments.phase is not None
    ):
        parser.error("--with-audio requires --frames START END")

    if arguments.export_timeline is not None:
        request = RenderRequest(
            mode=RenderMode.TIMELINE_EXPORT,
            melody_name=arguments.melody,
            timeline_export_path=Path(arguments.export_timeline),
        )
    elif arguments.audio_only:
        request = RenderRequest(
            mode=RenderMode.AUDIO_ONLY,
            melody_name=arguments.melody,
        )

    else:
        return _parse_video_request(arguments, settings)
    return request


def _parse_video_request(
    arguments: argparse.Namespace, settings: ApplicationSettings
) -> RenderRequest:
    resume_from_frame = (
        arguments.resume if arguments.resume is not None else settings.rendering.resume_from_frame
    )
    if arguments.phase is not None:
        request = RenderRequest(
            mode=RenderMode.PHASE,
            phase_group=arguments.phase,
            resume_from_frame=resume_from_frame,
            melody_name=arguments.melody,
        )
    elif arguments.frames is not None:
        request = RenderRequest(
            mode=RenderMode.RANGE,
            frame_range=(arguments.frames[0], arguments.frames[1]),
            include_audio=arguments.with_audio,
            resume_from_frame=resume_from_frame,
            melody_name=arguments.melody,
        )
    else:
        request = RenderRequest(
            mode=RenderMode.FULL,
            resume_from_frame=resume_from_frame,
            melody_name=arguments.melody,
        )
    return replace(
        request,
        png_frames=arguments.png_frames,
        quality=arguments.quality,
        workers=arguments.workers,
        encoder=arguments.encoder,
        voiceover=not arguments.no_voiceover,
        all_phase_titles=arguments.all_phase_titles,
        narration_path=arguments.voiceover,
    )


def resolve_voiceover(request: RenderRequest) -> RenderRequest:
    """Resolves the narration file to mix, reporting when the default is unavailable.

    Raises:
        ValueError: If an explicitly requested narration file does not exist.
    """

    if not request.voiceover or not RenderOrchestrator._requires_audio(request):
        return replace(request, narration_path=None)
    if request.narration_path is not None:
        if not request.narration_path.is_file():
            raise ValueError(f"voiceover file not found: {request.narration_path}")
        return request
    if DEFAULT_NARRATION_PATH.is_file():
        return replace(request, narration_path=DEFAULT_NARRATION_PATH)
    _report(
        f"  No voiceover found at {DEFAULT_NARRATION_PATH.as_posix()}; rendering music only. "
        "Generate it with: python voiceover/generate_voiceover.py "
        "--config voiceover/dialogue_voiceover_config.py (or pass --voiceover PATH)."
    )
    return request


def create_orchestrator(settings: ApplicationSettings) -> RenderOrchestrator:
    """Creates the compatibility render orchestrator for one process run.

    Args:
        settings: Prepared settings, including mutable facade overrides.

    Returns:
        Fully composed render orchestrator.
    """

    from asa_35mm_of_music import _legacy_compatibility

    return _legacy_compatibility.create_orchestrator(settings, reporter=_report)


def run(argv: Sequence[str] | None = None) -> int:
    """Executes a CLI operation and translates domain failures to an exit code.

    Args:
        argv: Optional arguments excluding the executable name. Uses ``sys.argv``
            when omitted.

    Returns:
        Zero on success or one when a domain operation fails.

    Raises:
        SystemExit: If argparse rejects command-line usage.
    """

    arguments = list(sys.argv[1:] if argv is None else argv)
    logger = configure_compatibility_logging()
    try:
        source = prepare_legacy_config(arguments)
        settings = SettingsLoader.load(source)
        request = resolve_voiceover(parse_request(arguments, settings))
        orchestrator = create_orchestrator(settings)
        is_video = request.mode not in {RenderMode.AUDIO_ONLY, RenderMode.TIMELINE_EXPORT}
        resuming = (request.resume_from_frame or 0) > 0
        if is_video and not request.png_frames and not resuming:
            from asa_35mm_of_music.acceleration import execute_fast

            execute_fast(orchestrator, request, tuple(arguments))
        else:
            if is_video and resuming and not request.png_frames:
                _report("  --resume requires saved PNG frames; using the PNG pipeline.")
            orchestrator.execute(request)
    except _DOMAIN_ERRORS as exc:
        logger.error(str(exc))
        return 1
    return 0


__all__ = [
    "build_parser",
    "configure_compatibility_logging",
    "create_orchestrator",
    "get_compatibility_logger",
    "parse_request",
    "prepare_legacy_config",
    "resolve_voiceover",
    "run",
]
