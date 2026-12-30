"""Read the remix settings once, when the renderer starts."""

import json
from pathlib import Path

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parent
config = json.loads((ROOT / "scene.json").read_text(encoding="utf-8"))
# These four lines have precisely drawn outlines, including intermediate frames.
# Each replacement uses its own live layout, leaving the other tracks intact.
ORIGINAL_TEXT = {
    "opening": "Imagine to have all your tool",
    "prompt": "Create a neo goth model for a clothing brand.",
    "status": "Asian neo goth model portrait",
    "tagline": "The AI powered platform for modern creatives",
}


def changed(name):
    return config[name] != ORIGINAL_TEXT[name]


media = ROOT / config["media"]
files = sorted(
    (p for p in media.glob("*") if p.is_file() and not p.name.startswith(".")),
    key=lambda p: p.name.casefold(),
)
images = [p for p in files if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}]
audio = next(
    (p for p in files if p.suffix.lower() in {".wav", ".m4a", ".mp3", ".flac", ".aac"}),
    None,
)


def color(key):
    rgb = bytes.fromhex(config[key].removeprefix("#"))
    if len(rgb) != 3:
        raise ValueError(f"{key} must have six hex digits")
    return tuple(rgb[::-1])


def typeset(text, width, height, align="center", count=None):
    """Set a line at a stable size. A typed prefix uses the full line's metrics."""
    # Supersample short UI labels for smooth, light strokes.
    ss = 2 if height < 160 else 1
    w, h = width * ss, height * ss
    font = cv.FONT_HERSHEY_SIMPLEX
    (tw, th), desc = cv.getTextSize(text, font, 3, 5)
    size = min((w - 4) / tw, (h - 4) / (th + desc)) * 3
    pen = max(1, round(1.05 * size))
    (tw, th), desc = cv.getTextSize(text, font, size, pen)
    x = (w - tw) // 2 if align == "center" else 1
    canvas = np.zeros((h, w), np.uint8)
    cv.putText(
        canvas,
        text[:count],
        (x, (h + th - desc) // 2),
        font,
        size,
        255,
        pen,
        cv.LINE_AA,
    )
    return (
        cv.resize(canvas, (width, height), interpolation=cv.INTER_AREA)
        if ss > 1
        else canvas
    )
