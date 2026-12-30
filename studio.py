"""Two-camera studio, dither screen and search UI."""

import json
import math

from editions import crop
from scene import ORIGINAL_TEXT, ROOT, changed, config, typeset
from shared import (
    H,
    W,
    art,
    asset,
    blur,
    cv,
    data,
    ease,
    ink,
    key,
    layout,
    lift,
    lru_cache,
    mix,
    np,
    rounded,
    scale,
    shape,
    solid,
)

zoom = json.loads((art / "zoom.json").read_text())


def field(t, name, suffix=""):
    f = data(name)
    keys = {
        int(k[: -len(suffix)] if suffix else k): v
        for k, v in f.items()
        if (
            k.endswith(suffix) and k[: -len(suffix)].isdigit()
            if suffix
            else k.isdigit()
        )
    }
    before = max([k for k in keys if k <= t] or [min(keys)])
    r = min([k for k in keys if k >= t] or [max(keys)])
    if before == r:
        return keys[before]
    if keys[before].shape != keys[r].shape:
        return keys[before] if t - before < r - t else keys[r]
    return mix(keys[before], keys[r], (t - before) / (r - before))


@lru_cache(None)
def screen(w, h, pitch):
    # Recursively construct an ordered screen. Render the dots on a square lattice.
    b = np.array([[0, 2], [3, 1]])
    for _ in range(2):
        b = np.block([[4 * b, 4 * b + 2], [4 * b + 3, 4 * b + 1]])
    y = (np.arange(h) / pitch).astype(int) % 8
    x = (np.arange(w) / pitch).astype(int) % 8
    return ((b[y[:, None], x[None, :]] + 0.5) / 64).astype(np.float32)


def clouds(g, h=1080, pitch=3, phase=0):
    v = scale(g, W, h).astype("float32")
    luma = np.clip((v - 85) / 167, 0, 1)
    luma = np.clip(luma + 0.36 * (luma - cv.GaussianBlur(luma, (17, 17), 3.7)), 0, 1)
    cut = screen(W, h, pitch)
    dots = (luma > cut).astype("uint8") * 255
    # Soften the edges a fraction of a pixel, just as on the projected display.
    dots = cv.GaussianBlur(dots, (3, 3), 0.56)
    return cv.merge(
        [
            cv.addWeighted(dots, 0.016, dots, 0, 251),
            cv.addWeighted(dots, 0.186, dots, 0, 207),
            cv.addWeighted(dots, 0.667, dots, 0, 85),
        ]
    )


@lru_cache(None)
def replacement(name):
    """Optional still backdrops are cropped to fill the canvas."""
    path = ROOT / "overrides" / (name + ".jpg")
    if not path.is_file():
        return None
    image = cv.imread(str(path), cv.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"Unable to read {path}")
    return scale(crop(image, W / H))


@lru_cache(None)
def desktop():
    image = replacement("screen")
    return image if image is not None else clouds(field(250, "cloud"))


def studio(n):
    custom = replacement("studio")
    if custom is not None:
        # Keep the transition free of the office-shaped glass and reveal mattes.
        zoom_factor = 1 + 0.06 * ease(n, 160, 249)
        transform = cv.getRotationMatrix2D((W / 2, H / 2), 0, zoom_factor)
        backdrop = cv.warpAffine(custom, transform, (W, H))
        return mix(solid(), backdrop, ease(n, 160, 189))
    colour = scale(field(n, "bloom"))
    if n < 187:
        return colour
    fac = (
        zoom[str(n)][0][0]
        if str(n) in zoom
        else float(key(n, {187: 0.977, 193: 0.9824}))
    )
    wide = n <= 215
    base = asset("loft" if wide else "push" if n == 216 else "near")
    if n == 216:
        fac = 1.0
    mat = cv.warpAffine(
        base,
        np.array([[fac, 0, 960 * (1 - fac)], [0, fac, 540 * (1 - fac)]]),
        (W, H),
        borderMode=cv.BORDER_REPLICATE,
    )
    if n >= 194:
        if wide:
            x, y, w, h = 799, 462, 324, 185
        elif n == 216:
            x, y, w, h = 720, 423, 483, 276
        else:
            x, y, w, h = 704, 415, 514, 295
        x, y, w, h = map(
            round, [960 + (x - 960) * fac, 540 + (y - 540) * fac, w * fac, h * fac]
        )
        cv.rectangle(mat, (x - 7, y - 7), (x + w + 7, y + h + 7), (21, 19, 17), -1)
        mat[y : y + h, x : x + w] = scale(desktop(), w, h, cv.INTER_AREA)
    if n < 216:
        matte = scale(field(n, "reveal"), W, H).astype("float32") / 255
        if n <= 195:
            # Preserve the white-hot upper half of the glass as the lower shelf resolves.
            y, x = np.ogrid[0:H, 0:W]
            wet = np.clip((y - 573) / 147, 0, 1) * np.clip(
                (554 - np.abs(x - 935)) / 93, 0, 1
            )
            matte *= 0.16 + 0.84 * (wet + (1 - wet) * ease(n, 191, 196))
        return mix(colour, mat, matte)
    # Keep the last daylight colour change across the hard cut.
    return cv.addWeighted(mat, 0.94, colour, 0.06, 0)


