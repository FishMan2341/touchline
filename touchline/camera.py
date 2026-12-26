"""Recover a broadcast camera from the four picture corners on the grass.

Input per frame: where the corners of the TV picture land on the pitch (metres).
Assumptions: one fixed, level (no roll) main camera per half, 16:9 picture, no lens
distortion. The seat (x, y, height) is shared by all frames of a half; pan, tilt and
zoom are solved per frame. The two upper corners are clipped to a line behind the far
touchline in the source data, so they only constrain the slanted picture edges.
"""
import numpy as np
from scipy.optimize import least_squares

ASPECT = 9 / 16  # picture height / width


def axes(pan, tilt):
    """Unit forward, right and up vectors. pan 0 looks along +y; tilt is downwards."""
    s, c, sp, cp = np.sin(pan), np.cos(pan), np.sin(tilt), np.cos(tilt)
    zero = np.zeros_like(pan)
    return (np.stack([s * cp, c * cp, -sp], -1), np.stack([c, -s, zero], -1),
            np.stack([s * sp, c * sp, cp], -1))


def corners(pose, seat, y_clip=39.0):
    """Forward model: footprint corners in source order TL, BL, BR, TR as (n, 8)."""
    d, r, u = axes(pose[:, 0], pose[:, 1])
    k = np.exp(-pose[:, 2])[:, None]
    out = {}
    for side, X in (("L", -1), ("R", 1)):
        v = d + X * k * r - ASPECT * k * u
        t = -seat[2] / np.minimum(v[:, 2], -1e-3)
        out["B" + side] = (seat[0] + t * v[:, 0], seat[1] + t * v[:, 1])
        n = np.cross(d + X * k * r, u)
        out["T" + side] = (seat[0] + (n[:, 2] * seat[2] - n[:, 1] * (y_clip - seat[1])) / n[:, 0],
                           np.broadcast_to(np.asarray(y_clip, float), d[:, 0].shape))
    return np.stack([*out["TL"], *out["BL"], *out["BR"], *out["TR"]], -1)


def residuals(pose, seat, C):
    """(n, 6) misfit in metres; far-edge terms are down-weighted by half."""
    d, r, u = axes(pose[:, 0], pose[:, 1])
    k = np.exp(-pose[:, 2])[:, None]
    out = []
    for X, ib, it in ((-1, 2, 0), (1, 4, 6)):
        v = d + X * k * r - ASPECT * k * u
        t = -seat[2] / np.minimum(v[:, 2], -1e-3)
        out += [seat[0] + t * v[:, 0] - C[:, ib], seat[1] + t * v[:, 1] - C[:, ib + 1]]
        n = np.cross(d + X * k * r, u)
        x = seat[0] + (n[:, 2] * seat[2] - n[:, 1] * (C[:, it + 1] - seat[1])) / n[:, 0]
        out.append((x - C[:, it]) * 0.5)
    return np.stack(out, -1)


def solve_pose(seat, C, iters=15):
    """Batched Levenberg-Marquardt for pan, tilt, log(focal / half width)."""
    n = len(C)
    mx, my = (C[:, 2] + C[:, 4]) / 2, (C[:, 3] + C[:, 5]) / 2
    dist = np.hypot(mx - seat[0], my - seat[1])
    half = np.hypot(C[:, 4] - C[:, 2], C[:, 5] - C[:, 3]) / 2
    f = np.hypot(dist, seat[2]) / np.maximum(half, 2)
    pose = np.stack([np.clip(np.arctan2(mx - seat[0], my - seat[1]), -1.2, 1.2),
                     np.clip(np.arctan2(seat[2], dist) - np.arctan(ASPECT / f), .02, 1.2),
                     np.log(f)], -1)
    lam = np.full(n, 1e-3)
    R = residuals(pose, seat, C)
    S = (R ** 2).sum(1)
    for _ in range(iters):
        J = np.stack([(residuals(pose + e, seat, C) - R) / 1e-5 for e in np.eye(3) * 1e-5], -1)
        H = np.einsum("nki,nkj->nij", J, J)
        g = np.einsum("nki,nk->ni", J, R)
        H = H + lam[:, None, None] * np.einsum("nii->ni", H)[:, :, None] * np.eye(3) + 1e-9 * np.eye(3)
        step = np.clip(-np.linalg.solve(H, g[..., None])[..., 0], -.3, .3)
        R2 = residuals(pose + step, seat, C)
        S2 = (R2 ** 2).sum(1)
        ok = S2 < S
        pose = np.where(ok[:, None], pose + step, pose)
        R = np.where(ok[:, None], R2, R)
        S = np.where(ok, S2, S)
        lam = np.where(ok, lam * .3, lam * 10)
    return pose, np.sqrt((R ** 2).mean(1))


def find_seat(C, n=400, seed=1, start=(0, -75, 20)):
    """Camera seat (x, y, height in metres from the centre spot) for one half."""
    ok = np.flatnonzero(np.isfinite(C).all(1) & (C[:, 1] > 38) & (C[:, 7] > 38))
    pick = np.random.default_rng(seed).choice(ok, min(n, len(ok)), replace=False)
    D = C[pick].astype(float)
    fit = least_squares(lambda c: solve_pose(c, D, 12)[1], start, loss="soft_l1", f_scale=.5,
                        diff_step=1e-3, x_scale=(10, 20, 10),
                        bounds=((-40, -160, 4), (40, -36, 70)))
    return fit.x
