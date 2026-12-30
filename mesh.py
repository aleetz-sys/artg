"""Generate adaptive triangular artwork and render with smooth shading."""

import ctypes
import subprocess
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

base = Path(__file__).resolve().parent
art = base / "art"


def init():
    lib = base / ("facet-" + sys.platform + ".so")
    if not lib.exists() or lib.stat().st_mtime < (base / "facet.cpp").stat().st_mtime:
        subprocess.run(
            [
                "c++",
                "-std=c++14",
                "-O3",
                "-ffast-math",
                "-fPIC",
                "-shared",
                str(base / "facet.cpp"),
                "-o",
                str(lib),
            ],
            check=True,
        )
    lib = ctypes.CDLL(str(lib))
    lib.paint.argtypes = [ctypes.c_int] * 3 + [ctypes.c_void_p] * 5
    lib.paint.restype = None
    return lib


raster = init()


def paint(t, col, goal=None, step=None):
    h, w = col.shape[:2]
    frame = np.zeros_like(col) if step is None else None
    raster.paint(
        w,
        h,
        len(t),
        *(
            v.ctypes.data if v is not None else None
            for v in [t, frame, col, goal, step]
        ),
    )
    return frame


def build(key, guide, fraction=0.071, limit=1.95):
    h, w = guide.shape[:2]
    goal = np.ascontiguousarray(guide, np.float32)
    # Start on a coarse scaffold, then add points at the strongest remaining changes in tone.
    y, x = np.mgrid[0:h:24, 0:w:24]
    xy = np.stack((x, y), axis=2).reshape(-1, 2)
    xy = np.concatenate([xy, [[w - 1, 0], [0, h - 1], [w - 1, h - 1]]]).astype(
        np.float32
    )
    subdiv = cv.Subdiv2D((0, 0, w, h))
    rng = np.random.default_rng(116)
    space = int(w * h * fraction)
    stamp = np.ones((h, w), np.float32)
    seed = goal.copy()
    for r in range(10):
        subdiv.insert(xy)
        stamp[xy[:, 1].astype(int), xy[:, 0].astype(int)] = 0
        tris = subdiv.getTriangleList().reshape(-1, 3, 2).astype(np.int32)
        t = np.ascontiguousarray(tris[:, :, 0] + w * tris[:, :, 1])
        used = np.count_nonzero(stamp == 0)
        if used >= space or r == 9:
            break
        err = cv.absdiff(goal, paint(t, seed)).max(axis=2)
        err *= stamp
        # Reject near duplicates. Decrease spacing as detail is resolved.
        spacing = 5 if r < 2 else 3 if r < 6 else 1
        e = err * rng.uniform(0.92, 1.08, (h, w)).astype(np.float32)
        keep = np.where(
            (e >= cv.dilate(e, np.ones((spacing, spacing), np.uint8))) & (err > limit)
        )
        count = min(space - used, len(keep[0]), max(int(space * 0.17), int(used * 1.6)))
        if count <= 0:
            break
        k = np.argpartition(-e[keep], count - 1)[:count]
        xy = np.column_stack([keep[1][k], keep[0][k]]).astype(np.float32)
    # Fit the colour at each vertex to all adjacent surfaces.
    ids = np.unique(t)
    for it in range(5):
        step = np.zeros((h, w, 4), np.float32)
        paint(t, seed, goal, step)
        s = step.reshape(-1, 4)[ids]
        seed.reshape(-1, 3)[ids] += 1.32 * s[:, :3] / np.maximum(0.1, s[:, 3:])
    np.savez_compressed(
        art / (key + ".npz"),
        size=[h, w],
        points=ids,
        shades=np.round(seed.reshape(-1, 3)[ids].clip(0, 255)).astype("uint8"),
        faces=np.searchsorted(ids, t).astype("int32"),
    )
    return len(ids)


def render(key):
    with np.load(art / (key + ".npz")) as file:
        h, w = file["size"]
        idx = file["points"]
        col = np.zeros((h * w, 3), np.float32)
        col[idx] = file["shades"]
        t = np.ascontiguousarray(idx[file["faces"]], np.int32)
        return cv.convertScaleAbs(paint(t, col.reshape(h, w, 3)))
