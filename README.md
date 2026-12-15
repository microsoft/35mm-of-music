# 35 Millimeters of Music

Watch the cochlea unfold into a 35 mm ruler and follow each piano note to
the region most sensitive to its frequency. The animation compares responses
to soft and loud tones, shows how two tones can give rise to a third, and
ends with a musical sequence set to Bach's Prelude in C major by default.

This is an educational visualization, not a hearing test or a quantitative
model of an individual ear. See [Scientific scope and limitations](SCIENTIFIC_SCOPE.md)
for how to interpret the curves, moving hair cells, and synthesized tones.

The original idea and first visualization were created for the ASA 2026 Gallery of
Acoustics. This repository was created afterward as part of the 191st meeting
of the Acoustical Society of America (ASA).

## How to cite this work

If you use *35 Millimeters of Music* in your teaching, research, or
presentations, please cite the accompanying manuscript:

> Dimitra Emmanouilidou and Robert Gordon. *35 Millimeters of Music: A configurable audiovisual toolbox for teaching cochlear tonotopy and nonlinearity*. Submitted to arXiv.

You can also use GitHub's **Cite this repository** button or download the
[citation metadata](CITATION.cff).

## Explore it visually: the demo booth

The quickest way to explore the project is the **[demo booth](demo_booth/README.md)**: a
full-screen offline gallery where you can watch the narrated film (with captions) and three
"Let's Dance!" clips in which the cochlea's tuning curves dance to Bach, Jingle Bells and
Pocket Parade. It was first shown at the 191st ASA meeting in Baltimore.

