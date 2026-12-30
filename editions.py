"""Make the photographic inserts as discrete, static editorial cuts."""

from posters import poster
from scene import config, images
from shared import cv, layout, lru_cache, mix, np, plane, project, rect, solid

# Frames at which each card appears. The two closing images follow these 28.
cues = [
    442,
    453,
    460,
    470,
    477,
    483,
    490,
    502,
    510,
    514,
    518,
    520,
    527,
    535,
    539,
    543,
    547,
    550,
    553,
    559,
    563,
    567,
    570,
    574,
    577,
    580,
    584,
    585,
]


def focus_for(index):
    return config["focus"].get(str(index + 1), [0.5, 0.5])


def crop(a, ratio, focus=0.5, cy=0.5):
    h, w = a.shape[:2]
    box_w = max(1, min(w, round(h * ratio)))
    box_h = max(1, min(h, round(w / ratio)))
    left = max(0, min(w - box_w, round(w * focus - box_w * 0.5)))
    t = max(0, min(h - box_h, round(h * cy - box_h * 0.5)))
    return np.ascontiguousarray(a[t : t + box_h, left : left + box_w])


@lru_cache(None)
def still(i):
    if not images:
        return poster(i, config["seed"])
    path = images[i % len(images)]
    a = cv.imread(str(path), cv.IMREAD_COLOR)
    if a is None:
        raise ValueError(f"Unable to read image {path}")
    if max(a.shape[:2]) > 2000:
        scale = 2000 / max(a.shape[:2])
        a = cv.resize(a, None, fx=scale, fy=scale, interpolation=cv.INTER_AREA)
    return a


def card(a, number, q, edge=True):
    patch = crop(still(number), 0.75, *focus_for(number))
    project(a, patch, q, edge)


def cut_at(n):
    return max(i for i, e in enumerate(cues) if e <= n)


def sidecar(a, center, h, ystart, slant=0):
    w = round(h * 0.70)
    x = center - w // 2
    r = x + w
    return plane(x, r, ystart, ystart + slant, ystart + h - slant, ystart + h)


def paper_stack(p, x, y, w, h, depth, k):
    for j in range(depth, 0, -1):
        d = 1 - 0.075 * j
        v = y + round((h - h * d) * 0.5)
        left = x - 18 * j
        fill = crop(still(k - j), 0.75, *focus_for(k - j))
        fill = mix(fill, solid(fill.shape[1], fill.shape[0]), 0.21 + j * 0.04)
        project(
            p,
            fill,
            plane(left, left + round(w * d), v, v + 18, v + h * d - 18, v + h * d),
            True,
        )


def insert(k):
    # Each composition is held unchanged for its entire shot.
    a = solid()
    if k < 12:
        size = [598, 478, 519, 487, 453, 480, 500, 473, 440, 436, 449, 431][k]
        x = round(960 - size * 0.51)
        r = x + size
        top = round(540 - size * 0.68)
        if k >= 8:
            top -= [10, 47, 50, 54][k - 8]
        slant = [0, 0, 4, 26, 38, 42, 45, 43, 38, 34, 32, 31][k]
        if k > 2:
            paper_stack(a, x, top + 30, size, round(size * 1.25), min(k - 2, 5), k)
        card(
            a,
            k,
            plane(x, r, top, top + slant, top + size * 1.36 - slant, top + size * 1.36),
        )
    elif k < 18:
        # Offset, overlapping contact prints.
        if k < 15:
            card(a, 11, sidecar(a, 650, 622, 264, 22))
            card(a, 12, sidecar(a, 976, 592, 162, 28))
            if k >= 13:
                card(a, 13, sidecar(a, 1300, 550, 288, 18))
            if k >= 14:
                card(a, 14, sidecar(a, 1532, 506, 185, 17))
        else:
            card(a, 10, sidecar(a, 90, 492, 371, 14))
            card(a, 11, sidecar(a, 299, 539, 223, 13))
            card(a, 12, sidecar(a, 520, 512, 363, 18))
            card(a, 15, sidecar(a, 730, 542, 263, 18))
            if k >= 16:
                card(a, 16, sidecar(a, 1000, 550, 184, 19))
            if k >= 17:
                card(a, 17, sidecar(a, 1251, 561, 356, 16))
    elif k < 27:
        # Assemble two held contact sheets. The front photograph cuts with the clicks.
        if k < 22:
            for j, (cx, y, h) in enumerate(
                [
                    (15, 288, 435),
                    (147, 382, 480),
                    (314, 301, 461),
                    (498, 226, 498),
                    (657, 407, 515),
                ]
            ):
                card(a, 13 + j, sidecar(a, cx, h, y, 13))
        else:
            for j, (cx, y, h) in enumerate(
                [
                    (100, 401, 352),
                    (212, 302, 361),
                    (330, 426, 309),
                    (444, 338, 376),
                    (565, 283, 359),
                    (682, 410, 365),
                ]
            ):
                card(a, 12 + j, sidecar(a, cx, h, y, 9))
        if k in [18, 19]:
            layout(a, "gets", 866, 140, 188)
            layout(a, "better", 837, 852, 248)
        h = [582, 605, 639, 667, 702, 680, 657, 651, 647][k - 18]
        card(a, k, sidecar(a, 964, h, round(546 - h * 0.5), 15))
    else:
        layout(a, "you", 50, 502)
        layout(a, "create", 1318, 490)
        for j, (cx, y, h) in enumerate(
            [
                (359, 455, 202),
                (429, 431, 236),
                (489, 486, 213),
                (558, 428, 251),
                (644, 463, 224),
                (709, 392, 244),
            ]
        ):
            card(a, [7, 4, 0, 9, 6, 5][j], sidecar(a, cx, h, y, 8))
        card(a, k, rect(716, 200, 1220, 872))
    return a
