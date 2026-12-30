"""Loading typesetting and the abstract dot-matrix buildup."""

import json
import math

from shared import art, cv, data, ease, ink, key, layout, np, solid

moves = json.loads((art / "heading.json").read_text())
track = json.loads((art / "progress.json").read_text())


def progress(n):
    a = solid()
    if n < 375:
        if n >= 358:
            layout(a, "Build", moves[str(n)], 470, c=data("progress")[str(n)])
        return a
    x, y, _ = track[str(n)]
    layout(a, "heading", x, y)
    # vertical rule lengthens as the rows scroll upwards
    cv.line(
        a,
        (235, max(211, y + 100)),
        (235, int(key(n, {375: 850, 418: 850}))),
        (135, 135, 135),
        1,
        cv.LINE_AA,
    )
    v = np.arange(204)
    value = (139 + 40 * np.sin(0.032 * v + 0.27 * (n - 375))).astype("uint8")
    layout(a, "working", 180, 875, c=np.tile(value[None, :, None], (1, 1, 3)))
    delta = y - 84
    for i, (name, start, x, top, u, accent) in enumerate(
        [
            ("processing", 380, 364, 193, 632, (222, 28, 229)),
            ("generating", 388, 364, 354, 632, (245, 164, 92)),
            ("image", 395, 364, 511, 522, (56, 198, 246)),
            ("assemble", 405, 429, 683, 669, (48, 54, 211)),
        ]
    ):
        if n < start:
            continue
        if i < 3:
            layout(a, "icon" + str(i), 291, top + delta, c=accent)
        colour = key(n, {start: accent, start + 3: accent, start + 8: ink})
        layout(a, name, x, top + delta, c=colour)
        layout(a, "details", u, top + delta, c=(173, 173, 173))
    return a


def dots(n):
    # Use the same distribution of coloured dots. The last pattern is a field of
    # chromatic light rather than a portrait. Hold the photographs as separate cuts.
    p = solid()
    masks = data("dots")
    d = masks[str(min(n, 436))]
    step = 32.76 - (n - 426) * 0.024
    for i in range(29):
        for j in range(22):
            x = 959.5 + (j - 10.5) * step
            y = 535 + (i - 14) * step
            c = d[i, j]
            if n < 436 and np.abs(np.float32(c) - 231).max() < 12:
                continue
            if n >= 433:
                if np.abs(np.float32(c) - 231).max() < 12 and n < 438:
                    continue
                u = (
                    math.sin(i * 0.22 + j * 0.38) + math.sin(0.69 * j - 0.14 * i)
                ) * 0.24 + 0.5
                hue = np.array([146 + 88 * u, 84 + 118 * u, 186 + 55 * u])
                c = np.float32(c) * (1 - ease(n, 431, 436)) + hue * ease(n, 431, 436)
                c = np.float32(c) * (1 - ease(n, 436, 442)) + np.array(
                    [60 + 96 * u, 34 + 63 * u, 73 + 45 * u]
                ) * ease(n, 436, 442)
            r = 16.1 if n < 439 else 16.2 + 1.6 * (n - 439)
            cv.circle(
                p,
                (round(x * 16), round(y * 16)),
                round(r * 16),
                tuple(map(int, c)),
                -1,
                cv.LINE_AA,
                4,
            )
    return p
