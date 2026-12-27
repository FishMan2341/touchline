"""Checks added after the sealed test, on the same six matches. Nothing frozen is changed.

1. The far/near ratio for literal halves. The frozen `score.far_near` leaves out the middle nine metres.
2. The same ratio with no camera model: is each spot inside the four published corners?
3. The corner misfit with every point at full weight. The frozen one counts the two far points by half.
"""
import json
import os
import numpy as np
from . import boards, camera, data
from .score import RESULTS, interval

OFFSETS = (0, 2, 3, 4, 6, 8)
Y = boards.END_Y


def halves(t, gap=0):
    """Airtime beyond `gap` metres on the far side of the goal's centre over the same on the camera side."""
    return float(t[Y > gap].sum() / t[Y < -gap].sum())


def inside(quad, P):
    """Which ground points (m, 2) lie inside each footprint (n, 4, 2): an (n, m) flag."""
    a, b = quad[:, :, None], np.roll(quad, -1, 1)[:, :, None]
    s = (b[..., 0] - a[..., 0]) * (P[:, 1] - a[..., 1]) - (b[..., 1] - a[..., 1]) * (P[:, 0] - a[..., 0])
    return (s > 0).all(1) | (s < 0).all(1)


def spread(x):
    return [round(float(np.exp(v)), 2) for v in interval(np.log(x))]


def run():
    model, raw, full = [], {o: [] for o in OFFSETS}, []
    for m in data.split()["sealed"]:
        s, cam = data.summary(m), data.recover(m)
        T = s["T"].sum(0)
        model.append(T[boards.LEFT] + T[boards.RIGHT])
        C = np.load(os.path.join(data.DATA, f"{m}.npz"))["C"].astype(float)
        k = np.flatnonzero(np.isfinite(C).all(1) & np.isfinite(cam["misfit"]))
        for o in OFFSETS:
            S = boards.segments(s["length"], s["width"], o).mean(1)
            t = sum(inside(c.reshape(-1, 4, 2), S[105:]).sum(0) for c in np.array_split(C[k], 40))
            raw[o].append(t[:67] + t[67:])
        r = np.concatenate([camera.residuals(cam["pose"][j], cam["seat"][p], C[j]) for p in (0, 1) for j in [k[cam["half"][k] == p + 1]]])
        r[:, [2, 5]] *= 2
        full.append(round(float(np.median(np.sqrt((r ** 2).mean(1)))), 3))
    h = [halves(t) for t in model]
    out = dict(note="Computed after the sealed test, on the same six matches. results/sealed.json is unchanged.",
               matches=data.split()["sealed"],
               halves=dict(geomean_lo_hi=spread(h), per_match=[round(v, 2) for v in h]),
               without_camera_model={f"{o} m": dict(halves=spread([halves(t) for t in v]), without_middle_nine_metres=spread([halves(t, 4) for t in v])) for o, v in raw.items()},
               misfit_median_full_weight_m=full)
    json.dump(out, open(os.path.join(RESULTS, "audit.json"), "w"), indent=1)
    return out
