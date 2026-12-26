"""Pitch-side boards as 1 m segments, and how much of the picture each one fills."""
import numpy as np
from .camera import ASPECT, axes

OFFSET, HEIGHT = 4.0, 0.9   # assumed: boards 4 m behind the lines, 0.9 m tall
FAR_X = np.arange(-52, 53).astype(float)   # metres along the far touchline (105 segments)
END_Y = np.arange(-33, 34).astype(float)   # metres along each goal line, camera side negative
N = len(FAR_X) + 2 * len(END_Y)
POS = np.r_[FAR_X, END_Y, END_Y]
IS_FAR = np.arange(N) < len(FAR_X)
LEFT = slice(105, 172)
RIGHT = slice(172, 239)


def segments(length=105., width=68., offset=OFFSET):
    """(239, 2, 2) end points. Order: far side, left goal line, right goal line."""
    S = []
    y = width / 2 + offset
    for x in FAR_X * length / 105:
        S.append(((x - .5, y), (x + .5, y)))
    for side in (-1, 1):
        x = side * (length / 2 + offset)
        for v in END_Y * width / 68:
            S.append(((x, v - .5), (x, v + .5)))
    return np.array(S)


def _project(pose, seat, P):
    d, r, u = axes(pose[:, 0], pose[:, 1])
    f = np.exp(pose[:, 2])[:, None]
    V = (P - seat).T
    z = d @ V
    z = np.where(z > 1, z, np.nan)
    return f * (r @ V) / z, f * (u @ V) / z


def exposure(pose, seat, S, height=HEIGHT):
    """On-screen flag and share of the picture area, both (frames, segments)."""
    m = len(S)
    lo, hi, mid = np.zeros(m), np.full(m, height), np.full(m, height / 2)
    c = S.mean(1)
    xb, yb = _project(pose, seat, np.c_[c, lo])
    _, yt = _project(pose, seat, np.c_[c, hi])
    x1, _ = _project(pose, seat, np.c_[S[:, 0], mid])
    x2, _ = _project(pose, seat, np.c_[S[:, 1], mid])
    with np.errstate(invalid="ignore"):
        on = (np.abs(xb) < 1) & (yb > -ASPECT) & (yt < ASPECT)
    return on, np.where(on, np.abs(x2 - x1) * np.abs(yt - yb) / (4 * ASPECT), 0.)


def totals(pose, seat, S, chunk=400):
    """Summed on-screen frames and picture area per segment, in small chunks."""
    t, a = np.zeros(len(S)), np.zeros(len(S))
    for i in range(0, len(pose), chunk):
        on, ar = exposure(pose[i:i + chunk], seat, S)
        t += on.sum(0)
        a += ar.sum(0)
    return t, a


def symmetric(m):
    """Average left with right; teams swap ends, so a forecast should not favour one."""
    o = m.copy()
    o[:105] = (m[:105] + m[104::-1]) / 2
    o[LEFT] = o[RIGHT] = (m[LEFT] + m[RIGHT]) / 2
    return o
