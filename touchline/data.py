"""Stream SkillCorner Open Data (MIT) into compact arrays, then recover the camera."""
import hashlib
import json
import os
import time
import urllib.request
import numpy as np
from . import boards, camera

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
BASE = "https://media.githubusercontent.com/media/SkillCorner/opendata/master/data/matches/{0}/{0}_{1}"
RAW = "https://raw.githubusercontent.com/SkillCorner/opendata/master/data/matches/{0}/{0}_{1}"
KEYS = [f"{a}_{b}" for b in ("top_left", "bottom_left", "bottom_right", "top_right") for a in "xy"]


def split():
    return json.load(open(os.path.join(ROOT, "models", "split.json")))


def _open(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-script/1.0"}), timeout=60)


def fetch(match):
    out = os.path.join(DATA, f"{match}.npz")
    if os.path.exists(out):
        return
    os.makedirs(DATA, exist_ok=True)
    for attempt in range(6):
        try:
            _fetch(match, out)
            return
        except OSError as e:
            print(match, "retry", repr(e)[:90], flush=True)
            time.sleep(5)
    raise RuntimeError(f"could not download {match}")


def _fetch(match, out):
    info = json.load(_open(RAW.format(match, "match.json")))
    team = {p["id"]: int(p["team_id"] != info["home_team"]["id"]) for p in info["players"]}
    dm = lambda v: -32768 if v is None else int(round(v * 10))
    F, C, B, P = [], [], [], []
    sha = hashlib.sha256()
    with _open(BASE.format(match, "tracking_extrapolated.jsonl")) as r:
        for line in r:
            sha.update(line)
            d = json.loads(line)
            if d["period"] is None:
                continue
            h, m, s = d["timestamp"].split(":")
            g = {None: -1, "home team": 0, "away team": 1}.get(d["possession"]["group"], -2)
            F.append((d["frame"], d["period"], int(h) * 3600 + int(m) * 60 + float(s), g, d["possession"]["player_id"] or -1))
            ic = d["image_corners_projection"] or {}
            C.append([np.nan if ic.get(k) is None else ic[k] for k in KEYS])
            B.append([np.nan if d["ball_data"][k] is None else float(d["ball_data"][k]) for k in ("x", "y", "z", "is_detected")])
            row, i = [[-32768] * 3 for _ in range(22)], [0, 11]
            for p in d["player_data"]:
                q = team.get(p["player_id"], 0)
                if i[q] < 11 * (q + 1):
                    row[i[q]] = [dm(p["x"]), dm(p["y"]), int(p["is_detected"])]
                    i[q] += 1
            P.append(row)
    json.dump(info, open(out[:-4] + "_match.json", "w"))
    np.savez_compressed(out + ".tmp.npz", F=np.array(F, float), C=np.array(C, np.float32),
                        B=np.array(B, np.float32), P=np.array(P, np.int16), sha=sha.hexdigest())
    os.replace(out + ".tmp.npz", out)


def info(match):
    return json.load(open(os.path.join(DATA, f"{match}_match.json")))


def recover(match):
    """Seats per half and pose per frame; cached."""
    path = os.path.join(DATA, f"{match}_camera.npz")
    if not os.path.exists(path):
        z = np.load(os.path.join(DATA, f"{match}.npz"))
        C, half = z["C"].astype(float), z["F"][:, 1]
        pose, misfit, seats = np.full((len(C), 3), np.nan), np.full(len(C), np.nan), []
        for p in (1, 2):
            k = np.flatnonzero((half == p) & np.isfinite(C).all(1))
            seat = camera.find_seat(C[k], seed=p)
            seats.append(seat)
            for j in np.array_split(k, 10):
                pose[j], misfit[j] = camera.solve_pose(seat, C[j])
        np.savez_compressed(path, pose=pose.astype(np.float32), misfit=misfit.astype(np.float32), seat=np.array(seats), half=half.astype(np.int8))
    z = np.load(path)
    return dict(pose=z["pose"].astype(float), misfit=z["misfit"], seat=z["seat"], half=z["half"])


MAX_MISFIT, STEP = 1.0, 2   # frames with a worse fit are dropped; every 2nd frame (5 per second) is used


def summary(match, offset=boards.OFFSET):
    """Per-match, per-half seconds on screen and picture area for the 239 board metres."""
    path = os.path.join(DATA, f"{match}_summary_{offset:g}.npz")
    j = info(match)
    if not os.path.exists(path):
        cam = recover(match)
        S = boards.segments(j["pitch_length"], j["pitch_width"], offset)
        T, A, sec, aim = np.zeros((2, boards.N)), np.zeros((2, boards.N)), np.zeros(2), []
        for p in (0, 1):
            k = np.flatnonzero((cam["half"] == p + 1) & (cam["misfit"] < MAX_MISFIT))
            t, a = boards.totals(cam["pose"][k[::STEP]], cam["seat"][p], S)
            T[p], A[p], sec[p] = t * STEP / 10, a * STEP / 10, len(k[::STEP]) * STEP / 10
            aim.append(aims(cam["pose"][k], cam["seat"][p]))
        aim = np.concatenate(aim)
        aim = aim[np.linspace(0, len(aim) - 1, 900).astype(int)]
        np.savez_compressed(path, T=T, A=A, sec=sec, aim=aim, seat=cam["seat"],
                            misfit=np.nanpercentile(cam["misfit"], [50, 95, 99]), covered=np.isfinite(cam["misfit"]).mean())
    out = dict(np.load(path))
    out.update(match=match, venue=venue_key(j), name=j["stadium"]["name"], length=j["pitch_length"], width=j["pitch_width"])
    return out


def aims(pose, seat):
    """Where the picture centre lands, and framing (focal / distance), free of the seat."""
    d = camera.axes(pose[:, 0], pose[:, 1])[0]
    t = -seat[2] / np.minimum(d[:, 2], -.03)
    return np.c_[seat[0] + t * d[:, 0], seat[1] + t * d[:, 1], np.exp(pose[:, 2]) / t]


ALIAS = {"Bankwest Stadium": "CommBank Stadium", "Melbourne Rectangular Stadium": "AAMI Park"}  # renamed grounds


def venue_key(j):
    return ALIAS.get(j["stadium"]["name"], j["stadium"]["name"])
