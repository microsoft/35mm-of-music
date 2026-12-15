// Copyright (c) Microsoft Corporation.
// Licensed under the MIT License.

"use strict";

// Clip files, start offsets and musical cue times come from media/manifest.js, which
// scripts/build_demo_booth.py writes after rendering. See demo_booth/README.md.
const manifest = window.BOOTH_MANIFEST?.clips || {};
const DECORATIONS = window.BOOTH_SETTINGS?.decorations !== false;
const labels = {
  film: { title: "The Full Film", kind: "ASA Gallery of Acoustics 2026 / With narration" },
  bach: { title: "Bach Prelude", kind: "Let's Dance! / Dancing curves" },
  jingle: { title: "Jingle Bells", kind: "Let's Dance! / Dancing curves" },
  parade: { title: "Pocket Parade", kind: "Let's Dance! / Dancing curves" },
};
const clips = Object.fromEntries(
  Object.entries(labels).map(([key, label]) => [key, { ...label, ...manifest[key] }]),
);
const cue = (key, name, fallback) => manifest[key]?.cues?.[name] ?? fallback;
if (!DECORATIONS) document.body.classList.add("plain");

const gallery = document.getElementById("gallery");
const playerView = document.getElementById("player-view");
const video = document.getElementById("video");
const playPause = document.getElementById("play-pause");
const volume = document.getElementById("volume");
const volumeValue = document.getElementById("volume-value");
const speed = document.getElementById("speed");
const speedValue = document.getElementById("speed-value");
const errorMessage = document.getElementById("playback-error");
const playbackStatus = document.getElementById("playback-status");
const captionsButton = document.getElementById("captions");
const festive = document.getElementById("festive");
const toyparade = document.getElementById("toyparade");
// Pocket Parade: confetti bursts as the melody ends.
const PARADE_CONFETTI_START = cue("parade", "melody_end", 41.9);
const PARADE_CONFETTI_END = PARADE_CONFETTI_START + 3.5;

// Lullaby-style twinkles: a few stars stay put, mostly in the top band, and softly flicker.
const twinkleZones = [
  [2, 98, 2, 30],   // top band: x from, x to, y from, y to (% of the stage)
  [1, 14, 30, 48],  // upper left margin
  [86, 99, 30, 48], // upper right margin
];
const TWINKLE_COUNT = 14;
for (let i = 0; i < TWINKLE_COUNT; i += 1) {
  const item = document.createElement("i");
  // Every 5th star goes to a side margin; the rest twinkle across the top.
  const zone = i % 5 === 4 ? twinkleZones[1 + ((i / 5) | 0) % 2] : twinkleZones[0];
  const [x0, x1, y0, y1] = zone;
  item.textContent = i % 2 === 0 ? "⭐" : "✨";
  item.style.left = `${x0 + Math.random() * (x1 - x0)}%`;
  item.style.top = `${y0 + Math.random() * (y1 - y0)}%`;
  item.style.fontSize = `${12 + Math.random() * 14}px`;
  const cycle = 2.2 + Math.random() * 3;
  item.style.animationDuration = `${cycle}s`;
  item.style.animationDelay = `${-Math.random() * cycle}s`;
  toyparade.querySelector(".sky").append(item);
}
const confettiColors = ["#f6cf85", "#f3b3c8", "#a7dfd4", "#7aa2ff", "#ff7a7a", "#b6f08a"];
for (let i = 0; i < 60; i += 1) {
  const bit = document.createElement("i");
  bit.style.left = `${40 + Math.random() * 20}%`;
  bit.style.background = confettiColors[i % confettiColors.length];
  bit.style.setProperty("--dx", `${(Math.random() - 0.5) * 900}px`);
  bit.style.setProperty("--up", `${-40 - Math.random() * 120}px`);
  bit.style.setProperty("--spin", `${(Math.random() - 0.5) * 1440}deg`);
  bit.style.animationDelay = `${Math.random() * 0.25}s`;
  toyparade.querySelector(".confetti").append(bit);
}

