# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Builds every media file used by the offline demo booth in ``demo_booth/``.

The booth page plays pre-rendered videos. This script renders them with the regular
renderer, post-processes the "Let's Dance!" clips, and writes the small data files the
page reads (``manifest.js`` and ``captions.js``). Nothing it produces is committed:
``demo_booth/media/`` is ignored by git.

Steps:
    1. Generate the dialogue narration if it is missing (needs ``edge-tts`` + internet).
    2. Render the narrated film.
    3. Render the dance phase for each melody in ``demo_booth/booth.json``.
    4. Post-process each clip: hide the byline, add a stereo room
       reverb, optionally trim the generic finale, and loudness-match it to the film.
    5. Write thumbnails, ``captions.js`` / ``film.en.srt`` and ``manifest.js``. Cue times
       (first note, end of melody, ...) come from the renderer's own timeline, so they stay
       correct when melodies or timing change.

Usage (from the repository root)::

    python scripts/build_demo_booth.py
    python scripts/build_demo_booth.py --only clips
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

REPO = Path(__file__).resolve().parent.parent
BOOTH = REPO / "demo_booth"
MEDIA = BOOTH / "media"
NARRATION_CONFIG = REPO / "voiceover" / "dialogue_voiceover_config.py"
NARRATION_FILE = (
    REPO / "voiceover" / "output" / "voiceover_dialogue" / "full_narration_dialogue.mp3"
)
BACKGROUND = "0x09080F"
FILM_THUMB_TIME_S = 5.0
# Fraction of the frame around the coiled cochlea used for the film thumbnail: x, y, w, h.
FILM_THUMB_CROP = (0.170, 0.132, 0.734, 0.694)
CLIP_LEAD_IN_S = 1.0
TRIM_TAIL_S = 0.0
TRIM_FADE_S = 0.65
REVERB_WET_GAIN_DB = 30.0


class BuildError(RuntimeError):
    """Raised when a build step cannot complete."""


@dataclass(frozen=True)
class Cues:
    """Times (seconds from the start of a ``--phase dance`` clip) of musical events."""

    duration: float
    first_note: float
    final_note: float
    melody_end: float
    last_note_start: float
    chorus: float | None


def run(command: list[str], *, cwd: Path = REPO) -> str:
    """Runs a command, returning combined output or raising with its tail on failure."""

    result = subprocess.run(
        command,
        cwd=cwd,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    output = result.stdout + result.stderr
    if result.returncode != 0:
        tail = "\n".join(output.strip().splitlines()[-25:])
        raise BuildError(f"Command failed ({result.returncode}): {' '.join(command)}\n{tail}")
    return output


def media_duration(path: Path) -> float:
    """Returns a media file's duration in seconds using ffprobe."""

    output = run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]
    )
    return float(output.strip())


def integrated_lufs(path: Path, start: float, end: float) -> float:
    """Measures EBU R128 integrated loudness of ``path`` between two times."""

    output = run(
        ["ffmpeg", "-hide_banner", "-nostats", "-ss", f"{start:.3f}", "-to", f"{end:.3f}"]
        + ["-i", str(path), "-vn", "-af", "ebur128", "-f", "null", "-"]
    )
    values = re.findall(r"I:\s+(-?[\d.]+) LUFS", output)
    if not values:
        raise BuildError(f"Could not measure loudness of {path}")
    return float(values[-1])


def render(arguments: list[str]) -> Path:
    """Runs the renderer and returns the verified MP4 it reports."""

    output = run([sys.executable, "poc_helix_unfolding.py", *arguments])
    matches = re.findall(r"Verified video:\s*(.+\.mp4)", output)
    if not matches:
        raise BuildError("The renderer did not report a verified video.")
    return Path(matches[-1].strip())


