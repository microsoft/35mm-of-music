# How 35 Millimeters of Music works

Watch the peak above the keyboard as the piano plays A3, A4, and A6.
Each note moves the peak to the right. What determines where it lands,
why are there two curves, and how does the animation stay in time with the music?

## From a piano key to a place in the cochlea

The animation unfolds a spiral into a 35 mm ruler. The **apex** (the tip
of the spiral) is on the left and responds most strongly to low frequencies.
The **base** is on the right and responds most strongly to high frequencies.
This arrangement is called *tonotopy*.

The keyboard uses the same scale as the ruler. Unlike a real piano, its keys
have unequal widths because the distance along the cochlea between adjacent
notes varies with pitch.

| Note | Frequency | Distance from the apex in the animation |
|---|---:|---:|
| A3 | 220 Hz | 5.7 mm |
| A4 | 440 Hz | 9.2 mm |
| A6 | 1,760 Hz | 17.7 mm |

For example, doubling the frequency from A3 to A4 shifts the peak about
3.4 mm toward the base. It does not double the distance from the apex.

### The calculation

The animation uses [Greenwood's frequency-position function](https://doi.org/10.1121/1.399052).
Here `f` is the frequency in hertz and `x` is the fraction of the distance
from the apex (`0`) to the base (`1`).

```text
Frequency at a position:  f = 165.4 × (10^(2.1 × x) − 0.88)
Position of a frequency:  x = log10(f / 165.4 + 0.88) / 2.1
Distance from the apex:   35 × x mm
```

The [drawing code](src/asa_35mm_of_music/math_utils.py) places zero at the
midpoint of the ruler, so it subtracts 17.5 mm from the distances in the table.

## Why each note has two curves

The curves illustrate how sensitive the basilar membrane is at different
places along the cochlea. Sensitivity here means **motion per unit of sound
pressure**. The colored curve represents a soft tone, and the broader gray-blue
curve represents a louder tone. A lower peak for the louder tone means less
motion *per unit of pressure*, not necessarily less motion overall.

The renderer draws a bell-shaped curve with a steeper slope toward the apex
and a gentler slope toward the base. It uses the note's fundamental frequency
to position the peak. You can hear the piano's higher harmonics, but the
animation does not draw a separate peak for each one.

The 55 hair-cell symbols grow taller and sway more near the peak to draw
attention to that region. Their movements are visual cues, not measurements.
See [Scientific scope and limitations](SCIENTIFIC_SCOPE.md) for what the
animation leaves out.

## Where the third tone comes from

In the two-tone demonstration, listen to each tone separately and then to
both together. The teal peak illustrates a **distortion-product otoacoustic
emission** (DPOAE), a sound the inner ear can produce in response to two tones.

| First tone, f₁ | Second tone, f₂ | Illustrated component, 2f₁ − f₂ |
|---:|---:|---:|
| 1,000 Hz | 1,200 Hz | 800 Hz |
| 500 Hz | 600 Hz | 400 Hz |
| 800 Hz | 960 Hz | 640 Hz |

In the first example, `2 × 1,000 − 1,200 = 800 Hz`. The teal peak appears
to the left of both primary peaks because 800 Hz is lower than either input.
The soundtrack adds this component deliberately so you can hear it. The
software does not measure a response from your ear.

## How sound and video stay in sync

The renderer builds one [timeline](src/asa_35mm_of_music/timeline.py) for
the notes, highlighted keys, curves, and chapter titles. Changing the main
melody or its playback speed changes the dance sequence. The introductory
notes and two-tone examples stay the same.

The built-in synthesizer combines five harmonics for each piano note and
lets the higher harmonics fade faster. If you supply a compatible SoundFont
and install FluidSynth, the renderer can play sampled piano sounds instead.
Neither option changes where the peaks appear.

At the default 30 frames per second, each frame lasts about 33 milliseconds.
FFmpeg combines the frames and audio into an MP4. Narration is a separate
recording, so check its timing again if you change the sequence.

## Try it yourself

After [installing the prerequisites](README.md#prerequisites), run these
commands from the repository root. Neither command generates speech online.

```bash
# Render just the two-tone demonstration with sound.
python poc_helix_unfolding.py --phase dpoae --no-voiceover

# Save the start and end times of every phase without rendering a video.
python poc_helix_unfolding.py --export-timeline
```

A partial render keeps the selected chapter titles in their full-film
positions. Add `--all-phase-titles` to show the earlier titles as well.
For a different musical example, see [using your own melody](README.md#custom-piano-melody-midi-or-notes).
