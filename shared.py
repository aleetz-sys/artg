"""Drawing primitives. The colour order is BGR throughout, as in OpenCV."""

import json
from functools import lru_cache
from itertools import pairwise

from mesh import art, cv, np, render
from scene import changed, color, config, typeset


def plane(x, r, a, b, c, d):
    return np.float32([[x, a], [r, b], [r, c], [x, d]])


def rect(x, y, r, b):
    return plane(x, r, y, y, b, b)


def mapquad(q, sz):
    w, h = sz
    return cv.getPerspectiveTransform(rect(0, 0, w - 1, h - 1), q.astype("float32"))


W, H = 1920, 1080
paper = color("paper")
ink = color("ink")


def solid(w=W, h=H, c=paper):
    a = np.empty((h, w, 3), np.uint8)
    a[:] = c
    return a


def scale(a, w=W, h=H, mode=cv.INTER_CUBIC):
    return cv.resize(a, (int(w), int(h)), interpolation=mode)


def mix(a, b, x):
    if np.ndim(x) == 0:
        return cv.addWeighted(a, 1 - x, b, x, 0)
    if x.ndim == 2:
        x = x[:, :, None]
    return np.clip(a + (np.float32(b) - a) * np.float32(x), 0, 255).astype("uint8")


def key(t, frames):
    ks = sorted(frames)
    if t <= ks[0]:
        return np.asarray(frames[ks[0]], float)
    for a, b in pairwise(ks):
        if t <= b:
            return np.asarray(frames[a]) + np.subtract(
                np.asarray(frames[b], float), frames[a]
            ) * (t - a) / (b - a)
    return np.asarray(frames[ks[-1]], float)


def ease(n, a, b):
    t = np.clip((n - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lift(pic, xy, patch, alpha=None):
    x, y = map(round, xy)
    h, w = patch.shape[:2]
    x1, y1 = max(0, x), max(0, y)
    x2, y2 = min(pic.shape[1], x + w), min(pic.shape[0], y + h)
    if x1 >= x2 or y1 >= y2:
        return
    s = np.s_[y1 - y : y2 - y, x1 - x : x2 - x]
    target = pic[y1:y2, x1:x2]
    if alpha is None:
        target[:] = patch[s]
    else:
        target[:] = mix(target, patch[s], alpha[s])


def project(pic, patch, q, edge=False):
    q = np.float32(q)
    x, y, w, h = cv.boundingRect(q)
    w += 3
    h += 3
    x -= 1
    y -= 1
    if x + w < 0 or y + h < 0 or x >= W or y >= H:
        return
    b = patch.shape[1]
    if w < b * 0.71:
        patch = scale(patch, max(w, 32), max(h, 32), cv.INTER_AREA)
    q = q - np.float32([x, y])
    M = mapquad(q, patch.shape[1::-1])
    mat = cv.warpPerspective(
        patch, M, (w, h), flags=cv.INTER_LINEAR, borderMode=cv.BORDER_REPLICATE
    )
    poly = np.round(q * 16).astype("int32")
    mask = cv.fillConvexPoly(np.zeros((h, w), np.uint8), poly, 255, cv.LINE_AA, 4)
    if edge:
        cv.polylines(
            mat, [poly[:2], poly[[0, 3]]], False, (130, 132, 131), 1, cv.LINE_AA, 4
        )
    lift(pic, (x, y), mat, mask.astype("float32") / 255)


def shape(pic, p, c, s=1):
    return cv.fillPoly(
        pic, [np.round(np.array(p) * s * 16).astype("int32")], c, cv.LINE_AA, 4
    )


def blur(pic, s):
    if s <= 0.1:
        return pic
    if s >= 6:
        h, w = pic.shape[:2]
        d = max(2, round(s / 3.5))
        return scale(blur(scale(pic, w // d, h // d, cv.INTER_AREA), s / d), w, h)
    return cv.GaussianBlur(pic, (0, 0), s)


@lru_cache(None)
def asset(name):
    return render(name)


@lru_cache(None)
def data(name):
    with np.load(art / (name + ".npz")) as file:
        return {k: file[k] for k in file.files}


def grain(pic, n, amount=1.6):
    g = np.random.default_rng(353 + n).normal(0, amount, pic.shape[:2]).astype("int16")
    return cv.add(pic, cv.merge([g, g, g]), dtype=cv.CV_8U)


def rounded(w, h, r):
    r = min(r, h // 2, w // 2)
    m = np.zeros((h, w), np.uint8)
    cv.rectangle(m, (0, r), (w - 1, h - 1 - r), 255, -1)
    cv.rectangle(m, (r, 0), (w - 1 - r, h - 1), 255, -1)
    for x in [r, w - 1 - r]:
        for y in [r, h - 1 - r]:
            cv.circle(m, (x, y), r, 255, -1, cv.LINE_AA)
    return m.astype("float32") / 255


def layout(pic, keyname, x, y, w=None, h=None, c=ink, alpha=1, clip=None):
    m = letter(keyname)
    if w is None:
        w = m.shape[1]
    if h is None:
        h = round(w * m.shape[0] / m.shape[1])
    w, h = round(w), round(h)
    if (w, h) != m.shape[::-1]:
        m = scale(m, w, h, cv.INTER_AREA if w < m.shape[1] else cv.INTER_LINEAR)
    if clip is not None:
        m = m.copy()
        m[:, max(0, round(clip)) :] = 0
    layer = solid(w, h, c) if np.ndim(c) == 1 else scale(np.uint8(c), w, h)
    lift(pic, (x, y), layer, m.astype("float32") * (alpha / 255))


outlines = json.loads((art / "paths.json").read_text())


@lru_cache(None)
def letter(name):
    meta = outlines[name]
    w, h = meta[:2]
    if name in config["labels"]:
        align = "left" if name.startswith("copy") or name == "settings" else "center"
        return typeset(config["labels"][name], w, h, align)
    if name == "Imagine" and changed("opening"):
        return typeset(config["opening"], w, h)
    if name == "details" and changed("status"):
        return typeset(config["status"], w, 75, "left")
    if name in ("prompt", "prompt2") and changed("prompt"):
        return typeset(config["prompt"], w, h, "left")
    s = 4
    g = np.zeros((h * s, w * s), np.uint8)
    contours = [np.array(p, "int32") for p in meta[2]]
    if len(contours):
        cv.fillPoly(g, contours, 255, cv.LINE_AA)
    return scale(g, w, h, cv.INTER_AREA)