def load_narration_config() -> Any:
    """Imports the dialogue voiceover configuration module."""

    spec = importlib.util.spec_from_file_location("dialogue_voiceover_config", NARRATION_CONFIG)
    if spec is None or spec.loader is None:
        raise BuildError(f"Cannot load {NARRATION_CONFIG}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ensure_narration() -> None:
    """Generates the dialogue narration MP3 when it is missing."""

    if NARRATION_FILE.is_file():
        return
    print("Narration missing; generating it with edge-tts (needs internet)...")
    run([sys.executable, "voiceover/generate_voiceover.py", "--config", str(NARRATION_CONFIG)])
    if not NARRATION_FILE.is_file():
        raise BuildError(f"Narration was not created at {NARRATION_FILE}")


def section_starts(config: Any, durations: dict[str, float]) -> dict[str, float]:
    """Returns where each narration section starts in the film, in seconds.

    The combined narration is ``pause, section, pause, section, ...`` starting at 0:00
    (see ``voiceover/generate_voiceover.py``), and the renderer mixes it in at 0:00.
    """

    starts: dict[str, float] = {}
    time = 0.0
    for section in config.SECTIONS:
        name = section["name"]
        time += float(config.SECTION_PAUSES_BEFORE.get(name, 0.0))
        starts[name] = time
        time += durations[name]
    return starts


def assemble_captions(
    relative: dict[str, list[list[Any]]], starts: dict[str, float]
) -> list[tuple[float, float, str]]:
    """Converts section-relative caption lines into absolute film times."""

    cues: list[tuple[float, float, str]] = []
    for name, lines in relative.items():
        if name not in starts:
            raise BuildError(f"Caption section '{name}' is not in the narration config")
        for start, end, text in lines:
            cues.append((round(starts[name] + start, 2), round(starts[name] + end, 2), text))
    return sorted(cues)


def srt_timestamp(seconds: float) -> str:
    """Formats seconds as an SRT timestamp (``HH:MM:SS,mmm``)."""

    milliseconds = round(seconds * 1000)
    hours, milliseconds = divmod(milliseconds, 3_600_000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    secs, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{milliseconds:03}"


def write_captions(cues: list[tuple[float, float, str]]) -> None:
    """Writes ``captions.js`` for the page and ``film.en.srt`` for other players."""

    data = [[start, end, text] for start, end, text in cues]
    (MEDIA / "captions.js").write_text(
        "// Generated by scripts/build_demo_booth.py; edit demo_booth/narration_captions.json.\n"
        f"window.BOOTH_CAPTIONS = {json.dumps({'film': data}, ensure_ascii=False, indent=1)};\n",
        encoding="utf-8",
    )
    blocks = [
        f"{index}\n{srt_timestamp(start)} --> {srt_timestamp(end)}\n{text}\n"
        for index, (start, end, text) in enumerate(cues, 1)
    ]
    (MEDIA / "film.en.srt").write_text("\n".join(blocks), encoding="utf-8")


def byline_box(width: int, height: int) -> tuple[int, int, int, int]:
    """Mask the byline only; --phase dance already omits earlier narrative rows."""

    sys.path.insert(0, str(REPO / "src"))
    from asa_35mm_of_music.config.visuals import LEGACY_CONSTANTS as visual

    byline = float(visual["TEXT_Y_TITLE"]) - float(visual["TEXT_ROW_STEP"])
    top = round((1 - byline - 0.027) * height)
    bottom = round((1 - byline + 0.011) * height)
    return round(0.224 * width), top, round(0.552 * width), bottom - top


def compute_cues(melody: Path, chorus_marker: str | None) -> Cues:
    """Computes a melody's dance-phase cues in a subprocess (config state is global)."""

    output = run(
        [sys.executable, __file__, "--_cues", str(melody), "--_marker", chorus_marker or ""]
    )
    return Cues(**json.loads(output.strip().splitlines()[-1]))


def _print_cues(melody: str, marker: str) -> None:
    """Prints cues as JSON for ``compute_cues`` (internal entry point)."""

    sys.path[:0] = [str(REPO / "src"), str(REPO)]
    import utils.poc_helix_unfolding_cfg as legacy_config
    from asa_35mm_of_music.cli import prepare_legacy_config
    from asa_35mm_of_music.config import SettingsLoader
    from asa_35mm_of_music.timeline import TimelineBuilder
    from utils import credits_outro

    settings = SettingsLoader.load(
        prepare_legacy_config(["--melody-file", melody], source=legacy_config)
    )
    timeline = TimelineBuilder(
        credits_outro_frame_count=credits_outro.get_frame_count(),
        dpoae_key_color_resolver=lambda _frequency: "#ffffff",
    ).build(settings)
    start, end = timeline.phase_groups["dance"]
    fps = timeline.fps
    intro = settings.melody.intro_note_count
    # The timeline adds an uncounted lead-in rest before the melody, so find the melody's end
    # by counting the fixed finale/coda notes back from the end of the note list.
    definition = settings.melody.registry[settings.melody.name]
    outro = sum(len(section) for section in definition["outro_sections"])
    main = timeline.note_events[intro : len(timeline.note_events) - outro]
    audible = [event for event in main if event.frequency_hz > 0]
    every = [event for event in timeline.note_events if event.frequency_hz > 0]

    def seconds(frame: int) -> float:
        return round((frame - start) / fps, 3)

    chorus = None
    if marker:
        lines = Path(melody).read_text(encoding="utf-8").splitlines()
        data = [
            line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#")
        ]
        before = lines[: next(i for i, line in enumerate(lines) if line.strip().startswith(marker))]
        notes_before = (
            sum(1 for line in before if line.strip() and not line.lstrip().startswith("#")) - 1
        )
        if not 0 <= notes_before < len(audible) or len(data) - 1 != len(audible):
            raise BuildError(f"Chorus marker '{marker}' does not map onto the melody's notes")
        chorus = seconds(audible[notes_before].start_frame)
    print(
        json.dumps(
            {
                "duration": seconds(end + 1),
                "first_note": seconds(audible[0].start_frame),
                "final_note": seconds(audible[-1].start_frame),
                "melody_end": seconds(audible[-1].start_frame + audible[-1].duration_frames),
                "last_note_start": seconds(every[-1].start_frame),
                "chorus": chorus,
            }
        )
    )


def write_room_impulse(path: Path, sample_rate: int = 44100) -> None:
    """Writes a synthetic stereo small-hall impulse response (about 1.5 s RT60)."""

    length, rt60, predelay = 2.2, 1.5, 0.018
    samples = int(sample_rate * length)
    time = np.arange(samples) / sample_rate
    channels = []
    for seed in (11, 29):
        noise = np.random.default_rng(seed).standard_normal(samples) * np.exp(-6.91 * time / rt60)
        # A one-pole low-pass that closes over time darkens the tail like a real room.
        smoothing = 0.15 + 0.7 * np.minimum(time / length, 1.0)
        tail = np.empty_like(noise)
        state = 0.0
        for index in range(samples):
            state = (1 - smoothing[index]) * noise[index] + smoothing[index] * state
            tail[index] = state
        for delay_ms, gain in ((7, 0.5), (13, 0.35), (23, 0.25), (31, 0.18)):
            tail[int(delay_ms * sample_rate / 1000) + seed % 5] += gain * (3 if seed == 11 else -3)
        tail = np.concatenate([np.zeros(int(predelay * sample_rate)), tail])
        channels.append(tail / np.abs(tail).max())
    pcm = (np.stack(channels, axis=1) * 0.9 * 32767).astype("<i2")
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(2)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        handle.writeframes(pcm.tobytes())


def video_size(path: Path) -> tuple[int, int]:
    """Returns the width and height of the first video stream."""

    output = run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries"]
        + ["stream=width,height", "-of", "csv=p=0", str(path)]
    )
    width, height = output.strip().split(",")[:2]
    return int(width), int(height)


def poster(video: Path, time: float, target: Path, crop: tuple[float, ...] | None = None) -> None:
    """Saves one frame as a 960-px-wide JPEG, optionally cropping fractions x, y, w, h."""

    filters = "scale=960:-1"
    if crop:
        x, y, w, h = crop
        filters = f"crop=iw*{w}:ih*{h}:iw*{x}:ih*{y}," + filters
    run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{time:.3f}"]
        + ["-i", str(video), "-frames:v", "1", "-vf", filters, str(target)]
    )


