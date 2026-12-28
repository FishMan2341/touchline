"""Build site/index.html (the short page), site/details/index.html (the full page) and site/data.json from the result files.

    python site/generator/build.py

Every number on both pages is a {{name}} in a template, filled here and in front.py from results/*.json, web/*.json
or a published figure quoted in RESEARCH_LEDGER.md. share.png is a 1200 by 627 screenshot of share.html. An unknown name, or a number typed by hand, stops the build.
"""
import html
import io
import contextlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE, ROOT = HERE.parent, HERE.parent.parent
sys.path[:0] = [str(ROOT), str(HERE)]
import numpy as np                                    # noqa: E402
from touchline import boards, followup, price          # noqa: E402
import front                                          # noqa: E402

load = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
SEALED, FOLLOW, AUDIT = load("results/sealed.json"), load("results/followup.json"), load("results/audit.json")
HALVES = AUDIT["halves"]          # far half over near half; the frozen code's own figure is SEALED["far_near_ratio"]
for _q, _r in zip(SEALED["matches"], HALVES["per_match"]): _q["halves"] = _r
EXPO, CAMS, CLIP = load("web/exposure.json"), load("web/cameras.json"), load("web/segment.json")
LEDGER = (ROOT / "RESEARCH_LEDGER.md").read_text(encoding="utf-8")
INK, SOFT, HAIR, GREEN, GREY = "ink", "soft", "hair", "map", "list"
num = lambda v, d=0: f"{v:,.{d}f}".replace("-", "\u2212")
esc = html.escape


# ---------- data.json for the playable clip
def intervals(on):
    """Frames in which a metre is on screen, as [start, end) runs."""
    e = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0]))
    return e.reshape(-1, 2).tolist()


def clip():
    pose = np.array(CLIP["pose"]) * CLIP["pose_scale"]
    pose[:, 2] = np.log(pose[:, 2])
    on, _ = boards.exposure(pose, np.array(CLIP["seat"]), boards.segments(*map(float, CLIP["pitch"])))
    t = price.tables()
    keep = ("credit", "start_second", "fps", "pitch", "seat", "pose_scale", "pose", "ball_cm", "players")
    return dict({k: CLIP[k] for k in keep}, on=[intervals(on[:, i]) for i in range(boards.N)], match_seconds=t["seconds"].round(1).tolist(),
                map=t["map"].round(7).tolist(), rochdale=t["rochdale"].round(7).tolist())


# ---------- small SVG kit
class Svg:
    def __init__(self, w, h, title):
        self.w, self.h, self.title, self.o = w, h, title, []

    def add(self, s):
        self.o.append(s)

    def rect(self, x, y, w, h, c, tip="", r=0):
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" class="{c}"' + (f' rx="{r}"' if r else "") + (f' data-tip="{esc(tip)}"' if tip else "") + "/>")

    def line(self, x1, y1, x2, y2, c=HAIR):
        self.add(f'<path d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}" class="{c}"/>')

    def dot(self, x, y, c, tip="", r=5.5):
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" class="{c}"/>' + (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="13" class="hit" data-tip="{esc(tip)}"/>' if tip else ""))

    def text(self, x, y, s, a="start", c=SOFT):
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{a}" class="{c}">{esc(s)}</text>')

    def out(self, cls):
        return f'<svg class="{cls}" viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{esc(self.title)}">{"".join(self.o)}</svg>'


def both(draw, wide, narrow, mid=None):
    """One drawing per screen size, so that the type keeps its size; CSS shows one of them."""
    return draw(wide).out("wide full" if mid else "wide") + (draw(mid).out("mid") if mid else "") + draw(narrow).out("narrow")


def table(head, rows, caption):
    th = "".join(f'<th scope="col">{esc(h)}</th>' for h in head)
    tr = "".join(f'<tr><th scope="row">{esc(str(r[0]))}</th>' + "".join(f"<td>{esc(str(c))}</td>" for c in r[1:]) + "</tr>" for r in rows)
    return f'<details class="data"><summary>Show the numbers<span class="vh">: {esc(caption)}</span></summary><div role="region" tabindex="0" aria-label="{esc(caption)}, table"><table><caption class="vh">{esc(caption)}</caption><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div></details>'


