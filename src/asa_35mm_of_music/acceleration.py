# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Bounded CPU workers streaming full-quality frames to a tested FFmpeg encoder."""

from __future__ import annotations

import json
import multiprocessing
import os
import subprocess
import tempfile
import time
from collections import deque
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from multiprocessing.shared_memory import SharedMemory
from pathlib import Path

from asa_35mm_of_music.encoding import EncodingRequest, VideoEncoder, VideoEncodingError
from asa_35mm_of_music.models import HelixGeometry, OutputPaths, RenderRequest
from asa_35mm_of_music.orchestrator import OutputReporter, RenderOrchestrator
from asa_35mm_of_music.visuals import FrameRenderer

ENCODERS = {
    "cpu": ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18"],
    # --quality high: slower software encode with more bits for the same pixels.
    "cpu-high": ["-c:v", "libx264", "-preset", "slow", "-crf", "14"],
    "nvenc": ["-c:v", "h264_nvenc", "-preset", "p1", "-rc", "vbr", "-cq", "18", "-b:v", "0"],
    "qsv": ["-c:v", "h264_qsv", "-preset", "veryfast", "-global_quality", "18"],
    "amf": ["-c:v", "h264_amf", "-quality", "speed", "-rc", "cqp", "-qp_i", "18", "-qp_p", "18"],
    "videotoolbox": ["-c:v", "h264_videotoolbox", "-allow_sw", "0", "-b:v", "20M"],
}

_worker: RenderOrchestrator | None = None
_geometry: HelixGeometry | None = None
_phase_titles: frozenset[str] | None = None


