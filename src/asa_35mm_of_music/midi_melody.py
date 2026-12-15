# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Dependency-free MIDI and CSV notes loading for monophonic melodies."""

from __future__ import annotations

import csv
import json
import math
import struct
from dataclasses import dataclass
from pathlib import Path

MIN_MIDI_NOTE = 21
MAX_MIDI_NOTE = 108
MIN_NOTE_SECONDS = 0.05
DEFAULT_MELODY_PATH = Path(__file__).parent / "melodies" / "bach_prelude.mid"
DEFAULT_FREQUENCY_MAP_PATH = Path(__file__).parent / "config" / "piano_frequencies.json"
_NOTE_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
_DEFAULT_TEMPO_US = 500_000
_MAX_TITLE_CHARACTERS = 90


class MidiMelodyError(ValueError):
    """Raised when a melody file or its configuration cannot be loaded."""


@dataclass(frozen=True, slots=True)
class MelodyMetadata:
    title: str
    playback_speed: float = 1.0
    frequency_map: Path | None = None


def _read_json_object(path: Path) -> dict[str, object]:
    try:
        content = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise MidiMelodyError(f"Cannot read melody configuration '{path}': {exc}") from exc
    try:
        data = json.loads(content)
    except json.JSONDecodeError as exc:
        raise MidiMelodyError(f"Invalid JSON in melody configuration '{path}': {exc}") from exc
    if not isinstance(data, dict):
        raise MidiMelodyError(f"Melody configuration '{path}' must contain a JSON object.")
    return data