Playback is offline. The first build (about 15–20 minutes) sends the dialogue
to an online speech service if narration is missing. See [Data and network use](#data-and-network-use)
before building. For a local-only render, skip the booth build and follow the instructions there.

```bash
pip install -r requirements.txt          # plus ffmpeg/ffprobe on PATH
pip install -r voiceover/requirements.txt  # for online narration generation
python scripts/build_demo_booth.py       # renders and prepares demo_booth/media/
# then open demo_booth/index.html (Windows: double-click demo_booth/Start-Booth.cmd)
```

See [`demo_booth/README.md`](demo_booth/README.md) for prerequisites, options and
customizing.

## Entry point and configuration

- Run [poc_helix_unfolding.py](poc_helix_unfolding.py) from the repository root.
- Edit [the configuration](utils/poc_helix_unfolding_cfg.py) to adjust timing,
  audio, frame rate, and which phases appear.
- The [closing card](utils/credits.txt) credits Dimitra Emmanouilidou and
  Rob Gordon. Its eight headings collapse into a line as the cochlea refolds.

See [how the animation works](TECHNICAL_NOTES.md) for worked examples of
frequency mapping, tuning curves, and the two-tone demonstration.

## Package architecture

Implementation code is split by responsibility under `src/asa_35mm_of_music/`:

| Area | Responsibility |
|------|----------------|
| `config/` | Immutable domain settings and conversion from the mutable legacy config |
| `models.py` | Typed, immutable requests, timelines, geometry, and frame state |
| `math_utils.py`, `geometry.py` | Pure numerical transformations and helix construction |
| `timeline.py` | Canonical phase, note, and DPOAE event schedule |
| `phases.py` | Resolves a frame index into complete visual state |
| `visuals/` | Focused artists plus figure creation, composition, and PNG output |
| `audio/` | Additive and SoundFont synthesis behind one audio renderer |
| `encoding.py` | Explicit FFmpeg request and command construction |
| `orchestrator.py` | Output paths, resume/cleanup, frame iteration, audio, and encoding |
| `cli.py` | Argument parsing, compatibility logging, request creation, and process exit |

Dependencies flow from the CLI and orchestrator toward these focused components; package
modules do not import the root script. The compatibility facades keep existing commands,
imports, symbols, and mutable config overrides working while new code can use typed
package APIs.

## Prerequisites

Use Python 3.12 or newer. From the repository root, run:

```bash
pip install -r requirements.txt
```

`requirements.txt` covers `numpy`, `matplotlib`, `scipy`, `seaborn`, and `pillow`. You
also need `ffmpeg` on your `PATH` for video encoding.

### Realistic piano audio (optional)

By default the piano notes are synthesized with a SoundFont via
[FluidSynth](https://www.fluidsynth.org/) (`pyfluidsynth` + the system FluidSynth
library). If FluidSynth or the SoundFont file isn't available, the script automatically
falls back to a built-in additive-synthesis piano — no extra setup required, just
lower audio fidelity.

The SoundFont referenced by `utils/poc_helix_unfolding_cfg.py`
(`utils/SALC5-Light-SF-v2_7/SalC5Light2.sf2`) is **not bundled with this repository**.
If you want the realistic-piano path, source your own copy of that SoundFont (or
point `cfg.SF2_PATH` at any other `.sf2` file you're licensed to use) — see
`utils/SALC5-Light-SF-v2_7/README.md` for download instructions and attribution.
Everything works without it; you'll just get the additive-synthesis fallback.

## Running it

```bash
# Full render: all frames, music, voiceover (if available) and final MP4.
# Streams frames from parallel CPU workers to a tested GPU/CPU H.264 encoder.
python poc_helix_unfolding.py

# Archival/projection master: identical pixels, slower and larger CPU libx264 encode
python poc_helix_unfolding.py --quality high

# CPU-only machine, or explicitly limit resource use
python poc_helix_unfolding.py --encoder cpu --workers 2

# Music only (skip the narration track)
python poc_helix_unfolding.py --no-voiceover

# Use a different timeline-aligned narration file
python poc_helix_unfolding.py --voiceover path/to/narration.mp3

# Audio only — synthesize the music WAV and exit, no frames rendered
python poc_helix_unfolding.py --audio-only

# Render only a specific frame range (no audio) — useful for previewing a phase
python poc_helix_unfolding.py --frames 0 100

# Render a specific frame range with synchronized audio
# (synthesizes and retains the complete timeline WAV)
python poc_helix_unfolding.py --frames 1000 1200 --with-audio

# Render one full-quality narrative phase, with audio
python poc_helix_unfolding.py --phase dance
# choices: anatomy, physiology, function, tuning, dpoae, dance, credits, outro

# Keep the full film's cumulative phase titles in a partial render
python poc_helix_unfolding.py --phase dance --all-phase-titles

# Original PNG-per-frame pipeline (much slower; keeps every frame on disk)
python poc_helix_unfolding.py --png-frames

# Resume a PNG render, skipping frames that already exist on disk (implies --png-frames)
python poc_helix_unfolding.py --resume 2000

# Export the narrative phase timeline (frame + second boundaries) as JSON and exit
python poc_helix_unfolding.py --export-timeline
```

By default, `--phase` and `--frames` show only the on-screen trail titles for phases
included in the selected span, at their full-film positions and with their usual
reveal timing. Hidden rows leave gaps. `--all-phase-titles` keeps the same trail as
the full film at those frames. Full renders and the closing credits card are unchanged.

`--with-audio` is valid only with `--frames`. It preserves exact timeline audio by
synthesizing the complete WAV and seeking to the selected start frame during FFmpeg
muxing. With `--png-frames`, the normal resume fallback still applies (`--resume`, or
`cfg.RESUME_FROM_FRAME` if omitted), but audio-enabled ranges fail fast if that
resolved resume point is after the selected start frame. The WAV remains in `output/`,
so a short preview can spend substantially more time generating audio than rendering
frames.

`render_all.ps1` launches all seven `--phase` renders in parallel using the Python
on your PATH, each with one worker and the CPU encoder. Activate your environment first.
A single full render is usually faster.

### Rendering pipeline and quality

Every render preserves the configured resolution, frame rate, timeline, and audio. At
the full-quality defaults this means **3120 x 1440 at 30 fps**; nothing is skipped or
downscaled. The default and `--png-frames` pipelines draw **pixel-identical frames**;
only the H.264 encode differs.

| Option | Encoder | Use |
|--------|---------|-----|
| default (`--quality standard`) | tested GPU encoder, else `libx264 -preset veryfast -crf 18` | everyday renders |
| `--quality high` | `libx264 -preset slow -crf 14` | archival/projection masters; slower, larger |
| `--png-frames` | `libx264 -crf 18` from saved PNGs | original workflow, `--resume`, frame inspection |

- CPU processes draw frames concurrently. Automatic concurrency uses half the
  available logical CPUs, with a minimum of one and a maximum of four workers.
  `--workers N` overrides this; use `--workers 1` on resource-constrained machines.
- One FFmpeg process receives ordered raw frames through bounded shared-memory
  slots. Intermediate PNG compression, disk writes, and PNG decoding are removed.
- Audio synthesis runs concurrently with frame rendering, then is joined before muxing.
- The renderer batches line segments, reuses its raster canvas, and caches repeated
  text.
- `--encoder auto` tests real H.264 encoding at the output resolution, trying NVIDIA
  NVENC, Intel Quick Sync, AMD AMF, and Apple VideoToolbox before CPU `libx264`.
  A GPU, compatible driver, and a suitable FFmpeg build are needed for hardware
  encoding; each unavailable backend is reported. GPU acceleration applies to
  **video encoding**; drawing remains CPU-based.
- Force a backend with `--encoder cpu|nvenc|qsv|amf|videotoolbox`. An explicitly
  requested unavailable backend fails rather than silently changing encoders.
  H.264 encoding is lossy; hardware quality settings are not numerically identical
  to x264 CRF.
- Requires `ffmpeg` **and `ffprobe`** on `PATH`. The completed MP4 is checked for
  the requested dimensions, frame count, and frame rate before publication.

Streamed renders produce the final MP4 directly (including silent frame-range
previews) and retain the music WAV when audio is requested, but **do not retain
PNGs**. Avoid launching several renders simultaneously: each already uses multiple CPU
processes. Actual runtime depends on CPU speed, memory, GPU/driver support, and the
selected timeline.

The default animation runs for about 2 minutes 45 seconds (4,936 frames).
Rendering time depends on your hardware and settings. More workers do not
always improve throughput.

### Phase timeline export

`--export-timeline [PATH]` (default `output/phase_timeline.json`) writes out the same
frame/second boundaries that are printed to the console at the start of a normal render
— one entry per narrative phase (title, helix unfold, hair cells, frequency tuning,
DPOAE, dance, credits, outro), each with `start_frame`, `end_frame`, `start_s`, `end_s`,
and `duration_s`. It's a pure read of the values the renderer already computes (no
separate timing logic), intended for other tools — e.g. the voiceover narration scripts
under `voiceover/` — to consume instead of hand-transcribing timestamps from the
console output.

## Data and network use

The renderer and booth player do not send usage analytics or diagnostic
telemetry. After installing dependencies, you can render locally with
`python poc_helix_unfolding.py --no-voiceover` or supply a local audio file
with `--voiceover`. Neither option generates speech online.

The separate voiceover generator sends narration text and voice settings
to Microsoft Edge's online speech service via `edge-tts`. Listing voices
also contacts the service. Do not submit confidential or personal information.
See the [Microsoft Privacy Statement](https://privacy.microsoft.com/privacystatement).

The booth builder checks for narration **even with `--only`** and runs the
generator if the combined track is missing. To avoid those requests, skip
the generator and booth builder or prepare the combined track and all
section audio locally before building. Playback of built media is offline.
See [third-party notices](NOTICE.md) before sharing rendered media.

## Voiceover narration (optional)

`voiceover/` contains a standalone narration pipeline built on
[edge-tts](https://github.com/rany2/edge-tts) (Microsoft Edge's neural TTS, no API key
needed) and `pydub` for post-processing (loudness normalization, stereo panning, silence
padding):

- **`voiceover_config.py`** — single-voice narration sections.
- **`dialogue_voiceover_config.py`** — two-voice (guide + scientist) dialogue variant.
- **`generate_voiceover.py`** — CLI that synthesizes and post-processes a config's
  sections into a combined MP3: `python voiceover/generate_voiceover.py --config voiceover/voiceover_config.py`.
- **`print_phase_timeline.py`** — displays phase boundaries from
  `output/phase_timeline.json` so you can align narration with the animation.
  Run `python poc_helix_unfolding.py --export-timeline` first.

```bash
pip install -r voiceover/requirements.txt
```

### Voiceover in rendered videos

Renders with audio (full, `--phase`, and `--frames ... --with-audio`) automatically
mix in `voiceover/output/voiceover_dialogue/full_narration_dialogue.mp3` when it exists.
That file is produced by:

```bash
python voiceover/generate_voiceover.py --config voiceover/dialogue_voiceover_config.py
```

Its `SECTION_PAUSES_BEFORE` values place each line on the animation timeline starting
at 0:00, so no manual alignment is needed; partial renders seek to the matching
offset. The mix matches the ASA 2026 submitted master: narration at unity gain, music
at half amplitude (-6 dB) in both channels, with a limiter guarding against clipping.
The final soundtrack is stereo; the music-only WAV in `output/` is left unchanged.

If the file is missing, the render reports that and continues with music only. Use
`--voiceover PATH` for another timeline-aligned narration file or `--no-voiceover` for
music only. Generated narration is not committed (`output/` directories are ignored),
and generating it requires network access to the Edge TTS service. After changing
phase timings, regenerate or re-time the narration; the single-voice
`voiceover_config.py` has no timeline pauses and is not suitable for automatic mixing.

## Output location

Rendered frames, audio, and video go to `output/` by default (`cfg.OUTPUT_DIR` /
`cfg.OUTPUT_AV_DIR` in `utils/poc_helix_unfolding_cfg.py`). Override those in the config
if you want renders written elsewhere.

## License

This project's own code is released under the [MIT License](LICENSE.txt).
See the [third-party notices](NOTICE.md) for music credits, external dependencies,
and the optional SoundFont, which is not bundled with this repository.

## Custom piano melody (MIDI or notes)

Custom melodies can be Standard MIDI files (`.mid` or `.midi`) or editable
comma-separated `.notes` files. They replace only the main piano tune, not the
intro tuning tones, transition, finale/coda or DPOAE demonstration. Files can live
in any directory; select one with `--melody-file` without editing the code or
registering it manually.

The default melody is
`src/asa_35mm_of_music/melodies/bach_prelude.mid` (regenerate with
`python scripts/generate_default_melody_midi.py`). To use your own:

```bash
python poc_helix_unfolding.py --melody-file path/to/tune.mid
```

Requirements: a single monophonic track (no chords/overlaps), notes within A0–C8, and
notes at least 0.05 s long. Rests are preserved. MIDI tempo is honored, and the piano phase
(and total video length) stretches to fit the melody. The intro tuning tones, finale and
DPOAE sections are unchanged.

To set the on-screen melody title, place a JSON file with the same stem alongside
the melody file. For example, `jingle_bells.mid` and `jingle_bells.json`:

```json
{
  "title": "Jingle Bells!",
  "PlaybackSpeed": 1.0
}
```

User-supplied `title` values in the melody companion JSON of up to **90 characters**
are used exactly as written, including casing
and punctuation. Longer titles keep their first 90 characters and append three
literal dots (`...`), producing 93 characters in total. The shortened title is
used consistently in the dance caption, timeline export, and console output;
the original JSON is not modified. This limit does not apply to built-in phase
captions or filename-derived titles. If the companion file is absent, the melody
filename is cleaned into a title (`my_custom-tune.mid` becomes `My Custom Tune`).
An existing companion must be valid UTF-8 JSON containing an object with a nonempty
string `title`; invalid companions stop the render with an error.

`PlaybackSpeed` is optional and defaults to `1.0` (normal speed). Each main-tune
note and rest lasts its source duration divided by this value: `0.5` plays at half
speed, while `1.9` plays faster. The earlier melody slowdown of `1.7` corresponds
to `PlaybackSpeed` of approximately `0.588235`. Bundled companions specify their own
playback speeds; `bach_prelude.json` uses `0.588235` so the default Bach Prelude keeps
the tempo of the original (pre-MIDI) animation.
Audio and animation use the same frame schedule; durations are rounded cumulatively
to avoid drift, with a minimum of one frame per note/rest. Extremely short events
or high speeds are therefore limited by the rendering frame rate. Intro tones,
transition gaps, finale/coda, and other phases retain their existing phase timing.
Changing playback speed does not change pitch.

### Simple `.notes` files

A UTF-8 comma-separated file offers an alternative to MIDI. The first **data** line is
`default_pause_ms,default_duration_ms`; each following data line is
`note[,pause_ms[,duration_ms]]`. Pauses occur **after** each note, including the last
note unless overridden to zero. Missing or empty fields inherit defaults.

| Row | Column | Meaning |
| --- | --- | --- |
| Defaults | `default_pause_ms` | Default silence after each note, in milliseconds |
| Defaults | `default_duration_ms` | Default note duration, in milliseconds |
| Note | `note` | Standard piano key name, such as `A1`, `C4` or `C#4` |
| Note | `pause_ms` | Optional pause override for this note; `0` means no pause |
| Note | `duration_ms` | Optional duration override for this note |

Blank lines and whole-line comments starting with `#` are ignored, including
comments with leading whitespace. Comments can appear before the defaults or
between notes. Inline comments are not supported; the `#` inside a key name such
as `C#4` denotes a sharp and is not a comment.

For example, save this as `my_tune.notes`:

```text
# Defaults: pause after each note (ms), note duration (ms)
50,300

# Notes: piano key, optional pause (ms), optional duration (ms)
A1
A2,100,500
A3,,700
A2,0
# Finish without a trailing pause
A1,0,600
```

This uses a 50 ms default pause and a 300 ms default note duration. `A2,100,500`
plays for 500 ms, then pauses for 100 ms. Durations must be positive and pauses
nonnegative; both must be finite numbers in milliseconds. Piano keys use standard
octave names and sharps (for example `A1`, `C4`, `C#4`), in the A0–C8 range.
Unknown keys, invalid rows, and files without notes stop rendering with an error.
Reported line numbers refer to the original file, including comments and blank lines.

### Frequency maps

The bundled default frequency map is
`src/asa_35mm_of_music/config/piano_frequencies.json`, covering all 88 piano keys.
It is used automatically for both MIDI and `.notes`. The optional `FrequencyMap`
attribute points to a JSON object overriding only the specified keys:

```json
{
  "title": "My Tune",
  "PlaybackSpeed": 1.0,
  "FrequencyMap": "custom_frequencies.json"
}
```

For example, `custom_frequencies.json` could contain `{"A2": 112.0, "A3": 224.0}`.
Relative paths resolve beside the companion file; unspecified keys retain the
bundled defaults. Override frequencies must be positive finite numbers. A missing
or invalid explicitly configured override is an error, not a silent fallback.
Nonstandard frequencies use additive audio synthesis so their pitch is preserved
rather than rounded to a SoundFont's nearest piano key.

Render the original 30.72-second **Pocket Parade** tune at normal speed with audio:

```bash
python poc_helix_unfolding.py \
  --melody-file src/asa_35mm_of_music/melodies/pocket_parade.notes \
  --phase dance
```

The resulting dance video is longer than the tune because it also includes the
existing transition and ending sections.

### Adding your own melody

1. Create a `.notes` file using the format above, or export a monophonic `.mid`/`.midi`
   file that meets the MIDI requirements.
2. Optionally create a same-stem companion JSON beside it, such as `my_tune.json`
   beside `my_tune.notes`, containing `{"title": "My Tune!", "PlaybackSpeed": 1.0}`.
   Omit `FrequencyMap` to use the bundled piano frequencies, or add it to select a
   partial override. Companion and frequency-map files use standard JSON, which
   does **not** support `#` comments.
3. Render the dance section with audio:

   ```bash
   python poc_helix_unfolding.py --melody-file path/to/my_tune.notes --phase dance
   ```

Omit `--phase dance` to render the full film with the same custom melody. The
companion title supplies the dance caption, and `PlaybackSpeed` controls the
main tune's synchronized audio/animation timing.

## Contributing and support

See the [contribution guide](CONTRIBUTING.md) and [Code of Conduct](CODE_OF_CONDUCT.md).
For help, see [Support](SUPPORT.md). Report [security concerns](SECURITY.md) privately.

## Trademarks

This project may contain trademarks or logos for projects, products, or services.
Authorized use of Microsoft trademarks or logos is subject to and must follow
[Microsoft's Trademark & Brand Guidelines](https://www.microsoft.com/legal/intellectualproperty/trademarks/usage/general).
Use of Microsoft trademarks or logos in modified versions of this project must not cause
confusion or imply Microsoft sponsorship. Any use of third-party trademarks or logos
is subject to those third parties' policies.