def build_film(workers: int) -> dict[str, Any]:
    """Renders the narrated film into ``media/film.mp4`` and returns its manifest entry."""

    rendered = render(["--workers", str(workers)])
    shutil.move(rendered, MEDIA / "film.mp4")
    rendered.with_suffix(".wav").unlink(missing_ok=True)
    film = MEDIA / "film.mp4"
    poster(film, FILM_THUMB_TIME_S, MEDIA / "film.jpg", FILM_THUMB_CROP)
    return {
        "file": "film.mp4",
        "start": 0,
        "duration": round(media_duration(film), 3),
    }


def film_music_lufs(film: Path, captions: list[tuple[float, float, str]]) -> float:
    """Measures the film's music after the narration ends, as the clips' loudness target."""

    narration_end = max(end for _start, end, _text in captions) + 1.0
    end = media_duration(film) - 20.0
    if end - narration_end < 10:
        raise BuildError("Film has too little narration-free music to measure loudness")
    return integrated_lufs(film, narration_end, end)


def build_clip(
    spec: dict[str, Any], target_lufs: float, workers: int, impulse: Path, encoder: list[str]
) -> dict[str, Any]:
    """Renders and post-processes one "Let's Dance!" clip."""

    key = spec["key"]
    melody = REPO / spec["melody"]
    cues = compute_cues(melody, spec.get("chorus_marker"))
    raw = render(
        [
            "--melody-file",
            str(melody),
            "--phase",
            "dance",
            "--no-voiceover",
            "--workers",
            str(workers),
        ]
    )
    try:
        width, height = video_size(raw)
        x, y, w, h = byline_box(width, height)
        mask = f"drawbox=x={x}:y={y}:w={w}:h={h}:color={BACKGROUND}:t=fill"
        end = cues.duration
        audio_tail = ""
        if spec.get("trim_finale"):
            end = cues.melody_end + TRIM_TAIL_S
            audio_tail = f",afade=t=out:st={end - TRIM_FADE_S:.3f}:d={TRIM_FADE_S}"
        reverb = (
            f"[0:a]pan=stereo|c0=c0|c1=c0,asplit=2[dry][wet];[wet][1:a]afir,volume={REVERB_WET_GAIN_DB}dB[room];"
            f"[dry][room]amix=inputs=2:normalize=0{audio_tail}"
        )
        staged = MEDIA / f"{key}.staged.mp4"
        run(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(raw),
                "-i",
                str(impulse),
                "-t",
                f"{end:.3f}",
            ]
            + ["-filter_complex", f"[0:v]{mask}[v];{reverb},alimiter=limit=0.89:level=disabled[a]"]
            + [
                "-map",
                "[v]",
                "-map",
                "[a]",
                *encoder,
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                str(staged),
            ]
        )
        gain = target_lufs - integrated_lufs(staged, cues.first_note, min(cues.melody_end, end))
        run(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(staged),
                "-map",
                "0:v",
                "-map",
                "0:a",
            ]
            + ["-c:v", "copy", "-af", f"volume={gain:.2f}dB,alimiter=limit=0.89:level=disabled"]
            + ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(MEDIA / f"{key}.mp4")]
        )
        staged.unlink()
    finally:
        raw.unlink(missing_ok=True)
        raw.with_suffix(".wav").unlink(missing_ok=True)
    clip = MEDIA / f"{key}.mp4"
    start = max(0.0, round(cues.first_note - CLIP_LEAD_IN_S, 2))
    poster(clip, start + (min(cues.melody_end, end) - start) * 0.45, MEDIA / f"{key}.jpg")
    return {
        "file": f"{key}.mp4",
        "start": start,
        "duration": round(media_duration(clip), 3),
        "cues": {
            "first_note": cues.first_note,
            "final_note": cues.final_note,
            "melody_end": cues.melody_end,
            "last_note_start": cues.last_note_start,
            "chorus": cues.chorus,
        },
    }


