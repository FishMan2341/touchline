"""Exploratory follow-up on all 20 matches, run after the sealed test. None of it was pre-registered."""
import json
import os
import numpy as np
from . import boards, data, models as M
from .score import RESULTS, interval, shares

# 2024/25 regular-season points, https://en.wikipedia.org/wiki/2024%E2%80%9325_A-League_Men
POINTS = {"Auckland FC": 53, "Melbourne City": 48, "Western United": 47, "Western Sydney": 46, "Melbourne V FC": 43,
          "Adelaide United": 38, "Sydney FC": 37, "Macarthur FC": 33, "Newcastle": 30, "CC Mariners": 26,
          "Wellington P FC": 24, "Brisbane FC": 21, "Perth Glory": 17}
FAR = M.IS_FAR
HALFWAY, WING, CORNER, G_NEAR, G_MID, G_FAR = (M.ZONE6 == k for k in range(6))


def ends(match):
    """Per half: share of behind-goal exposure at the end the stronger and the home team attack."""
    s, j = data.summary(match), data.info(match)
    z = np.load(os.path.join(data.DATA, f"{match}.npz"))
    F, P = z["F"], z["P"]
    home, away = POINTS[j["home_team"]["short_name"]], POINTS[j["away_team"]["short_name"]]
    out = []
    for p in (0, 1):
        k = np.flatnonzero(F[:, 1] == p + 1)[::50]
        hx = P[k][:, :11, 0].astype(float)
        ax = P[k][:, 11:, 0].astype(float)
        home_right = hx[hx > -3000].mean() < ax[ax > -3000].mean()     # deeper on the left = attacks right
        assert home_right == (j["home_team_side"][p] == "left_to_right"), match
        a = s["A"][p]
        right = a[boards.RIGHT].sum() / (a[boards.LEFT].sum() + a[boards.RIGHT].sum())
        h = right if home_right else 1 - right
        out.append(dict(home=h, strong=h if home > away else 1 - h, weight=a[~FAR].sum()))
    w = np.array([o["weight"] for o in out])
    return dict(gap=abs(home - away), home=float(np.average([o["home"] for o in out], weights=w)),
                strong=float(np.average([o["strong"] for o in out], weights=w)), halves=[round(float(o["strong"]), 3) for o in out],
                fixed_right=float(s["A"].sum(0)[boards.RIGHT].sum() / s["A"].sum(0)[~FAR].sum()))


def swings(S):
    """Relative exposure (1 = average metre) and how much it moves between matches."""
    r = shares(S) * boards.N
    sd, mean = r.std(0, ddof=1), r.mean(0)
    order = lambda v: [dict(side="far" if FAR[i] else "left goal" if i < 172 else "right goal", metre=float(boards.POS[i]),
                            mean=round(float(mean[i]), 2), sd=round(float(sd[i]), 2), low=round(float(r[:, i].min()), 2),
                            high=round(float(r[:, i].max()), 2)) for i in v]
    zones = {n: dict(mean=round(float(r[:, M.ZONE6 == k].mean()), 2), sd_of_single_metre=round(float(sd[M.ZONE6 == k].mean()), 2),
                     relative_sd=round(float((sd / mean)[M.ZONE6 == k].mean()), 2)) for k, n in enumerate(M.ZONE6_NAMES)}
    return dict(top=order(np.argsort(-sd)[:10]), steadiest_far=order([i for i in np.argsort(sd / mean) if FAR[i]][:5]), zones=zones), mean, sd


ROCHDALE = dict(source="https://rochdaleafc.co.uk/perimeter-advertising-boards/", unit="GBP per 20 ft board per season, plus VAT, undated",
                tv_arc=1500, corner=1200, perimeter=1000, behind_goal=2000)
NIELSEN = dict(source="https://www.sportspro.com/news/premier-league-sponsorship-value-stadium-wraps-behind-closed-doors/",
               unit="GBP per match per zone, 2020 estimate, midpoint of range", halfway=400000, corner=200000, behind_goal=135000)


def resplit(S, budget=100000, draws=4000):
    """Spread one budget over every camera-facing metre: by published zone prices, and by exposure."""
    r = shares(S)
    rng = np.random.default_rng(0)
    goal = ~FAR
    # the price page does not say where the TV arc ends, so two readings are kept
    plans = {
        "rochdale, arc = far side up to the corners": np.select([CORNER, FAR, goal], [ROCHDALE["corner"], ROCHDALE["tv_arc"], ROCHDALE["behind_goal"]]),
        "rochdale, arc = halfway only": np.select([CORNER, HALFWAY, WING, goal], [ROCHDALE["corner"], ROCHDALE["tv_arc"], ROCHDALE["perimeter"], ROCHDALE["behind_goal"]]),
        "nielsen midpoints, zones treated as equal length": np.select([HALFWAY, WING | CORNER, goal], [NIELSEN["halfway"], NIELSEN["corner"], NIELSEN["behind_goal"]]),
        "same price per metre": np.ones(boards.N)}
    groups = dict(halfway=HALFWAY, wing=WING, corner=CORNER, goal_far_side=~FAR & (boards.POS > 0), goal_camera_side=~FAR & (boards.POS <= 0))
    m = M.learned_map(r)
    split = lambda w: {g: round(float(budget * M.unit(w)[i].sum())) for g, i in groups.items()}
    out = dict(budget=budget, metres={g: int(i.sum()) for g, i in groups.items()}, exposure_map=split(m), plans={})
    boot = [M.learned_map(r[rng.integers(0, len(r), len(r))]) for _ in range(draws)]
    for n, w in plans.items():
        w = w.astype(float)
        moved = [M.misplaced(w, b) * budget / 100 for b in boot]
        per = m / M.unit(w)                       # exposure per pound, 1 = average pound
        out["plans"][n] = dict(split=split(w), moved=round(M.misplaced(w, m) * budget / 100), moved_95=[round(float(v)) for v in np.percentile(moved, [2.5, 97.5])],
                               exposure_per_pound={g: round(float(np.average(per[i], weights=M.unit(w)[i])), 2) for g, i in groups.items()})
    return out


def run():
    ms = data.split()["explore"] + data.split()["sealed"]
    S = [data.summary(m) for m in ms]
    sw, mean, sd = swings(S)
    E = [ends(m) for m in ms]
    strong, gap = np.array([e["strong"] for e in E]), np.array([e["gap"] for e in E])
    big = gap >= 10
    halves = np.array([e["halves"] for e in E])
    out = dict(note="Exploratory, after the sealed test, all 20 matches. Main-camera exposure only.", swings=sw,
               strength=dict(measure="regular-season points at season end, known only afterwards", all_matches=interval(strong), above_half=int((strong > .5).sum()), n=len(strong),
                             gap_10_or_more=interval(strong[big]), gap_10_n=int(big.sum()), gap_10_above_half=int((strong[big] > .5).sum()),
                             home_side=interval([e["home"] for e in E]), per_half_range=[float(halves.min()), float(halves.max())],
                             fixed_end_share_range=[round(min(e["fixed_right"] for e in E), 2), round(max(e["fixed_right"] for e in E), 2)]),
               budget=resplit(S))
    json.dump(out, open(os.path.join(RESULTS, "followup.json"), "w"), indent=1)
    return out