# ---------- charts
SEC = np.array(EXPO["seconds_per_match"], float)
GOAL = (SEC[boards.LEFT] + SEC[boards.RIGHT]) / 2 / 60
Y = boards.END_Y


def profile(w):
    h, l, r, t, b = 330, 34, 8, 30, 62
    s = Svg(w, h, "Main-camera minutes per match for each metre behind the goal, from the camera side to the far side. The far half is several times higher.")
    x = lambda v: l + (v + 33.5) / 67 * (w - l - r)
    y = lambda v: h - b - v / 16 * (h - t - b)
    for v in (0, 5, 10, 15):
        s.line(l, y(v), w - r, y(v)); s.text(l - 8, y(v) + 4, str(v), "end")
    s.text(0, 14, "Minutes on the main camera in an average match")
    bw = (w - l - r) / 67
    for v, m in zip(Y, GOAL):
        where = "level with the centre of the goal" if v == 0 else f"{abs(v):.0f} m from the goal's centre, {'far side' if v > 0 else 'camera side'}"
        s.rect(x(v - .5) + .75, y(m), bw - 1.5, y(0) - y(m), GREEN if v > 0 else GREY if v < 0 else "mid", f"{m:.1f} min, {where}")
    s.rect(x(-3.66), h - b + 5, x(3.66) - x(-3.66), 5, "goal")
    s.text(x(0), h - b + 26, "Goal", "middle")
    s.text(x(-33.5), h - b + 26, "Near half", c=INK); s.text(x(-33.5), h - b + 45, "camera side")
    s.text(x(33.5), h - b + 26, "Far half", "end", INK); s.text(x(33.5), h - b + 45, "opposite the camera" if w > 500 else "opposite side", "end")
    return s


def ratios(w):
    m = SEALED["matches"]
    mean, lo, hi = HALVES["geomean_lo_hi"]
    row, top, l = 32, 48, 158
    h = top + row * 7 + 34
    s = Svg(w, h, f"Far half over near half airtime in six sealed matches. Average {mean}, 95% interval {lo} to {hi}. Every match is above the mark of 3.")
    x = lambda v: l + (v - 1) / 6 * (w - l - 12)
    base = top + row * 7
    for v in range(1, 8):
        s.line(x(v), top - 8, x(v), base); s.text(x(v), base + 20, f"{v}\u00d7", "middle")
    s.line(x(3), top - 12, x(3), base, "ref"); s.text(x(3), top - 20, "mark set in advance: 3\u00d7", "middle")
    seen = {}
    for i, q in enumerate(m):
        yy = top + row * i + 10
        seen[q["venue"]] = seen.get(q["venue"], 0) + 1
        n = q["venue"].replace("Melbourne Rectangular Stadium", "Melbourne Rect.").replace(" Stadium", "")
        n += f", match {seen[q['venue']]}" if sum(p["venue"] == q["venue"] for p in m) > 1 else ""
        s.text(0, yy + 4.5, n); s.dot(x(q["halves"]), yy, GREEN, f"{q['halves']:.2f} times, {q['venue']}")
    yy = top + row * 6 + 12
    s.text(0, yy + 4.5, "Average, 95% interval", c=INK)
    s.rect(x(lo), yy - 5, x(hi) - x(lo), 10, "band", f"95% interval {lo} to {hi}"); s.rect(x(mean) - 1.5, yy - 9, 3, 18, GREEN, f"Average {mean}")
    return s


PLANS = [("flat", "One price for every metre", ""), ("zone4", "One price behind the goals", "4 zones"), ("zone6", "Three prices behind the goals", "6 zones"), ("learned_map", "Metre-by-metre map", "")]