cursors = {int(n): x for n, x in json.loads((art / "caret.json").read_text()).items()}


# First frame of each keystroke or camera shift and the visible character count.
TYPING = {
    250: 0,
    255: 1,
    256: 2,
    257: 3,
    258: 4,
    259: 5,
    260: 6,
    261: 7,
    262: 8,
    263: 9,
    264: 10,
    265: 11,
    267: 11,
    268: 12,
    270: 13,
    275: 14,
    280: 15,
    283: 16,
    285: 17,
    288: 18,
    290: 19,
    292: 20,
    294: 21,
    296: 22,
    298: 23,
    300: 23,
    301: 30,
    302: 31,
    303: 31,
    304: 32,
    305: 33,
    307: 34,
    309: 35,
    310: 36,
    311: 37,
    313: 38,
    315: 40,
    317: 41,
    319: 42,
    320: 43,
    322: 44,
    325: 45,
}


def typed_count(n):
    cue = max(t for t in TYPING if t <= n)
    return round(len(config["prompt"]) * TYPING[cue] / len(ORIGINAL_TEXT["prompt"]))


def prompt_mask(n, width=625, height=50):
    return typeset(config["prompt"], width, height, "left", count=typed_count(n))


def closeup(n):
    y = 289 if n == 267 else 197
    p = solid()
    center = scale(field(n, "cloud", "glass"), W, H - 2 * y)
    p[y : H - y] = blur(center, 4)
    for which in ["a", "b"]:
        top = clouds(field(n, "cloud", which), y, 4.4 if n != 267 else 3.2)
        top[-30:] = np.uint8(top[-30:] * np.linspace(1, 0.93, 30)[:, None, None])
        if which == "a":
            p[:y] = top
        else:
            p[-y:] = top
    backdrop = replacement("screen")
    if backdrop is not None:
        p[:y] = backdrop[:y]
        p[-y:] = backdrop[-y:]
    for j in [y, H - y - 9]:
        p[j : j + 9] = [255, 255, 255]
    # Keep the original cursor path, including the space after "goth".
    cue = max(t for t in TYPING if t <= n)
    end = cursors[n]
    if changed("prompt"):
        text = config["prompt"]
        count = typed_count(n)
        if count:
            mask = typed(text[:count])
            lift(
                p,
                (end - mask.shape[1] - 33, 352),
                solid(mask.shape[1], 372, ink),
                mask.astype("float32") / 255,
            )
    else:
        if cue == 288:
            cue = 285  # the intervening space shifts the previous outline
        dx = end - cursors[cue] - (69 if n in (288, 289) else 0)
        layout(p, "type" + str(cue), dx, 352)
    if n == 267:
        p[417:649, 677:691] = ink
    else:
        p[373:688, end - 19 : end + 1] = ink
    return p


@lru_cache(2)
def typed(text):
    width = cv.getTextSize(text, cv.FONT_HERSHEY_SIMPLEX, 11.6, 15)[0][0] + 4
    return typeset(text, width, 372, "left")


def send(p, x, y, ang, s=1):
    t = math.radians(ang)
    mat = np.float32([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]])
    for flip in [-1, 1]:
        path = np.float32(
            [(0, 14), (0, -15)]
            + [
                (flip * 10 * (1 - math.cos(a)), -15 + 13 * math.sin(a))
                for a in np.linspace(0, np.pi / 2, 24)
            ]
        )
        pts = (path @ mat * s + [x, y]) * 16
        cv.polylines(
            p, [np.int32(pts)], False, ink, max(2, round(3 * s)), cv.LINE_AA, 4
        )


def pointer(a, x, y):
    poly = np.float32(
        [[0, 0], [0, 39], [10, 30], [18, 46], [24, 43], [16, 27], [29, 27]]
    )
    poly += np.float32([x, y])
    cv.polylines(a, [poly.astype(int)], True, (255, 255, 255), 5, cv.LINE_AA)
    shape(a, poly, ink)


