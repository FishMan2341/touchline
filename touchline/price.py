"""Price one board from its place and length, using the exported 20-match exposure map."""
import argparse
import json
import os
import numpy as np
from . import boards, data, models as M
from .followup import CORNER, FAR, NIELSEN, ROCHDALE

SIDES = {"far": slice(0, 105), "left": boards.LEFT, "right": boards.RIGHT}


def tables():
    """Per-metre share of one budget under the map and two published price lists, plus airtime and spread."""
    e = json.load(open(os.path.join(data.ROOT, "web", "exposure.json")))
    goal = ~FAR
    halfway = M.ZONE6 == 0
    lists = dict(rochdale=np.select([CORNER, FAR, goal], [ROCHDALE["corner"], ROCHDALE["tv_arc"], ROCHDALE["behind_goal"]]),
                 nielsen=np.select([halfway, FAR, goal], [NIELSEN["halfway"], NIELSEN["corner"], NIELSEN["behind_goal"]]))
    mean = np.array(e["mean"])
    return dict(map=M.unit(boards.symmetric(mean)), **{k: M.unit(v.astype(float)) for k, v in lists.items()},
                seconds=boards.symmetric(np.array(e["seconds_per_match"], float)),
                spread=boards.symmetric(np.array(e["sd"])) / mean.sum())


def weights(side, at, length):
    """Metres of each 1 m segment that the board covers."""
    pos = boards.POS[SIDES[side]]
    if length <= 0 or at - length / 2 < pos[0] - .5 or at + length / 2 > pos[-1] + .5:
        raise ValueError(f"that board does not fit: the {side} side runs from {pos[0] - .5:g} to {pos[-1] + .5:g} m")
    w = np.zeros(boards.N)
    w[SIDES[side]] = np.clip(np.minimum(at + length / 2, pos + .5) - np.maximum(at - length / 2, pos - .5), 0, 1)
    return w


def quote(side, at, length, budget=100000.):
    t, w = tables(), weights(side, at, length)
    q = {k: float(budget * (w @ t[k])) for k in ("map", "rochdale", "nielsen", "spread")}
    return dict(q, seconds=float(w @ t["seconds"] / w.sum()), share=q["map"] / budget)


def place(side, at):
    if side == "far":
        return "on the far touchline, " + ("at halfway" if at == 0 else f"{abs(at):g} m {'left' if at < 0 else 'right'} of halfway")
    where = "level with the goal" if at == 0 else f"{abs(at):g} m from the goal's centre, {'far from' if at > 0 else 'near'} the camera"
    return f"behind the {side} goal, {where}"


def text(side, at, length, budget=100000.):
    q = quote(side, at, length, budget)
    m, s = divmod(round(q["seconds"]), 60)
    lo, hi = q["map"] - q["spread"], q["map"] + q["spread"]
    return "\n".join([
        f"{length:g} m board {place(side, at)}", "",
        f"  Main-camera airtime    {m} min {s:02d} s in an average match",
        f"  Share of exposure      {q['share']:.2%} of all camera-facing boards", "",
        f"  Its part of a {budget:,.0f} perimeter budget",
        f"    by exposure          {q['map']:,.0f}  ({max(lo, 0):,.0f} to {hi:,.0f}, one SD between matches)",
        f"    Rochdale AFC list    {q['rochdale']:,.0f}",
        f"    Nielsen estimates    {q['nielsen']:,.0f}", "",
        "Main camera only. Replays and close-ups are not measured."])


def main(argv):
    p = argparse.ArgumentParser(prog="python -m touchline price", description="Price one pitch-side board by main-camera exposure.")
    p.add_argument("--side", choices=SIDES, default="far", help="far touchline, or behind the left or right goal")
    p.add_argument("--at", type=float, default=0., help="centre of the board in metres: from halfway (right is positive), or from the goal's centre (away from the camera is positive)")
    p.add_argument("--length", type=float, default=6., help="metres (default 6, about 20 ft)")
    p.add_argument("--budget", type=float, default=100000., help="total for every camera-facing board, any currency")
    a = p.parse_args(argv)
    try:
        print(text(a.side, a.at, a.length, a.budget))
    except ValueError as e:
        p.error(str(e))