def ladder(w):
    small = w < 500
    row, l, top = (58, 0, 8) if small else (50, 250, 8)
    h = top + row * 4 + 46
    s = Svg(w, h, "Share of a budget on the wrong metres, by pricing method, in six sealed matches: " + ", ".join(f"{n.lower()} {SEALED['mean_misplaced_pct'][k]}%" for k, n, _ in PLANS))
    x = lambda v: l + 8 + v / 35 * (w - l - 22)
    base = top + row * 4
    for v in range(0, 36, 5):
        if small and v % 10: continue
        s.line(x(v), top, x(v), base); s.text(x(v), base + 20, f"{v}%", "middle")
    s.text(x(0) - 8 if small else x(0), base + 40, "Budget on the wrong metres")
    for i, (k, n, z) in enumerate(PLANS):
        yy = top + row * i + (38 if small else row / 2)
        mean = SEALED["mean_misplaced_pct"][k]
        c = GREEN if k == "learned_map" else GREY
        s.text(0, yy - 20 if small else yy + 5, n + (f" ({z})" if z and small else ""), c=INK)
        if z and not small: s.text(0, yy + 22, z)
        for q in SEALED["matches"]:
            s.dot(x(q["error"][k]), yy, c + " faint", f"{q['error'][k]:.1f}%, {q['venue']}", 4.5)
        s.rect(x(mean) - 2, yy - 11, 4, 22, c + " mean", f"Average {mean:.1f}%")
        far = max(q["error"][k] for q in SEALED["matches"])
        s.text(x(far) + 13, yy + 5, f"{mean:.1f}%", c=INK) if x(far) < w - 60 else s.text(x(min(q["error"][k] for q in SEALED["matches"])) - 12, yy + 5, f"{mean:.1f}%", "end", INK)
    return s


def gains(w):
    small = w < 500
    l, row, top = (0, 62, 46) if small else (215, 50, 46)
    h = top + 2 * row + 46
    G = SEALED["gain_over_zone6"]
    s = Svg(w, h, "Gain over the six-zone price list in percentage points. Learned map: interval above zero. Stadium model: interval crosses zero.")
    x = lambda v: l + 14 + (v + 2) / 6 * (w - l - 28)
    base = top + 2 * row
    for v in range(-2, 5):
        s.line(x(v), top - 8, x(v), base); s.text(x(v), base + 20, num(v), "middle")
    s.line(x(0), top - 12, x(0), base, "ref"); s.text(x(0), top - 20, "0 = no better than the price list", "middle")
    s.text(w if small else x(4), base + 40, "Points of budget saved, 95% interval", "end")
    for i, (k, n, c) in enumerate([("learned_map", "Metre-by-metre map", GREEN), ("stadium", "Stadium-specific model", GREY)]):
        m, lo, hi = G[k]["mean_lo_hi"]
        yy = top + row * i + (40 if small else row / 2)
        s.text(0, yy - 20 if small else yy + 5, n, c=INK)
        s.rect(x(lo), yy - 5, x(hi) - x(lo), 10, "band" if c == GREEN else "band dull", f"{num(lo, 2)} to {num(hi, 2)}")
        s.dot(x(m), yy, c, f"Average gain {num(m, 2)} points", 6.5)
    return s


def coverage(w):
    m = SEALED["matches"]
    row, l, top = 30, 158, 26
    h = top + row * 6 + 6
    s = Svg(w, h, "Share of frames where the main camera could be recovered, six sealed matches: " + ", ".join(f"{100 - round(100 * (1 - q['covered']))}%" for q in m))
    x = lambda v: l + v * (w - l)
    s.text(x(0), 14, "Measured", c=INK); s.text(w, 14, "Not measured", "end", INK)
    seen = {}
    for i, q in enumerate(m):
        yy = top + row * i
        seen[q["venue"]] = seen.get(q["venue"], 0) + 1
        n = q["venue"].replace("Melbourne Rectangular Stadium", "Melbourne Rect.").replace(" Stadium", "")
        n += f", match {seen[q['venue']]}" if sum(p["venue"] == q["venue"] for p in m) > 1 else ""
        s.text(0, yy + 15, n)
        c = q["covered"]
        s.rect(x(0), yy, x(c) - x(0) - 1, 20, GREEN, f"Main camera recovered in {100 - round(100 * (1 - c))}% of frames"); s.rect(x(c) + 1, yy, w - x(c) - 1, 20, "void", f"{1 - c:.0%} of frames not measured")
        s.text(x(0) + 8, yy + 15, f"{100 - round(100 * (1 - c))}%", c="on")
    return s