function updateToyParade() {
  const t = video.currentTime;
  toyparade.classList.toggle("burst", currentClip === "parade" && t >= PARADE_CONFETTI_START && t < PARADE_CONFETTI_END);
}
const greeting = document.getElementById("greeting");
const GREETING_SECONDS = 7;
let greetingTimer = null;

function hideGreeting() {
  clearTimeout(greetingTimer);
  greetingTimer = null;
  greeting.hidden = true;
  snow.classList.remove("ending");
}

function showGreeting() {
  greeting.hidden = false;
  festive.hidden = true;
  snow.classList.add("on", "ending");
  snow.classList.remove("paused");
  greetingTimer = setTimeout(() => {
    if (loopOn) restartClip();
    else goHome("Happy Holidays! Choose another clip to keep exploring!");
  }, GREETING_SECONDS * 1000);
}

// Loop mode (attract mode): off on every page load; when on, clips restart instead of returning home.
let loopOn = false;
const loopButton = document.getElementById("loop");

function updateLoopButton() {
  // The label stays "Loop"; the highlighted (pressed) style shows when it is on.
  loopButton.setAttribute("aria-pressed", String(loopOn));
}

function restartClip() {
  if (!currentClip) return;
  video.currentTime = clips[currentClip].start || 0;
  resetFestive();
  playVideo();
}
const pianist = document.getElementById("pianist");
const snow = document.getElementById("snow");
// Jingle Bells: snow starts just before the chorus ("Jingle bells, jingle bells...").
const SNOW_START = cue("jingle", "chorus", 31.7) - 0.15;

for (let i = 0; i < 70; i += 1) {
  const flake = document.createElement("i");
  const size = 3 + Math.random() * 6;
  if (i % 7 === 0) {
    flake.className = "flake";
    flake.textContent = "❄";
    flake.style.fontSize = `${14 + Math.random() * 14}px`;
  } else {
    flake.style.width = `${size}px`;
    flake.style.height = `${size}px`;
  }
  const fall = 7 + Math.random() * 8;
  flake.style.left = `${Math.random() * 100}%`;
  flake.style.opacity = String(0.45 + Math.random() * 0.5);
  flake.style.animationDuration = `${fall}s, ${2 + Math.random() * 2.5}s`;
  // Negative delays spread flakes over the whole frame as soon as the snow appears.
  flake.style.animationDelay = `${-Math.random() * fall}s, ${-Math.random() * 3}s`;
  snow.append(flake);
}

function updateSnow() {
  snow.classList.toggle("on", currentClip === "jingle" && video.currentTime >= SNOW_START);
  snow.classList.toggle("focus", currentClip === "jingle" && secondSleighOnScreen());
}

// The parade's 6th item (second sleigh) crosses during 36-42.7 s of its 42 s cycle.
const PARADE_CYCLE_MS = 42000;
const SECOND_SLEIGH_MS = [36000, 43200];

function secondSleighOnScreen() {
  if (festive.hidden) return false;
  const anim = festive.children[5]?.getAnimations().find((a) => a.animationName === "festive-cross");
  const t = anim?.currentTime;
  if (typeof t !== "number" || t < SECOND_SLEIGH_MS[0]) return false;
  const inCycle = (t - SECOND_SLEIGH_MS[0]) % PARADE_CYCLE_MS;
  return inCycle < SECOND_SLEIGH_MS[1] - SECOND_SLEIGH_MS[0];
}

// Bach: the pianist enters as the first note plays, slows down for the sparse finale after the
// last melody note, and rests once the final note has rung.
const BACH_PIANIST_IN = cue("bach", "first_note", 11.2) + 0.3;
const BACH_OUTRO_START = cue("bach", "final_note", 34.7) - 0.2;
const BACH_REST_START = cue("bach", "last_note_start", 41.4) + 1.1;