def _positive_finite(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise MidiMelodyError(f"{label} must be a positive finite number.")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise MidiMelodyError(f"{label} must be a positive finite number.")
    return number


def load_melody_metadata(path: str | Path) -> MelodyMetadata:
    """Loads optional same-stem JSON, with normal speed and a cleaned title by default."""

    path = Path(path)
    companion = path.with_suffix(".json")
    if not companion.exists():
        return MelodyMetadata(
            title=" ".join(path.stem.replace("_", " ").replace("-", " ").split()).title()
        )
    metadata = _read_json_object(companion)
    title = metadata.get("title")
    if not isinstance(title, str) or not title.strip():
        raise MidiMelodyError(f"Melody companion '{companion}' requires a nonempty string 'title'.")
    if len(title) > _MAX_TITLE_CHARACTERS:
        title = title[:_MAX_TITLE_CHARACTERS] + "..."
    speed = _positive_finite(metadata.get("PlaybackSpeed", 1.0), f"'{companion}' PlaybackSpeed")
    frequency_map = None
    if "FrequencyMap" in metadata:
        map_name = metadata["FrequencyMap"]
        if not isinstance(map_name, str) or not map_name.strip():
            raise MidiMelodyError(f"'{companion}' FrequencyMap must be a nonempty path string.")
        frequency_map = companion.parent / map_name
    return MelodyMetadata(title, speed, frequency_map)


def load_melody_title(path: str | Path) -> str:
    """Reads a sibling JSON title, or cleans the MIDI filename if JSON is absent."""

    return load_melody_metadata(path).title


def load_piano_frequencies(override: Path | None = None) -> dict[str, float]:
    """Loads the bundled 88-key mapping, then overlays any explicitly configured keys."""

    frequencies: dict[str, float] = {}
    piano_keys = {midi_note_name(note) for note in range(MIN_MIDI_NOTE, MAX_MIDI_NOTE + 1)}
    for path in (DEFAULT_FREQUENCY_MAP_PATH, override):
        if path is None:
            continue
        data = _read_json_object(path)
        for key, value in data.items():
            if key not in piano_keys:
                raise MidiMelodyError(f"Frequency map '{path}' contains unknown piano key '{key}'.")
            frequencies[key] = _positive_finite(value, f"Frequency map '{path}' key '{key}'")
        if path == DEFAULT_FREQUENCY_MAP_PATH and frequencies.keys() != piano_keys:
            raise MidiMelodyError(f"Default frequency map '{path}' must define all 88 piano keys.")
    return frequencies


def _milliseconds(text: str, *, duration: bool, location: str) -> float:
    try:
        value = float(text)
    except ValueError as exc:
        raise MidiMelodyError(f"{location}: invalid milliseconds '{text}'.") from exc
    if not math.isfinite(value) or (value <= 0 if duration else value < 0):
        constraint = "positive" if duration else "nonnegative"
        raise MidiMelodyError(f"{location}: milliseconds must be finite and {constraint}.")
    return value / 1000.0


def _load_notes_melody(path: Path, frequencies: dict[str, float]) -> list[tuple[float, str, float]]:
    try:
        with path.open(encoding="utf-8", newline="") as stream:
            reader = csv.reader(
                (
                    "\n" if not line.strip() or line.lstrip().startswith("#") else line
                    for line in stream
                ),
                strict=True,
            )
            rows = [(reader.line_num, [field.strip() for field in row]) for row in reader if row]
    except (OSError, UnicodeError, csv.Error) as exc:
        raise MidiMelodyError(f"Cannot read notes file '{path}': {exc}") from exc
    if not rows or len(rows[0][1]) != 2:
        raise MidiMelodyError(f"Notes file '{path}': first data line must be pause_ms,duration_ms.")
    line, header = rows[0]
    location = f"Notes file '{path}', line {line}"
    default_pause = _milliseconds(header[0], duration=False, location=location)
    default_duration = _milliseconds(header[1], duration=True, location=location)
    notes: list[tuple[float, str, float]] = []
    for line, row in rows[1:]:
        location = f"Notes file '{path}', line {line}"
        if not 1 <= len(row) <= 3:
            raise MidiMelodyError(f"{location}: expected note[,pause_ms[,duration_ms]].")
        key = row[0]
        if key not in frequencies:
            raise MidiMelodyError(f"{location}: unknown piano key '{key}'.")
        pause = (
            _milliseconds(row[1], duration=False, location=location)
            if len(row) >= 2 and row[1]
            else default_pause
        )
        duration = (
            _milliseconds(row[2], duration=True, location=location)
            if len(row) == 3 and row[2]
            else default_duration
        )
        notes.append((frequencies[key], key, duration))
        if pause > 0:
            notes.append((0.0, "", pause))
    if not notes:
        raise MidiMelodyError(f"Notes file '{path}' must contain at least one note.")
    return notes


def load_melody_file(
    path: str | Path, *, frequency_map: Path | None = None
) -> list[tuple[float, str, float]]:
    """Loads unscaled note/rest durations from MIDI or CSV notes, using piano frequencies."""

    path = Path(path)
    if path.suffix.lower() not in (".mid", ".midi", ".notes"):
        raise MidiMelodyError(f"Unsupported melody file '{path}'; use .mid, .midi or .notes.")
    frequencies = load_piano_frequencies(frequency_map)
    if path.suffix.lower() == ".notes":
        return _load_notes_melody(path, frequencies)
    return [
        (frequencies[name] if name else 0.0, name, seconds)
        for _, name, seconds in load_midi_melody(path)
    ]


def midi_note_name(note: int) -> str:
    return f"{_NOTE_NAMES[note % 12]}{note // 12 - 1}"


# Legacy hand-rounded value kept so the default melody matches historical output.
_FREQUENCY_OVERRIDES = {76: 659.25}


def midi_note_frequency(note: int) -> float:
    if note in _FREQUENCY_OVERRIDES:
        return _FREQUENCY_OVERRIDES[note]
    return round(440.0 * 2 ** ((note - 69) / 12), 2)


def _read_vlq(data: bytes, pos: int) -> tuple[int, int]:
    value = 0
    for _ in range(4):
        if pos >= len(data):
            raise MidiMelodyError("Truncated MIDI data.")
        byte = data[pos]
        pos += 1
        value = (value << 7) | (byte & 0x7F)
        if not byte & 0x80:
            return value, pos
    raise MidiMelodyError("Invalid MIDI variable-length value.")


def _write_vlq(value: int) -> bytes:
    out = [value & 0x7F]
    value >>= 7
    while value:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    return bytes(reversed(out))


def _parse_events(data: bytes) -> tuple[int, list[tuple[int, int, str, int, int]]]:
    """Returns ticks_per_beat and (track, tick, kind, a, b) events; kind is on/off/tempo."""

    if data[:4] != b"MThd" or len(data) < 14:
        raise MidiMelodyError("Not a Standard MIDI File.")
    _fmt, ntracks, division = struct.unpack(">HHH", data[8:14])
    if division & 0x8000:
        raise MidiMelodyError("SMPTE time division is not supported.")
    events: list[tuple[int, int, str, int, int]] = []
    pos = 8 + struct.unpack(">I", data[4:8])[0]
    for track in range(ntracks):
        if data[pos : pos + 4] != b"MTrk":
            raise MidiMelodyError("Malformed MIDI track header.")
        length = struct.unpack(">I", data[pos + 4 : pos + 8])[0]
        pos += 8
        end = min(pos + length, len(data))
        tick, status = 0, 0
        while pos < end:
            delta, pos = _read_vlq(data, pos)
            tick += delta
            if data[pos] & 0x80:
                status = data[pos]
                pos += 1
            if status == 0xFF:
                meta_type = data[pos]
                size, pos = _read_vlq(data, pos + 1)
                if meta_type == 0x51 and size == 3:
                    events.append(
                        (track, tick, "tempo", int.from_bytes(data[pos : pos + 3], "big"), 0)
                    )
                pos += size
            elif status in (0xF0, 0xF7):
                size, pos = _read_vlq(data, pos)
                pos += size
            else:
                kind = status & 0xF0
                size = 1 if kind in (0xC0, 0xD0) else 2
                a = data[pos]
                b = data[pos + 1] if size == 2 else 0
                pos += size
                if kind == 0x90 and b > 0:
                    events.append((track, tick, "on", a, status & 0x0F))
                elif kind == 0x80 or (kind == 0x90 and b == 0):
                    events.append((track, tick, "off", a, status & 0x0F))
        pos = end
    return division, events


def load_midi_melody(path: str | Path) -> list[tuple[float, str, float]]:
    """Loads a monophonic MIDI file as ``(freq_hz, name, duration_s)`` tuples.

    Rests between notes become ``(0.0, "", duration)`` entries. Chords, overlapping
    notes, out-of-range pitches (A0..C8) and very short notes are rejected.
    """

    path = Path(path)
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise MidiMelodyError(f"Cannot read MIDI file '{path}': {exc}") from exc
    try:
        division, events = _parse_events(data)
    except (IndexError, struct.error) as exc:
        raise MidiMelodyError(f"Malformed MIDI file '{path}'.") from exc

    tempos = sorted((t, v) for _trk, t, k, v, _ in events if k == "tempo")
    ordering = {"off": 0, "tempo": 1, "on": 2}
    note_events = sorted(
        (e for e in events if e[2] in ("on", "off")), key=lambda e: (e[1], ordering[e[2]])
    )

    def seconds(tick: int) -> float:
        elapsed, last_tick, tempo = 0.0, 0, _DEFAULT_TEMPO_US
        for t_tick, t_val in tempos:
            if t_tick >= tick:
                break
            elapsed += (t_tick - last_tick) * tempo / (division * 1_000_000)
            last_tick, tempo = t_tick, t_val
        return elapsed + (tick - last_tick) * tempo / (division * 1_000_000)

    melody: list[tuple[float, str, float]] = []
    active: tuple[int, int] | None = None
    cursor = 0.0
    for _trk, tick, kind, note, _chan in note_events:
        now = seconds(tick)
        if kind == "on":
            if active is not None:
                raise MidiMelodyError(
                    f"'{path.name}' is not monophonic (overlapping notes at {now:.2f}s)."
                )
            if not MIN_MIDI_NOTE <= note <= MAX_MIDI_NOTE:
                raise MidiMelodyError(
                    f"Note {note} at {now:.2f}s is outside the keyboard range "
                    f"{MIN_MIDI_NOTE}-{MAX_MIDI_NOTE}."
                )
            if now - cursor > 1e-6:
                melody.append((0.0, "", round(now - cursor, 6)))
            active = (note, tick)
            cursor = now
        elif active is not None and active[0] == note:
            duration = round(now - cursor, 6)
            if duration < MIN_NOTE_SECONDS:
                raise MidiMelodyError(
                    f"Note {midi_note_name(note)} at {cursor:.2f}s is shorter than "
                    f"{MIN_NOTE_SECONDS}s."
                )
            melody.append((midi_note_frequency(note), midi_note_name(note), duration))
            active = None
            cursor = now
    if active is not None:
        raise MidiMelodyError(f"'{path.name}' has a note that never ends.")
    if not any(freq for freq, _n, _d in melody):
        raise MidiMelodyError(f"'{path.name}' contains no notes.")
    return melody


def write_midi_melody(
    path: str | Path,
    notes: list[tuple[int, float]],
    *,
    ticks_per_beat: int = 1000,
) -> None:
    """Writes ``(midi_note, seconds)`` pairs as a 60 bpm single-track MIDI file."""

    track = bytearray()
    track += _write_vlq(0) + b"\xff\x51\x03" + (1_000_000).to_bytes(3, "big")
    for note, duration in notes:
        track += _write_vlq(0) + bytes([0x90, note, 90])
        track += _write_vlq(round(duration * ticks_per_beat)) + bytes([0x80, note, 0])
    track += _write_vlq(0) + b"\xff\x2f\x00"
    header = b"MThd" + struct.pack(">IHHH", 6, 0, 1, ticks_per_beat)
    Path(path).write_bytes(header + b"MTrk" + struct.pack(">I", len(track)) + bytes(track))
