"""Draw profile/city.svg and profile/fish.svg from the live contribution graph.

Usage: GITHUB_TOKEN=... python3 scripts/draw_panels.py
The drawings come from city.py and fish.py, adapted from sudoengineer-resources (see LICENSE-sudoengineer).
"""
import os
from pathlib import Path

import city
import fish

USER = "siliconstardust"

ACCENT = "#5ad1f7"
LEVELS = ["#4b48a0", "#6f66d8", "#6aa0f5", "#5ad1f7"]  # few to many contributions
COLOURS = {
    "#121a46": "#141838", "#0a1230": "#0a0d21", "#05141c": "#060812",  # water
    "#8f9bc4": "#aab2d5", "#5d6890": "#8f95b8",  # captions
}


def draw_fish(weeks, total):
    fish.ACCENT = ACCENT
    fish.CELLS[:] = ["#ffffff"] + LEVELS
    svg = fish.render(weeks, total)
    for old, new in COLOURS.items():
        svg = svg.replace(old, new)
    return svg


if __name__ == "__main__":
    data = fish.fetch(USER, os.environ["GITHUB_TOKEN"])
    out = Path(__file__).resolve().parent.parent / "profile"
    out.mkdir(exist_ok=True)
    (out / "city.svg").write_text(city.render(data), encoding="utf-8")
    (out / "fish.svg").write_text(draw_fish(data["weeks"], data["total"]), encoding="utf-8")
