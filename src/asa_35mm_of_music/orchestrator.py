# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Output preparation and dependency-injected render orchestration."""

from __future__ import annotations

import json
import re
import tempfile
from dataclasses import replace
from pathlib import Path
from typing import Protocol

from asa_35mm_of_music.config import ApplicationSettings
from asa_35mm_of_music.config.geometry import GeometrySettings
from asa_35mm_of_music.encoding import EncodingRequest, mix_voiceover
from asa_35mm_of_music.models import (
    FrameState,
    HelixGeometry,
    OutputPaths,
    PhaseTimeline,
    RenderMode,
    RenderRequest,
)
from asa_35mm_of_music.phases import phase_titles_for_range
from asa_35mm_of_music.timeline import TimelineExportError

_FRAME_FILE_PATTERN = re.compile(r"frame_(?:\d{4}|[1-9]\d{4,})\.png\Z")
_TIMESTAMP_FORMAT = "%Y%m%d-%H%M%S"


class Clock(Protocol):
    """Provides wall-clock operations used during one execution."""

    def strftime(self, format_string: str) -> str:
        """Formats the current local time."""

    def time(self) -> float:
        """Returns the current time in fractional seconds."""


class OutputReporter(Protocol):
    """Reports compatibility output without coupling the package to ``print``."""

    def __call__(
        self,
        message: str,
        *,
        end: str = "\n",
        flush: bool = False,
    ) -> None:
        """Reports one message with console-compatible formatting controls."""


class GeometryBuilder(Protocol):
    """Builds immutable base geometry from typed settings."""

    def __call__(self, settings: GeometrySettings) -> HelixGeometry:
        """Builds the geometry used for all requested frames."""


class StateResolver(Protocol):
    """Resolves one global frame index into complete render state."""

    def resolve(self, frame_index: int, geometry: HelixGeometry) -> FrameState:
        """Resolves frame state."""


class FrameRenderService(Protocol):
    """Writes one fully resolved frame to a PNG path."""

    def render(
        self,
        frame_index: int,
        geometry: HelixGeometry,
        state: FrameState,
        output_path: Path,
    ) -> None:
        """Renders one frame."""


class AudioRenderService(Protocol):
    """Writes timeline audio to a WAV path."""

    def render(self, timeline: PhaseTimeline, output_path: Path) -> None:
        """Renders timeline audio."""


class VideoEncodeService(Protocol):
    """Encodes one explicit video request."""

    def encode(self, request: EncodingRequest) -> None:
        """Encodes the request."""


class AudioMixer(Protocol):
    """Mixes timeline-aligned narration over a music WAV."""

    def __call__(self, music_path: Path, narration_path: Path, output_path: Path) -> None:
        """Writes the mixed WAV to ``output_path``."""

        ...


class PathFactory(Protocol):
    """Creates execution paths and their required directories."""

    def create(self, request: RenderRequest) -> OutputPaths:
        """Creates paths for ``request``."""


class OutputPreparationError(OSError):
    """Reports a failed output-directory creation or frame cleanup."""

    def __init__(self, operation: str, path: Path) -> None:
        """Stores the failed operation and affected path."""

        self.operation = operation
        self.path = Path(path)
        super().__init__(f"Unable to {operation} {self.path}")


class RenderRangeError(ValueError):
    """Reports a frame request that cannot select timeline frames."""


class OutputPathFactory:
    """Creates exact mode-specific output paths at execution time."""

    def __init__(
        self,
        settings: ApplicationSettings,
        clock: Clock,
    ) -> None:
        """Stores output settings and the sole runtime timestamp source."""

        self._rendering = settings.rendering
        self._clock = clock

    def create(self, request: RenderRequest) -> OutputPaths:
        """Creates required directories and returns paths for one execution."""

        timestamp = self._clock.strftime(_TIMESTAMP_FORMAT)
        frames_dir = Path(self._rendering.output_dir)
        output_dir = Path(self._rendering.output_av_dir)
        self._create_directory(frames_dir)
        self._create_directory(output_dir)

        video_path = self._video_path(request, output_dir, timestamp)
        if request.mode is RenderMode.AUDIO_ONLY:
            audio_path = output_dir / f"cochlea_audio_{timestamp}.wav"
        else:
            audio_path = video_path.with_suffix(".wav")

        timeline_path = request.timeline_export_path
        if timeline_path is not None:
            self._create_directory(timeline_path.parent)

        return OutputPaths(
            frames_dir=frames_dir,
            audio_path=audio_path,
            video_path=video_path,
            timeline_path=timeline_path,
        )

    def _video_path(
        self,
        request: RenderRequest,
        output_dir: Path,
        timestamp: str,
    ) -> Path:
        prefix = self._rendering.video_name
        if request.mode is RenderMode.PHASE:
            prefix = f"{prefix}_{request.phase_group}"
        return output_dir / f"{prefix}_{timestamp}.mp4"

    @staticmethod
    def _create_directory(path: Path) -> None:
        try:
            path.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise OutputPreparationError("create output directory", path) from exc