function updatePianist() {
  const t = video.currentTime;
  pianist.classList.toggle("shown", currentClip === "bach" && t >= BACH_PIANIST_IN);
  pianist.classList.toggle("outro", currentClip === "bach" && t >= BACH_OUTRO_START && t < BACH_REST_START);
  pianist.classList.toggle("rest", currentClip === "bach" && t >= BACH_REST_START);
}

function updateScenes() {
  updateSnow();
  updatePianist();
  updateToyParade();
}

// Restarts the Jingle Bells icon parade from the first icon (re-showing restarts CSS animations).
function resetFestive() {
  hideGreeting();
  festive.hidden = true;
  festive.classList.add("paused");
  snow.classList.add("paused");
  snow.classList.remove("on");
  void festive.offsetWidth;
  festive.hidden = !DECORATIONS || currentClip !== "jingle";
  snow.hidden = !DECORATIONS || currentClip !== "jingle";
  pianist.hidden = !DECORATIONS || currentClip !== "bach";
  pianist.classList.add("paused");
  pianist.classList.remove("outro", "rest", "shown");
  toyparade.hidden = true;
  toyparade.classList.add("paused");
  toyparade.classList.remove("burst");
  void toyparade.offsetWidth;
  toyparade.hidden = !DECORATIONS || currentClip !== "parade";
}
let captionsOn = true;
let currentClip = null;

const captionTrack = video.addTextTrack("captions", "English", "en");
for (const [start, end, text] of window.BOOTH_CAPTIONS?.film || []) {
  captionTrack.addCue(new VTTCue(start, end, text));
}

const captionCount = (window.BOOTH_CAPTIONS?.film || []).length;
const ccOverlay = document.getElementById("cc");

// Captions are drawn in our own overlay at a fixed spot above the control bar. The browser's
// built-in rendering anchors them to the video box (which includes letterbox bars) and moves
// them under/around its control bar, so the same caption appeared at different heights.
function renderCaption() {
  const cue = captionTrack.mode === "hidden" ? captionTrack.activeCues?.[0] : null;
  ccOverlay.textContent = cue ? cue.text : "";
  ccOverlay.hidden = !cue;
}
captionTrack.addEventListener("cuechange", renderCaption);

// Approximate when the video's built-in control bar is showing (it appears on pointer movement
// and while paused, and hides ~3 s after the pointer goes idle) so captions can step above it.
const ccStage = document.querySelector(".stage");
let controlsTimer = null;
function updateControlsUp() {
  ccStage.classList.toggle("controls-up", video.paused || controlsTimer !== null);
}
ccStage.addEventListener("pointermove", () => {
  clearTimeout(controlsTimer);
  controlsTimer = setTimeout(() => { controlsTimer = null; updateControlsUp(); }, 2800);
  updateControlsUp();
});
ccStage.addEventListener("pointerleave", () => {
  clearTimeout(controlsTimer);
  controlsTimer = null;
  updateControlsUp();
});
video.addEventListener("play", updateControlsUp);
video.addEventListener("pause", updateControlsUp);

function updateCaptions() {
  // TextTrack.cues is null while a track is disabled, so use the source cue count.
  const available = currentClip === "film" && captionCount > 0;
  captionsButton.hidden = !available;
  captionsButton.textContent = captionsOn ? "CC on" : "CC off";
  captionsButton.setAttribute("aria-pressed", String(captionsOn));
  captionTrack.mode = available && captionsOn ? "hidden" : "disabled";
  renderCaption();
}
let lastCard = null;
let selection = 0;

video.volume = Number(volume.value);

function showPlaybackError(message) {
  errorMessage.textContent = message;
  errorMessage.hidden = false;
  playbackStatus.textContent = "";
}

async function playVideo() {
  const attempt = selection;
  try {
    await video.play();
  } catch (error) {
    // Changing clips or going home deliberately interrupts a pending play request.
    if (attempt !== selection) return;
    if (error.name === "NotAllowedError") {
      playbackStatus.textContent = "Press Play to start the sound and video.";
    } else if (error.name !== "AbortError") {
      showPlaybackError("This clip could not start. Return to the gallery and try again. If it still fails, please ask the booth presenter.");
      console.error("Booth playback failed:", error);
    } else {
      playbackStatus.textContent = "Playback was interrupted. Press Play to continue.";
    }
  }
}