def pick_encoder(choice: str) -> list[str]:
    """Returns ffmpeg video-encoder arguments for the post-processing re-encode."""

    if choice == "nvenc":
        return ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "19", "-b:v", "0"]
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18"]


def write_manifest(entries: dict[str, Any]) -> None:
    """Writes ``manifest.js``, merging with an existing one so partial builds keep other clips."""

    path = MEDIA / "manifest.js"
    existing: dict[str, Any] = {}
    if path.is_file():
        match = re.search(
            r"window\.BOOTH_MANIFEST = (\{.*\});", path.read_text(encoding="utf-8"), re.DOTALL
        )
        if match:
            existing = json.loads(match.group(1))
    existing.setdefault("clips", {}).update(entries)
    path.write_text(
        "// Generated by scripts/build_demo_booth.py. Do not edit; re-run the build instead.\n"
        f"window.BOOTH_MANIFEST = {json.dumps(existing, indent=1)};\n",
        encoding="utf-8",
    )


def main(argv: list[str] | None = None) -> int:
    """Parses arguments and builds the requested booth media."""

    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--only", choices=["film", "clips", "captions"], help="Build just one part."
    )
    parser.add_argument("--workers", type=int, default=0, help="Renderer workers (0 = automatic).")
    parser.add_argument(
        "--encoder",
        choices=["cpu", "nvenc"],
        default="cpu",
        help="Encoder for clip post-processing.",
    )
    parser.add_argument("--_cues", help=argparse.SUPPRESS)
    parser.add_argument("--_marker", default="", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args._cues:
        _print_cues(args._cues, args._marker)
        return 0

    for tool in ("ffmpeg", "ffprobe"):
        if shutil.which(tool) is None:
            raise BuildError(f"{tool} was not found on PATH")
    MEDIA.mkdir(parents=True, exist_ok=True)
    config = json.loads((BOOTH / "booth.json").read_text(encoding="utf-8"))
    entries: dict[str, Any] = {}

    ensure_narration()
    narration = load_narration_config()
    durations = {
        section["name"]: media_duration(REPO / "voiceover" / section["output"])
        for section in narration.SECTIONS
    }
    relative = json.loads((BOOTH / "narration_captions.json").read_text(encoding="utf-8"))[
        "sections"
    ]
    captions = assemble_captions(relative, section_starts(narration, durations))
    write_captions(captions)
    print(f"Captions: {len(captions)} lines")
    if args.only == "captions":
        return 0

    with tempfile.TemporaryDirectory(prefix="demo-booth-") as folder:
        scratch = Path(folder)
        if args.only in (None, "film"):
            print("Rendering the narrated film (about 5 minutes)...")
            entries["film"] = build_film(args.workers)
        film = MEDIA / "film.mp4"
        if args.only in (None, "clips"):
            if not film.is_file():
                raise BuildError("Build the film first: the clips are loudness-matched to it.")
            target = film_music_lufs(film, captions)
            impulse = scratch / "room.wav"
            write_room_impulse(impulse)
            for spec in config["clips"]:
                print(f"Rendering clip '{spec['key']}' (2-3 minutes)...")
                entries[spec["key"]] = build_clip(
                    spec, target, args.workers, impulse, pick_encoder(args.encoder)
                )
    write_manifest(entries)
    print(f"Done. Open {BOOTH / 'index.html'} (or run demo_booth/Start-Booth.cmd on Windows).")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BuildError as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)
