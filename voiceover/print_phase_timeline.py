# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
Print the exported phase boundaries for aligning narration with the animation.
Export a new timeline after changing the melody, playback speed, or phase settings.

Usage:
    # 1. Regenerate the timeline JSON from the current renderer config
    python poc_helix_unfolding.py --export-timeline

    # 2. Print the formatted reference block
    python voiceover/print_phase_timeline.py
"""

import json
from pathlib import Path

TIMELINE_PATH = Path(__file__).resolve().parent.parent / "output" / "phase_timeline.json"


def format_timestamp(seconds: float) -> str:
    minutes, secs = divmod(seconds, 60)
    return f"{int(minutes)}:{secs:04.1f}"


def main():
    if not TIMELINE_PATH.exists():
        raise SystemExit(
            f"{TIMELINE_PATH} not found. Run "
            "'python poc_helix_unfolding.py --export-timeline' first."
        )
    data = json.loads(TIMELINE_PATH.read_text(encoding="utf-8"))
    print(
        f"Full-render timing reference "
        f"(SLOWDOWN = {data['slowdown']}x, FPS = {data['fps']}):"
    )
    name_width = max(len(p["name"]) for p in data["phases"])
    for phase in data["phases"]:
        start = format_timestamp(phase["start_s"])
        end = format_timestamp(phase["end_s"])
        print(f"  Phase {phase['name']:<{name_width}} ({start} - {end})  {phase['description']}")


if __name__ == "__main__":
    main()