function openClip(key, card) {
  const clip = clips[key];
  selection += 1;
  video.pause();
  currentClip = key;
  lastCard = card;
  errorMessage.hidden = true;
  errorMessage.textContent = "";
  playbackStatus.textContent = "Loading your clip...";
  document.getElementById("gallery-status").textContent = "";
  document.getElementById("player-title").textContent = clip.title;
  document.getElementById("player-kind").textContent = clip.kind;
  video.setAttribute("aria-label", clip.title);
  // The dance clips are silent for ~11 s; the media fragment starts playback just before the first note.
  video.src = clip.start ? `media/${clip.file}#t=${clip.start}` : `media/${clip.file}`;
  updateCaptions();
  resetFestive();
  speed.value = "1";
  applySpeed();
  video.poster = `media/${key}.jpg`;
  gallery.hidden = true;
  playerView.hidden = false;
  document.body.classList.add("playing");
  document.getElementById("player-title").focus();
  playVideo();
}

function goHome(message = "") {
  selection += 1;
  hideGreeting();
  loopOn = false;
  updateLoopButton();
  if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
  video.pause();
  video.removeAttribute("src");
  video.load();
  currentClip = null;
  playerView.hidden = true;
  document.body.classList.remove("playing");
  gallery.hidden = false;
  document.getElementById("gallery-status").textContent = message;
  (lastCard || document.getElementById("gallery-title")).focus();
}

document.querySelectorAll("[data-clip]").forEach((card) => {
  const clip = clips[card.dataset.clip];
  if (!clip?.file) {
    card.disabled = true;
    return;
  }
  const playable = clip.duration - (clip.start || 0);
  card.querySelector("[data-duration]").textContent =
    `${Math.floor(playable / 60)}:${String(Math.floor(playable % 60)).padStart(2, "0")}`;
  card.addEventListener("click", () => openClip(card.dataset.clip, card));
});
if (!Object.keys(manifest).length) {
  document.getElementById("gallery-status").textContent =
    "The booth videos have not been built yet. Run: python scripts/build_demo_booth.py (see demo_booth/README.md).";
}
document.getElementById("back").addEventListener("click", () => goHome());
document.getElementById("back-bottom").addEventListener("click", () => goHome());
loopButton.addEventListener("click", () => {
  loopOn = !loopOn;
  updateLoopButton();
});
playPause.addEventListener("click", () => {
  if (video.ended || !greeting.hidden) {
    // Playing again after the end restarts at the clip's start, not at 0 s.
    video.currentTime = clips[currentClip].start || 0;
    resetFestive();
    playVideo();
  } else if (video.paused) playVideo();
  else video.pause();
});
document.getElementById("replay").addEventListener("click", () => {
  if (video.readyState < 1) {
    playbackStatus.textContent = "The clip is still loading. Please wait, or return to the gallery.";
    return;
  }
  video.currentTime = clips[currentClip].start || 0;
  resetFestive();
  playVideo();
});
volume.addEventListener("input", () => {
  video.volume = Number(volume.value);
  video.muted = video.volume === 0;
});
function applySpeed() {
  video.preservesPitch = true;
  video.playbackRate = Number(speed.value);
  speedValue.value = `${Number(speed.value).toFixed(1)}×`;
}
speed.addEventListener("input", applySpeed);
captionsButton.addEventListener("click", () => {
  captionsOn = !captionsOn;
  updateCaptions();
});
// Loading a new source resets playbackRate, so re-apply the selected speed.
video.addEventListener("loadedmetadata", applySpeed);
video.addEventListener("volumechange", () => {
  const level = video.muted ? 0 : video.volume;
  volume.value = String(level);
  volumeValue.value = `${Math.round(level * 100)}%`;
});
video.addEventListener("play", () => {
  playPause.textContent = "⏸ Pause";
  errorMessage.hidden = true;
});
video.addEventListener("playing", () => {
  playbackStatus.textContent = "";
  festive.classList.remove("paused");
  snow.classList.remove("paused");
  pianist.classList.remove("paused");
  toyparade.classList.remove("paused");
});
video.addEventListener("pause", () => {
  playPause.textContent = "▶ Play";
  festive.classList.add("paused");
  snow.classList.add("paused");
  pianist.classList.add("paused");
  toyparade.classList.add("paused");
});
video.addEventListener("timeupdate", updateScenes);
video.addEventListener("seeked", updateScenes);
video.addEventListener("waiting", () => {
  if (currentClip) playbackStatus.textContent = "Loading your clip...";
});
video.addEventListener("loadedmetadata", () => {
  if (!currentClip || !Number.isFinite(video.duration)) return;
  const playable = video.duration - (clips[currentClip].start || 0);
  const minutes = Math.floor(playable / 60);
  const seconds = Math.floor(playable % 60).toString().padStart(2, "0");
  document.querySelector(`[data-duration="${currentClip}"]`).textContent = `${minutes}:${seconds}`;
});
video.addEventListener("ended", () => {
  if (currentClip === "jingle" && DECORATIONS) showGreeting();
  else if (currentClip && loopOn) restartClip();
  else if (currentClip) goHome(`That was ${clips[currentClip].title}. Choose another clip to keep exploring!`);
});
video.addEventListener("error", () => {
  if (!currentClip) return;
  showPlaybackError("This clip is missing or could not be played. Please ask the booth presenter to check the media folder. You can return to the gallery and choose another clip.");
  console.error("Booth media error:", video.error);
});

