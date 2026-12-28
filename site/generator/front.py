"""Numbers and drawings for the short front page (index.template.html). Everything comes from the values build.py already has, or from the price tool."""
import json
import numpy as np
from touchline import boards, camera, price

AD = 6                       # metres, the 20 ft board in Rochdale AFC's price list
FRAME = 230                  # one real picture from web/segment.json, looking at the right-hand goal
WALK = [("left", a) for a in range(-30, 31)] + [("far", a) for a in range(-49, 50)] + [("right", a) for a in range(30, -31, -1)]
NEAR_GOAL, FAR_GOAL = WALK.index(("right", -17)), WALK.index(("right", 17))
near_word = lambda v: f"{round(v)} times"


def airtime(side, at):
    """A length of time as a person would say it: whole minutes, or tens of seconds when it is short."""
    s = price.quote(side, at, AD)["seconds"]
    return f"{round(s / 60)} min" if s >= 45 else f"{round(s, -1):.0f} sec"


def field(half=False):
    """White lines of a 105 by 68 m field, y pointing at the camera. With half, only the right-hand end."""
    x = -12 if half else -52.5
    box = lambda s, d, w: f"M{s * 52.5} {-w / 2}H{s * (52.5 - d)}V{w / 2}H{s * 52.5}"
    ends = "".join(box(s, d, w) for s in ((1,) if half else (-1, 1)) for d, w in ((16.5, 40.32), (5.5, 18.32)))
    circle = "M0 -9.15A9.15 9.15 0 0 1 0 9.15" + ("" if half else "A9.15 9.15 0 0 1 0 -9.15")
    if half: circle += "M0 -9.15A9.15 9.15 0 0 0 0 9.15"
    edge = f"M{x} -34H52.5V34H{x}" + ("" if half else "Z")
    goals = "".join(f"M{s * 52.5} -3.66h{s * 2.4}v7.32h{-s * 2.4}" for s in ((1,) if half else (-1, 1)))
    return f'<path class="lines" d="{edge}M0 -34V34{circle}{ends}"/><path class="net" d="{goals}"/>'


def cam(x, y):
    return f'<path class="cam" d="M{x - 3.4} {y - 2.4}h6.8v4.8h-6.8zM{x - 1.5} {y - 4.6}h3v2.4h-3z"/><text x="{x + 5.4}" y="{y + 1.7}">TV camera</text>'


def view(clip):
    """What the camera saw in one frame, and which boards behind the goal were in the picture."""
    pose = np.array(clip["pose"][FRAME], float) * clip["pose_scale"]
    seat = np.array(clip["seat"])
    d, r, u = (v[0] for v in camera.axes(pose[:1], pose[1:2]))
    length, width = clip["pitch"]
    stop = [(1, width / 2 + boards.OFFSET + 1.5), (0, length / 2 + boards.OFFSET + 1.5)]
    def foot(X, Y):
        v = d + X / pose[2] * r + Y * camera.ASPECT / pose[2] * u
        t = [-seat[2] / v[2]] if v[2] < -1e-6 else []
        t += [(lim - seat[a]) / v[a] for a, lim in stop if v[a] > 0]
        return seat[:2] + min(t) * v[:2]
    left, right = [foot(-1, k) for k in (1, -1)], [foot(1, k) for k in (1, -1)]
    pts = [left[1], left[0], np.array([stop[1][1], stop[0][1]]), right[0], right[1]]
    shape = "M" + "L".join(f"{x:.1f} {-y:.1f}" for x, y in pts) + "Z"
    logpose = np.array([[pose[0], pose[1], np.log(pose[2])]])
    on = boards.exposure(logpose, seat, boards.segments(float(length), float(width)))[0][0][boards.RIGHT]
    x = 105 / 2 + boards.OFFSET
    ads = "".join(f'<rect class="{"lit" if on[a:b].mean() > .5 else "out"}" x="{x}" y="{-boards.END_Y[b - 1] - .5 + .4:.1f}" width="4" height="{b - a - .8:.1f}"/>' for a, b in ((0, 7), (7, 14), (14, 21), (21, 28), (28, 39), (39, 46), (46, 53), (53, 60), (60, 67)))
    rays = f'M{seat[0]:.1f} {-seat[1]:.1f}L{left[1][0]:.1f} {-left[1][1]:.1f}M{seat[0]:.1f} {-seat[1]:.1f}L{right[1][0]:.1f} {-right[1][1]:.1f}'
    return (f'<svg class="view" viewBox="-13 -44 76 107" role="img" aria-label="A soccer field from above. The TV camera is on the near side. In this picture it sees the ads on the far side of the goal, and misses the ones nearest to it.">'
            f'{field(True)}<path class="seen" d="{shape}"/><path class="rays" d="{rays}"/>{ads}{cam(round(seat[0], 1), 57)}</svg>')


def values(b, V):
    """b is the build module, V its values for the details page."""
    hidden = round(10 * (1 - np.mean([q["covered"] for q in b.SEALED["matches"]])))
    ratio = b.HALVES["geomean_lo_hi"][0]
    assert ratio < 4 and round(ratio) == 4, "the line says almost 4 times"
    line = f"Same goal. Far-side ads got almost {round(ratio)} times the airtime."
    club = V["roch_goal_price"]
    return dict(
        ratio=V["ratio"], line=line, matches={6: "six"}[len(b.SEALED["matches"])], hidden=str(hidden), near_w=f"{100 / ratio:.1f}", club_price=club, other=near_word(float(V["pub_far"])),
        story=f"In {({6: 'six'}[len(b.SEALED['matches'])])} A-League soccer matches, ads on the far side of the goal were on the main TV camera {V['ratio']} times as long as ads on the near side.",
        line_h1=line.replace("Far-side", "<b>Far-side</b>"), share_alt=f"An empty soccer stadium with a row of blank ad boards behind the goal. The words say: {line}",
        view=view(b.CLIP), screens="".join(f'<i{" class=gone" if i >= 10 - hidden else ""}></i>' for i in range(10)),
        field=field(), cam=cam(0, 57), start=airtime(*WALK[NEAR_GOAL]),
        ads=json.dumps(dict(at=NEAR_GOAL, time=[airtime(*w) for w in WALK]), separators=(",", ":")))
