import numpy as np
from touchline import boards, camera, models, score

SEAT = np.array([1.5, -62., 16.])


def scene(n=300, seed=0):
    r = np.random.default_rng(seed)
    tx, ty = r.uniform(-38, 38, n), r.uniform(-8, 12, n)
    dy = ty - SEAT[1]
    dist = np.hypot(tx - SEAT[0], dy)
    return np.c_[np.arctan2(tx - SEAT[0], dy), np.arctan2(SEAT[2], dist), np.log(r.uniform(3.2, 5, n))]


def test_known_camera_is_recovered_from_corners():
    pose = scene()
    C = camera.corners(pose, SEAT)
    seat = camera.find_seat(C)
    assert np.abs(seat - SEAT).max() < .05
    got, misfit = camera.solve_pose(seat, C)
    assert np.abs(got - pose).max() < 2e-3 and misfit.max() < .02


def test_recovery_survives_corner_noise():
    C = camera.corners(scene(), SEAT)
    noisy = C + np.random.default_rng(1).normal(0, .2, C.shape) * np.array([1, 0, 1, 1, 1, 1, 1, 0])
    seat = camera.find_seat(noisy)
    assert np.hypot(*(seat - SEAT)[:2]) < 1.5 and abs(seat[2] - SEAT[2]) < 1.


def test_exposure_matches_hand_projection():
    # level look straight at the far boards: depth d, focal f -> width f/d, height .9 f/d (frame is 2 by 2*9/16)
    seat = np.array([0., -60., .45])
    pose = np.array([[0., 0., np.log(4.)]])
    on, area = boards.exposure(pose, seat, boards.segments())
    i = 52                                       # x = 0
    d = 34 + 4 + 60
    assert on[0, i] and np.isclose(area[0, i], (4 / d) * (.9 * 4 / d) / (4 * 9 / 16))
    assert not on[0, 0]                          # x = -52 is outside a +-24.5 m view


def test_layout_and_symmetry():
    S = boards.segments(105, 68, 4)
    assert S.shape == (boards.N, 2, 2)
    assert np.allclose(S[boards.LEFT][:, 0, 0], -56.5) and np.allclose(S[:105, 0, 1], 38)
    v = np.random.default_rng(0).random(boards.N)
    s = boards.symmetric(v)
    assert np.isclose(s.sum(), v.sum()) and np.allclose(s[boards.LEFT], s[boards.RIGHT])


def test_replay_reproduces_its_own_camera():
    from touchline import data
    pose = scene(400)
    seat = SEAT * [0, 1, 1]
    direct = models.unit(boards.symmetric(boards.totals(pose, seat, boards.segments())[1]))
    again = models.replay(seat, data.aims(pose, seat), 105, 68)
    assert models.misplaced(again, direct) < .5


def test_misplaced_budget_and_tariff():
    a, b = np.zeros(239), np.zeros(239)
    a[0], b[1] = 1, 1
    assert models.misplaced(a, a) == 0 and models.misplaced(a, b) == 100
    t = models.tariff(np.random.default_rng(0).random((3, 239)), models.ZONE6)
    assert len(np.unique(t.round(12))) == 6 and np.isclose(t.sum(), 1)


def test_corner_count_agrees_with_the_camera_model():
    from touchline import audit
    pose = scene(400)
    quads = camera.corners(pose, SEAT).reshape(-1, 4, 2)
    S = boards.segments()
    flat = audit.inside(quads, S.mean(1)[105:]).sum(0)
    on, _ = boards.exposure(pose, SEAT, S, height=1e-6)
    assert abs(flat.sum() / on[:, 105:].sum() - 1) < .02
    assert audit.halves(np.where(audit.Y > 0, 3., 1.)) == 3


def test_interval_is_student_t():
    m, lo, hi = score.interval([1, 2, 3])
    assert m == 2 and np.isclose(hi - m, 4.3027 / np.sqrt(3), atol=1e-3)


def test_exported_segment_matches_the_package_projection():
    import json, os
    from touchline import data
    web = os.path.join(data.ROOT, "web")
    g, s, e = (json.load(open(os.path.join(web, n + ".json"))) for n in ("geometry", "segment", "exposure"))
    assert len(g["boards"]["segments"]) == len(e["mean"]) == boards.N
    assert len(s["pose"]) == len(s["ball_cm"]) == len(s["players"]) == 450
    pose = np.array(s["pose"]) * s["pose_scale"]
    pose[:, 2] = np.log(pose[:, 2])
    on, _ = boards.exposure(pose, np.array(s["seat"]), np.array(g["boards"]["segments"]))
    assert on.any(1).mean() > .95            # the main camera nearly always shows some board
    assert not {"player_id", "name"} & set(s)


def test_price_of_whole_perimeter_matches_the_published_split():
    import json, os
    from touchline import data, price
    b = json.load(open(os.path.join(data.ROOT, "results", "followup.json")))["budget"]
    want = dict(map=b["exposure_map"], rochdale=b["plans"]["rochdale, arc = far side up to the corners"]["split"],
                nielsen=b["plans"]["nielsen midpoints, zones treated as equal length"]["split"])
    for name, w in want.items():
        far = price.quote("far", 0, 105)[name]
        goal = sum(price.quote(s, 17, 33)[name] for s in ("left", "right"))
        near = sum(price.quote(s, -16.5, 34)[name] for s in ("left", "right"))
        assert abs(far - w["halfway"] - w["wing"] - w["corner"]) < 5
        assert abs(goal - w["goal_far_side"]) < 5 and abs(near - w["goal_camera_side"]) < 5


def test_board_that_does_not_fit_is_refused():
    import pytest
    from touchline import price
    with pytest.raises(ValueError):
        price.quote("left", 33, 6)


def test_page_matches_the_result_files():
    import importlib.util, json, os
    from touchline import data
    site = os.path.join(data.ROOT, "site")
    spec = importlib.util.spec_from_file_location("build", os.path.join(site, "generator", "build.py"))
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    read = lambda *p: open(os.path.join(site, *p), encoding="utf-8").read()
    assert b.fill(read("generator", "index.template.html"), b.values()) == read("index.html")
    assert json.loads(json.dumps(b.clip())) == json.loads(read("data.json"))