def search(n):
    if 267 <= n <= 315:
        return closeup(n)
    backdrop = replacement("screen")
    pic = (
        backdrop.copy()
        if backdrop is not None
        else clouds(field(n, "cloud"), pitch=3 if n != 316 else 4)
    )
    x = round(
        float(
            key(
                n,
                {
                    250: 548,
                    251: 553,
                    253: 558,
                    256: 560,
                    315: 560,
                    316: 68,
                    317: 560,
                    347: 560,
                    350: 559,
                    352: 558,
                    353: 554,
                    354: 547,
                    355: 536,
                    356: 524,
                },
            )
        )
    )
    w = (
        800
        if n >= 256
        else (824 if n == 250 else 810 if n == 251 else 804 if n == 252 else 801)
    )
    if n == 316:
        w = 1539
    s = w / 800
    h = round(78 * s)
    y = round(540 - h / 2)
    r = round(29 * s)
    mask = rounded(w, h, r)
    # Refract the sides of the panel on submission.
    pad = 35
    alpha = cv.copyMakeBorder(mask, pad, pad, pad, pad, cv.BORDER_CONSTANT, value=0)
    layer = pic[y - pad : y + h + pad, x - pad : x + w + pad]
    layer[:] = mix(
        layer, solid(w + 2 * pad, h + 2 * pad, (70, 93, 85)), blur(alpha, 13) * 0.25
    )
    fill = scale(data("glass")[str(n if n != 316 else 317)], w, h)
    fill = blur(fill, 4)
    inner = rounded(w - 4, h - 4, r - 2)
    edge = mask.copy()
    edge[2:-2, 2:-2] -= inner
    panel = mix(fill, solid(w, h, (255, 255, 255)), edge * 0.8)
    if n >= 350:
        # Pressure bulge travelling along the lower edge.
        amp = float(key(n, {350: 0, 352: 9, 354: 6, 356: 1}))
        xx = np.arange(w)
        warp = np.exp(-(((xx - (675 - 40 * (n - 350))) / 95) ** 2)) * amp
        for k in [-1, 1]:
            yy = 540 + np.int32(k * (h / 2 + warp))
            pts = np.stack([xx + x, yy], axis=-1)[r:-r]
            cv.polylines(pic, [pts], False, (255, 252, 238), 2, cv.LINE_AA)
            cv.fillPoly(
                pic,
                [np.vstack([pts, [pts[-1, 0], 540], [pts[0, 0], 540]])],
                tuple(map(int, panel[15, w // 2])),
            )
    lift(pic, (x, y), panel, mask)
    center = x + w - round(50 * s)
    d = round(float(key(n, {250: 46, 319: 46, 325: 45, 328: 40, 332: 45, 356: 46})) * s)
    pastel = key(
        n,
        {
            250: [177, 215, 211],
            327: [177, 215, 211],
            330: [247, 251, 200],
            333: [250, 250, 218],
            336: [202, 230, 252],
            339: [199, 200, 248],
            345: [178, 216, 218],
        },
    )
    lift(
        pic,
        (center - d // 2, 540 - d // 2),
        solid(d, d, pastel),
        rounded(d, d, round(5 * s)) * 0.9,
    )
    if n == 316:
        if changed("prompt"):
            mask = prompt_mask(n, 1105, 105)
            lift(pic, (101, 492), solid(1105, 105, ink), mask.astype("float32") / 255)
        else:
            layout(pic, "prompt2", 101, 492)
        send(pic, 1514, 540, 0, 1.93)
        return pic
    arot = float(
        key(n, {342: 0, 343: -12, 344: -21, 345: -65, 346: -81, 347: -86, 349: -90})
    )
    ax = float(
        key(
            n,
            {
                343: center,
                344: 1309,
                345: 1307,
                346: 1304,
                347: 1294,
                348: 1280,
                349: 1265,
                350: 1208,
                351: 1171,
                352: 1123,
                353: 1056,
                354: 966,
                355: 572,
                356: 561,
            },
        )
    )
    if n < 317:
        caret = cursors[n]
        clip = caret - 582 - 3
    elif n <= 349:
        caret = round(
            float(
                key(
                    n,
                    {
                        317: 1149,
                        318: 1149,
                        319: 1164,
                        320: 1183,
                        321: 1183,
                        322: 1202,
                        324: 1202,
                        325: 1209,
                    },
                )
            )
        )
        clip = caret - 582 - 3
    else:
        caret = None
        clip = (
            ax
            - (x + 20)
            - int(key(n, {350: 0, 351: 1, 352: 10, 353: 26, 354: 35, 355: 36}))
        )
    if changed("prompt") and caret is not None and n >= 255:
        # Draw complete characters and attach the caret to the last one.
        mask = prompt_mask(n)
        columns = np.flatnonzero(mask.any(axis=0))
        caret = x + 23 + (int(columns[-1] + 1) if columns.size else 0)
        lift(pic, (x + 20, 516), solid(625, 50, ink), mask.astype("float32") / 255)
    elif 255 <= n < 355:
        layout(pic, "prompt", x + 20, 516, clip=clip)
    if caret and n not in (330, 331, 332, 342, 343, 344, 345):
        pic[521:557, caret - 1 : caret + 1] = ink
    send(pic, ax, 540, arot)
    if 317 <= n <= 326:
        px, py = key(
            n,
            {
                317: [1324, 586],
                318: [1317, 570],
                319: [1313, 559],
                320: [1311, 553],
                322: [1310, 546],
                326: [1310, 542],
            },
        )
        pointer(pic, int(px), int(py))
    return pic
