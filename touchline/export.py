"""Compact JSON for an interactive page. Contains positions only: no names, ids or shirt numbers."""
import json
import os
import numpy as np
from . import boards, data, models as M
from .score import RESULTS, shares

WEB = os.path.join(data.ROOT, "web")
CREDIT = "Tracking data: SkillCorner Open Data, MIT licence, https://github.com/SkillCorner/opendata"
SECONDS, FPS = 90, 5


def _dump(name, obj):
    path = os.path.join(WEB, name)
    with open(path, "w", newline="\n") as f:
        json.dump(obj, f, separators=(",", ":"))
    print(name, os.path.getsize(path))


def geometry():
    return dict(
        credit=CREDIT, units="metres from the centre spot; x along the pitch, y away from the camera, z up",
        pitch=dict(length=105, width=68, penalty_area=[16.5, 40.32], goal_area=[5.5, 18.32], circle=9.15, penalty_spot=11, goal=[7.32, 2.44]),
        boards=dict(offset=boards.OFFSET, height=boards.HEIGHT, assumed=True,
                    order="105 far-side metres from left to right, then the left goal line and the right goal line, 67 each, camera side first",
                    segments=boards.segments().round(2).tolist(), zone=M.ZONE6.tolist(), zone_names=M.ZONE6_NAMES),
        projection=["forward=(sin pan cos tilt, cos pan cos tilt, -sin tilt)", "right=(cos pan, -sin pan, 0)", "up=(sin pan sin tilt, cos pan sin tilt, cos tilt)",
                    "v=point-seat; depth=v.forward; X=focal*(v.right)/depth; Y=focal*(v.up)/depth", "in picture when |X|<1 and |Y|<9/16"])


def cameras(S):
    out = {}
    for s in S:
        out.setdefault(s["venue"], dict(pitch=[s["length"], s["width"]], matches=[]))["matches"].append(
            dict(match=s["match"], sealed=s["match"] in data.split()["sealed"], seat_by_half=s["seat"].round(2).tolist(), median_misfit=round(float(s["misfit"][0]), 3)))
    return dict(credit=CREDIT, note="Seats recovered from the picture corners; not surveyed positions.", venues=out)


def exposure(S):
    r = shares(S) * boards.N
    T = np.array([s["T"].sum(0) for s in S])
    main = np.array([s["sec"].sum() for s in S])
    f = json.load(open(os.path.join(RESULTS, "followup.json")))
    frozen = np.load(os.path.join(data.ROOT, "models", "frozen.npz"))
    return dict(credit=CREDIT, note="Main-camera exposure only, 20 matches. 1 = average metre.", mean=r.mean(0).round(3).tolist(), sd=r.std(0, ddof=1).round(3).tolist(),
                seconds_per_match=T.mean(0).round(0).astype(int).tolist(), share_of_main_camera_time=(T / main[:, None]).mean(0).round(3).tolist(),
                main_camera_minutes=round(float(main.mean() / 60), 1), tested_forecast=(frozen["learned_map"] * boards.N).round(3).tolist(),
                tested_tariff=(frozen["zone6"] * boards.N).round(3).tolist(), budget=f["budget"])


def pick(matches):
    """The 90 seconds with full camera and ball cover that pan the most."""
    best = (0,)
    n = SECONDS * 10
    for m in matches:
        cam, z = data.recover(m), np.load(os.path.join(data.DATA, f"{m}.npz"))
        ok = (cam["misfit"] < .4) & np.isfinite(z["B"][:, 0]) & (z["P"][:, :, 0] > -30000).all(1)
        good = np.r_[0, np.cumsum(ok)]
        step = np.r_[0, np.cumsum(np.abs(np.nan_to_num(np.diff(cam["pose"][:, 0], append=np.nan))))]
        for i in range(0, len(ok) - n, 25):
            if good[i + n] - good[i] == n and cam["half"][i] == cam["half"][i + n] and z["F"][i + n, 0] - z["F"][i, 0] == n:
                pan = cam["pose"][i:i + n, 0]
                if pan.min() < -.35 and pan.max() > .35 and step[i + n] - step[i] > best[0]:
                    best = (step[i + n] - step[i], m, i)
    return best


def segment(matches):
    travel, m, i = pick(matches)
    cam, z, j = data.recover(m), np.load(os.path.join(data.DATA, f"{m}.npz")), data.info(m)
    k = np.arange(i, i + SECONDS * 10, 10 // FPS)
    p = cam["pose"][k]
    half = int(cam["half"][i])
    cm = lambda v: np.round(np.nan_to_num(v) * 100).astype(int).tolist()
    return dict(credit=CREDIT, match=m, venue=j["stadium"]["name"], half=half, start_second=float(z["F"][i, 2]), fps=FPS, pitch=[j["pitch_length"], j["pitch_width"]],
                seat=cam["seat"][half - 1].round(3).tolist(), pose_scale=[1e-4, 1e-4, 1e-3], pose_columns=["pan", "tilt", "focal"],
                pose=np.c_[np.round(p[:, :2] * 1e4), np.round(np.exp(p[:, 2]) * 1e3)].astype(int).tolist(),
                ball_cm=cm(z["B"][k, :3]), players_dm="per frame: 22 rows of x, y, seen (0 = position estimated off screen); rows 0-10 home, 11-21 away",
                players=z["P"][k].reshape(len(k), -1).tolist())


def run():
    os.makedirs(WEB, exist_ok=True)
    ms = data.split()["explore"] + data.split()["sealed"]
    S = [data.summary(m) for m in ms]
    _dump("geometry.json", geometry())
    _dump("cameras.json", cameras(S))
    _dump("exposure.json", exposure(S))
    _dump("segment.json", segment(ms))
