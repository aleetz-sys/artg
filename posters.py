"""A series of procedural screen prints. No external images required."""

import cv2 as cv
import numpy as np

# Paper, shadow, midtone, highlight and sun. Hex values are RGB.
PALETTES = [
    ("FFE8C5", "240D3D", "9C236D", "FF683E", "FFE758"),
    ("CCF5FA", "061F50", "1550EC", "00DBEA", "FDFFC2"),
    ("FFFBE3", "152923", "197264", "91BD87", "FF5133"),
    ("FBAABC", "150829", "5723C8", "AD83FA", "FCF4E0"),
    ("F4E9D1", "121716", "656749", "D6EF34", "FE4E15"),
    ("FCD098", "31092A", "CE1930", "FA6D25", "FFEE9B"),
]


def ramp(t, colors):
    """Use a small colour lookup table to shade a 2D array."""
    palette = np.uint8([list(bytes.fromhex(c))[::-1] for c in colors])
    lut = cv.resize(palette[None], (256, 1), interpolation=cv.INTER_LINEAR)[0]
    return lut[np.uint8(np.clip(255 * t, 0, 255))]


def landscape(x, y, rng, palette):
    paper, shadow, mid, light, sun = palette
    image = ramp(y * 1.18, [mid, light, paper, paper])
    cx, cy = rng.uniform(0.27, 0.73), rng.uniform(0.28, 0.46)
    radius = rng.uniform(0.16, 0.29)
    disk = np.hypot((x - cx) * 0.75, y - cy) < radius
    image[disk] = list(bytes.fromhex(sun))[::-1]
    # Build successively darker mountain ridges from octave noise.
    for i in range(7):
        line = np.full((1, x.shape[1]), 0.48 + i * 0.076, np.float32)
        for width in [4, 8, 16, 32, 64, 128, 256, 512]:
            noise = rng.normal(size=(1, width)).astype(np.float32)
            line += cv.resize(noise, line.shape[::-1], interpolation=cv.INTER_CUBIC) * (
                0.25 / width
            )
        z = y - line
        shade = 0.84 - 0.125 * i - z * 1.12
        layer = ramp(shade, [shadow, mid, light, paper])
        np.copyto(image, layer, where=(z >= 0)[..., None])
    return image


def orbits(x, y, rng, palette):
    paper, shadow, mid, light, sun = palette
    image = ramp(0.18 + 0.72 * y, [shadow, shadow, mid])
    angle = rng.uniform(-1.3, 1.3)
    u, v = (x - 0.5) * 1.5, (y - 0.5) * 2
    a = u * np.cos(angle) - v * np.sin(angle)
    b = v * np.cos(angle) + u * np.sin(angle)
    # A lit sphere occludes the far half of the rings.
    r = np.hypot(a, b)
    normal = np.sqrt(np.maximum(0, 1 - (r / 0.46) ** 2))
    sphere = ramp(
        0.19 + normal * 0.58 - 0.94 * v + u * 0.32, [shadow, mid, light, sun, paper]
    )
    np.copyto(image, sphere, where=(r < 0.46)[..., None])
    radius = np.hypot(a, b * rng.uniform(2.4, 4))
    bands = np.sin(radius * 154 + np.cos(radius * 20) * 2.4)
    rings = ramp(0.47 + 0.33 * bands + a * 0.26, [mid, light, paper, sun])
    visible = (radius > 0.56) & (radius < 1.12) & ((r >= 0.46) | (b > 0))
    np.copyto(image, rings, where=visible[..., None])
    return image


def folds(x, y, rng, palette):
    paper, shadow, mid, light, sun = palette
    turn = rng.uniform(-0.9, 0.9)
    u = x + turn * y + rng.uniform(-0.4, 0.4)
    v = y - 0.5 * turn * x
    for i in range(3):
        u += (0.24 / (i + 1)) * np.sin(v * (i + 1) * 4.7 + rng.uniform(0, 6))
        v += (0.18 / (i + 1)) * np.cos(u * (i + 1) * 4.2 + rng.uniform(0, 6))
    t = np.mod(3.5 * v + 1.4 * u, 1.0)
    return ramp(t, [shadow, mid, light, paper, sun, mid, shadow])


def poster(index, seed=17):
    rng = np.random.default_rng(seed + index)
    palette = PALETTES[(5 * index + index // 3) % len(PALETTES)]
    y, x = np.mgrid[0:960, 0:720].astype(np.float32)
    y /= 960
    x /= 720
    draw = (landscape, folds, orbits)[index % 3]
    image = draw(x, y, rng, palette)
    noise = rng.normal(0, 6.3, x.shape).astype(np.int16)
    return cv.add(image, cv.merge([noise] * 3), dtype=cv.CV_8U)