def worker_count(requested: int, frame_count: int) -> int:
    """Bounds automatic concurrency without assuming a GPU or many CPU cores."""

    available = getattr(os, "process_cpu_count", os.cpu_count)() or 1
    automatic = min(4, max(1, available // 2))
    return min(requested or automatic, frame_count)


def raw_command(encoder: str, fps: int, width: int, height: int, output: Path) -> list[str]:
    """Builds a pipe-input encode; software encoders choose their own thread count."""

    return [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-filter_threads",
        "1",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgba",
        "-video_size",
        f"{width}x{height}",
        "-framerate",
        str(fps),
        "-i",
        "pipe:0",
        "-an",
        "-vf",
        "pad=ceil(iw/2)*2:ceil(ih/2)*2",
        *ENCODERS[encoder],
        "-pix_fmt",
        "yuv420p",
        str(output),
    ]


def select_encoder(
    requested: str, width: int, height: int, fps: int, report: OutputReporter
) -> str:
    """Tests hardware at the actual resolution; auto failures are reported."""

    candidates = (
        ["nvenc", "qsv", "amf", "videotoolbox", "cpu"] if requested == "auto" else [requested]
    )
    for candidate in candidates:
        command = [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-filter_threads",
            "1",
            "-f",
            "lavfi",
            "-i",
            f"color=c=black:s={width + width % 2}x{height + height % 2}:r={fps}",
            "-frames:v",
            "1",
            *ENCODERS[candidate],
            "-threads",
            "1",
            "-pix_fmt",
            "yuv420p",
            "-f",
            "null",
            "-",
        ]
        try:
            result = subprocess.run(
                command, capture_output=True, text=True, check=False, timeout=30
            )
        except OSError as exc:
            raise VideoEncodingError(
                f"Unable to launch FFmpeg encoder probe: {exc}",
                output_path=Path("<encoder-probe>"),
                returncode=None,
            ) from exc
        except subprocess.TimeoutExpired as exc:
            if requested != "auto":
                raise VideoEncodingError(
                    f"Encoder {candidate} probe timed out",
                    output_path=Path("<encoder-probe>"),
                    returncode=None,
                ) from exc
            report(f"  Encoder {candidate} probe timed out; trying next backend.")
            continue
        if result.returncode == 0:
            report(f"  Encoder: {candidate} (test encode passed)")
            return candidate
        detail = result.stderr.strip()[-800:]
        if requested != "auto" or candidate == "cpu":
            raise VideoEncodingError(
                f"Encoder {candidate} unavailable: {detail}",
                output_path=Path("<encoder-probe>"),
                returncode=result.returncode,
                stderr_tail=detail,
            )
        report(f"  Encoder {candidate} unavailable; trying next backend: {detail}")
    raise VideoEncodingError(
        "No usable FFmpeg encoder", output_path=Path("<encoder-probe>"), returncode=None
    )


def _initialize_worker(argv: tuple[str, ...], phase_titles: frozenset[str] | None) -> None:
    global _worker, _geometry, _phase_titles
    import matplotlib

    matplotlib.use("Agg")
    from asa_35mm_of_music.cli import create_orchestrator, prepare_legacy_config
    from asa_35mm_of_music.config import SettingsLoader

    _worker = create_orchestrator(SettingsLoader.load(prepare_legacy_config(argv)))
    _phase_titles = phase_titles
    _geometry = _worker._geometry_builder(_worker._settings.geometry)


def _render_to_slot(index: int, slot_name: str, size: int) -> int:
    if _worker is None or _geometry is None:
        raise RuntimeError("render worker was not initialized")
    renderer = _worker._frame_renderer
    if not isinstance(renderer, FrameRenderer):
        raise TypeError("Accelerated rendering requires a raw-pixel FrameRenderer")
    state = _worker._resolve_frame_state(index, _geometry, _phase_titles)
    pixels = renderer.render_rgba(index, state.geometry, state)
    if len(pixels) != size:
        raise ValueError(f"Frame {index} has unexpected raw pixel dimensions")
    slot = SharedMemory(name=slot_name)
    try:
        buffer = slot.buf
        if buffer is None:
            raise RuntimeError("Shared-memory frame slot is closed")
        buffer[:size] = pixels
    finally:
        slot.close()
    return index


def verify_video(path: Path, count: int, width: int, height: int, fps: int) -> None:
    """Checks actual encoded packet count, dimensions and frame rate before publishing."""

    try:
        result = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-count_packets",
                "-show_entries",
                "stream=width,height,avg_frame_rate,nb_read_packets",
                "-of",
                "json",
                str(path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        raise VideoEncodingError(
            f"Unable to launch ffprobe for {path}", output_path=path, returncode=None
        ) from exc
    if result.returncode != 0:
        raise VideoEncodingError(
            f"Unable to verify {path}: {result.stderr[-800:]}",
            output_path=path,
            returncode=result.returncode,
        )
    streams = json.loads(result.stdout).get("streams", [])
    if len(streams) != 1:
        raise ValueError(f"Expected one video stream in {path}")
    stream = streams[0]
    numerator, denominator = map(int, stream["avg_frame_rate"].split("/"))
    if (
        int(stream["nb_read_packets"]) != count
        or stream["width"] != width + width % 2
        or stream["height"] != height + height % 2
        or numerator != fps * denominator
    ):
        raise ValueError(f"Encoded video does not match requested frames/size/fps: {stream}")


def _stream_frames(
    argv: tuple[str, ...],
    start: int,
    end: int,
    workers: int,
    command: list[str],
    size: int,
    output: Path,
    report: OutputReporter,
    phase_titles: frozenset[str] | None,
) -> None:
    slots: list[SharedMemory] = []
    started = time.perf_counter()
    with tempfile.TemporaryFile(mode="w+b") as errors:
        try:
            for _ in range(workers):
                slots.append(SharedMemory(create=True, size=size))
            with subprocess.Popen(
                command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=errors
            ) as process:
                assert process.stdin is not None
                try:
                    with ProcessPoolExecutor(
                        max_workers=workers,
                        mp_context=multiprocessing.get_context("spawn"),
                        initializer=_initialize_worker,
                        initargs=(argv, phase_titles),
                    ) as pool:
                        pending = deque(
                            (index, slot, pool.submit(_render_to_slot, index, slot.name, size))
                            for index, slot in zip(range(start, end + 1), slots)
                        )
                        next_index = start + len(pending)
                        try:
                            while pending:
                                index, slot, future = pending.popleft()
                                if future.result() != index:
                                    raise ValueError("Frame worker returned an out-of-order frame")
                                buffer = slot.buf
                                if buffer is None:
                                    raise RuntimeError("Shared-memory frame slot is closed")
                                frame = buffer[:size]
                                try:
                                    process.stdin.write(frame)
                                finally:
                                    frame.release()
                                if next_index <= end:
                                    pending.append(
                                        (
                                            next_index,
                                            slot,
                                            pool.submit(
                                                _render_to_slot, next_index, slot.name, size
                                            ),
                                        )
                                    )
                                    next_index += 1
                                completed = index - start + 1
                                if completed % 120 == 0 or index == end:
                                    elapsed = time.perf_counter() - started
                                    total = end - start + 1
                                    report(
                                        f"  {completed}/{total} frames; "
                                        f"{completed / elapsed:.1f} frames/s; "
                                        f"ETA {(total - completed) * elapsed / completed:.0f}s"
                                    )
                        finally:
                            for _, _, future in pending:
                                future.cancel()
                    process.stdin.close()
                    returncode = process.wait()
                    if returncode != 0:
                        errors.seek(0)
                        detail = errors.read().decode("utf-8", errors="replace")[-800:]
                        raise VideoEncodingError(
                            f"FFmpeg streaming encode failed: {detail}",
                            output_path=output,
                            returncode=returncode,
                            stderr_tail=detail,
                        )
                except OSError as exc:
                    if process.poll() is None:
                        process.terminate()
                    process.wait()
                    errors.seek(0)
                    detail = errors.read().decode("utf-8", errors="replace")[-800:]
                    raise VideoEncodingError(
                        f"Unable to stream frames to FFmpeg: {exc}; {detail}",
                        output_path=output,
                        returncode=process.returncode,
                        stderr_tail=detail,
                    ) from exc
                finally:
                    if process.poll() is None:
                        process.terminate()
                        process.wait()
                    if not process.stdin.closed:
                        process.stdin.close()
        finally:
            for slot in slots:
                slot.close()
                slot.unlink()


def execute_fast(
    orchestrator: RenderOrchestrator, request: RenderRequest, argv: tuple[str, ...]
) -> OutputPaths:
    """Streams ordered frames, muxes audio, then verifies and atomically publishes."""

    if request.resume_from_frame:
        raise ValueError("streamed renders do not keep PNG frames; --resume needs --png-frames")
    paths = orchestrator._path_factory.create(request)
    start, end = orchestrator._resolve_frame_range(request)
    count = end - start + 1
    rendering = orchestrator._settings.rendering
    width, height = (int(inches * rendering.dpi) for inches in rendering.figsize)
    report = orchestrator._report
    started = time.perf_counter()
    requested_encoder = "cpu-high" if request.quality == "high" else request.encoder
    encoder = select_encoder(requested_encoder, width, height, rendering.fps, report)
    workers = worker_count(request.workers, count)
    report(
        f"  Streaming {count} frames at {width}x{height}, {rendering.fps} fps "
        f"using {workers} CPU worker(s) and one encoder; no intermediate PNGs."
    )
    with (
        ThreadPoolExecutor(max_workers=1) as audio_pool,
        tempfile.TemporaryDirectory(prefix="render-", dir=paths.video_path.parent) as directory,
    ):
        temporary = Path(directory)
        silent = temporary / "silent.mp4"
        audio_future = (
            audio_pool.submit(orchestrator._render_audio_when_required, request, paths)
            if orchestrator._requires_audio(request)
            else None
        )
        _stream_frames(
            argv,
            start,
            end,
            workers,
            raw_command(encoder, rendering.fps, width, height, silent),
            width * height * 4,
            silent,
            report,
            orchestrator._visible_phase_titles(request, start, end),
        )
        if audio_future is not None:
            audio_future.result()
        if orchestrator._requires_audio(request):
            staged = temporary / "complete.mp4"
            VideoEncoder().encode(
                EncodingRequest(
                    fps=rendering.fps,
                    frame_pattern=silent,
                    output_path=staged,
                    audio_path=orchestrator.soundtrack_path(request, paths, temporary),
                    audio_offset_seconds=start / rendering.fps,
                )
            )
        else:
            staged = silent
        verify_video(staged, count, width, height, rendering.fps)
        staged.replace(paths.video_path)
    report(f"  Verified video: {paths.video_path.resolve()}")
    report(f"  Total render + audio + encode: {time.perf_counter() - started:.1f}s")
    return paths