def seats():
    out = []
    for v, d in CAMS["venues"].items():
        for m in d["matches"]:
            s = np.array(m["seat_by_half"]).mean(0)
            out.append((v, -s[1], s[2], m["median_misfit"]))
    return out


def elevation(w):
    """Side view, true scale: camera seats on the left, the pitch on the right."""
    small = w < 500
    x0, x1 = 100, (-44 if not small else -2)
    k = w / (x0 - x1)
    up = 25 if not small else 36
    h = int(up * k + 60)
    g = h - 56
    s = Svg(w, h, f"Side view of {len(CAMS['venues'])} stadiums. Camera seats sit {min(q[1] for q in seats()):.0f} to {max(q[1] for q in seats()):.0f} metres from the centre spot and {min(q[2] for q in seats()):.0f} to {max(q[2] for q in seats()):.0f} metres up.")
    x = lambda d: (x0 - d) * k
    y = lambda z: g - z * k
    s.rect(x(34), g, x(max(-34, x1)) - x(34), 5, "turf")
    s.line(0, g, w, g, "ground")
    for d in ((80, 60, 40, 20, 0, -20) if not small else (80, 60, 40, 20)):
        s.line(x(d), g + 5, x(d), g + 11, "ground"); s.text(x(d), g + 28, f"{d} m" if d > 0 else "centre spot" if d == 0 else f"{-d} m", "middle", "light")
    for z in (10, 20):
        s.line(0, y(z), w, y(z), "faintline"); s.text(w, y(z) - 6, f"{z} m up", "end", "light")
    S = seats()
    by = {}
    for v, d, z, _ in S:
        by.setdefault(v, []).append((d, z))
    sky = by["Sky Stadium"][0]
    s.line(x(sky[0]), y(sky[1]), x(0), y(0), "sight")
    low = min(S, key=lambda q: q[1])
    s.line(x(low[1]), y(low[2]), x(0), y(0), "sight")
    for v, d, z, mis in S:
        s.dot(x(d), y(z), "seat", f"{v}: {d:.0f} m from the centre spot, {z:.0f} m up", 5 if not small else 4)
    s.text(x(sky[0]) - 4 if not small else 0, y(sky[1]) + 22, "Sky Stadium", c="light")
    s.text(x(low[1]) + 12, y(low[2]) - 12, low[0], c="light")
    ms = max(S, key=lambda q: q[2] if "Mount" in q[0] else 0)
    s.text(x(ms[1]) - 4 if not small else 0, y(ms[2]) - 14, "Mount Smart", c="light")
    s.text(x(0) if not small else x(20), g + 48, "Pitch", "middle", "light")
    return s


# ---------- the rate card
def rate_card():
    b = FOLLOW["budget"]
    A, B = b["plans"]["rochdale, arc = far side up to the corners"], b["plans"]["nielsen midpoints, zones treated as equal length"]
    cols = [("Rochdale AFC price list", A["split"], ""), ("Nielsen zone estimates", B["split"], ""), ("Main-camera exposure", b["exposure_map"], "ours")]
    zones = [("Facing the camera", [("halfway", "Halfway"), ("wing", "Wings"), ("corner", "Corners")]), ("Behind the goals", [("goal_far_side", "Far half"), ("goal_camera_side", "Near half")])]
    top = max(v for _, s, _ in cols for v in s.values())
    cell = lambda v, c, tag="td": f'<{tag} class="n {c}"><span>\u00a3{num(round(v, -2))}</span>' + (f'<i style="width:{v / top * 100:.1f}%"></i>' if tag == "td" else "") + f"</{tag}>"
    o = ['<table class="card"><caption class="vh">How \u00a3100,000 splits across the boards under two published price lists and under main-camera exposure</caption><thead><tr><th scope="col">Position</th>']
    o += [f'<th scope="col" class="n {c}">{n}</th>' for n, _, c in cols] + ["</tr></thead>"]
    for name, zs in zones:
        o.append(f'<tbody><tr class="sum"><th scope="rowgroup">{name}</th>' + "".join(f'<td class="n {c}">\u00a3{num(round(sum(s[z] for z, _ in zs), -2))}</td>' for _, s, c in cols) + "</tr>")
        for z, lab in zs:
            o.append(f'<tr><th scope="row">{lab} <small>{b["metres"][z]} m</small></th>' + "".join(cell(s[z], c) for _, s, c in cols) + "</tr>")
        o.append("</tbody>")
    mv = lambda p: f'<td class="n">\u00a3{num(round(p["moved"], -2))}<small>\u00a3{num(round(p["moved_95"][0], -2))} to \u00a3{num(round(p["moved_95"][1], -2))}</small></td>'
    o.append(f'<tfoot><tr><th scope="row">Would move to match exposure<small>95% range from match to match</small></th>{mv(A)}{mv(B)}<td class="n ours"></td></tr></tfoot></table>')
    return "".join(o)


