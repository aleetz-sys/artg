"""Closing washes, end title, and the static project panel."""

from editions import crop, focus_for, still
from opening import handles, nodes
from scene import changed, config
from shared import (
    blur,
    cv,
    ease,
    grain,
    ink,
    key,
    layout,
    lift,
    lru_cache,
    mix,
    np,
    scale,
    solid,
)
from studio import field


@lru_cache(None)
def project_card():
    a = solid(800, 607, (255, 255, 255))
    photo = still(29)
    a[:312] = scale(crop(photo, 800 / 312, *focus_for(29)), 800, 312, cv.INTER_AREA)
    for i, c in enumerate([20, 34, 81, 135, 192, 232]):
        layout(a, "copy" + str(i), 9, 346 + 25 * i, c=(c, c, c))
    layout(a, "settings", 10, 566, c=ink)
    return a


def glyph(pic, x, y, r, index):
    if r <= 2:
        return
    color = [(99, 230, 247), (242, 152, 52)][index]
    edge = [(35, 108, 160), (164, 78, 26)][index]
    cv.circle(pic, (x, y), r, color, -1, cv.LINE_AA)
    w = round(0.51 * r)
    h = round(0.39 * r)
    cv.rectangle(pic, (x - w, y - h), (x + w - 2 * index, y + h), edge, 2, cv.LINE_AA)
    if not index:
        cv.circle(pic, (x - w // 2, y - h // 2), max(1, r // 11), edge, 1, cv.LINE_AA)
        cv.polylines(
            pic,
            [np.int32([(x - w, y + h), (x, y - 1), (x + 3, y + 1), (x + w, y - h)])],
            False,
            edge,
            2,
            cv.LINE_AA,
        )
    else:
        cv.polylines(
            pic,
            [np.int32([(x + w - 1, y), (x + w + 5, y - 5), (x + w + 5, y + 5)])],
            True,
            edge,
            2,
            cv.LINE_AA,
        )


def title_key(n):
    """The full line holds through two small shifts before words drop out."""
    if n <= 658 or n >= 695:
        return n
    return 665 if n < 689 else 690


# The six entrances start with two words together in the original line.
# Each group settles into its final tracking over a handful of frames.
TITLE_CUES = (627, 633, 635, 640, 645, 650)
TITLE_SPACING = {
    627: 0.55,
    631: 1,
    632: 0.45,
    633: 0.70,
    634: 1,
    635: 0.19,
    636: 0.72,
    639: 1,
    640: 0.41,
    641: 0.77,
    644: 1,
    645: 0.24,
    646: 0.67,
    649: 1,
    650: 0.36,
    653: 0.70,
    658: 0.93,
    665: 1,
    690: 0.92,
    699: 0.89,
}


@lru_cache(None)
def word_masks(text):
    """Fit the full line once. Individual words keep their size as it grows."""
    words = text.split()
    if not words:
        return [], 0
    font = cv.FONT_HERSHEY_SIMPLEX
    width = cv.getTextSize(" ".join(words), font, 4, 7)[0][0]
    size = min(4.0, 4.0 * 2320 / width)
    pen = max(1, round(1.05 * size))
    gap = max(4, round(10 * size))
    masks = []
    for i, word in enumerate(words):
        # Map any number of words onto the same six beats.
        group = (
            max(0, i - 1) if len(words) == 7 else round(5 * i / max(1, len(words) - 1))
        )
        (w, h), desc = cv.getTextSize(word, font, size, pen)
        m = np.zeros((140, w + 10), np.uint8)
        cv.putText(
            m, word, (4, (140 + h - desc) // 2), font, size, 255, pen, cv.LINE_AA
        )
        columns = np.flatnonzero(m.any(axis=0))
        if columns.size:
            masks.append((group, m[:, columns[0] : columns[-1] + 1]))
    return masks, gap


def custom_title(pic, n):
    """Recenter whole words on each beat and follow them with the handles."""
    masks, gap = word_masks(config["tagline"])
    visible = [(g, m) for g, m in masks if n >= TITLE_CUES[g]]
    if not visible:
        return
    spacing = round(gap * float(key(n, TITLE_SPACING)))
    w = sum(m.shape[1] for _, m in visible) + (len(visible) - 1) * spacing
    row = np.zeros((140, w), np.uint8)
    x = 0
    for group, mask in visible:
        if n < 700 or group % 2 == 0:
            row[:, x : x + mask.shape[1]] = mask
        x += mask.shape[1] + spacing
    # The first word group anticipates the second by one frame.
    advance = 0
    if n == 632:
        advance = round(sum(m.shape[1] + spacing for g, m in masks if g == 1) / 4)
    width = max(1, round(w / 2))
    left = 960 - advance - width // 2
    mask = scale(row, width, 70, cv.INTER_AREA)
    lift(
        pic,
        (left, 502),
        solid(width, 70, (240, 237, 240)),
        mask.astype("float32") / 255,
    )
    half = width // 2 + 28 + advance
    for x, y, w, h in nodes.get(str(n), []):
        side = 1 if x >= 960 else -1
        # The right handle contracts first on the last two frames.
        reach = half * (
            1 if side < 0 else float(key(n, {699: 1, 700: 0.84, 701: 0.57}))
        )
        x = 960 + side * round(reach) - w // 2
        pic[y : y + h, x : x + w] = (29, 18, 30)


def ending(n):
    a = scale(field(n, "aurora"))
    if n < 623:
        # Carry the square silhouette into the wash as a series of soft colour fields.
        v = 1 - ease(n, 609, 623)
        u = np.mgrid[0:270, 0:480]
        y, x = u[0].astype("float32"), u[1].astype("float32")
        y /= 270
        x /= 480
        cover = np.zeros((270, 480), np.float32)
        cv.rectangle(cover, (184, 55), (302, 214), 0.82, -1)
        for i in range(5):
            cv.rectangle(
                cover,
                (79 + 22 * i, 106 + i % 2 * 13),
                (105 + 22 * i, 173 - i % 2 * 15),
                0.62,
                -1,
            )
        cover = blur(cover, 1 + (n - 610) * 0.63)
        tone = np.stack(
            [
                135 + 73 * np.sin(15 * x - 6 * y + v * 5),
                77 + 41 * np.cos(18 * y + v * 4),
                157 + 87 * np.sin(6 * x - 10 * y + v * 3),
            ],
            axis=-1,
        )
        a = mix(a, scale(tone.astype("uint8")), scale(cover) * v * 0.78)
        if n < 617:
            layer = a.copy()
            layout(layer, "you", 50, 502)
            layout(layer, "create", 1318, 490)
            a = mix(a, blur(layer, 3 + (n - 610) * 1.8), 0.66 * (1 - ease(n, 610, 617)))
    if n <= 701:
        a = grain(a, n, 2.1)
        if n >= 627:
            if changed("tagline"):
                custom_title(a, n)
            else:
                handles(a, n)
                layout(a, "tag" + str(title_key(n)), 0, 502, c=(240, 237, 240))
    elif n < 715:
        # Straight cut to each still. Only the coloured backdrop changes.
        a = grain(a, n, 2.1)
        q = np.int32([[547, 362], [1335, 261], [1259, 865], [428, 736]])
        m = cv.fillConvexPoly(np.zeros((1080, 1920), np.uint8), q, 255, cv.LINE_AA)
        box = scale(crop(still(28), 910 / 610, *focus_for(28)), 910, 610)
        lift(a, (427, 259), box, m[259:869, 427:1337].astype("float32") / 255)
        for x, y in q:
            cv.rectangle(a, (x - 7, y - 7), (x + 7, y + 7), (32, 22, 32), -1)
    else:
        a = grain(a, n, 2.1)
        x, y = 582, 289
        w, h = 750, 569
        patch = scale(project_card(), w, h, cv.INTER_AREA)
        lift(a, (x, y), patch[:505])
        lift(a, (x, y + 521), patch[521:])
        r = int(key(n, {715: 0, 716: 7, 718: 15, 720: 18, 723: 17}))
        glyph(a, x - 66, y + 381, r, 0)
        glyph(a, x + w + 58, y + 91, r, 1)
    return a
