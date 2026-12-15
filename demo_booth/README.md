# Demo booth: explore *35 Millimeters of Music* visually

A full-screen, offline gallery for a demo booth, classroom or outreach event. Visitors tap
a panel to watch the narrated film or one of three "Let's Dance!" clips, where the
cochlea's tuning curves dance to Bach, Jingle Bells and Pocket Parade.

The page needs no server or internet connection. The videos are **not** stored in the
repository: you build them once on your computer with one command (below), and they
are saved to `demo_booth/media/`, which git ignores.

## What's in the booth

For a guide to the two sensitivity curves and the third peak in the
two-tone demonstration, see [Scientific scope and limitations](../SCIENTIFIC_SCOPE.md).

| Panel | Video | Extras (when `decorations` is on) |
|---|---|---|
| **The Full Film** | The narrated film, with captions (on by default, CC toggle) | Trophy mascot |
| **Bach Prelude** | Dance phase, music only | A cartoon pianist plays along, slowing down for the finale |
| **Jingle Bells** | Dance phase with a full verse + chorus, finale trimmed | Santa's sleigh, reindeer, presents, snow and dancing elves at the chorus, then "Happy Holidays!" |
| **Pocket Parade** | Dance phase, music only | Marching toys, twinkling stars and a confetti burst at the end |

Player controls: Play/Pause, Replay, Back to gallery, Loop (restarts the clip instead
of returning to the gallery, handy to attract visitors; it switches off when you return
to the gallery or reload), Fullscreen, Speed (pitch preserved) and Volume.

## 1. Set up once

You need the same tools as the main renderer (see the main [README](../README.md#prerequisites)):

1. **Python 3.12+** and the requirements, from the repository root:

   ```bash
   pip install -r requirements.txt
   ```

2. **ffmpeg and ffprobe** on your `PATH`.
3. **Narration tools**: if `voiceover/output/voiceover_dialogue/full_narration_dialogue.mp3`
   is missing, even a partial build sends the dialogue and voice settings to
   Microsoft Edge's online speech service. Read [Data and network use](../README.md#data-and-network-use)
   first. Offline builds require both the combined track and the individual section files.

   ```bash
   pip install -r voiceover/requirements.txt
   ```

4. *Optional:* a piano SoundFont you have permission to use and FluidSynth
   (see [Realistic piano audio](../README.md#realistic-piano-audio-optional)). Without them the
   build still works but uses the simpler synthesized piano.

## 2. Build the booth videos (about 15–20 minutes)

From the repository root:

```bash
python scripts/build_demo_booth.py
```

This:

1. generates the narration if it is missing (needs internet once);
2. renders the narrated film (about 5 minutes);
3. renders the dance phase for each melody in [`booth.json`](booth.json) (2–3 minutes each);
4. post-processes each dance-only clip: hides the byline, adds a gentle
   stereo room reverb, trims the Jingle Bells finale, and matches its loudness to the
   film's music;
5. writes thumbnails, the captions (`captions.js`, plus `film.en.srt` for other players)
   and `manifest.js` with each clip's start time and musical cue times. The cues (first
   note, chorus, end of the melody, last note) come from the renderer's own timeline, so the
   animations stay in sync even if melodies or timing change.

Useful options:

| Option | Effect |
|---|---|
| `--only film` / `--only clips` / `--only captions` | Rebuild just one part (clips need the film first) |
| `--encoder nvenc` | Use an NVIDIA GPU for the clip re-encode (faster) |
| `--workers N` | Renderer worker processes (default: automatic) |

When it finishes, check that `demo_booth/media/` contains `film.mp4`, `bach.mp4`,
`jingle.mp4`, `parade.mp4`, their `.jpg` thumbnails, `captions.js` and `manifest.js`.

## 3. Run the booth

- **Windows:** double-click `demo_booth/Start-Booth.cmd` (opens Microsoft Edge).
- **macOS/Linux:** open `demo_booth/index.html` in Chrome or Edge.

Then:

- Press **F11** (or the browser's full-screen command) to hide the browser bars.
- For full-screen video, use the page's **⛶ Fullscreen** button or double-click the video. The
  video's own full-screen icon is disabled because it would hide the animations.
- Check the laptop/speaker volume; the player starts at 45%.
- Keep the media on the computer itself (not online-only cloud placeholders) so it plays offline.

## Customizing

- **Plain booth:** set `decorations: false` in [`settings.js`](settings.js) to turn off all
  the fun overlays and mascots.
- **Different melodies:** edit [`booth.json`](booth.json). `melody` accepts any file that works
  with `--melody-file` (MIDI or `.notes`, see the main README). Keep the keys `bach`,
  `jingle` and `parade` or update the panels in `index.html` to match.
- **Caption text:** edit [`narration_captions.json`](narration_captions.json) (times are relative
  to each narration section) and run `python scripts/build_demo_booth.py --only captions`.
- **Jingle Bells:** [`melodies/jingle_bells_full.notes`](melodies/jingle_bells_full.notes) is the
  full public-domain verse and chorus; its `.json` companion sets the playback speed.

## Troubleshooting

| Problem | Fix |
|---|---|
| "The booth videos have not been built yet" | Run the build (step 2). |
| A panel is greyed out | Its video is missing from `demo_booth/media/`; re-run the build. |
| A clip won't play | Use an up-to-date Chrome or Edge (H.264/AAC). |
| Animations out of sync after changing the renderer | Re-run the build; cue times are recomputed. |
| Narration generation fails | It needs internet and `voiceover/requirements.txt`; see [`voiceover/`](../voiceover/). |

## Rights

See [third-party notices](../NOTICE.md) before sharing videos. The project's
code license does not establish rights to distribute generated speech or sampled audio.

The built videos come from this repository's renderer and narration. The film originally
submitted to the ASA 2026 Gallery of Acoustics is not part of the repository; please don't
redistribute it without permission.
