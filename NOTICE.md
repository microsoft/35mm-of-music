# Third-party notices

The [MIT license](LICENSE.txt) covers this project's own code. It does not
grant rights to separately obtained software, samples, or recordings.

## Music

The project's piano examples include music from Johann Sebastian Bach's
*Prelude in C major* (BWV 846) and James Lord Pierpont's *Jingle Bells*
(1857), including the full verse and chorus used by the
demo booth. These underlying
compositions are in the public domain. That status does not necessarily apply
to a particular arrangement, edition, or recording.

*Pocket Parade* and the film's intro and outro melodies are original
compositions created for this project. They are covered by the
[MIT license](LICENSE.txt).

## External software and audio

The following are installed separately, not distributed as binaries or
vendored source in this repository. Check the license files in the versions
you install, including notices for libraries bundled in binary packages.

| Component | Upstream licensing information |
|---|---|
| Rendering packages | [NumPy](https://numpy.org/doc/stable/license.html), [SciPy](https://github.com/scipy/scipy/blob/main/LICENSE.txt) and [seaborn](https://github.com/mwaskom/seaborn/blob/master/LICENSE.md) use BSD-style licenses. See also the [Matplotlib license](https://matplotlib.org/stable/project/license.html) and [Pillow license](https://pillow.readthedocs.io/en/stable/about.html#license). |
| FFmpeg and FFprobe | [FFmpeg licensing](https://ffmpeg.org/legal.html) depends on build options, including whether GPL components are enabled. |
| Optional SoundFont playback | [FluidSynth](https://github.com/FluidSynth/fluidsynth/blob/master/LICENSE) (LGPL) and [pyFluidSynth](https://pypi.org/project/pyfluidsynth/) (MIT). |
| Optional narration | [edge-tts](https://github.com/rany2/edge-tts) (LGPLv3), [pydub](https://github.com/jiaaro/pydub) (MIT), and [audioop-lts](https://pypi.org/project/audioop-lts/) (PSF-2.0 on supported Python versions). |

The `edge-tts` client license does not grant permission to use the online
service or redistribute speech recordings. Check the applicable service terms
and obtain permission for your intended use before sharing generated audio.
Alternatively, use your own cleared recording or render with `--no-voiceover`.

The optional Salamander C5 Light SoundFont from HED Sounds is not included.
HED Sounds describes it as free for personal use and prohibits selling or
repackaging it for sale. Do not assume those terms authorize public distribution
of recordings made with it.
See the [SoundFont attribution and source](utils/SALC5-Light-SF-v2_7/README.md).
Before distributing rendered media, check the terms for the samples, voices,
and other assets you used. You can render without a SoundFont using the
built-in additive synthesizer.
