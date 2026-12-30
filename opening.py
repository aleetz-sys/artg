"""Glass refraction, staircase matte and the title sequence."""

import json
import math
from itertools import pairwise

from editions import crop, still
from shared import (
    H,
    W,
    art,
    cv,
    data,
    ease,
    ink,
    key,
    layout,
    letter,
    lru_cache,
    mix,
    np,
    scale,
    solid,
)

lines = json.loads((art / "strips.json").read_text())
nodes = json.loads((art / "nodes.json").read_text())
titles = json.loads((art / "credits.json").read_text())


def handles(a, n):
    for x, y, w, h in nodes.get(str(n), []):
        a[y : y + h, x : x + w] = ink if n < 200 else (29, 18, 30)


@lru_cache(None)
def thumbnail(i):
    # Source dimensions before the three in-line prints scale up and settle.
    w, h = (
        (46, 46),
        (47, 47),
        (78, 79),
        (80, 80),
        (46, 46),
        (47, 47),
        (79, 80),
        (46, 46),
    )[i]
    return scale(crop(still(i), 1), w, h, cv.INTER_AREA)


def opening(n):
    if n <= 86:
        values = data("silhouette")
        edges = [0] + lines[str(n)] + [H]
        pic = solid()
        for i, (top, r) in enumerate(pairwise(edges)):
            pic[top:r] = scale(values[f"{n}-{i}bg"], W, r - top)
            pic[top:r, 295:1625] = scale(values[f"{n}-{i}"], 1330, r - top)
            if n >= 63:
                pic[top:r, :295] = pic[top:r, 295:296]
                pic[top:r, 1625:] = pic[top:r, 1624:1625]
            if top > 0:
                pic[top - 1 : top + 2] = cv.addWeighted(
                    pic[top - 1 : top + 2], 0.54, solid(W, 3, (255, 255, 255)), 0.46, 0
                )
        if n >= 13 and n < 75:
            color = data("wave").get(str(n), [255] * 3)
            layout(pic, "Imagine", 505, 487, c=color)
        if n >= 63:
            cells = data("tiles")[str(n)]
            xx = np.rint(np.arange(50) * W / 49).astype(int)
            yy = np.rint(np.arange(48) * H / 47).astype(int)
            for y, x in zip(*np.where(cells.max(axis=2) > 0)):
                pic[yy[y] : yy[y + 1], xx[x] : xx[x + 1]] = cells[y, x]
    else:
        pic = solid()
    if n >= 74:
        handles(pic, n)
        if str(n) in titles:
            opacity = float(1 - np.clip((n - 145) / 7.6, 0, 1))
            shrink = 1 - 0.069 * ease(n, 143, 153)
            z = titles[str(n)]
            for name, x in z.items():
                c = ink
                if name in ["intro", "ducing"]:
                    c = tuple(
                        key(
                            n,
                            {
                                117: [93, 35, 162],
                                122: [80, 20, 129],
                                129: [48, 18, 65],
                                136: [20, 15, 20],
                            },
                        )
                    )
                if (name == "left" and n < 80) or (name == "right" and n < 78):
                    c = (94, 38, 161)
                w = letter(name).shape[1]
                layout(
                    pic,
                    name,
                    x,
                    484 + round(54 * (1 - shrink)),
                    round(w * shrink),
                    c=c,
                    alpha=opacity,
                )
            if n >= 117:
                p = key(
                    n,
                    {
                        117: [895, 6, 0, 0],
                        120: [854, 38, 20, 0],
                        124: [838, 46, 65, 0],
                        125: [837, 47, 73, 9],
                        130: [833, 48, 79, 41],
                        136: [832, 48, 81, 48],
                        145: [834, 48, 80, 48],
                        152: [840, 42, 73, 43],
                    },
                )
                for j, (sx, sy) in enumerate([(p[0], 534), (926, 533), (999, 534)]):
                    d = round(p[j + 1])
                    if d <= 0:
                        continue
                    x = round(
                        sx if j == 0 else (p[0] + p[1] + 4 if j == 1 else sx - d / 2)
                    )
                    y = round(sy - d / 2)
                    # First the left and middle images change, then all three.
                    index = (
                        (0 if n < 127 else 1, 2 if n < 132 else 3, 4)[j]
                        if n < 140
                        else 5 + j
                    )
                    layer = scale(thumbnail(index), d, d)
                    pic[y : y + d, x : x + d] = mix(
                        pic[y : y + d, x : x + d], layer, opacity
                    )
                # Opposing thin arrows travel out from the word.
                x = key(
                    n,
                    {
                        117: 523,
                        118: 496,
                        120: 418,
                        123: 379,
                        126: 363,
                        131: 340,
                        137: 318,
                    },
                )
                for sign in (-1, 1):
                    cx = float(x if sign == -1 else W - x)
                    a = pic.copy()
                    for dy in [-1, 1]:
                        arr = [
                            (
                                round(cx - sign * 32 + sign * 20 * math.cos(t)),
                                round(536 + dy * 35 * math.sin(t)),
                            )
                            for t in np.linspace(0, math.pi / 2, 24)
                        ]
                        cv.polylines(
                            a, [np.int32(arr)], False, (194, 201, 227), 4, cv.LINE_AA
                        )
                    cv.line(
                        a,
                        (round(cx - 46), 536),
                        (round(cx + 46), 536),
                        (194, 201, 227),
                        4,
                        cv.LINE_AA,
                    )
                    pic = mix(pic, a, 0.88 * (1 - ease(n, 124, 138)))
    return pic
