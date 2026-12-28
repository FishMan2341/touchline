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


def built():
    """The site's build module, and a reader for files under site/."""
    import importlib.util, os, sys
    from touchline import data
    site = os.path.join(data.ROOT, "site")
    if "build" not in sys.modules:
        spec = importlib.util.spec_from_file_location("build", os.path.join(site, "generator", "build.py"))
        sys.modules["build"] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules["build"])
    return sys.modules["build"], lambda p: open(os.path.join(site, p), encoding="utf-8").read()


def visible(page):
    """The words a reader sees, screen by screen. Hidden scripts and the drawings' descriptions are left out."""
    import html, re
    body = re.sub(r"(?s)<(script|picture)\b.*?</\1>|<!--.*?-->", " ", page[page.index("<body"):])
    parts = re.split(r"(?=<section\b|<footer\b)", body)
    return [html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", p))).strip() for p in parts]


def test_pages_match_the_result_files():
    import json
    b, read = built()
    for path, text in b.pages().items():
        name = path.relative_to(b.SITE).as_posix()
        assert (json.loads(text) == json.loads(read(name))) if name.endswith("json") else (text == read(name)), name


def test_front_page_is_short():
    import re
    _, read = built()
    page = read("index.html")
    screens = [len([w for w in t.split() if re.search(r"\w", w)]) for t in visible(page)]
    assert sum(screens) <= 250 and max(screens) <= 60, screens
    line = re.sub("<.*?>", "", re.search(r"<h1>(.*?)</h1>", page)[1])
    assert len(line.split()) <= 10
    assert visible(page)[0] == f"Touchline {line} Scroll"
    assert "Far-side ads got" in line and "One ad" not in line      # halves were measured, not single ads
    for place in (re.sub("</?b>", "", read("generator/share.html")), read("../README.md"), re.search(r"<title>.*?</title>", page)[0], re.search(r'og:title" content=".*?"', page)[0]):
        assert line in place
    assert "Photo: a stadium in Poland, not one we measured." in " ".join(visible(page))


def test_front_page_numbers_come_from_the_data():
    """The template holds no typed number except the words "in 10", and what the build fills in follows from the result files."""
    import json, os, re
    from touchline import data, followup
    b, read = built()
    for text in visible(read("generator/index.template.html")):
        assert not re.search(r"\d", re.sub(r"{{\w+}}", "", text).replace("in 10 TV pictures", "")), text
    load = lambda p: json.load(open(os.path.join(data.ROOT, "results", p), encoding="utf-8"))
    ratio, sealed = load("audit.json")["halves"]["geomean_lo_hi"][0], load("sealed.json")["matches"]
    page, words = read("index.html"), " ".join(visible(read("index.html")))
    assert 3.5 < ratio < 4 and "almost 4 times the airtime" in words and f"{ratio:.1f} times" in words
    assert len(sealed) == 6 and "six soccer matches" in words
    unseen = 1 - np.mean([m["covered"] for m in sealed])
    assert f"About {round(10 * unseen)} in 10" in words and page.count('class=gone') == round(10 * unseen)
    assert abs(float(re.search(r'class="near" style="width:([\d.]+)%', page)[1]) - 100 / ratio) < .1
    assert words.count(f"\u00a3{followup.ROCHDALE['behind_goal']:,}") == 2
    ledger = open(os.path.join(data.ROOT, "RESEARCH_LEDGER.md"), encoding="utf-8").read()
    assert round(float(re.search(r"Their far/near gap is about ([\d.]+)", ledger)[1])) == 2 and "a gap of about 2 times" in words


def test_drag_times_match_the_price_tool():
    import json, re
    from touchline import price
    _, read = built()
    got = json.loads(re.search(r'id="data">(.*?)</script>', read("index.html"))[1])
    walk = [("left", a) for a in range(-30, 31)] + [("far", a) for a in range(-49, 50)] + [("right", a) for a in range(30, -31, -1)]
    assert len(got["time"]) == len(walk) and walk[got["at"]] == ("right", -17)
    for (side, at), shown in zip(walk, got["time"]):
        n, unit = shown.split()
        assert abs(int(n) * dict(min=60, sec=1)[unit] - price.quote(side, at, 6)["seconds"]) <= (30 if unit == "min" else 5), (side, at, shown)
    script = read("front.js")          # the page walks the same path, in the same order
    assert "y = 30; y >= -30" in script and "x = -49; x <= 49" in script and "y = -30; y <= 30" in script


def test_rochdale_is_never_passed_off_as_measured():
    _, read = built()
    for page in ("index.html", "details/index.html"):
        for text in visible(read(page)):
            if "Rochdale" in text:
                assert "A-League" in text or "did not measure Rochdale's matches" in text, text[:80]


def test_links_and_old_addresses_work():
    import re
    b, read = built()
    pages = {p: read(p) for p in ("index.html", "details/index.html")}
    ids = {p: set(re.findall(r'\bid="([^"]+)"', t)) for p, t in pages.items()}
    for p, t in pages.items():
        links = re.findall(r'(?:href|src)="([^"]+)"', t) + [u.split()[0] for s in re.findall(r'srcset="([^"]+)"', t) for u in s.split(",")]
        for link in links:
            if link.startswith("http"):
                continue
            path, _, anchor = link.partition("#")
            target = ((b.SITE / p).parent / path).resolve() if path else b.SITE / p
            target = target / "index.html" if target.is_dir() else target
            assert target.exists(), (p, link)
            assert not anchor or anchor in ids[target.relative_to(b.SITE).as_posix()], (p, link)
    old = set(re.search(r"\^#\(([\w|]+)\)", pages["index.html"])[1].split("|"))
    assert {"result", "test", "money", "limits", "method"} <= old <= ids["details/index.html"]
    assert not old & ids["index.html"]