class RenderOrchestrator:
    """Coordinates output, rendering, audio, and encoding collaborators."""

    def __init__(
        self,
        *,
        settings: ApplicationSettings,
        timeline: PhaseTimeline,
        path_factory: PathFactory,
        geometry_builder: GeometryBuilder,
        state_resolver: StateResolver,
        frame_renderer: FrameRenderService,
        audio_renderer: AudioRenderService,
        video_encoder: VideoEncodeService,
        clock: Clock,
        reporter: OutputReporter,
        audio_mixer: AudioMixer = mix_voiceover,
    ) -> None:
        """Stores every dependency required by the execution workflow."""

        self._settings = settings
        self._timeline = timeline
        self._path_factory = path_factory
        self._geometry_builder = geometry_builder
        self._state_resolver = state_resolver
        self._frame_renderer = frame_renderer
        self._audio_renderer = audio_renderer
        self._video_encoder = video_encoder
        self._clock = clock
        self._report = reporter
        self._audio_mixer = audio_mixer

    def execute(self, request: RenderRequest) -> OutputPaths:
        """Executes one validated render request and returns its output paths."""

        paths = self._path_factory.create(request)
        if request.mode is RenderMode.TIMELINE_EXPORT:
            self._export_timeline(paths)
            return paths
        if request.mode is RenderMode.AUDIO_ONLY:
            self._report(f"Audio-only mode  ->  {paths.audio_path}")
            self._audio_renderer.render(self._timeline, paths.audio_path)
            self._report("Done.")
            return paths

        start_frame, end_frame = self._resolve_frame_range(request)
        render_start = self._resolve_render_start(request, start_frame, end_frame)
        self._prepare_frames(request, paths.frames_dir, start_frame, end_frame)
        geometry = self._geometry_builder(self._settings.geometry)
        self._render_frames(
            request,
            paths,
            start_frame,
            render_start,
            end_frame,
            geometry,
        )
        self._render_audio_when_required(request, paths)
        self._encode(request, paths, start_frame, end_frame)
        return paths

    def _export_timeline(self, paths: OutputPaths) -> None:
        timeline_path = paths.timeline_path
        assert timeline_path is not None
        try:
            timeline_path.write_text(
                json.dumps(self._timeline.to_legacy_dict(), indent=2),
                encoding="utf-8",
            )
        except OSError as exc:
            raise TimelineExportError(
                f"Unable to export phase timeline to {timeline_path}"
            ) from exc
        self._report(f"Phase timeline exported  ->  {timeline_path.resolve()}")

    def _resolve_frame_range(self, request: RenderRequest) -> tuple[int, int]:
        if request.mode is RenderMode.FULL:
            start_frame, requested_end = 0, self._timeline.total_frames - 1
        elif request.mode is RenderMode.RANGE:
            assert request.frame_range is not None
            start_frame, requested_end = request.frame_range
        else:
            assert request.mode is RenderMode.PHASE
            assert request.phase_group is not None
            try:
                start_frame, requested_end = self._timeline.phase_groups[request.phase_group]
            except KeyError as exc:
                raise RenderRangeError(f"unknown phase group '{request.phase_group}'") from exc

        if start_frame >= self._timeline.total_frames:
            raise RenderRangeError(
                f"start frame {start_frame} is outside timeline "
                f"0..{self._timeline.total_frames - 1}"
            )
        end_frame = min(requested_end, self._timeline.total_frames - 1)
        if end_frame < start_frame:
            raise RenderRangeError(f"end frame {requested_end} does not select any timeline frames")
        return start_frame, end_frame

    @staticmethod
    def _resolve_render_start(
        request: RenderRequest,
        start_frame: int,
        end_frame: int,
    ) -> int:
        render_start = max(start_frame, request.resume_from_frame or start_frame)
        if (
            request.mode is RenderMode.RANGE
            and request.include_audio
            and render_start > start_frame
        ):
            raise RenderRangeError(
                "audio-enabled frame ranges cannot resume after "
                f"the selected start frame {start_frame}"
            )
        if request.mode is RenderMode.FULL and render_start > end_frame:
            raise RenderRangeError(
                f"resume frame {request.resume_from_frame} is outside selected range "
                f"{start_frame}..{end_frame}"
            )
        return render_start

    def _prepare_frames(
        self,
        request: RenderRequest,
        frames_dir: Path,
        start_frame: int,
        end_frame: int,
    ) -> None:
        if request.mode is RenderMode.FULL and (request.resume_from_frame or 0) > 0:
            try:
                existing_count = sum(
                    1 for path in frames_dir.iterdir() if _FRAME_FILE_PATTERN.fullmatch(path.name)
                )
            except OSError as exc:
                raise OutputPreparationError("inspect frame directory", frames_dir) from exc
            self._report(
                f"  Resuming from frame {request.resume_from_frame}  "
                f"({existing_count} frames already on disk)"
            )
            return

        if request.mode in {RenderMode.RANGE, RenderMode.PHASE}:
            for frame_index in range(start_frame, end_frame + 1):
                self._remove_frame(frames_dir / f"frame_{frame_index:04d}.png")
            selected_count = end_frame - start_frame + 1
            if request.mode is RenderMode.PHASE:
                self._report(
                    f"  Phase group '{request.phase_group}': frames "
                    f"{start_frame} - {end_frame}  ({selected_count} frames, with audio)"
                )
            else:
                audio_label = "with audio" if self._requires_audio(request) else "no audio"
                self._report(
                    f"  Frame range: {start_frame} - {end_frame}  "
                    f"({selected_count} frames, {audio_label})"
                )
            return

        try:
            old_frames = sorted(
                path for path in frames_dir.iterdir() if _FRAME_FILE_PATTERN.fullmatch(path.name)
            )
        except OSError as exc:
            raise OutputPreparationError("inspect frame directory", frames_dir) from exc
        for path in old_frames:
            self._remove_frame(path)
        if old_frames:
            self._report(f"  Cleared {len(old_frames)} old frame(s) from {frames_dir}")

    @staticmethod
    def _remove_frame(path: Path) -> None:
        try:
            path.unlink(missing_ok=True)
        except OSError as exc:
            raise OutputPreparationError("remove frame", path) from exc

    def _render_frames(
        self,
        request: RenderRequest,
        paths: OutputPaths,
        start_frame: int,
        render_start: int,
        end_frame: int,
        geometry: HelixGeometry,
    ) -> None:
        render_total = end_frame - start_frame + 1
        self._report(f"\nRendering {render_total} frame(s)  ->  {paths.frames_dir.resolve()}\n")
        self._report_phase_boundaries()
        rendering = self._settings.rendering
        self._report(
            f"\n  {rendering.figsize[0]}x{rendering.figsize[1]} in  @  "
            f"{rendering.dpi} dpi  ({rendering.fps} fps)\n"
        )
        started_at = self._clock.time()
        phase_titles = self._visible_phase_titles(request, start_frame, end_frame)

        for frame_index in range(render_start, end_frame + 1):
            state = self._resolve_frame_state(frame_index, geometry, phase_titles)
            self._frame_renderer.render(
                frame_index,
                state.geometry,
                state,
                paths.frames_dir / f"frame_{frame_index:04d}.png",
            )
            self._report_progress(
                frame_index,
                start_frame,
                render_total,
                started_at,
            )

        total_seconds = self._clock.time() - started_at
        self._report(
            f"\n\n  Done!  {render_total} frames in {total_seconds:.1f}s  "
            f"({total_seconds / render_total:.2f}s/frame)"
        )
        self._report(f"\n  Frames saved to:  {paths.frames_dir.resolve()}")

    def _visible_phase_titles(
        self, request: RenderRequest, start_frame: int, end_frame: int
    ) -> frozenset[str] | None:
        if request.all_phase_titles or request.mode is RenderMode.FULL:
            return None
        return phase_titles_for_range(self._timeline.phases, start_frame, end_frame)

    def _resolve_frame_state(
        self, frame_index: int, geometry: HelixGeometry, phase_titles: frozenset[str] | None
    ) -> FrameState:
        state = self._state_resolver.resolve(frame_index, geometry)
        if phase_titles is not None and state.phase_trail:
            return replace(state, visible_phase_titles=phase_titles)
        return state

    def _report_progress(
        self,
        frame_index: int,
        start_frame: int,
        render_total: int,
        started_at: float,
    ) -> None:
        elapsed = self._clock.time() - started_at
        completed = frame_index - start_frame + 1
        actual_fps = completed / elapsed if elapsed > 0 else 0.0
        eta = (render_total - completed) / actual_fps if actual_fps > 0 else 0.0
        filled = int(42 * completed / render_total)
        bar = "#" * filled + "." * (42 - filled)
        self._report(
            f"\r  [{bar}]  {completed / render_total * 100:5.1f}%"
            f"  {completed}/{render_total}"
            f"  eta {eta:4.0f}s",
            end="",
            flush=True,
        )

    def _report_phase_boundaries(self) -> None:
        phases = {phase.name: phase for phase in self._timeline.phases}
        required_names = {"1a", "1b", "1c", "1d", "2", "3", "4", "5", "6", "7a", "8"}
        if not required_names.issubset(phases):
            return

        self._report(f"  Phase 1a title         frames  0 - {phases['1a'].end_frame:>3}")
        self._report(
            f"  Phase 1b helix+jiggle  frames {phases['1b'].start_frame:>3} - "
            f"{phases['1b'].end_frame:>3}"
        )
        self._report(
            f"  Phase 1c trail text    frames {phases['1c'].start_frame:>3} - "
            f"{phases['1c'].end_frame:>3}"
        )
        self._report(
            f"  Phase 1d dots+legend   frames {phases['1d'].start_frame:>3} - "
            f"{phases['1d'].end_frame:>3}"
        )
        self._report(
            f"  Phase 2  cam top→side  frames {phases['2'].start_frame:>3} - "
            f"{phases['2'].end_frame:>3}"
        )
        self._report(
            f"  Phase 3  unroll+cam    frames {phases['3'].start_frame:>3} - "
            f"{phases['3'].end_frame:>3}"
        )
        self._report(
            f"  Phase 4  line hold     frames {phases['4'].start_frame:>3} - "
            f"{phases['4'].end_frame:>3}"
        )
        anatomy_pause = phases.get("4p")
        if anatomy_pause is not None and anatomy_pause.frame_count > 0:
            self._report(
                f"  Phase 4+ anatomy pause frames {anatomy_pause.start_frame:>3} - "
                f"{anatomy_pause.end_frame:>3}  "
                f"({self._settings.phases.phase_anatomy_pause_seconds:.1f}s)"
            )
        self._report(
            f"  Phase 5  hair cells    frames {phases['5'].start_frame:>3} - "
            f"{phases['5'].end_frame:>3}"
        )
        self._report(
            f"  Phase 6  micro-moves   frames {phases['6'].start_frame:>3} - "
            f"{phases['6'].end_frame:>3}"
        )
        self._report(
            f"  Phase 7a Freq Tuning   frames {phases['7a'].start_frame:>3} - "
            f"{phases['7a'].end_frame:>3}  (intro piano notes)"
        )
        dpoae = phases.get("7b")
        if dpoae is not None and dpoae.frame_count > 0:
            self._report(
                f"  Phase 7b DPOAE         frames {dpoae.start_frame:>3} - "
                f"{dpoae.end_frame:>3}  (DPOAE)"
            )
        self._report(
            f"  Phase 8  Let's Dance!  frames {phases['8'].start_frame:>3} - "
            f"{phases['8'].end_frame:>3}  ({self._settings.melody.title} + outro)"
        )
        credits = phases.get("9")
        if credits is not None and credits.frame_count > 0:
            paragraph_count = self._count_paragraphs(self._settings.credits.text)
            self._report(
                f"  Phase 9  Credits       frames {credits.start_frame:>3} - "
                f"{credits.end_frame:>3}  ({paragraph_count} paragraphs)"
            )
        outro = phases.get("10")
        if outro is not None and outro.frame_count > 0:
            self._report(
                f"  Phase 10 Outro/Recoil  frames {outro.start_frame:>3} - "
                f"{outro.end_frame:>3}  ({outro.frame_count} frames)"
            )

    @staticmethod
    def _count_paragraphs(text: str) -> int:
        paragraph_count = 0
        in_paragraph = False
        for line in text.splitlines():
            if line.strip():
                if not in_paragraph:
                    paragraph_count += 1
                in_paragraph = True
            else:
                in_paragraph = False
        return paragraph_count

    def _render_audio_when_required(
        self,
        request: RenderRequest,
        paths: OutputPaths,
    ) -> None:
        if not self._requires_audio(request):
            return
        self._report(f"\n  Synthesising audio  ->  {paths.audio_path.name} ...")
        self._audio_renderer.render(self._timeline, paths.audio_path)

    @staticmethod
    def _requires_audio(request: RenderRequest) -> bool:
        """Returns whether this request requires canonical audio synthesis and muxing."""

        return request.mode in {RenderMode.FULL, RenderMode.PHASE} or (
            request.mode is RenderMode.RANGE and request.include_audio
        )

    def _encode(
        self,
        request: RenderRequest,
        paths: OutputPaths,
        start_frame: int,
        end_frame: int,
    ) -> None:
        render_total = end_frame - start_frame + 1
        is_bounded = request.mode in {RenderMode.RANGE, RenderMode.PHASE}
        silent_path = paths.video_path.with_stem(paths.video_path.stem + "_silent")
        self._report(f"\n  Encoding silent video  ->  {silent_path} ...")
        self._video_encoder.encode(
            EncodingRequest(
                fps=self._settings.rendering.fps,
                frame_pattern=paths.frames_dir / "frame_%04d.png",
                output_path=silent_path,
                start_number=start_frame if is_bounded else 0,
                frame_count=render_total if is_bounded else None,
            )
        )
        silent_size_mb = silent_path.stat().st_size / 1024 / 1024
        self._report(f"  Silent video ready:  {silent_path.resolve()}  ({silent_size_mb:.2f} MB)\n")

        if not self._requires_audio(request):
            return
        self._report(f"  Encoding with audio  ->  {paths.video_path} ...")
        with tempfile.TemporaryDirectory(dir=paths.video_path.parent) as directory:
            self._video_encoder.encode(
                EncodingRequest(
                    fps=self._settings.rendering.fps,
                    frame_pattern=silent_path,
                    output_path=paths.video_path,
                    start_number=start_frame if is_bounded else 0,
                    frame_count=render_total if is_bounded else None,
                    audio_path=self.soundtrack_path(request, paths, Path(directory)),
                    audio_offset_seconds=(
                        start_frame / self._settings.rendering.fps if is_bounded else 0.0
                    ),
                )
            )
        video_size_mb = paths.video_path.stat().st_size / 1024 / 1024
        self._report(f"  Video ready:  {paths.video_path.resolve()}  ({video_size_mb:.2f} MB)\n")

    def soundtrack_path(self, request: RenderRequest, paths: OutputPaths, work_dir: Path) -> Path:
        """Returns the audio to mux, mixing narration into ``work_dir`` when requested."""

        if request.narration_path is None:
            return paths.audio_path
        mixed_path = work_dir / f"{paths.audio_path.stem}_with_voiceover.wav"
        self._report(f"  Mixing voiceover  <-  {request.narration_path}")
        self._audio_mixer(paths.audio_path, request.narration_path, mixed_path)
        return mixed_path


__all__ = [
    "Clock",
    "OutputPathFactory",
    "OutputPreparationError",
    "OutputReporter",
    "RenderOrchestrator",
    "RenderRangeError",
]
