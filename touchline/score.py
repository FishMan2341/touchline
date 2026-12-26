"""Exploration (leave one venue out), freezing, and the single sealed test."""
import json
import os
import sys
import numpy as np
from scipy import stats
from . import boards, data, models as M

FROZEN = os.path.join(data.ROOT, "models", "frozen.npz")
RESULTS = os.path.join(data.ROOT, "results")


def shares(S):
    A = np.array([s["A"].sum(0) for s in S])
    return A / A.sum(1, keepdims=True)


def size(s):
    return float(s["length"]), float(s["width"])


def fit(train):
    r = shares(train)
    aims = np.concatenate([s["aim"][::3] for s in train])
    corr = M.fit_stadium(r, aims, [s["seat"].mean(0) for s in train], [size(s) for s in train])
    return dict(flat=M.flat(r), zone4=M.tariff(r, M.ZONE4), bell=M.bell(r), zone6=M.tariff(r, M.ZONE6),
                learned_map=M.learned_map(r), aims=aims, correction=corr)


def forecasts(f, seat, length, width):
    out = {k: f[k] for k in ("flat", "zone4", "bell", "zone6", "learned_map")}
    out["stadium"] = M.stadium(seat, f["aims"], f["correction"], length, width)
    return out


def interval(x):
    """Mean and 95% t interval."""
    x = np.asarray(x, float)
    h = stats.t.ppf(.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x)) if len(x) > 1 else np.nan
    return [round(float(v), 3) for v in (x.mean(), x.mean() - h, x.mean() + h)]


def far_near(s):
    """Airtime of the far half of the behind-goal boards over the camera-side half."""
    T, y = s["T"].sum(0), boards.END_Y
    e = T[boards.LEFT] + T[boards.RIGHT]
    return float(e[y > 4].sum() / e[y < -4].sum())


def report(rows, S):
    names = list(rows[0]["error"])
    E = {n: np.array([r["error"][n] for r in rows]) for n in names}
    venue = np.array([s["venue"] for s in S])
    by_venue = lambda d: [d[venue == v].mean() for v in dict.fromkeys(venue)]
    gain = {n: E["zone6"] - E[n] for n in ("learned_map", "stadium")}
    ratio = np.array([far_near(s) for s in S])
    g = interval(np.log(ratio))
    return dict(mean_misplaced_pct={n: round(float(v.mean()), 2) for n, v in E.items()},
                gain_over_zone6={n: dict(mean_lo_hi=interval(d), wins=int((d > 0).sum()), n=len(d),
                                         venue_level=interval(by_venue(d)), venues=len(set(venue))) for n, d in gain.items()},
                far_near_ratio=dict(geomean_lo_hi=[round(float(np.exp(v)), 2) for v in g], per_match=[round(v, 2) for v in ratio.tolist()]),
                misfit_median_m=[round(float(s["misfit"][0]), 3) for s in S], misfit_p95_m=[round(float(s["misfit"][1]), 3) for s in S],
                half_seat_shift_m=[round(float(np.hypot(*(s["seat"][0] - s["seat"][1])[:2])), 2) for s in S],
                matches=rows)


def row(s, fc, **extra):
    r = shares([s])[0]
    return dict(match=s["match"], venue=s["name"], seat=[round(float(v), 1) for v in s["seat"].mean(0)], covered=round(float(s["covered"]), 3),
                error={n: round(float(M.misplaced(p, r)), 3) for n, p in fc.items()}, **extra)


def explore():
    S = [data.summary(m) for m in data.split()["explore"]]
    rows = []
    for s in S:
        f = fit([t for t in S if t["venue"] != s["venue"]])
        rows.append(row(s, forecasts(f, s["seat"].mean(0), *size(s))))
    out = report(rows, S)
    json.dump(out, open(os.path.join(RESULTS, "exploration.json"), "w"), indent=1)
    return out


def freeze():
    S = [data.summary(m) for m in data.split()["explore"]]
    f = fit(S)
    venues = list(dict.fromkeys(s["venue"] for s in S))
    seats = np.array([np.mean([s["seat"].mean(0) for s in S if s["venue"] == v], 0) for v in venues])
    np.savez_compressed(FROZEN, venues=np.array(venues), seats=seats, **{k: np.asarray(v, np.float64) for k, v in f.items()})


def sealed():
    path = os.path.join(RESULTS, "sealed.json")
    if os.path.exists(path):
        sys.exit("results/sealed.json exists: the sealed test has already been run")
    f = dict(np.load(FROZEN))
    known = dict(zip(f["venues"].tolist(), f["seats"]))
    S, rows = [], []
    for m in data.split()["sealed"]:
        data.fetch(m)
        s = data.summary(m)
        seen = s["venue"] in known
        own = s["seat"].mean(0)
        seat = known[s["venue"]] if seen else own
        rows.append(row(s, forecasts(f, seat, *size(s)), seen_venue=seen, far_near=round(far_near(s), 2),
                        seat_distance_from_exploration_m=round(float(np.hypot(*(own - seat)[:2])), 2) if seen else None))
        S.append(s)
    out = report(rows, S)
    for tag, want in (("seen_venues", True), ("new_venues", False)):
        k = [i for i, r in enumerate(rows) if r["seen_venue"] == want]
        if len(k) > 1:
            sub = report([rows[i] for i in k], [S[i] for i in k])
            sub.pop("matches")
            out[tag] = sub
    g = out["gain_over_zone6"]
    out["marks"] = dict(primary_map_beats_zone6=g["learned_map"]["mean_lo_hi"][1] > 0,
                        stadium_beats_zone6=g["stadium"]["mean_lo_hi"][1] > 0,
                        far_near_ratio_above_3=out["far_near_ratio"]["geomean_lo_hi"][1] > 3,
                        camera_misfit=max(out["misfit_median_m"]) <= .25 and max(out["misfit_p95_m"]) <= 1. and max(out["half_seat_shift_m"]) <= 1.)
    json.dump(out, open(path, "w"), indent=1)
    return out