const stage = document.querySelector(".stage");

// Pin the parade overlays to the video picture (not the whole stage), so they keep their place in
// the empty band under the title even when the video is letterboxed, e.g. in fullscreen.
function fitOverlaysToPicture() {
  const s = stage.getBoundingClientRect(), r = video.getBoundingClientRect();
  const vw = video.videoWidth || 3120, vh = video.videoHeight || 1440;
  const scale = Math.min(r.width / vw, r.height / vh);
  const w = vw * scale, h = vh * scale;
  for (const el of [festive, toyparade]) {
    Object.assign(el.style, {
      inset: "auto",
      left: `${r.left - s.left + (r.width - w) / 2}px`,
      top: `${r.top - s.top + (r.height - h) / 2}px`,
      width: `${w}px`,
      height: `${h}px`,
    });
  }
}
new ResizeObserver(fitOverlaysToPicture).observe(video);
video.addEventListener("loadedmetadata", fitOverlaysToPicture);
video.addEventListener("play", fitOverlaysToPicture);
document.addEventListener("fullscreenchange", () => requestAnimationFrame(fitOverlaysToPicture));
const fullscreenButton = document.getElementById("fullscreen");

// The video's built-in fullscreen shows only the <video>, hiding the overlays, and Edge doesn't
// pass clicks on that icon to the page, so it is disabled (controlslist) in favour of this button,
// which fullscreens the whole stage (video + overlays).
async function toggleStageFullscreen() {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await stage.requestFullscreen();
  } catch (error) {
    playbackStatus.textContent = "Fullscreen is unavailable here. Press F11 for browser fullscreen instead.";
    console.error("Booth fullscreen failed:", error);
  }
}

fullscreenButton.addEventListener("click", toggleStageFullscreen);
video.addEventListener("dblclick", (event) => {
  event.preventDefault();
  toggleStageFullscreen();
});
document.addEventListener("fullscreenchange", () => {
  fullscreenButton.textContent = document.fullscreenElement ? "⛶ Exit fullscreen" : "⛶ Fullscreen";
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && !playerView.hidden && !document.fullscreenElement) goHome();
});