def values():
    m, g, r = SEALED["mean_misplaced_pct"], SEALED["gain_over_zone6"], SEALED["far_near_ratio"]
    b = FOLLOW["budget"]
    roch, alt = b["plans"]["rochdale, arc = far side up to the corners"], b["plans"]["rochdale, arc = halfway only"]
    niel = b["plans"]["nielsen midpoints, zones treated as equal length"]
    goal = lambda s: s["goal_far_side"] + s["goal_camera_side"]
    cov = [q["covered"] for q in SEALED["matches"]]
    sky = next(q for q in SEALED["matches"] if q["venue"] == "Sky Stadium")
    pub = re.search(r"far/near gap is about (\d+\.\d+) against (\d+\.\d+) for ours on that layout, and sideline/goal (\d+\.\d+) against (\d+\.\d+)", LEDGER).groups()
    S = seats()
    kayo = [q[2] for q in S if q[0] == "Kayo Stadium"]
    k = lambda v: num(round(v, -3))
    pt = lambda t: dict(mean=num(t[0], 2), lo=num(t[1], 2), hi=num(t[2], 2))
    mp, st = pt(g["learned_map"]["mean_lo_hi"]), pt(g["stadium"]["mean_lo_hi"])
    far, near = price.quote("right", 20, 6), price.quote("right", -20, 6)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        price.main(["--side", "right", "--at", "20", "--length", "6"])
    v = dict(
        **{n: num(v, 1) for n, v in zip(("ratio", "ratio_lo", "ratio_hi"), HALVES["geomean_lo_hi"])}, ratio_min=num(min(HALVES["per_match"]), 1),
        **{n: num(v, 2) for n, v in zip(("code_ratio", "code_lo", "code_hi"), r["geomean_lo_hi"])}, **{f"gap_{o}": num(AUDIT["without_camera_model"][f"{o} m"]["halves"][0], 1) for o in (0, 4, 8)},
        err_map=num(m["learned_map"], 2), err_six=num(m["zone6"], 2), err_four1=num(m["zone4"], 1), err_six1=num(m["zone6"], 1), wins=g["learned_map"]["wins"], n=g["learned_map"]["n"],
        gain=mp["mean"], gain_lo=mp["lo"], gain_hi=mp["hi"], st_gain=st["mean"], st_lo=st["lo"], st_hi=st["hi"], sky_model=num(sky["error"]["stadium"], 1), sky_list=num(sky["error"]["zone6"], 1),
        roch_goal=k(goal(roch["split"])), map_goal=k(goal(b["exposure_map"])), niel_move=k(niel["moved"]), alt_move=num(round(alt["moved"], -2)), roch_move=num(round(roch["moved"], -2)), metres=sum(b["metres"].values()),
        unseen_lo=round(100 * (1 - max(cov))), unseen_hi=round(100 * (1 - min(cov))), pub_side=pub[2], our_side=pub[3], pub_far=pub[0], our_far=pub[1],
        matches=sum(len(d["matches"]) for d in CAMS["venues"].values()), stadiums=len(CAMS["venues"]), trained=sum(not q["sealed"] for d in CAMS["venues"].values() for q in d["matches"]),
        kayo_gap=round(max(kayo) - min(kayo)), seat_near=round(min(q[1] for q in S)), seat_far=round(max(q[1] for q in S)), seat_low=round(min(q[2] for q in S)), seat_high=round(max(q[2] for q in S)),
        misfit_lo=num(min(AUDIT["misfit_median_full_weight_m"]), 2), misfit_hi=num(max(AUDIT["misfit_median_full_weight_m"]), 2), offset=f"{boards.OFFSET:g}", height=f"{boards.HEIGHT:g}",
        clip_seconds=round(len(CLIP["pose"]) / CLIP["fps"]), roch_goal_price=num(followup.ROCHDALE["behind_goal"]), roch_arc_price=num(followup.ROCHDALE["tv_arc"]), roch_corner_price=num(followup.ROCHDALE["corner"]),
        niel_half=num(followup.NIELSEN["halfway"]), niel_corner=num(followup.NIELSEN["corner"]), niel_goal=num(followup.NIELSEN["behind_goal"]),
        far_price=num(far["map"]), near_price=num(near["map"]), one_price=num(far["rochdale"]), cli=esc(buf.getvalue().strip()))
    mt = lambda q: q["venue"]
    v.update(
        chart_profile=both(profile, 800, 350) + table(["Metres from the goal's centre", "Minutes per match"], [(f"{abs(a):.0f} m, {'far' if a > 0 else 'camera'} side" if a else "Centre", f"{GOAL[list(Y).index(a)]:.1f}") for a in range(-32, 33, 8)], "Main-camera minutes behind the goal"),
        chart_ratios=both(ratios, 780, 350) + table(["Match", "Far half over near half"], [(mt(q), f"{q['halves']:.2f}") for q in SEALED["matches"]], "Far over near airtime by match"),
        chart_ladder=both(ladder, 1360, 350, 780) + table(["Match"] + [n for _, n, _ in PLANS], [(mt(q), *[f"{q['error'][k]:.1f}%" for k, _, _ in PLANS]) for q in SEALED["matches"]] + [("Average", *[f"{m[k]:.1f}%" for k, _, _ in PLANS])], "Budget on the wrong metres by match"),
        chart_gains=both(gains, 640, 350), chart_coverage=both(coverage, 640, 350), rate_card=rate_card(),
        chart_seats=both(elevation, 1360, 350, 780) + table(["Stadium", "Distance from centre spot", "Height"], [(a, f"{d:.0f} m", f"{z:.0f} m") for a, d, z, _ in S], "Recovered camera seats"))
    return {k: str(x) for k, x in v.items()}


def fill(template, v):
    body = re.sub(r"<(style|script)\b.*?</\1>|<head>.*?</head>|<svg.*?</svg>|<!--.*?-->", "", template, flags=re.S)
    typed = [t for t in re.findall(r">([^<]*\d[^<]*)<", re.sub(r"\{\{\w+\}\}", "", body)) if not re.search(r"data-ok", t)]
    allowed = [html.unescape(a) for a in re.findall(r"<!-- typed: (.*?) -->", template)]
    for t in map(html.unescape, typed):
        rest = t
        for a in sorted(allowed, key=len, reverse=True): rest = rest.replace(a, "")
        if re.search(r"\d", rest): sys.exit(f"number typed by hand in the template: {t.strip()!r}")
    missing = set(re.findall(r"\{\{(\w+)\}\}", template)) - set(v)
    if missing: sys.exit(f"no value for {sorted(missing)}")
    page = re.sub(r"\s*<!-- typed: .*? -->", "", re.sub(r"\{\{(\w+)\}\}", lambda m: v[m.group(1)], template))
    parts = re.split(r"(<pre.*?</pre>|<script.*?</script>)", page, flags=re.S)
    return "".join(p if i % 2 else re.sub(r"(?<=[\d.]) (?=(m|ft|points)\b(?![^<]*\">))", "&nbsp;", p) for i, p in enumerate(parts))


def pages():
    """Every page the build writes, as {path: text}."""
    V = values()
    F = front.values(sys.modules[__name__], V)
    read = lambda n: (HERE / n).read_text(encoding="utf-8")
    return {SITE / "index.html": fill(read("index.template.html"), F), SITE / "details/index.html": fill(read("details.template.html"), V), HERE / "share.html": fill(read("share.template.html"), F),
            SITE / "data.json": json.dumps(clip(), separators=(",", ":"))}


if __name__ == "__main__":
    for path, text in pages().items():
        path.write_text(text, encoding="utf-8", newline="\n")
        print(path.relative_to(SITE).as_posix(), path.stat().st_size)
